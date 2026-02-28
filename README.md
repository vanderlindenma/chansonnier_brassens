# Chansonnier Brassens (trié)

Génère un PDF trié alphabétiquement à partir de `chansonnier brassens.txt`.

## Exécution en une seule ligne (venv personnalisable)

```bash
VENV_DIR="${VENV_DIR:-.venv}" && python3 -m venv "$VENV_DIR" && source "$VENV_DIR/bin/activate" && python -m pip install -r requirements.txt && python "sort_brassens.py"
```

- Pour un venv personnalisé : `VENV_DIR=.venv-brassens` avant la commande.
- Sortie générée : `chansonnier_brassens_sorted.pdf`.
