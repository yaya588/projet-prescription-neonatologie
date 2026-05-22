import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "prescriptions.db")


def charger_regles(nom_medicament):
    """
    Lit les règles d'un médicament depuis la base de données.
    Retourne un dictionnaire avec toutes ses informations.
    """
    connexion = sqlite3.connect(DB_PATH)
    curseur = connexion.cursor()

    curseur.execute("""
        SELECT id, nom, dose_min_mg_kg, dose_max_mg_kg,
               age_min_sa, voies_autorisees, contre_indique_neo
        FROM medicaments
        WHERE nom = ?
    """, (nom_medicament,))

    ligne = curseur.fetchone()
    connexion.close()

    if ligne is None:
        return None

    return {
        "id":                  ligne[0],
        "nom":                 ligne[1],
        "dose_min":            ligne[2],
        "dose_max":            ligne[3],
        "age_min_sa":          ligne[4],
        "voies_autorisees":    ligne[5].split(","),
        "contre_indique_neo":  bool(ligne[6])
    }


def verifier_prescription(medicament, poids_kg, dose_mg, age_sa, voie):
    """
    Vérifie une prescription contre les règles.
    Retourne un dictionnaire avec le statut et la liste des alertes.
    """
    alertes = []
    regles = charger_regles(medicament)

    # Médicament inconnu dans la base
    if regles is None:
        alertes.append({
            "type":    "medicament_inconnu",
            "message": f"Le médicament '{medicament}' est introuvable dans la base.",
            "gravite": "critique"
        })
        return {"statut": "erreur", "alertes": alertes}

    # Règle 0 : contre-indication absolue
    if regles["contre_indique_neo"]:
        alertes.append({
            "type":    "contre_indication",
            "message": f"{medicament} est contre-indiqué en néonatologie.",
            "gravite": "critique"
        })
        return {"statut": "erreur", "alertes": alertes}

    # Calcul de la dose par kg
    dose_par_kg = dose_mg / poids_kg

    # Règle 1 : dose trop faible
    if dose_par_kg < regles["dose_min"]:
        alertes.append({
            "type":    "dose_trop_faible",
            "message": f"Dose {dose_par_kg:.2f} mg/kg inférieure au minimum "
                       f"({regles['dose_min']} mg/kg).",
            "gravite": "avertissement"
        })

    # Règle 2 : surdosage
    elif dose_par_kg > regles["dose_max"]:
        alertes.append({
            "type":    "surdosage",
            "message": f"Dose {dose_par_kg:.2f} mg/kg dépasse le maximum "
                       f"({regles['dose_max']} mg/kg).",
            "gravite": "critique"
        })

    # Règle 3 : voie non autorisée
    if voie not in regles["voies_autorisees"]:
        alertes.append({
            "type":    "voie_interdite",
            "message": f"Voie '{voie}' non autorisée pour {medicament}. "
                       f"Autorisées : {', '.join(regles['voies_autorisees'])}.",
            "gravite": "critique"
        })

    # Règle 4 : âge gestationnel insuffisant
    if age_sa < regles["age_min_sa"]:
        alertes.append({
            "type":    "age_insuffisant",
            "message": f"Âge gestationnel {age_sa} SA inférieur au minimum requis "
                       f"({regles['age_min_sa']} SA) pour {medicament}.",
            "gravite": "critique"
        })

    # Déterminer le statut final
    gravites = [a["gravite"] for a in alertes]

    if "critique" in gravites:
        statut = "erreur"
    elif "avertissement" in gravites:
        statut = "ambigu"
    else:
        statut = "valide"

    return {"statut": statut, "alertes": alertes}


def sauvegarder_prescription(medicament, poids_kg, dose_mg, age_sa, voie, statut):
    """
    Sauvegarde une prescription dans la base de données.
    """
    connexion = sqlite3.connect(DB_PATH)
    curseur = connexion.cursor()

    curseur.execute("SELECT id FROM medicaments WHERE nom = ?", (medicament,))
    ligne = curseur.fetchone()

    if ligne is None:
        connexion.close()
        return None

    medicament_id = ligne[0]

    curseur.execute("""
        INSERT INTO prescriptions
            (medicament_id, poids_kg, dose_mg, age_gestationnel_sa, voie, statut)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (medicament_id, poids_kg, dose_mg, age_sa, voie, statut))

    prescription_id = curseur.lastrowid
    connexion.commit()
    connexion.close()

    return prescription_id


def sauvegarder_alertes(prescription_id, alertes):
    """
    Sauvegarde les alertes liées à une prescription.
    """
    connexion = sqlite3.connect(DB_PATH)
    curseur = connexion.cursor()

    for alerte in alertes:
        curseur.execute("""
            INSERT INTO alertes (prescription_id, type_erreur, message, source)
            VALUES (?, ?, ?, ?)
        """, (prescription_id, alerte["type"], alerte["message"], "moteur_regles"))

    connexion.commit()
    connexion.close()


def tester_moteur():
    """
    Teste le moteur avec 4 cas concrets.
    """
    cas_tests = [
        {
            "nom":        "Cas 1 — Prescription correcte",
            "medicament": "Amoxicilline",
            "poids_kg":   1.8,
            "dose_mg":    72.0,
            "age_sa":     32,
            "voie":       "IV"
        },
        {
            "nom":        "Cas 2 — Surdosage",
            "medicament": "Gentamicine",
            "poids_kg":   1.5,
            "dose_mg":    15.0,
            "age_sa":     30,
            "voie":       "IV"
        },
        {
            "nom":        "Cas 3 — Contre-indication",
            "medicament": "Ibuprofene",
            "poids_kg":   2.0,
            "dose_mg":    20.0,
            "age_sa":     35,
            "voie":       "PO"
        },
        {
            "nom":        "Cas 4 — Dose faible + voie incorrecte",
            "medicament": "Vancomycine",
            "poids_kg":   2.0,
            "dose_mg":    10.0,
            "age_sa":     29,
            "voie":       "PO"
        },
    ]

    for cas in cas_tests:
        print(f"\n{'='*50}")
        print(f"{cas['nom']}")
        print(f"  Médicament : {cas['medicament']}")
        print(f"  Poids      : {cas['poids_kg']} kg")
        print(f"  Dose       : {cas['dose_mg']} mg")
        print(f"  Âge        : {cas['age_sa']} SA")
        print(f"  Voie       : {cas['voie']}")

        resultat = verifier_prescription(
            cas["medicament"], cas["poids_kg"],
            cas["dose_mg"],    cas["age_sa"], cas["voie"]
        )

        print(f"\n  Statut : {resultat['statut'].upper()}")

        if resultat["alertes"]:
            print("  Alertes :")
            for alerte in resultat["alertes"]:
                print(f"    [{alerte['gravite'].upper()}] {alerte['message']}")
        else:
            print("  Aucune alerte — prescription valide.")

        # Sauvegarde dans la base
        prescription_id = sauvegarder_prescription(
            cas["medicament"], cas["poids_kg"],
            cas["dose_mg"],    cas["age_sa"],
            cas["voie"],       resultat["statut"]
        )

        if prescription_id and resultat["alertes"]:
            sauvegarder_alertes(prescription_id, resultat["alertes"])
            print(f"  Sauvegardé en base (ID prescription : {prescription_id})")


if __name__ == "__main__":
    tester_moteur()