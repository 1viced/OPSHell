#!/usr/bin/env python3
# opsh -- JALON 4 : variables  $VAR  ${VAR}  $?  $!  export
# Contient les jalons 1, 2 et 3.
import os
import sys
import signal
import re
import shlex
import subprocess

historique = []              # toutes les lignes tapées (commande 'past')
bg = []                      # liste des processus lancés en arrière-plan
variables = {}               # variables locales du shell :  X=5
dernier_code = 0             # valeur de $?   (code de retour de la dernière commande)
dernier_pid = ""             # valeur de $!   (pid du dernier processus en arrière-plan)

ALIAS = {"list": "ls", "show": "cat", "copy": "cp", "move": "mv",
         "del": "rm", "newdir": "mkdir", "newfile": "touch"}


# ===== JALON 3 : signaux =====
def gestion_sigint(signum, frame):
    # Ctrl+C : le shell ne s'arrête pas (le programme lancé, lui, s'arrête)
    print()


def gestion_sigchld(signum, frame):
    # Un fils s'est terminé : poll() le "récolte" (évite les processus zombies)
    for p in bg[:]:
        if p.poll() is not None:
            bg.remove(p)
            print("\n[fini]", p.pid)


signal.signal(signal.SIGINT, gestion_sigint)
if hasattr(signal, "SIGCHLD"):        # SIGCHLD n'existe pas sous Windows
    signal.signal(signal.SIGCHLD, gestion_sigchld)


# ===== JALON 4 : expansion des variables =====
def valeur(nom):
    if nom == "?":
        return str(dernier_code)
    if nom == "!":
        return str(dernier_pid)
    if nom in variables:                    # variable locale
        return variables[nom]
    return os.environ.get(nom, "")          # sinon variable d'environnement


def expandre(texte):
    """Remplace ${VAR}, $VAR, $? et $! par leur valeur."""
    def remplacer(m):
        return valeur(m.group(1) or m.group(2))
    return re.sub(r"\$\{(\w+)\}|\$(\?|!|\w+)", remplacer, texte)


# ---------- jalon 2 : redirections ----------
def analyser(ligne):
    mots = shlex.split(ligne)
    args, entree, sortie = [], None, None
    i = 0
    while i < len(mots):
        if mots[i] == ">" and i + 1 < len(mots):
            sortie = open(mots[i + 1], "w")
            i += 2
        elif mots[i] == ">>" and i + 1 < len(mots):
            sortie = open(mots[i + 1], "a")
            i += 2
        elif mots[i] == "<" and i + 1 < len(mots):
            entree = open(mots[i + 1], "r")
            i += 2
        else:
            args.append(mots[i])
            i += 1
    return args, entree, sortie


# ---------- jalon 2 : builtins ----------
def builtin(args, sortie):
    """Exécute une commande interne. Renvoie True si c'était un builtin."""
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
        print("Commandes : go quit path say info past osinfo export", file=sortie)
        print("Alias :", " ".join(ALIAS), file=sortie)
    elif cmd == "past":
        for i, h in enumerate(historique, 1):
            print(i, h, file=sortie)
    elif cmd == "osinfo":
        print("Systèmes d'Exploitation -- UIR/ESIN", file=sortie)
    elif cmd == "export":                   # JALON 4 : export X=5  ou  export X
        for a in args[1:]:
            if "=" in a:
                nom, val = a.split("=", 1)
            else:
                nom, val = a, variables.get(a, "")
            os.environ[nom] = val           # visible par les programmes lancés
    else:
        return False
    return True


# ===== JALON 3 : pipeline =====
def lancer_pipeline(segments, arriere):
    """Lance cmd1 -> cmd2 -> cmd3 : la sortie de chaque commande
    devient l'entrée de la suivante (un 'pipe' = tube entre deux processus)."""
    global dernier_pid
    precedent = None                    # sortie de la commande d'avant
    processus = []
    for i, seg in enumerate(segments):
        args, entree, sortie = analyser(seg)
        if not args:
            print("opsh : commande vide")
            return 1
        if args[0] in ALIAS:
            args[0] = ALIAS[args[0]]
        derniere = (i == len(segments) - 1)
        try:
            p = subprocess.Popen(
                args,
                stdin=precedent or entree,                       # entrée
                stdout=sortie if derniere else subprocess.PIPE)  # sortie
        except FileNotFoundError:
            print("commande introuvable :", args[0])
            return 127
        if precedent:
            precedent.close()
        precedent = p.stdout
        processus.append(p)
        if entree:
            entree.close()
        if sortie and derniere:
            sortie.close()

    if arriere:                          # & : on n'attend pas
        bg.extend(processus)
        dernier_pid = processus[-1].pid
        print("[%d]" % dernier_pid)
        return 0
    for p in processus:                  # sinon on attend la fin (wait)
        p.wait()
    return processus[-1].returncode      # code de retour = celui de la dernière commande


def executer_ligne(ligne):
    """Exécute une ligne et renvoie son code de retour (0 = succès)."""
    global dernier_code
    ligne = ligne.strip()
    if ligne == "" or ligne.startswith("#"):
        return 0

    # JALON 4 : affectation de variable :  X=5
    m = re.match(r"^(\w+)=(.*)$", ligne)
    if m:
        variables[m.group(1)] = expandre(m.group(2)).strip("\"'")
        return 0

    ligne = expandre(ligne)              # JALON 4 : $VAR -> valeur

    arriere = ligne.endswith("&")        # JALON 3 : commande lancée en arrière-plan
    if arriere:
        ligne = ligne[:-1]
    segments = ligne.split("->")         # JALON 3 : pipes

    # une seule commande ET c'est un builtin -> on l'exécute nous-mêmes
    if len(segments) == 1:
        args, entree, sortie = analyser(segments[0])
        if args and builtin(args, sortie):
            if entree:
                entree.close()
            if sortie:
                sortie.close()
            dernier_code = 0
            return 0
        if entree:
            entree.close()
        if sortie:
            sortie.close()
    dernier_code = lancer_pipeline(segments, arriere)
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
