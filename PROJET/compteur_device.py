# Mon deuxième counter : connexions de clés USB (device.csv) par (utilisateur, jour).
# Structure hyper similaire à compteur_logons.py, s'y référer en doute
# Il y a fallu ajouter un préfixe device aux colonnes (pour éviter les collisions (doublons?) avec logon)
# Les jours sans aucune clé USB n'apparaissent pas (c'est pas comme logon, parfois les gens n'utilisent pas USB)
from pathlib import Path
import pandas as kungfupanda
from parametres import HEURE_DEBUT_TRAVAIL, HEURE_FIN

DOSSIER = Path("r4.2")
FICHIER_DEVICE = DOSSIER / "device.csv"
SORTIE = Path("OUTPUT") / "device_par_jour.csv"

def construire_table(chemin):
    tableaupanda = kungfupanda.read_csv(chemin, usecols=["date", "user", "pc", "activity"])

    # pareil que logon (mois/jour/année heure:minute:seconde)
    tableaupanda["date"] = kungfupanda.to_datetime(tableaupanda["date"], format="%m/%d/%Y %H:%M:%S")
    tableaupanda["jour"] = tableaupanda["date"].dt.date
    tableaupanda["heure"] = tableaupanda["date"].dt.hour + tableaupanda["date"].dt.minute / 60
    tableaupanda["hors_horaire"] = (tableaupanda["heure"] < HEURE_DEBUT_TRAVAIL) | (tableaupanda["heure"] >= HEURE_FIN)

    # on compte seulement les branchements, pas les dépranchements (même logique que logins/logoff)
    connexions = tableaupanda[tableaupanda["activity"] == "Connect"]
    if connexions.empty:
        # nécessaire justeeee au cas que la valeur n'est pas "Connect", on affiche celles qui existent vraiment
        valeurs = tableaupanda["activity"].unique()
        raise ValueError(f"Aucune ligne 'Connect' trouvée. Valeurs de activity : {valeurs}")

    return connexions.groupby(["user", "jour"]).agg(
        device_nb_connexions=("pc", "size"),
        device_premiere_heure=("heure", "min"),
        device_nb_pc_distincts=("pc", "nunique"),
        device_nb_hors_horaire=("hors_horaire", "sum"),
    ).reset_index()

def main():
    # Les noms device_... sont longs : sans ça, pandas cache des colonnes avec des "..." dans le terminal et c'est frustrant
    kungfupanda.set_option("display.max_columns", None)
    kungfupanda.set_option("display.width", 200)

    if not FICHIER_DEVICE.is_file():
        print(f"Fichier introuvable: {FICHIER_DEVICE}")
        return

    table = construire_table(FICHIER_DEVICE)

    print(f"Lignes (user, jour): {len(table)}")
    print(f"Utilisateurs distincts: {table['user'].nunique()}")
    print(f"Période: {table['jour'].min()} -> {table['jour'].max()}\n")
    print(table.head(10))
    print(table.describe())

    SORTIE.parent.mkdir(exist_ok=True)
    table.to_csv(SORTIE, index=False)
    print(f"\nTableau sauvegardé ici: {SORTIE}!!")

if __name__ == "__main__":
    main()