# Profil individuel (comparaison de journées), l'étape qui suit seuils.py qui était global
# avec trop de fausses alertes. Gros focus sur la logique de "z", mon score d'étrangeté par
# rapport à l'historique de la personne (donc de son passé vu qu'on regarde jour par jour)

# autre notion : raw= valeur avec le même seuil comme device_nb_connxions
from pathlib import Path
import pandas as kungfupanda
from parametres import MIN_HISTORIQUE
from comparer_insiders import charger_insiders, etiqueter, TABLE, INSIDERS
from seuils import REGLES, evaluer

SORTIE_RESULTATS = Path("OUTPUT") / "resultats_profils.csv"
SORTIE_Z = Path("OUTPUT") / "profils_par_jour.csv"
# je réétuliserais z pour iso forest

# oui, ça fait qu'on manque les attaques au début
PLANCHER_STD = 0.5 # pour éviter /0
CIBLES_FALERTE = [2, 8, 30] # 2= strict, 8= volume rule03, 30= volume rule01

# false = hausse est suspect
CARACTERISTIQUES = {
    "nb_logons": False,
    "premiere_heure": True,
    "nb_hors_horaire": False,
    "device_nb_connexions": False,
    "device_nb_hors_horaire": False,
}

def historique(table, colonne, fonction):
    passe = table.groupby("user")[colonne].shift(1)
    fenetre = passe.groupby(table["user"]).expanding(min_periods=MIN_HISTORIQUE)
    return getattr(fenetre, fonction)().droplevel(0)

def ajouter_profils(table):
    # bilateral true, hausse et baisse sont suspect (comme l'heure d'arrivé) alors qu'à false seulement la hausse est suspecte (comme les USB)
    for colonne, bilateral in CARACTERISTIQUES.items():
        moyenne = historique(table, colonne, "mean")
        ecart_type = historique(table, colonne, "std").clip(lower=PLANCHER_STD)
        z = (table[colonne] - moyenne) / ecart_type
        table[f"z_{colonne}"] = z.abs() if bilateral else z

    table["z_max"] = table[[f"z_{c}" for c in CARACTERISTIQUES]].max(axis=1)

    # jours précédent avec USB
    table["freq_usb_hist"] = historique(table, "device_actif", "mean")
    return table

def rappel_a_volume_egal(table, score, falerte_par_jour):
    # seuil de tolérance (et mesure)
    vrai = table["etiquette"] == "insider_attaque"
    score = score.fillna(float("-inf")) # pas d'alerte sans historique
    nb_falerte = int(falerte_par_jour * table["jour"].nunique())
    seuil = score[~vrai].sort_values(ascending=False).iloc[nb_falerte]
    return evaluer(table, score > seuil)

def main():
    kungfupanda.set_option("display.max_columns", None) # sinon je peux pas tout voir et c'est pas idéal
    kungfupanda.set_option("display.width", 250)
    
    table = kungfupanda.read_csv(TABLE)
    table["jour"] = kungfupanda.to_datetime(table["jour"])
    table = etiqueter(table, charger_insiders(INSIDERS))
    table = table.sort_values(["user", "jour"]).reset_index(drop=True)
    table = ajouter_profils(table)

    # Diagnostic scénario 2 : à quoi ressemblent ses journées d'attaque ?
    colonnes_diag = ["device_actif", "device_nb_connexions", "z_device_nb_connexions", "freq_usb_hist"]
    sc2 = table[(table["etiquette"] == "insider_attaque") & (table["scenario"] == "2")]
    print(f"\nScénario 2 : {len(sc2)} journées d'attaque")
    print(sc2[colonnes_diag].describe())

    # Pour comparer : journées normales avec USB actif
    normal_usb = table[(table["etiquette"] == "normal") & (table["device_actif"] == 1)]
    print(f"\nJournées normales avec USB : {len(normal_usb)}")
    print(normal_usb[colonnes_diag].describe())

    vrai = table["etiquette"] == "insider_attaque"
    evaluables = (vrai & table["z_max"].notna()).sum()
    print(f"{len(table)} lignes, {vrai.sum()} journées d'attaquies dont {evaluables} avec assez d'historique"
          f"(>= {MIN_HISTORIQUE} jours)\n")

    # A
    # Comme seuils.py, mais appliqué sur le z
    lignes = {}
    for colonne in CARACTERISTIQUES:
        lignes[f"z_{colonne} >= 3"] = evaluer(table, table[f"z_{colonne}"] >= 3)
    for k in (2, 3, 4, 5, 6, 8):
        lignes[f"z_max >= {k}"] = evaluer(table, table["z_max"] >= k)

    # pour scénario 2 (anormal USB)
    for freq in (0, 0.05, 0.10, 0.25):
        lignes[f"USB actif ET usage passé <= {freq:.0%}"] = evaluer(
            table, (table["device_actif"] == 1) & (table["freq_usb_hist"] <= freq)
        ) 
    resultats = kungfupanda.DataFrame(lignes).T
    print("A. Seuils sur l'écart au profil")
    print(resultats, "\n")

    # B (volume d'alertes, profil vs raw values), fixe le nb de fausses alerte par jour
    scores = {f"profil z_max:": table["z_max"], "profil USB rare": (table["device_actif"] == 1) * (1 - table["freq_usb_hist"]),
              "profil z_device_nb_connexions:": table["z_device_nb_connexions"],
              "raw device_nb_connexions:": table["device_nb_connexions"],
              "raw device_nb_hors_horaire:": table["device_nb_hors_horaire"],
              "raw nb_hors_horaire:": table["nb_hors_horaire"]}
    rappel, falerte_reel, tous = {}, {}, {},
    for nom, score in scores.items():
        rappel[nom], falerte_reel[nom] = {}, {}
        for cible in CIBLES_FALERTE:
            r = rappel_a_volume_egal(table, score, cible)
            rappel[nom][f"{cible}/jour"] = r["rappel_%"]
            falerte_reel[nom][f"{cible}/jour"] = r["fausses_alertes_par_jour"]
            tous[f"{nom} @ {cible}/jour"] = r
    print("B. Rappel (%) à volume de fausses alertes égal")
    print(kungfupanda.DataFrame(rappel).T)
    print("\n   Fausses alertes par jour réellement obtenues (les égalités de valeurs brutes peuvent en réduire le nombre)")
    print(kungfupanda.DataFrame(falerte_reel).T, "\n")

    # les règles de référence repris de seuils.py
    reference = {nom: evaluer(table, regle(table)) for nom, regle in REGLES.items()}
    print("Référence : règles globales de seuils.py")
    print(kungfupanda.DataFrame(reference).T[["precision_%", "rappel_%", "fausses_alertes_par_jour", "insiders_detectes"]])

    SORTIE_RESULTATS.parent.mkdir(exist_ok=True)
    kungfupanda.concat([resultats, kungfupanda.DataFrame(tous).T]).to_csv(SORTIE_RESULTATS)
    colonnes_z = ["user", "jour"] + [f"z_{c}" for c in CARACTERISTIQUES] + ["z_max", "freq_usb_hist"]
    table[colonnes_z].to_csv(SORTIE_Z, index=False)
    print(f"\nRésultats sauvegardés ici: {SORTIE_RESULTATS}")
    print(f"Table des écarts (sans étiquettes) sauvegardée ici: {SORTIE_Z}")


if __name__ == "__main__":
    main()