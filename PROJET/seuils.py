# Utilise comparer_insiders.py, et caracteristiques_par_jour
# Ma tentative est de voir si quelques seuils simples sont suffisant pour détecter une journée d'attaque
# Vrai = alerte pour une règle (et j'évalue les alertes avec les étiquettes CERT, seulement pour évaluer)

# APRÈS le premier essai, je trouve que le seuil global n'était pas une bonne approche (comme prévu heureusement!),
# traiter tout le monde pareil donne BEAUCOUP trop de fausses alertes. Voir profils.py qui tente de rectifier le tir.
from pathlib import Path
import pandas as kungfupanda
from comparer_insiders import charger_insiders, etiqueter, TABLE, INSIDERS

SORTIE = Path("OUTPUT") / "resultats_seuils.csv"

# On peut en ajouter autant que voulu
REGLES = {
    "RULE01: logon hors horaire":            lambda t: t["nb_hors_horaire"] > 0,
    "RULE02: USB actif":                     lambda t: t["device_actif"] == 1,
    "RULE03 USB hors horaire":              lambda t: t["device_nb_hors_horaire"] > 0,
    "RULE04 USB >= 3 connexions":           lambda t: t["device_nb_connexions"] >= 3,
    "RULE05 R1 OU R3":                      lambda t: (t["nb_hors_horaire"] > 0) | (t["device_nb_hors_horaire"] > 0),
    "RULE06 USB actif & logon hors horaire": lambda t: (t["device_actif"] == 1) & (t["nb_hors_horaire"] > 0),
}

# pour comparer les alertes aux vraies journées d'attaques
def evaluer(table, alerte):
    vrai = table["etiquette"] == "insider_attaque"
    tp = int((alerte & vrai).sum()) # attaques détectées
    fp = int((alerte & ~vrai).sum()) # fausses alertes (normal + insider hors attaque)
    fn = int((~alerte & vrai).sum()) # attaques manquées

    precision = tp / (tp + fp) if (tp + fp) else 0
    rappel = tp / (tp + fn) if (tp + fn) else 0
    f1 = 2 * precision * rappel / (precision + rappel) if (precision + rappel) else 0

    attaques = table[vrai].assign(alerte=alerte[vrai])
    # Niveau insider : combien des insiders ont au moins UNE journée d'attaque détectée ?
    par_insider = attaques.groupby("user")["alerte"].any()

    resultat = {
        "alertes": int(alerte.sum()),
        "tp": tp, "fp": fp, "fn": fn,
        "precision_%": round(precision * 100, 2),
        "rappel_%": round(rappel * 100, 2),
        "f1_%": round(f1 * 100, 2),
        "fausses_alertes_par_jour": round(fp / table["jour"].nunique(), 1),
        "insiders_detectes": f"{int(par_insider.sum())}/{len(par_insider)}",
    }
    # Rappel par scénario (en % des journées d'attaque de ce scénario)
    for scenario, pct in (attaques.groupby("scenario")["alerte"].mean() * 100).round(1).items():
        resultat[f"rappel_scenario_{scenario}_%"] = pct
    return resultat

def main():
    kungfupanda.set_option("display.max_columns", None)
    kungfupanda.set_option("display.width", 250)

    table = kungfupanda.read_csv(TABLE)
    table["jour"] = kungfupanda.to_datetime(table["jour"])
    table = etiqueter(table, charger_insiders(INSIDERS))

    nb_attaque = (table["etiquette"] == "insider_attaque").sum()
    print(f"{len(table)} lignes, dont {nb_attaque} journées d'attaque ({nb_attaque / len(table) * 100:.2f} %)")
    print(f"Rappel : une accuracy serait inutile ici ({100 - nb_attaque / len(table) * 100:.2f} % en ne détectant RIEN).\n")

    lignes = {nom: evaluer(table, regle(table)) for nom, regle in REGLES.items()}

    # Balayage d'un seuil : "USB >= k connexions", pour voir le compromis rappel / fausses alertes
    for k in range(1, 6):
        lignes[f"balayage USB >= {k}"] = evaluer(table, table["device_nb_connexions"] >= k)

    resultats = kungfupanda.DataFrame(lignes).T
    print(resultats)

    SORTIE.parent.mkdir(exist_ok=True)
    resultats.to_csv(SORTIE)
    print(f"\nRésultats sauvegardés ici: {SORTIE}")

if __name__ == "__main__":
    main()