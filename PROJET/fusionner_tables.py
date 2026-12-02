# Fusion des tables de caractéristiques : logon + device -> une seule ligne par (utilisateur, jour).
# Entrées : OUTPUT/logon_par_jour.csv (compteur_logons.py) et OUTPUT/device_par_jour.csv (compteur_device.py)
# Sortie  : OUTPUT/caracteristiques_par_jour.csv, qui servira plus tard à l'essai "profil" et à Isolation Forest.
# Quand on ajoutera email/file, on ajoutera simplement un merge de plus dans fusionner().
from pathlib import Path
import pandas as kungfupanda

LOGON = Path("OUTPUT") / "logon_par_jour.csv"
DEVICE = Path("OUTPUT") / "device_par_jour.csv"
SORTIE = Path("OUTPUT") / "caracteristiques_par_jour.csv"

# Colonnes de comptage : "aucune activité ce jour-là" veut dire 0 (pas "inconnu")
COMPTES = ["nb_logons", "nb_pc_distincts", "nb_hors_horaire",
           "device_nb_connexions", "device_nb_pc_distincts", "device_nb_hors_horaire"]

def fusionner(logon, device):
    # how="outer" : on garde TOUS les (user, jour), même ceux qui n'existent que dans une des deux tables
    # indicator=True ajoute une colonne _merge qui dit d'où vient chaque ligne
    fusion = logon.merge(device, on=["user", "jour"], how="outer", indicator=True)

    print(f"Lignes logon seulement : {(fusion['_merge'] == 'left_only').sum()}")
    print(f"Lignes device seulement (USB sans aucun logon ce jour-là) : {(fusion['_merge'] == 'right_only').sum()}")
    print(f"Lignes dans les deux : {(fusion['_merge'] == 'both').sum()}")
    fusion = fusion.drop(columns="_merge")

    fusion[COMPTES] = fusion[COMPTES].fillna(0).astype(int)
    # Les "premiere_heure" restent vides (NaN) quand il n'y a pas d'événement : 0 h voudrait dire minuit.
    # On décidera quoi en faire au moment d'Isolation Forest (il n'accepte pas les cases vides).
    fusion["device_actif"] = (fusion["device_nb_connexions"] > 0).astype(int)
    return fusion.sort_values(["user", "jour"]).reset_index(drop=True)

def main():
    kungfupanda.set_option("display.max_columns", None)
    kungfupanda.set_option("display.width", 200)

    for chemin in (LOGON, DEVICE):
        if not chemin.is_file():
            print(f"Fichier introuvable: {chemin} (roule d'abord le compteur correspondant)")
            return

    logon = kungfupanda.read_csv(LOGON)
    device = kungfupanda.read_csv(DEVICE)
    table = fusionner(logon, device)

    print(f"\nLignes (user, jour): {len(table)}")
    print(f"Utilisateurs distincts: {table['user'].nunique()}\n")
    print(table.head(10))

    table.to_csv(SORTIE, index=False)
    print(f"\nTableau fusionné sauvegardé ici: {SORTIE}!!")

if __name__ == "__main__":
    main()