# Chansonnier Brassens — Intégral trié

Recueil des chansons de **Georges Brassens** (textes et accords guitare), trié alphabétiquement, en trois styles PDF.

---

## Contenu du dépôt

- **PDF prêts à l’emploi** — Les trois versions sont générées et disponibles à la racine du dépôt. Vous pouvez les télécharger et les utiliser tels quels (lecture, impression).
- **Données sources** — Le fichier `chansonnier brassens.txt` contient l’intégralité des textes et accords. Il est issu des sites [clarckgaybeul.free.fr](http://clarckgaybeul.free.fr/) (textes formatés et accords, « Made by Joulss in 2001 ») et [beausoleil.free.fr](http://beausoleil.free.fr/) (accords et textes), tels que crédités dans les PDF.
- **Script de mise en page** — Le script Python `sort_brassens.py` lit ce fichier, trie les chansons et produit les PDF. Vous pouvez le modifier (thèmes, polices, mise en page) et régénérer les PDF à tout moment.

---

## Déroulement du code

1. **Lecture** — Le script ouvre `chansonnier brassens.txt` (UTF-8) et lit le fichier ligne par ligne.
2. **Parsing** — Il repère les titres d’albums (lignes du type `1) NOM ALBUM`), les titres de chansons (lignes en majuscules, sans numéro d’album) et le contenu de chaque chanson (paroles + accords, format conservé).
3. **Tri** — Les chansons sont triées alphabétiquement par titre (normalisation des accents et des articles « le / la / les » en tête).
4. **Génération PDF** — Pour chaque thème (sépia, classique, brut), le script construit un PDF avec ReportLab : page de couverture, index (table des matières) sur deux colonnes, puis une page par chanson. Les thèmes ne changent que le style (couleurs, filets, ornements), pas le contenu.

Fichier unique à exécuter : `sort_brassens.py`. Aucun autre module métier ; dépendance : `reportlab`.

---

## Les trois PDF générés

| Fichier | Style | Usage |
|--------|--------|--------|
| `Brassens_chansonnier_intégral_sepia.pdf` | Sépia, ornements, filets | Écran, belle impression |
| `Brassens_chansonnier_intégral_classique.pdf` | Noir et gris, même mise en page | Impression courante, peu d’encre |
| `Brassens_chansonnier_intégral_brut.pdf` | Minimal, sans ornements | Impression très économe |

---

## Modifier le formateur et régénérer les PDF

Vous pouvez modifier `sort_brassens.py` (thèmes, polices, marges, etc.) et régénérer les trois PDF avec une seule commande. Prérequis : Python 3 et `reportlab` (voir `requirements.txt`).

**Une ligne (crée un venv, installe les dépendances, lance le script) :**

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt && .venv/bin/python sort_brassens.py
```

Venv personnalisé (optionnel) :

```bash
VENV_DIR=.venv-brassens python3 -m venv "$VENV_DIR" && "$VENV_DIR/bin/pip" install -r requirements.txt && "$VENV_DIR/bin/python" sort_brassens.py
```

Les PDF sont écrits dans le répertoire courant.

---

## Licence et crédits

Reformatage et mise en page PDF : Martin Van der Linden, Face B.  
Sources des textes et accords : voir les mentions sur la page de couverture des PDF.

---

# Chansonnier Brassens — Sorted Complete Edition (English)

A **Georges Brassens** songbook (lyrics and guitar chords), sorted alphabetically, in three PDF styles.

---

## What’s in this repository

- **Ready-made PDFs** — All three versions are built and available in the repo. You can download and use them as-is (reading, printing).
- **Source data** — The file `chansonnier brassens.txt` holds all lyrics and chords. It comes from [clarckgaybeul.free.fr](http://clarckgaybeul.free.fr/) (formatted texts and chords, “Made by Joulss in 2001”) and [beausoleil.free.fr](http://beausoleil.free.fr/) (chords and texts), as credited in the PDFs.
- **Layout script** — The Python script `sort_brassens.py` reads that file, sorts the songs, and produces the PDFs. You can change it (themes, fonts, layout) and regenerate the PDFs anytime.

---

## How the code works

1. **Read** — The script opens `chansonnier brassens.txt` (UTF-8) and reads it line by line.
2. **Parse** — It detects album titles (lines like `1) ALBUM NAME`), song titles (all-caps lines that are not album lines), and each song’s content (lyrics + chords, formatting preserved).
3. **Sort** — Songs are sorted alphabetically by title (accents and leading “le / la / les” normalized).
4. **Build PDFs** — For each theme (sepia, classique, brut), the script builds a PDF with ReportLab: cover page, two-column index (table of contents), then one page per song. Themes only change styling (colors, rules, ornaments), not content.

Single script to run: `sort_brassens.py`. No other custom modules; dependency: `reportlab`.

---

## The three generated PDFs

| File | Style | Use |
|------|--------|-----|
| `Brassens_chansonnier_intégral_sepia.pdf` | Sepia, ornaments, rules | Screen, nice print |
| `Brassens_chansonnier_intégral_classique.pdf` | Black and grey, same layout | Everyday print, low ink |
| `Brassens_chansonnier_intégral_brut.pdf` | Minimal, no ornaments | Very low ink |

---

## Changing the formatter and regenerating the PDFs

You can edit `sort_brassens.py` (themes, fonts, margins, etc.) and regenerate all three PDFs with one command. Requirements: Python 3 and `reportlab` (see `requirements.txt`).

**One-liner (creates a venv, installs deps, runs the script):**

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt && .venv/bin/python sort_brassens.py
```

Custom venv (optional):

```bash
VENV_DIR=.venv-brassens python3 -m venv "$VENV_DIR" && "$VENV_DIR/bin/pip" install -r requirements.txt && "$VENV_DIR/bin/python" sort_brassens.py
```

PDFs are written in the current directory.

---

## Licence and credits

Reformatting and PDF layout: Martin Van der Linden, Face B.  
Sources for lyrics and chords: see the credits on the PDF cover page.
