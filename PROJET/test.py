#  Script qui ouvre un fichier (genre email.csv), lis une ligne à la fois, calcule les statistiques bien simple 
# (nb de lignes, champ vides) et montre le tout dans le terminal
# temporaire (parce qu'il regarde seuleemnt les dates, identifiants) mais pourrait évoluer avec de l'analyse (ex nbr de courriels)
# CE QUE JE PENSE FAIRE-- 1. faire un résumé statistique par fichier
# 2. OBSERVER logon et device vu que c'est plutôt facile à interpréter avant d'analyser les courriels/fichiers
import csv
from pathlib import Path

# Interrupteur : False = le test ne roule pas quand on lance ce fichier (c'était un fichier temporaire).
# Mettre True pour le relancer
ACTIVER_APERCU = False

DOSSIER = Path("r4.2") # cert
FICHIERS = ["logon.csv", "device.csv", "file.csv", "email.csv"] # logon en priorité

def main():
    for nom in FICHIERS:
        chemin = DOSSIER / nom
        analyseCSV(chemin)

# même quand apercu est à false on peut importer analysecsv via, par exemple, from test import analyseCSV
def analyseCSV(chemin):
    print(f"Fichier actuel: {chemin.name}")
    with chemin.open("r", encoding="utf-8-sig", newline="") as file:
        parcours = csv.DictReader(file) # toujours une ligne en mémoire sinon explosion nucléaire

        # on transforme le csv en dictionnaires (noms colonnes deviennent clés) en reprenant le header du fichier csv
        # exemple : pour logon.cvs, on a id,date,user,pc,activity
        colonnes = parcours.fieldnames
        print("Colonnes :", ", ".join(colonnes))

        nbr_lignes = 0 # nomb. de saves
        # format USER, DATE, PC
        valeurs_manquantes = {
            col: 0 for col in colonnes
            }
        exemples = []

        for ligne in parcours:
            nbr_lignes += 1
            for colonne in colonnes:
                if not (ligne.get(colonne) or "").strip():
                    valeurs_manquantes[colonne] += 1
            if len(exemples) < 3: # je garde juste 3 exemples pour debug, je pourrais en prendre plus
                exemples.append(ligne)

            # stats
    print(f"Nombre d'enregistrements: {nbr_lignes}\n")
    print("\nValeurs manquantes :")
    # valeurs manquantes, probablement pas nécessaire vers la fin du projet
    # ne pas faire if not valeurs_manquante comme moi, qui a cru que tout était correct
    if any(valeurs_manquantes.values()):
        for colonne, total in valeurs_manquantes.items():
            if total:
                print(f"  {colonne}: {total}")
    else:
        print("Toutes les valeurs sont présentes.")

    print("\nExemples :")
    for exemple in exemples:
        print(exemple)

if __name__ == "__main__":
    if ACTIVER_APERCU:
        main()
    else:
        print("Aperçu désactivé (ACTIVER_APERCU = False dans test.py).")