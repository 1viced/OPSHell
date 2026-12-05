# opsh

Mini-shell en Python, réalisé pour le module Systèmes d'Exploitation (UIR / ESIN, Pr. Tougui), projet 2.

opsh lit une commande, la lance, et gère les redirections, les pipes, les processus en arrière-plan, les signaux, les variables et les scripts. Les noms des commandes changent par rapport à Bash : `cd` devient `go`, `ls` devient `list`, et le pipe s'écrit `->` au lieu de `|`.

## Groupe

- Ismail : jalons 1 et 2 (boucle de lecture, builtins, alias, redirections)
- Mohammed : jalons 3 et 4 (pipes, arrière-plan, signaux, variables)
- Youssef : jalon 5 (substitution de commandes, .opshrc, historique, complétion)
- Achraf : jalon 6 (mode script)

## Pour le faire tourner

Il faut Python 3.7 ou plus récent. Aucune bibliothèque à installer.

Le shell est prévu pour Linux et macOS. Sous Windows, il faut passer par WSL (Ubuntu), parce que les alias appellent des commandes Linux (`ls`, `cat`, `cp`...) et que le signal SIGCHLD n'existe pas sous Windows.

```
git clone https://github.com/1viced/opsh-ok.git
cd opsh-ok
python3 code/opsh
```

Il y a trois façons de le lancer :

```
python3 code/opsh                    # shell interactif, prompt opsh>
python3 code/opsh script.opsh        # exécute un fichier script
python3 code/opsh -c "say bonjour"   # exécute une seule commande
```

Pour sortir du shell interactif : `quit`, ou Ctrl+D.

## Les commandes

Commandes internes :

| Bash | opsh | Ce que ça fait |
|---|---|---|
| cd | go | change de dossier (sans argument : dossier personnel) |
| exit | quit | quitte le shell |
| pwd | path | affiche le dossier courant |
| echo | say | affiche du texte |
| help | info | liste les commandes |
| history | past | affiche les commandes déjà tapées |
| | osinfo | affiche Systèmes d'Exploitation -- UIR/ESIN |
| export | export | exporte une variable vers les programmes lancés |

Alias :

| Bash | opsh | Bash | opsh |
|---|---|---|---|
| ls | list | rm | del |
| cat | show | mkdir | newdir |
| cp | copy | touch | newfile |
| mv | move | | |

Toute autre commande (`wc`, `sleep`, `ps`, `grep`...) est lancée telle quelle.

## Utilisation

Redirections. Les symboles `>`, `>>` et `<` doivent être entourés d'espaces.

```
opsh> say hello > f.txt
opsh> say monde >> f.txt
opsh> show < f.txt
```

Pipes. La sortie d'une commande devient l'entrée de la suivante.

```
opsh> show f.txt -> wc -l
opsh> show f.txt -> sort -> uniq
```

Arrière-plan. Le shell affiche le pid et rend la main. Quand le processus se termine, il écrit `[fini]` suivi du pid. Ctrl+C arrête le programme en cours mais pas le shell.

```
opsh> sleep 10 &
opsh> ps
```

Variables. Pas d'espace autour du `=`.

```
opsh> X=5
opsh> say $X ${X}
opsh> export Y=7
opsh> say $?
opsh> sleep 5 &
opsh> say $!
```

`$?` donne le code de retour de la dernière commande, et `$!` le pid du dernier processus lancé avec `&`.

Substitution de commande :

```
opsh> say $(osinfo)
opsh> say `path`
```

Le fichier `~/.opshrc` est lu au démarrage du shell interactif. Chaque ligne est exécutée comme si on l'avait tapée. Exemple :

```
BIENVENUE=salut
say Bienvenue dans opsh
```

Les flèches haut et bas parcourent l'historique, et la touche Tab complète les noms de commandes et de fichiers.

## Scripts

Un script est un fichier texte qu'on lance avec `python3 code/opsh script.opsh`. Il n'y a pas de `then` ni de `do` : un bloc se ferme avec `fi` ou `done`. Une commande est considérée comme vraie quand son code de retour est 0.

```
for nom in alice bob
say bonjour $nom
done

if show f.txt
say le fichier existe
else
say le fichier est absent
fi

newfile marqueur.txt
while show marqueur.txt
say un seul tour
del marqueur.txt
done
```

La boucle `while` s'arrête dès que `marqueur.txt` est supprimé, parce que `show` échoue à ce moment-là.

## Démonstration

```
opsh> list
opsh> go ..
opsh> path
opsh> say hello > f.txt
opsh> show f.txt
opsh> show f.txt -> wc -l
opsh> sleep 10 &
opsh> ps
opsh> osinfo
```

## Fichiers

```
code/opsh        version finale, avec les six jalons
code/jalon1.py   boucle de lecture
code/jalon2.py   builtins, alias, redirections
code/jalon3.py   pipes, arrière-plan, signaux
code/jalon4.py   variables
code/jalon5.py   substitution, .opshrc, historique, complétion
code/jalon6.py   scripts
```

Chaque jalonN.py reprend le précédent et y ajoute sa partie. Les ajouts sont repérables avec les commentaires `# ===== JALON N =====`.

## Choix techniques

Pour lancer une commande externe, nous utilisons `subprocess` plutôt que `os.fork()` directement. En pratique `subprocess` fait un fork puis un exec, et le shell attend ensuite la fin du fils (wait).

`go` est une commande interne. Un processus fils ne peut pas changer le dossier courant de son père, donc si `go` était un programme externe, le `cd` n'aurait aucun effet sur le shell.

Pour un pipe, le shell lance toutes les commandes sans attendre la fin de la précédente, et relie la sortie de chacune à l'entrée de la suivante avec `subprocess.PIPE`. Il attend ensuite la fin de chaque processus. Les redirections ouvrent un fichier et le donnent à la commande à la place de l'entrée ou de la sortie standard (descripteurs 0 et 1).

Ctrl+C envoie SIGINT : le shell l'intercepte pour ne pas s'arrêter, alors que le programme lancé, lui, s'arrête. SIGCHLD prévient le shell qu'un fils s'est terminé, et le gestionnaire appelle `poll()` pour récupérer son code de retour. Sans ça, les processus lancés en arrière-plan resteraient à l'état de zombies.

Une erreur de l'utilisateur (fichier introuvable, guillemet non fermé) affiche un message et le shell continue.

## Limites

- Nous n'avons pas fait le job control optionnel (`jobs`, `fg`, `bg`).
- `$(...)` ne peut pas être imbriqué.
- `$VAR` est remplacé même entre apostrophes, contrairement à Bash.
- `go` vers un dossier qui n'existe pas affiche une erreur mais renvoie quand même le code 0.
- Les scripts n'ont pas de calcul arithmétique.
