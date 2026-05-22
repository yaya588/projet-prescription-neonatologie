import joblib
import pandas as pd
import os
import sys

sys.path.append(os.path.join(os.path.dirname(__file__), ".."))
from sklearn.metrics import classification_report, confusion_matrix

MODEL_DIR = os.path.join(os.path.dirname(__file__), "..", "models")
DATA_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "dataset.csv")


def evaluer():
    # Chargement
    modele       = joblib.load(os.path.join(MODEL_DIR, "modele_rf.pkl"))
    encodeur_med = joblib.load(os.path.join(MODEL_DIR, "encodeur_med.pkl"))
    scaler       = joblib.load(os.path.join(MODEL_DIR, "scaler.pkl"))

    df = pd.read_csv(DATA_PATH)
    df["medicament_encode"] = encodeur_med.transform(df["medicament"])

    features = [
        "medicament_encode", "poids_kg", "dose_mg",
        "dose_par_kg", "age_sa", "voie_encode"
    ]

    X = scaler.transform(df[features])
    y = df["etiquette"]

    y_pred = modele.predict(X)

    print(f"\n{'='*50}")
    print("  RAPPORT D'ÉVALUATION FINAL DU SYSTÈME")
    print(f"{'='*50}")
    print(classification_report(y, y_pred))

    cm = confusion_matrix(y, y_pred, labels=["valide", "ambigu", "erreur"])
    print("Matrice de confusion (valide / ambigu / erreur) :")
    print(f"             valide  ambigu  erreur")
    for i, ligne in enumerate(["valide", "ambigu", "erreur"]):
        print(f"  {ligne:<10}  {cm[i][0]:>5}   {cm[i][1]:>5}   {cm[i][2]:>5}")

    # Métriques clés
    rapport = classification_report(y, y_pred, output_dict=True)
    sensibilite = rapport["erreur"]["recall"]
    vpp         = rapport["erreur"]["precision"]
    f1          = rapport["erreur"]["f1-score"]

    print(f"\n--- Métriques clés pour la détection d'erreurs ---")
    print(f"  Sensibilité (recall)  : {sensibilite:.1%}")
    print(f"  VPP (precision)       : {vpp:.1%}")
    print(f"  F1-score              : {f1:.1%}")

    if sensibilite >= 0.80:
        print("\n  Sensibilité suffisante pour un usage clinique.")
    else:
        print("\n  Sensibilité insuffisante — plus de données nécessaires.")


if __name__ == "__main__":
    evaluer()