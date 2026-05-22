import sqlite3
import os

# On définit le chemin vers notre fichier de base de données
DB_PATH = os.path.join(os.path.dirname(__file__), "prescriptions.db")

def creer_base():
    connexion = sqlite3.connect(DB_PATH)
    curseur = connexion.cursor()

    # Table 1 : les médicaments et leurs règles
    curseur.execute("""
        CREATE TABLE IF NOT EXISTS medicaments (
            id INTEGER PRIMARY KEY,
            nom TEXT NOT NULL,
            dose_min_mg_kg REAL NOT NULL,
            dose_max_mg_kg REAL NOT NULL,
            age_min_sa INTEGER NOT NULL,
            voies_autorisees TEXT NOT NULL,
            contre_indique_neo INTEGER DEFAULT 0
        )
    """)

    # Table 2 : les prescriptions
    curseur.execute("""
        CREATE TABLE IF NOT EXISTS prescriptions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            medicament_id INTEGER NOT NULL,
            poids_kg REAL NOT NULL,
            dose_mg REAL NOT NULL,
            age_gestationnel_sa INTEGER NOT NULL,
            voie TEXT NOT NULL,
            statut TEXT DEFAULT 'en_attente',
            FOREIGN KEY (medicament_id) REFERENCES medicaments(id)
        )
    """)

    # Table 3 : les alertes générées
    curseur.execute("""
        CREATE TABLE IF NOT EXISTS alertes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            prescription_id INTEGER NOT NULL,
            type_erreur TEXT NOT NULL,
            message TEXT NOT NULL,
            source TEXT NOT NULL,
            date_creation TEXT DEFAULT (datetime('now')),
            FOREIGN KEY (prescription_id) REFERENCES prescriptions(id)
        )
    """)

    connexion.commit()
    connexion.close()
    print("Base de données créée avec succès !")


def remplir_medicaments():
    connexion = sqlite3.connect(DB_PATH)
    curseur = connexion.cursor()

    medicaments = [
        (1, "Amoxicilline",  25.0, 50.0, 28, "IV,PO", 0),
        (2, "Gentamicine",    3.0,  5.0, 26, "IV,IM", 0),
        (3, "Phenobarbital", 15.0, 20.0, 24, "IV,PO", 0),
        (4, "Ibuprofene",     0.0,  0.0, 99, "",      1),
        (5, "Vancomycine",   10.0, 15.0, 28, "IV",    0),
    ]

    curseur.executemany("""
        INSERT OR IGNORE INTO medicaments
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, medicaments)

    connexion.commit()
    connexion.close()
    print("Médicaments insérés avec succès !")


def afficher_medicaments():
    connexion = sqlite3.connect(DB_PATH)
    curseur = connexion.cursor()

    curseur.execute("SELECT * FROM medicaments")
    lignes = curseur.fetchall()

    print("\n--- Médicaments dans la base ---")
    for ligne in lignes:
        print(ligne)

    connexion.close()


# Point d'entrée : on exécute tout
if __name__ == "__main__":
    creer_base()
    remplir_medicaments()
    afficher_medicaments()