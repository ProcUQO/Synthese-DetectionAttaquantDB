# IMPORTANT : les étiquettes servent à ÉVALUER le résultat, pas à détecter
# (on ne les donnera pas à Isolation Forest, qui reste non supervisé).
# Nécessite r4.2/answers/insiders.csv et caracteristiques_par_jour.csv
from pathlib import Path
import pandas as kungfupanda

TABLE = Path("OUTPUT") / "caracteristiques_par_jour.csv"
INSIDERS = Path("r4.2") / "answers" / "insiders.csv"
SORTIE = Path("OUTPUT") / "avec_etiquettes.csv" # précédemment logon_avec_etiquettes

# !!! IMPORTANT
# Je tiens à mentionner que ce script a été partiellement rédigé 
# et révisé avec l'aide de l'intelligence artificielle. Il s'agit spécifiquement de
# la section utilisant lambda (au lieu du "mean" comme paramètre original, je
# n'étais pas satisfait du résultat) ainsi que le notna utilisé dans etiqueter. !!!

# Pour isoler les insiders de CERT 4.2
def charger_insiders(chemin):
    # dtype=str : pour justement ne pas mélanger aux autres datasets
    insiders = kungfupanda.read_csv(chemin, dtype=str)
    insiders = insiders[insiders["dataset"] == "4.2"].copy()
    # j'ignoer les heures, car je juge que cela n'est pas pertinent (le focus étant sur les dates)
    insiders["start"] = kungfupanda.to_datetime(insiders["start"], format="%m/%d/%Y %H:%M:%S").dt.normalize() 
    insiders["end"] = kungfupanda.to_datetime(insiders["end"], format="%m/%d/%Y %H:%M:%S").dt.normalize()
    return insiders[["user", "scenario", "start", "end"]]

# merge les noms (honnête ET insiders), qui seront étiquettés :)
def etiqueter(table, insiders):
    table = table.merge(insiders, on="user", how="left")
    est_insider = table["scenario"].notna() # true si c'est un insider, sinon false
    # pour qu'une journée est une journée d'attaque, il faut 1. utilisateur connu dans insiders.csv 2. journée >= date début fin 3. journée <= journée de fin)
    pendant = est_insider & (
        (table["jour"] >= table["start"]) &
        (table["jour"] <= table["end"])
    )

    # IL Y A 3 ÉTIQUETTES : normal, insider_hors_attaque, insider_attaque. Voir word si nécessaire.
    table["etiquette"] = "normal" # défaut
    table.loc[est_insider, "etiquette"] = "insider_hors_attaque"
    table.loc[pendant, "etiquette"] = "insider_attaque"

    table["est_weekend"] = table["jour"].dt.dayofweek >= 5 # samedi = 5 et dimanche = 6 (0-6)
    return table

# Crée le profil GLOBAL de chaque groupe labellé/scénario
def resumer(table, groupe):
    # Pour chaque groupe : taille, moyennes, et % de journées "suspectes" selon chaque caractéristique
    return table.groupby(groupe).agg(
        nb_lignes=("user", "size"),
        nb_logons_moy=("nb_logons", "mean"),
        premiere_heure_moy=("premiere_heure", "mean"),
        nb_pc_moy=("nb_pc_distincts", "mean"),
        pct_hors_horaire=("nb_hors_horaire", lambda s: (s > 0).mean() * 100),
        pct_multi_pc=("nb_pc_distincts", lambda s: (s > 1).mean() * 100),
        pct_weekend=("est_weekend", lambda s: s.mean() * 100),
        device_pct_actif=("device_actif", lambda s: s.mean() * 100),
        device_connexions_moy=("device_nb_connexions", "mean"),
        device_pct_hors_horaire=("device_nb_hors_horaire", lambda s: (s > 0).mean() * 100),        
    ).round(2)

def main():
    # affichage panda
    kungfupanda.set_option("display.max_columns", None)
    kungfupanda.set_option("display.width", 200)
    for chemin in (TABLE, INSIDERS):
        if not chemin.is_file():
            print(f"Fichier 'insiders' manquant: {chemin}")
            return

    table = kungfupanda.read_csv(TABLE)
    table["jour"] = kungfupanda.to_datetime(table["jour"])
    insiders = charger_insiders(INSIDERS)

    # pour voir la durée du scénario 2 :)
    duree = (insiders["end"] - insiders["start"]).dt.days + 1
    print(duree.groupby(insiders["scenario"]).describe())

    print(f"Il y a {len(insiders)} insiders dans la version 4.2")

    table = etiqueter(table, insiders)
    print("\nComparaison avec étiquette")
    print(resumer(table, "etiquette"))

    attaque = table[table["etiquette"] == "insider_attaque"]
    # normale = table[table["etiquette"] == "normal"]
    print("\nJours d'attaque par scénario (comparer avec la ligne du haut)")
    print(resumer(attaque, "scenario"))

    print(f"\nLe tableau labellé est sauvegardé ici: {SORTIE}")

if __name__ == "__main__":
    main()