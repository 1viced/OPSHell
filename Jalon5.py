# ===== JALON 5 : substitution de commande =====
def capturer(commande):
    """$(commande) : on lance un autre opsh qui exécute la commande
    et on récupère ce qu'elle affiche."""
    r = subprocess.run([sys.executable, CHEMIN, "-c", commande],
                       capture_output=True, text=True)
    # chaque mot est protégé par des guillemets (shlex.quote) pour que l'apostrophe
    # d'un résultat comme "Systèmes d'Exploitation" ne casse pas le découpage
    return " ".join(shlex.quote(mot) for mot in r.stdout.split())


def expandre(texte):
    """Remplace $(...), `...`, ${VAR}, $VAR, $? et $! par leur valeur."""
    texte = re.sub(r"\$\((.*?)\)", lambda m: capturer(m.group(1)), texte)
    texte = re.sub(r"`(.*?)`", lambda m: capturer(m.group(1)), texte)
    def remplacer(m):
        return valeur(m.group(1) or m.group(2))
    return re.sub(r"\$\{(\w+)\}|\$(\?|!|\w+)", remplacer, texte)
