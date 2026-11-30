#!/usr/bin/env python3
# opsh -- JALON 1 : boucle REPL (prompt, lecture, découpage par "->", exécution)
# Les jalons suivants s'ajoutent à ce fichier (jalon2.py contient celui-ci, etc.).
import sys
import shlex
import subprocess

historique = []              # toutes les lignes tapées (utilisé par 'past' au jalon 2)
dernier_code = 0             # code de retour de la dernière commande


# ===== JALON 1 : exécuter une commande =====
def lancer_commande(segment):
    """Lance UNE commande externe et attend sa fin.
    subprocess fait pour nous fork() + exec() + wait()."""
    args = shlex.split(segment)          # "ls -l" -> ["ls", "-l"]
    if not args:
        print("opsh : commande vide")
        return 1
    try:
        return subprocess.run(args).returncode
    except FileNotFoundError:
        print("commande introuvable :", args[0])
        return 127


def executer_ligne(ligne):
    """Exécute une ligne et renvoie son code de retour (0 = succès)."""
    global dernier_code
    ligne = ligne.strip()
    if ligne == "" or ligne.startswith("#"):
        return 0
    segments = ligne.split("->")         # découpage par le pipe "->"
    if len(segments) > 1:
        print("opsh : les pipes -> arrivent au jalon 3")
        dernier_code = 1
        return 1
    if ligne == "quit":                  # sera déplacé dans builtin() au jalon 2
        sys.exit()
    dernier_code = lancer_commande(segments[0])
    return dernier_code


def executer(ligne):
    """Comme executer_ligne, mais une erreur ne fait jamais planter le shell."""
    global dernier_code
    try:
        return executer_ligne(ligne)
    except (ValueError, OSError) as e:   # fichier introuvable, guillemet non fermé...
        print("opsh : erreur :", e)
        dernier_code = 1
        return 1


# ===== JALON 1 : la boucle REPL (Read - Eval - Print - Loop) =====
while True:
    try:
        ligne = input("opsh> ")
    except EOFError:                     # Ctrl+D
        print()
        break
    if ligne.strip() == "":
        continue
    historique.append(ligne)
    executer(ligne)
