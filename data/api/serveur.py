from flask import Flask, request, jsonify
from flask_cors import CORS
import joblib
import sqlite3
import os
import sys
 
sys.path.append(os.path.join(os.path.dirname(__file__), ".."))
from data.moteur_regles import verifier_prescription, sauvegarder_prescription, sauvegarder_alertes
 
app = Flask(__name__)
CORS(app)
 
MODEL_DIR = os.path.join(os.path.dirname(__file__), "..", "models")
DB_PATH   = os.path.join(os.path.dirname(__file__), "..", "data", "prescriptions.db")
 
def charger_modele():
    modele       = joblib.load(os.path.join(MODEL_DIR, "modele_rf.pkl"))
    encodeur_med = joblib.load(os.path.join(MODEL_DIR, "encodeur_med.pkl"))
    scaler       = joblib.load(os.path.join(MODEL_DIR, "scaler.pkl"))
    return modele, encodeur_med, scaler
 
modele, encodeur_med, scaler = charger_modele()
 
 
@app.route("/verifier", methods=["POST"])
def verifier():
    donnees = request.get_json()
 
    medicament = donnees.get("medicament")
    poids_kg   = float(donnees.get("poids_kg"))
    dose_mg    = float(donnees.get("dose_mg"))
    age_sa     = int(donnees.get("age_sa"))
    voie       = donnees.get("voie")
 
    # Étape 1 : moteur de règles
    resultat = verifier_prescription(medicament, poids_kg, dose_mg, age_sa, voie)
 
    # Étape 2 : si ambigu → modèle ML
    if resultat["statut"] == "ambigu":
        try:
            med_encode  = encodeur_med.transform([medicament])[0]
            voie_encode = {"IV": 0, "PO": 1, "IM": 2}.get(voie, 3)
            dose_par_kg = round(dose_mg / poids_kg, 3)
 
            X = scaler.transform([[
                med_encode, poids_kg, dose_mg,
                dose_par_kg, age_sa, voie_encode
            ]])
 
            prediction   = modele.predict(X)[0]
            probabilites = modele.predict_proba(X)[0]
            classes      = modele.classes_
 
            resultat["statut"]       = prediction
            resultat["source_ml"]    = True
            resultat["probabilites"] = {
                c: round(float(p), 3)
                for c, p in zip(classes, probabilites)
            }
        except Exception as e:
            resultat["ml_erreur"] = str(e)
 
    # Étape 3 : sauvegarde en base
    prescription_id = sauvegarder_prescription(
        medicament, poids_kg, dose_mg, age_sa, voie, resultat["statut"]
    )
    if prescription_id and resultat["alertes"]:
        sauvegarder_alertes(prescription_id, resultat["alertes"])
 
    resultat["prescription_id"] = prescription_id
    return jsonify(resultat)
 
 
@app.route("/medicaments", methods=["GET"])
def liste_medicaments():
    connexion = sqlite3.connect(DB_PATH)
    curseur   = connexion.cursor()
    curseur.execute("SELECT nom, dose_min_mg_kg, dose_max_mg_kg FROM medicaments")
    lignes    = curseur.fetchall()
    connexion.close()
 
    return jsonify([
        {"nom": l[0], "dose_min": l[1], "dose_max": l[2]}
        for l in lignes
    ])
 
 
@app.route("/ping", methods=["GET"])
def ping():
    return jsonify({"statut": "ok", "message": "Serveur actif"})
 
 
if __name__ == "__main__":
    print("Serveur Flask démarré sur http://localhost:5000")
    app.run(debug=True, port=5000)