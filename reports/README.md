# Reports

Ce dossier contient des **rapports humains versionnés** : audits datés, synthèses de résultats et, plus tard, éléments destinés au rapport final.

Le [rapport scientifique communal V24.1](final/main.pdf) est accompagné de ses [instructions de reproduction](final/README.md) et de son [audit scientifique](final/AUDIT.md).

## Organisation

```text
reports/
├── presentation/   # figures PNG de la présentation (scripts.integration.presentation_figures)
├── datasets/
│   └── <dataset>/
│       └── audit_YYYY_YYYY.md
└── generated/
    └── ...  # figures et sorties régénérables, non versionnées
```

Les tables sources Parquet, caches et données intermédiaires appartiennent à
`data/`. Les preuves finales d'une expérience (métriques, configurations,
signatures et registre des essais) peuvent accompagner son rapport pour rendre
ses chiffres vérifiables. Les grandes sorties de calcul restent sous `generated/`.

### Datasets disponibles

- [Enrichissement V3 — campagne du 23 novembre 2026](datasets/municipal_v3_20261123/report.md).
- [Modèles V2 — campagne du 23 novembre 2026](datasets/municipal_v2_20261123/report.md).
- [Bilan du pipeline au 26 octobre 2026](datasets/pipeline_validation_2026-10-26.md).
- [ESPOP — prototype de réutilisation indépendant](datasets/espop/reuse_2026-10-27.md).
- [V1 — audit de préparation et intégration](../docs/project/modeling_v1_audit.md).
- [ESPOP — faisabilité d'une extension 1981–2010](datasets/espop/audit_1981_2010.md).
- [Archive — brochures, audit du 6 octobre 2026](datasets/federal_explanations/audit_2011_2026.md).

Rapports régénérables : `generated/dataset_compatibility/audit.md` pour les sources,
`generated/modeling_dataset/report.md` pour la table exploratoire. Les manifestes
et dictionnaires nécessaires à cette dernière restent versionnés avec son Parquet.

Les rapports OFS et Swissvotes produits par `scripts/run_pipeline.py` sont générés à la racine de ce dossier et ignorés par Git. Ils sont recréés à chaque exécution.

- [Démonstration rétrospective du 3 novembre 2026](datasets/retrospective_demo/presentation.md) : scores de validation, figures et manifeste mesurés ; aucune évaluation du test réservé.
- [EDA du Ridge et apports des blocs](datasets/retrospective_demo/structured_eda.md) : comparaisons mesurées sur validation réutilisée et limites d'interprétation.
- [Recherche sur la sélection des variables](datasets/feature_selection.md) : méthodes et recommandations adaptées au projet.
- [Études comparables en Suisse et ailleurs](datasets/comparable_voting_studies_2026-11-01.md) : huit travaux, limites des comparaisons et trois expériences prioritaires.
- [Interactions et profils latents au 1er novembre 2026](datasets/interaction_experiment_2026-11-01.md) : neuf modèles sur cinq fenêtres internes, avec comparaisons isolées des ajouts.
- [Comparaison directe sur 2021–2022](datasets/interaction_validation_2021_2022.md) : mêmes observations que la démonstration, paramètres fixes et validation déjà exposée.
- [Population depuis 1981 : résultats du 1er novembre 2026](datasets/population_history_experiment_2026-11-01.md) : intégration officielle, couverture et comparaison récente/longue à variables identiques.
- [Âges historiques : résultats du 1er novembre 2026](datasets/census_age_experiment_2026-11-01.md) : intégration RFP/STATPOP et huit comparaisons sur les mêmes lignes.
- [Comparaison chronologique des blocs au 1er novembre 2026](datasets/block_selection_2026-11-01.md) : résultats des ajouts et retraits du Ridge sur cinq fenêtres internes.

- [Ablation cumulative Ridge](datasets/feature_ablation/report.md) : résultats A–E, groupes seuls et paires,
  figure et limites ; reproduction via `python -m scripts.modeling.feature_ablation`.
