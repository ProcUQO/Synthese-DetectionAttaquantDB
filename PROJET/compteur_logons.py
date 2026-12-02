# Première détection : compteur de logons par (utilisateur, jour).
# Produit un tableau de caractéristiques (une ligne = un utilisateur un jour donné)
# qui servira plus tard d'entrée à Isolation Forest (scikit-learn).
# Nécessite pandas : pip install pandas
# PARCE que pandas permet de travailler avec des données en tableau :-)
from pathlib import Path
import pandas as kungfupanda # le mot est dérivé de panel data mais un panda qui fait du sql, c'est bien plus drôle
from parametres import HEURE_DEBUT_TRAVAIL, HEURE_FIN

DOSSIER = Path("r4.2")
FICHIER_LOGON = DOSSIER / "logon.csv"
SORTIE = Path("OUTPUT") / "logon_par_jour.csv"

# (voir plus bas) pour l'instant, mon code est concentré uniquement sur logon.cvs
def construire_table(chemin):
    tableaupanda = kungfupanda.read_csv(chemin, usecols=["date", "user", "pc", "activity"])

    # Mon tableau devrait être en : mois/jour/année heure:minute:seconde
    tableaupanda["date"] = kungfupanda.to_datetime(tableaupanda["date"], format="%m/%d/%Y %H:%M:%S")
    tableaupanda["jour"] = tableaupanda["date"].dt.date
    tableaupanda["heure"] = tableaupanda["date"].dt.hour + tableaupanda["date"].dt.minute / 60
    tableaupanda["hors_horaire"] = (tableaupanda["heure"] < HEURE_DEBUT_TRAVAIL) | (tableaupanda["heure"] >= HEURE_FIN)

    # On ne compte que les connexions (pas les déconnexions)
    logons = tableaupanda[tableaupanda["activity"] == "Logon"]

    # équivalent d'un SELECT user, jour, COUNT(*), ... inspiré par SQL
    return logons.groupby(["user", "jour"]).agg(
        nb_logons=("pc", "size"),
        premiere_heure=("heure", "min"),
        nb_pc_distincts=("pc", "nunique"),
        nb_hors_horaire=("hors_horaire", "sum"),
    ).reset_index()

def main():
    # c'est possible d'utiliser set_options avec pandas pour mettre un max de colonnes, width sur le display, 
    # mais c'est pas utile en ce moment
    # mettre le code ici plus tard quand il y aura autre paramètre que logon (un ''if'' s'il nexiste pas)

    table = construire_table(FICHIER_LOGON)

    print(f"Lignes (user, jour): {len(table)}")
    print(f"Utilisateurs distincts: {table['user'].nunique()}")
    print(f"Période: {table['jour'].min()} -> {table['jour'].max()}\n")
    print(table.head(10)) # pour les 10 premières lignes, qui sont celles de AAE0190. J'ai choisi 10 pour montrer les fin de semaine :)
    print(table.describe()) # d'une précision EXTRÊME, ça se réduit mais ça fait de magnifique données qui me donne l'air intello

    SORTIE.parent.mkdir(exist_ok=True)
    table.to_csv(SORTIE, index=False)
    SORTIE.parent.mkdir(exist_ok=True)
    table.to_csv(SORTIE, index=False)
    print(f"\nTableau sauvegardé ici: {SORTIE}!!")

if __name__ == "__main__":
    main()