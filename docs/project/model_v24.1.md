# V24.1 — modèle communal de référence

## Décision de version

V24.1 reste la référence du projet. V41 a réduit la MAE de développement à 6,7404988692 pp, mais n'a pas amélioré le test 2023–2024. On conserve donc l'architecture V24.1, sans introduire les variantes de compression V39–V41 dans le modèle retenu. Le code historique de reproduction est celui de V29.6, complété par les audits de provenance V30.1a/b; ces audits ne modifient pas les têtes.

## Architecture et paramètres figés

- Une ligne d'entraînement par objet fédéral, 48 variables originales; blocs structurés (19 numériques et 23 catégorielles), texte (TF-IDF de caractères 3–5, SVD16, disponibilité) et quatre variables institutionnelles avec indicateurs d'absence. Les 365, 378 et 382 colonnes dépendent du vocabulaire appris dans chaque pli.
- Six XGBoost indépendants : moyenne communale non pondérée et cinq coordonnées de la PCA des contrastes communaux historiques. PCA pondérée par récence, demi-vie de cinq ans; poids uniformes des communes dans la base. Standardisation des cibles des têtes sur le train seulement.
- `reg:squarederror`, `base_score=0`, `tree_method=hist`, 300 arbres, profondeur 6, learning rate 0,03, L2 26,39595644479291, sous-échantillonnage des lignes et colonnes 0,8, graine 20261123. Configuration et paramètres exacts : [plan V5](../../experiments/municipal_v5/plan.json), [têtes robustes V24.1](../../scripts/modeling/robust_v241.py), [replay isolé V29.6](../../scripts/modeling/isolated_replay_v296.py).
- Reconstruction des parts communales et bornage [0,1], ancrage national par sondage disponible avant le scrutin (tendance bornée à 15 points), correction conjointe des marges linguistiques et d'habitat disponibles, poids démographiques ex ante.

## Résultats mesurés (points de pourcentage)

| Mesure | Développement V24.1 | Test rétrospectif V24.1 |
|---|---:|---:|
| MAE communale macro-objet | 6,950427808889042 | 8,460138711796723 |
| MAE centrée | 5,289253543823442 | 4,9256944930627204 |
| MAE nationale | 3,772388336313257 | 5,332488791817239 |
| MAE cantonale | 5,493756152418615 | 6,792426665390999 |

Développement : 66 objets, 23 dates, 138 868 lignes, trois fenêtres 2016–2018, 2019–2020, 2021–2022. Entraînement à partir de 1990, strictement antérieur à chaque fenêtre (240/270/282 objets). Test : entraînement sur 306 objets jusqu'au 31 décembre 2022, 15 objets sur cinq dates en 2023–2024, 31 575 lignes évaluées, 180 unités spéciales exclues. 15/15 brochures appariées, 15/15 objets avec sondage national, aucune marge géographique admise dans la période test. V41 et V24.1 donnent les mêmes prédictions ancrées, à la précision numérique près; sans sondage, MAE 11,3971 (V24.1) contre 11,8610 (V41). Les dates 2023–2025 avaient déjà été consultées en V2; ce test n'est pas indépendant de l'ensemble de la recherche. Ne pas interpréter ces scores comme une certification prospective. Le projet n'atteint pas l'objectif exploratoire de 4 pp.

## Reproduction

Les dépendances sont épinglées dans [requirements-experiments.txt](../../requirements-experiments.txt). Utiliser Python 3.12 et le workflow [V24.1 reference reproduction](../../.github/workflows/reproduce-v24.1.yml) (exécution manuelle sur main ou V24.1; exécution sur la PR de version). Il reconstruit le magasin historique (V29.4), vérifie les seize fichiers auxiliaires (V29.5c) et compare ligne à ligne les prédictions à la référence V24.1 à 2e-6 en proportion. Il ne lit pas les cibles 2023+ pour l'entraînement ou le score historique. Le workflow ne change pas les paramètres de modèle.

Preuves : [V29.6, run 46231617702](https://github.com/VictorGTheCoder/GML-Swiss-Voting/actions/runs/46231617702), [résultats JSON](../../reports/experiments/v29_campaign/V29.6-results.json), [V41 et contrôle](https://github.com/VictorGTheCoder/GML-Swiss-Voting/pull/100), [test 2023–2024](https://github.com/VictorGTheCoder/GML-Swiss-Voting/actions/runs/46522082825). Les quatre archives d'entrée sont épinglées par run, ID et SHA-256 dans [auxiliary_store_v295c.py](../../scripts/modeling/auxiliary_store_v295c.py) et [V29.5c](../../reports/experiments/v29_campaign/V29.5c-results.json). Les artefacts Actions ont une durée de conservation limitée; en cas d'expiration, il faut restaurer les fichiers d'origine vérifiés ou reconstruire et auditer un nouveau snapshot, pas remplacer silencieusement les données. Ce dépôt conserve le code, les rapports et les données versionnées existantes; les boosters entraînés et archives binaires temporaires ne sont pas tous empaquetés dans Git.

## Limites

Les audits V29 et V30 ne certifient pas intégralement la disponibilité documentaire, la géographie harmonisée 2026 ni les versions historiques des sondages. La validation a servi à de nombreux choix exploratoires. Les résultats concernent uniquement des agrégats communaux; pas d'inférence individuelle. Le modèle reste rétrospectif, non certifié pour la prévision stricte et non déployé comme service de production.

## Audit des données sans sondages — 1er décembre 2026

La campagne [qualité et représentation des entrées](../../reports/experiments/data_quality_20261201/README.md) reproduit les prédictions structurelles de V24.1 ligne par ligne (écart maximal de `1.45e-15`) et confirme une MAE communale macro-objet de **9.321595 pp**, sur 66 objets et 23 dates de 2016 à 2022.

Les 15 configurations prédéclarées représentent 270 ajustements indépendants : référence, huit variantes de représentation et six ablations de blocs. Aucune des huit nouvelles représentations n'améliore la moyenne globale. Le retrait du texte atteint 9.260031 pp, mais son gain de 0.061565 pp a un intervalle bootstrap par dates de [-0.508238, 0.586398] pp et dégrade la première fenêtre. La préparation de référence est conservée.

La campagne ajoute des contrats d'entrée, un mapping des colonnes encodées vers leurs sources, des mesures d'utilisation par tête, des ablations avec réentraînement et un audit reproductible des 89 replis documentaires vers le titre. La recherche et les décisions méthodologiques sont décrites dans [les pratiques de qualité des données](data_quality_practices.md). Les résultats restent rétrospectifs ; les éditions historiques des sources et les géographies ne sont pas certifiées ex ante.
