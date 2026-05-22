import pandas as pd
import numpy as np
import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "prescriptions.db")

# On fixe une graine pour que les données générées soient
# toujours les mêmes à chaque exécution
np.random.seed(42)

def charger_medicaments():
    """
    Charge les médicaments depuis la base de données.
    """
    connexion = sqlite3.connect(DB_PATH)
    curseur = connexion.cursor()
    curseur.execute("SELECT * FROM medicaments")
    lignes = curseur.fetchall()
    connexion.close()

    medicaments = {}
    for ligne in lignes:
        medicaments[ligne[1]] = {
            "id":                 ligne[0],
            "dose_min":           ligne[2],
            "dose_max":           ligne[3],
            "age_min_sa":         ligne[4],
            "voies_autorisees":   ligne[5].split(","),
            "contre_indique_neo": bool(ligne[6])
        }
    return medicaments


def generer_prescription(medicament, regles):
    """
    Génère une prescription aléatoire pour un médicament donné.
    Elle peut être correcte, en surdosage, sous-dosée, etc.
    """
    poids_kg  = round(np.random.uniform(0.5, 4.5), 1)
    age_sa    = int(np.random.randint(24, 42))
    voies     = ["IV", "PO", "IM"]

    # Contre-indication absolue
    if regles["contre_indique_neo"]:
        dose_mg = round(np.random.uniform(1, 20), 1)
        voie    = np.random.choice(voies)
        etiquette = "erreur"
        return poids_kg, dose_mg, age_sa, voie, etiquette

    # On tire au sort le type de prescription à générer
    # 60% correctes, 20% erreurs, 20% ambiguës
    tirage = np.random.random()

    if tirage < 0.60:
        # Prescription correcte
        dose_par_kg = np.random.uniform(
            regles["dose_min"],
            regles["dose_max"]
        )
        voie = np.random.choice(regles["voies_autorisees"])
        if age_sa >= regles["age_min_sa"]:
            etiquette = "valide"
        else:
            etiquette = "erreur"

    elif tirage < 0.80:
        # Erreur : surdosage ou sous-dosage
        sous_ou_sur = np.random.random()
        if sous_ou_sur < 0.5:
            dose_par_kg = np.random.uniform(
                regles["dose_max"] * 1.2,
                regles["dose_max"] * 2.5
            )
        else:
            dose_par_kg = np.random.uniform(
                regles["dose_min"] * 0.1,
                regles["dose_min"] * 0.8
            )
        voie      = np.random.choice(regles["voies_autorisees"])
        etiquette = "erreur"

    else:
        # Ambiguë : dose limite ou voie incorrecte
        dose_par_kg = np.random.uniform(
            regles["dose_min"] * 0.85,
            regles["dose_min"] * 0.99
        )
        toutes_voies = ["IV", "PO", "IM"]
        voies_interdites = [
            v for v in toutes_voies
            if v not in regles["voies_autorisees"]
        ]
        if voies_interdites:
            voie = np.random.choice(voies_interdites)
        else:
            voie = np.random.choice(regles["voies_autorisees"])
        etiquette = "ambigu"

    dose_mg = round(dose_par_kg * poids_kg, 1)
    return poids_kg, dose_mg, age_sa, voie, etiquette


def generer_dataset(nb_prescriptions=500):
    """
    Génère un dataset complet de prescriptions simulées.
    """
    medicaments = charger_medicaments()
    noms_meds   = list(medicaments.keys())

    lignes = []

    for _ in range(nb_prescriptions):
        # On choisit un médicament au hasard
        nom_med = np.random.choice(noms_meds)
        regles  = medicaments[nom_med]

        poids_kg, dose_mg, age_sa, voie, etiquette = generer_prescription(
            nom_med, regles
        )

        # Calcul de la dose par kg (feature importante pour le ML)
        dose_par_kg = round(dose_mg / poids_kg, 3)

        # Encodage de la voie en nombre (le ML ne comprend pas les textes)
        voie_encode = {"IV": 0, "PO": 1, "IM": 2}.get(voie, 3)

        lignes.append({
            "medicament":    nom_med,
            "poids_kg":      poids_kg,
            "dose_mg":       dose_mg,
            "dose_par_kg":   dose_par_kg,
            "age_sa":        age_sa,
            "voie":          voie,
            "voie_encode":   voie_encode,
            "etiquette":     etiquette
        })

    df = pd.DataFrame(lignes)
    return df


def sauvegarder_dataset(df):
    """
    Sauvegarde le dataset en fichier CSV dans le dossier data/.
    """
    chemin = os.path.join(os.path.dirname(__file__), "dataset.csv")
    df.to_csv(chemin, index=False)
    print(f"Dataset sauvegardé : {chemin}")
    return chemin


def afficher_stats(df):
    """
    Affiche les statistiques du dataset généré.
    """
    print(f"\n{'='*45}")
    print(f"  Dataset généré : {len(df)} prescriptions")
    print(f"{'='*45}")

    print("\nRépartition par étiquette :")
    for etiquette, compte in df["etiquette"].value_counts().items():
        pct = round(compte / len(df) * 100, 1)
        print(f"  {etiquette:<10} : {compte} ({pct}%)")

    print("\nRépartition par médicament :")
    for med, compte in df["medicament"].value_counts().items():
        print(f"  {med:<15} : {compte}")

    print("\nAperçu des 5 premières lignes :")
    print(df.head().to_string(index=False))


if __name__ == "__main__":
    print("Génération du dataset en cours...")
    df = generer_dataset(500)
    afficher_stats(df)
    sauvegarder_dataset(df)