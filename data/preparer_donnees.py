import pandas as pd
import numpy as np
import os
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.model_selection import train_test_split
import joblib

DATA_PATH  = os.path.join(os.path.dirname(__file__), "dataset.csv")
MODEL_DIR  = os.path.join(os.path.dirname(__file__), "..", "models")

def charger_et_preparer():
    # 1. Chargement du CSV
    df = pd.read_csv(DATA_PATH)
    print(f"Dataset chargé : {len(df)} lignes")

    # 2. Encodage du médicament en nombre
    encodeur_med = LabelEncoder()
    df["medicament_encode"] = encodeur_med.fit_transform(df["medicament"])

    # 3. Sélection des features (colonnes utilisées par le ML)
    features = [
        "medicament_encode",
        "poids_kg",
        "dose_mg",
        "dose_par_kg",
        "age_sa",
        "voie_encode"
    ]

    X = df[features]
    y = df["etiquette"]

    # 4. Normalisation (met toutes les valeurs sur la même échelle)
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)

    # 5. Séparation entraînement / test (80% / 20%)
    X_train, X_test, y_train, y_test = train_test_split(
        X_scaled, y, test_size=0.2, random_state=42, stratify=y
    )

    print(f"Entraînement : {len(X_train)} lignes")
    print(f"Test         : {len(X_test)} lignes")

    # 6. Sauvegarde de l'encodeur et du scaler pour les réutiliser plus tard
    os.makedirs(MODEL_DIR, exist_ok=True)
    joblib.dump(encodeur_med, os.path.join(MODEL_DIR, "encodeur_med.pkl"))
    joblib.dump(scaler,       os.path.join(MODEL_DIR, "scaler.pkl"))
    print("Encodeur et scaler sauvegardés dans models/")

    return X_train, X_test, y_train, y_test

if __name__ == "__main__":
    X_train, X_test, y_train, y_test = charger_et_preparer()
    print("\nDonnées prêtes pour l'entraînement du modèle ML.")