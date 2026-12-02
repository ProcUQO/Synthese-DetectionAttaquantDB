# Essai 3 : Isolation Forest (non supervisé) sur les écarts du profil (car sa job est d'isoler les observations)
# Au lieu de prendre le MAX des z (z_max) ou un seul z, la forêt combine les 5 écarts + la fréquence USB passée.
# Les étiquettes ne servent QU'À évaluer, jamais à entraîner (la forêt ne les voit pas).
# Nécessite : pip install scikit-learn
# Note personelle : j'ai fait l'erreur d'installer un autre python avec le microsoft store, python IsolationForest.py pour run
# + OUTPUT/profils_par_jour.csv (profils.py), OUTPUT/caracteristiques_par_jour.csv, r4.2/answers/insiders.csv
from pathlib import Path
import pandas as kungfupanda
from sklearn.ensemble import IsolationForest
from comparer_insiders import charger_insiders, etiqueter, TABLE, INSIDERS
from profils import CARACTERISTIQUES, rappel_a_volume_egal

PROFILS = Path("OUTPUT") / "profils_par_jour.csv"
SORTIE_SCORES = Path("OUTPUT") / "scores_isolation_forest.csv"
SORTIE_RESULTATS = Path("OUTPUT") / "resultats_isolation_forest.csv"

NB_ARBRES = 200 # plus il y en a, plus le score est stable (et plus c'est long) (la norme semble être 100)
GRAINE = 42 # même concept qu'une seed minecraft, c'est les valeurs aléatoires (rerun avec 42 sera toujours pareil)
CIBLES_FALERTE = [2, 8, 30]  # mêmes cibles que profils.py

COLONNES_Z = [f"z_{caracteristique}" for caracteristique in CARACTERISTIQUES]

    # avant de feed les données à IF
def preparer_entrees(profils):
    evaluable = profils["z_max"].notna() # on skippe les journées pour les employés sans encore de z_max
    entrees = profils.loc[evaluable, COLONNES_Z].copy()
    # Même logique que bilateral dans profils.py : pour un compteur, seule une HAUSSE est suspecte.
    # (sinon la forêt jugerait "anormal" quelqu'un qui a MOINS de connexions que d'habitude.)
    for colonne, bilateral in CARACTERISTIQUES.items():
        if not bilateral:
            entrees[f"z_{colonne}"] = entrees[f"z_{colonne}"].clip(lower=0)
    # zéro = écart ignoré, NaN = valeur manquante, mais Isolation Forest n'est pas fan du NaN
    return entrees.fillna(0), evaluable

def calculer_scores(entrees):
    foret = IsolationForest(
        n_estimators=NB_ARBRES, 
        random_state=GRAINE, 
        n_jobs=-1)
    foret.fit(entrees)
    # score_samples : plus c'est BAS, plus la journée est anormale. On inverse (le signe -)
    # pour que "grand score = suspect", comme pour les z (j'essaie de rester consistant).
    return -foret.score_samples(entrees)

def main():
    kungfupanda.set_option("display.max_columns", None)
    kungfupanda.set_option("display.width", 250)

    # Les étiquettes viennent d'ailleurs que du fichier de profils (qui reste sans étiquettes)
    table = kungfupanda.read_csv(TABLE)
    table["jour"] = kungfupanda.to_datetime(table["jour"])
    table = etiqueter(table, charger_insiders(INSIDERS))

    profils = kungfupanda.read_csv(PROFILS)
    profils["jour"] = kungfupanda.to_datetime(profils["jour"])
    donnees = profils.merge(
        table[["user", "jour", "etiquette", "scenario"]], 
        on=["user", "jour"], 
        how="left") # toutes les lignes

    entrees, evaluable = preparer_entrees(donnees)
    print(f"{len(donnees)} lignes, {len(entrees)} données à la forêt ({NB_ARBRES} arbres), "
          f"{(donnees['etiquette'] == 'insider_attaque').sum()} journées d'attaque\n")
    # j'inclus le tableau complet et ppas juste les journées évaluables

    donnees.loc[evaluable, "score_if"] = calculer_scores(entrees) # reste vide (NaN) sans historique

    # Comparaison à volume de fausses alertes égal : forêt vs meilleurs scores de profils.py
    scores = {"Isolation Forest": donnees["score_if"],
              "profil z_max": donnees["z_max"],
              "profil z_device_nb_connexions": donnees["z_device_nb_connexions"]}
    lignes = {}
    for nom, score in scores.items():
        for cible in CIBLES_FALERTE:
            lignes[f"{nom} @ {cible}/jour"] = rappel_a_volume_egal(donnees, score, cible)
    resultats = kungfupanda.DataFrame(lignes).T

#<  # oui oui affichage habituel
    print("Rappel à volume de fausses alertes égal")
    print(resultats[["fausses_alertes_par_jour", "precision_%", "rappel_%", "insiders_detectes",
                     "rappel_scenario_1_%", "rappel_scenario_2_%", "rappel_scenario_3_%"]])

    SORTIE_RESULTATS.parent.mkdir(exist_ok=True)
    resultats.to_csv(SORTIE_RESULTATS)
    donnees[["user", "jour", "score_if"]].to_csv(SORTIE_SCORES, index=False)  # sans étiquettes
    print(f"\nRésultats sauvegardés ici: {SORTIE_RESULTATS}")
    print(f"Scores d'anomalie sauvegardés ici: {SORTIE_SCORES}")

if __name__ == "__main__":
    main()