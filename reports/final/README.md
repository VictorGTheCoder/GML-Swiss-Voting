# Rapport scientifique communal V24.1

Ouvrir [le rapport scientifique (PDF)](main.pdf) ou la [version courte en graphiques (PDF)](illustre/guide.pdf). La [source principale](main.typ) assemble les sections, le style, la bibliographie, les tableaux CSV et les figures SVG. Le [registre de vérification](AUDIT.md) documente les entrées, le rapprochement avec le bilan de départ, les différences d'empreintes et les corrections après relecture.

Depuis la racine du projet, pour compiler les sources livrées avec Typst 0.15.1 :

```bash
typst compile --root . reports/final/main.typ reports/final/main.pdf
```

Le premier lancement télécharge Booktabs 0.0.4, Subpar 0.2.2 et Fletcher 0.6.0 (avec CeTZ 0.5.3). La fonte est Libertinus Serif. La compilation ultérieure utilise les paquets en cache. Les pièces nécessaires à la composition sont incluses dans ce dossier.

Pour recalculer les métriques, tous les graphiques, les répartitions territoriales et les exemples depuis les prédictions archivées, utiliser Python 3.12 avec les versions du dépôt. Les commandes ci-dessous créent un environnement isolé dans un nouveau dossier temporaire.

```bash
gml_env=$(mktemp -d)
uv venv --python 3.12 "$gml_env/venv"
uv pip install --python "$gml_env/venv/bin/python" -r requirements-experiments.txt
source "$gml_env/venv/bin/activate"
python reports/final/scripts/generate.py
typst compile --root . reports/final/main.typ reports/final/main.pdf
```

Le script lit les prédictions de `evidence/{dev,test}`, les comptes originaux de l'OFS et les titres Swissvotes dans `data/processed`. Il contrôle l'unicité des clés, la reconstruction de la cible et les quatre scores par objet pour chaque configuration archivée qu'il présente. Les tables sont en UTF-8. Les tableaux destinés directement à la composition utilisent la virgule décimale. Les exports analytiques utilisent le point.

Pour **réentraîner les six têtes** sur les fenêtres d'origine et refaire le test dans le même environnement, la commande suivante orchestre les étapes des workflows historiques. Elle requiert Node.js 22, Git avec l'objet de commit du test, et GitHub CLI avec accès en lecture aux artefacts du projet. Les deux sorties de calcul restent dans le répertoire temporaire annoncé. Les archives Actions ont une durée de conservation limitée. Le rapport inclut les prédictions nécessaires au calcul des scores même après expiration des entrées auxiliaires d'entraînement.

```bash
bash reports/final/scripts/replay.sh
```

L'inventaire des entrées peut se régénérer séparément avec `python reports/final/scripts/inventory.py CHEMIN_BASE CHEMIN_CORPUS_PARQUET`. Le premier argument désigne le dossier contenant la table reconstruite et son manifeste, le second le corpus textuel admis. Les champs initiaux après conversion des cinq sources structurées, les colonnes de la table préparatoire et les 48 variables d'objet sont dans `tables/champs_sources.csv`, `tables/schema_base.csv` et `tables/variables.csv`. Les fichiers `tables/objets.csv`, `cantons.csv`, `domaines.csv` et `majorites_opposees.csv` donnent les résultats détaillés.
