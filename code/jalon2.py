#!/usr/bin/env python3
# opsh -- JALON 2 : builtins, alias, redirections  >  >>  <
# Contient le jalon 1.
import os
import sys
import shlex
import subprocess

historique = []              # toutes les lignes tapées (commande 'past')
dernier_code = 0             # code de retour de la dernière commande

# ===== JALON 2 : alias (nom opsh -> vraie commande) =====
ALIAS = {"list": "ls", "show": "cat", "copy": "cp", "move": "mv",
         "del": "rm", "newdir": "mkdir", "newfile": "touch"}


# ===== JALON 2 : redirections =====
def analyser(ligne):
    """Découpe une commande et ouvre les fichiers des redirections.
    Renvoie (arguments, fichier d'entrée ou None, fichier de sortie ou None)."""
    mots = shlex.split(ligne)
    args, entree, sortie = [], None, None
    i = 0
    while i < len(mots):
        if mots[i] == ">" and i + 1 < len(mots):
            sortie = open(mots[i + 1], "w")      # > : écrase
            i += 2
        elif mots[i] == ">>" and i + 1 < len(mots):
            sortie = open(mots[i + 1], "a")      # >> : ajoute à la fin
            i += 2
        elif mots[i] == "<" and i + 1 < len(mots):
            entree = open(mots[i + 1], "r")      # < : lit depuis un fichier
            i += 2
        else:
            args.append(mots[i])
            i += 1
    return args, entree, sortie


# ===== JALON 2 : commandes internes (builtins) =====
def builtin(args, sortie):
    """Exécute une commande interne. Renvoie True si c'était un builtin.
    'go' (cd) DOIT être interne : un processus fils ne peut pas changer
    le dossier courant de son père."""
    cmd = args[0]
    if cmd == "go":
        try:
            os.chdir(args[1] if len(args) > 1 else os.environ["HOME"])
        except OSError as e:
            print("go :", e.strerror)
    elif cmd == "quit":
        sys.exit()
    elif cmd == "path":
        print(os.getcwd(), file=sortie)
    elif cmd == "say":
        print(" ".join(args[1:]), file=sortie)
    elif cmd == "info":
        print("Commandes : go quit path say info past osinfo", file=sortie)
        print("Alias :", " ".join(ALIAS), file=sortie)
    elif cmd == "past":
        for i, h in enumerate(historique, 1):
            print(i, h, file=sortie)
    elif cmd == "osinfo":
        print("Systèmes d'Exploitation -- UIR/ESIN", file=sortie)
    else:
        return False
    return True


def lancer_commande(args, entree, sortie):
    """Lance une commande externe avec ses redirections (stdin / stdout)."""
    try:
        if not args:
            print("opsh : commande vide")
            return 1
        if args[0] in ALIAS:
            args[0] = ALIAS[args[0]]
        try:
            return subprocess.run(args, stdin=entree, stdout=sortie).returncode
        except FileNotFoundError:
            print("commande introuvable :", args[0])
            return 127
    finally:
        if entree:
            entree.close()
        if sortie:
            sortie.close()


def executer_ligne(ligne):
    """Exécute une ligne et renvoie son code de retour (0 = succès)."""
    global dernier_code
    ligne = ligne.strip()
    if ligne == "" or ligne.startswith("#"):
        return 0
    segments = ligne.split("->")
    if len(segments) > 1:
        print("opsh : les pipes -> arrivent au jalon 3")
        dernier_code = 1
        return 1
    args, entree, sortie = analyser(segments[0])
    if args and builtin(args, sortie):       # interne : pas de nouveau processus
        if entree:
            entree.close()
        if sortie:
            sortie.close()
        dernier_code = 0
        return 0
    dernier_code = lancer_commande(args, entree, sortie)
    return dernier_code


def executer(ligne):
    """Comme executer_ligne, mais une erreur ne fait jamais planter le shell."""
    global dernier_code
    try:
        return executer_ligne(ligne)
    except (ValueError, OSError) as e:
        print("opsh : erreur :", e)
        dernier_code = 1
        return 1


# ---------- boucle REPL ----------
while True:
    try:
        ligne = input("opsh> ")
    except EOFError:
        print()
        break
    if ligne.strip() == "":
        continue
    historique.append(ligne)
    executer(ligne)
