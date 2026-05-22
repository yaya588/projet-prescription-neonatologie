import pandas as pd
import numpy as np
import os
import joblib
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report, confusion_matrix
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.model_selection import train_test_split

DATA_PATH  = os.path.join(os.path.dirname(__file__), "..", "data", "dataset.csv")
MODEL_DIR  = os.path.dirname(__file__)

def charger_donnees():
    df = pd.read_csv(DATA_PATH)

    encodeur_med = joblib.load(os.path.join(MODEL_DIR, "encodeur_med.pkl"))
    scaler       = joblib.load(os.path.join(MODEL_DIR, "scaler.pkl"))

    df["medicament_encode"] = encodeur_med.transform(df["medicament"])

    features = [
        "medicament_encode",
        "poids_kg",
        "dose_mg",
        "dose_par_kg",
        "age_sa",
        "voie_encode"
    ]

    X = scaler.transform(df[features])
    y = df["etiquette"]

    return train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)


def entrainer():
    print("Chargement des données...")
    X_train, X_test, y_train, y_test = charger_donnees()

    print("Entraînement du Random Forest...")
    modele = RandomForestClassifier(
        n_estimators=100,   # 100 arbres de décision
        max_depth=10,       # profondeur maximale de chaque arbre
        random_state=42
    )
    modele.fit(X_train, y_train)
    print("Entraînement terminé !")

    # Évaluation sur les données de test
    y_pred = modele.predict(X_test)

    print(f"\n{'='*45}")
    print("  Résultats sur les données de test")
    print(f"{'='*45}")
    print(classification_report(y_test, y_pred))

    print("Matrice de confusion :")
    print(confusion_matrix(y_test, y_pred))

    # Importance des features
    features = [
        "medicament_encode",
        "poids_kg",
        "dose_mg",
        "dose_par_kg",
        "age_sa",
        "voie_encode"
    ]
    print("\nImportance des variables :")
    for feature, score in sorted(
        zip(features, modele.feature_importances_),
        key=lambda x: x[1],
        reverse=True
    ):
        barre = "█" * int(score * 50)
        print(f"  {feature:<22} {barre} {score:.3f}")

    # Sauvegarde du modèle
    chemin = os.path.join(MODEL_DIR, "modele_rf.pkl")
    joblib.dump(modele, chemin)
    print(f"\nModèle sauvegardé : {chemin}")

    return modele


def tester_manuellement(modele):
    encodeur_med = joblib.load(os.path.join(MODEL_DIR, "encodeur_med.pkl"))
    scaler       = joblib.load(os.path.join(MODEL_DIR, "scaler.pkl"))

    print(f"\n{'='*45}")
    print("  Test manuel sur 3 prescriptions")
    print(f"{'='*45}")

    cas = [
        {
            "nom":             "Amoxicilline correcte",
            "medicament":      "Amoxicilline",
            "poids_kg":        1.8,
            "dose_mg":         72.0,
            "dose_par_kg":     40.0,
            "age_sa":          32,
            "voie_encode":     0
        },
        {
            "nom":             "Gentamicine surdosage",
            "medicament":      "Gentamicine",
            "poids_kg":        1.5,
            "dose_mg":         15.0,
            "dose_par_kg":     10.0,
            "age_sa":          30,
            "voie_encode":     0
        },
        {
            "nom":             "Vancomycine ambiguë",
            "medicament":      "Vancomycine",
            "poids_kg":        2.0,
            "dose_mg":         19.0,
            "dose_par_kg":     9.5,
            "age_sa":          29,
            "voie_encode":     1
        },
    ]

    for c in cas:
        med_encode = encodeur_med.transform([c["medicament"]])[0]
        X = scaler.transform([[
            med_encode,
            c["poids_kg"],
            c["dose_mg"],
            c["dose_par_kg"],
            c["age_sa"],
            c["voie_encode"]
        ]])
        prediction   = modele.predict(X)[0]
        probabilites = modele.predict_proba(X)[0]
        classes      = modele.classes_

        print(f"\n  {c['nom']}")
        print(f"  Prédiction : {prediction.upper()}")
        print("  Probabilités :")
        for classe, prob in zip(classes, probabilites):
            print(f"    {classe:<10} : {prob:.1%}")


if __name__ == "__main__":
    modele = entrainer()
    tester_manuellement(modele)