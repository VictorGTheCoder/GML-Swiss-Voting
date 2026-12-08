# V2.14 — Erreurs communales et recherche Optuna

## Analyse des erreurs (prédictions V24.1 de développement, 66 objets, 2105 communes)

Scripts : `commune_errors.py`, `commune_noise_directions.py` (à lancer depuis la racine ; lisent
`reports/final/evidence/*` et `data/processed/modeling/municipal_structured.parquet`). Table par commune : `commune_errors.csv`.
Les résultats observés servent uniquement au diagnostic, jamais d'entrée du modèle.

- **Les pires communes sont minuscules** (25 pires : 32–570 habitants). Spearman MAE ~ population −0,61 ;
  MAE 9,6 pp au décile le plus petit contre 5,6 pp au plus grand. L'écart au plancher de bruit binomial
  (1,9 pp en moyenne, 4,4 pp sous 130 votants) reste ~6 pp dans tous les déciles : l'excédent des petites
  communes est surtout du bruit d'échantillonnage, non corrigible par le modèle.
- **Peu de biais persistant** : la moyenne par commune du résidu ne représente que 3 % de sa variance, et
  elle ne se reproduit pas d'une période à l'autre (corrélation 2016–18 vs 2021–22 : −0,27).
- **Une direction résiduelle dominante** : la première composante du résidu commune × objet porte 30 % de
  sa variance. Elle correspond au clivage romand / gauche contre UDC (Spearman : francophone +0,78,
  Verts +0,61, UDC −0,61) et se concentre sur quelques objets (6210/6220 alimentation 2018, 6330, 6340, 6030).
  La base PCA contient ce clivage ; c'est l'**amplitude prédite par objet** de cette coordonnée qui manque.
- Pas de sous-dispersion globale (pente d'amplitude médiane 0,92). Romandie, VS, VD, JU et communes rurales
  ont les MAE les plus élevées.

## Conséquence pour les hyperparamètres

`reg_lambda = 26,4` est partagé par les six têtes entraînées sur ~250 objets : il rétrécit fortement les
coordonnées extrêmes. `tune.py` cherche donc les paramètres XGBoost communs **et un multiplicateur de
`reg_lambda` par tête** (6 paramètres).

## Recherche Optuna (`tune.py`)

À lancer depuis le paquet académique V24.1 extrait (même prérequis que `../v2.1-imputation/measure.py`,
dont il réutilise les fonctions et la vérification d'empreintes) : `python /chemin/vers/tune.py 200`.
Paquet : release GitHub `notebooks-v2-v2.1-data-20261208`.

**Linux obligatoire (WSL convient)** : sous Windows, XGBoost 3.4.1 ne reproduit pas la référence (écart jusqu'à
3,4 pp, `measure.py` échoue aussi). Le nombre de threads change également les arbres : `n_jobs=2` comme V24.1.

- Objectif : MSE structurelle exacte (profils reconstruits) sur les 20 % d'objets les plus récents de chaque
  entraînement de pli ; les 66 objets de développement ne servent pas à la recherche. Limite : la base PCA
  du pli a été ajustée avec ces objets internes.
- Le premier essai est la configuration V2 ; l'étude est reprise depuis `study.db`.
- Évaluation finale unique de V2.1 (garde de replay 6,945022 pp) et du meilleur essai, avec IC bootstrap
  apparié par date (`summary.json`, `object_metrics.csv`, `trials.csv`).

## Résultat (200 essais, WSL Ubuntu 24.04)

| | V2.1 | Meilleur essai (#154) |
|---|---:|---:|
| MSE structurelle interne | 0,0200 | 0,0178 (−11 %) |
| MAE développement, 66 objets | **6,945 pp** | 7,196 pp |
| Plis 2016–18 / 2019–20 / 2021–22 | 7,54 / 7,00 / 6,18 | 7,95 / 7,53 / 6,09 |

Delta +0,25 pp, IC 95 % [−0,002 ; +0,547] ; 28/66 objets améliorés. **Résultat négatif : les
hyperparamètres V2 sont conservés.** L'optimum interne réduit fortement la régularisation (`reg_lambda`
0,26, sous-échantillonnage ~40 % des lignes et ~27 % des colonnes) et surapprend les objets récents de l'entraînement. Les objets du clivage
romand (6210, 6220, 6340) se dégradent : régler les têtes ne suffit pas, il manque une variable
d'objet qui prédise l'intensité de ce clivage.
