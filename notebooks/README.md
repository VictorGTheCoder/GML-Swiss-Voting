# Notebooks

- [V2 (référence stable)](GML_modele_V2.ipynb).
- [V2.1 (imputation zéro, développement)](GML_modele_V2_1.ipynb) — [mesures](../reports/experiments/v2.1-imputation/README.md).

## Exploration

Ouvrir les notebooks avec l'environnement `swiss-votes-ml`. Ils retrouvent la racine
via `environment.yml` et lisent les fichiers déjà préparés : aucun téléchargement
n'est effectué dans les cellules. Les analyses OFS et électorales nécessitent les
tables `interim/`, reconstruites par le pipeline.

- [Votations OFS](datasets/ofs_votes/eda.ipynb) : couverture, valeurs manquantes et contrôles qualité.
- [Élections](datasets/elections/eda.ipynb) : présence des partis, données manquantes et pourcentages.
- [Brochures](datasets/federal_explanations/eda.ipynb) : couverture et qualité d'extraction.

Préparation depuis la racine : `python -m scripts.run_pipeline --all`.
Les graphiques exportés vont dans `reports/generated/`, ignoré par Git.
Les notebooks OFS historiques dépendant du CSV API ont été remplacés par l'analyse
du pipeline PX ; il n'existe plus de collecte concurrente dans les notebooks.

Le [notebook HistGradientBoosting exécuté](modeling/01_hist_gradient_boosting.ipynb)
est conservé comme expérience originale #61. Le [guide de démonstration](../docs/project/retrospective_demo.md)
fournit la commande reproductible complète et les figures, avec le test réservé.

Le [notebook EDA du Ridge](modeling/02_structured_eda.ipynb) décrit les variables
sur l'entraînement et compare les blocs sur la validation rétrospective réutilisée.
Son [protocole](../docs/project/structured_eda.md) détaille les références, exports
et limites ; aucune sélection de variables ni consultation du test réservé.
