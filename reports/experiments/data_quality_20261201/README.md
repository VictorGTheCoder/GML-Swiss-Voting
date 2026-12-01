# Audit des données et représentations, sans sondages

**Campagne du 1er décembre 2026 — décision : conserver la référence V24.1.**

La référence structurelle est reproduite à **9,321595 points de MAE communale**. Les huit nouvelles représentations testées ont toutes une erreur globale supérieure. La suppression du texte améliore légèrement la moyenne, mais son effet varie selon la période et son intervalle d’incertitude inclut zéro : elle reste un diagnostic, sans modification de la référence.

Le travail apporte des contrôles de données exécutables, un inventaire des entrées réellement utilisées, des mesures d’activité et des ablations réentraînées. Il identifie surtout un chantier documentaire précis : **89 objets utilisent leur titre comme repli**, dont 82 antérieurs à 2016. Cela ne signifie pas que 89 documents corrects peuvent être récupérés automatiquement.

Les décisions et chiffres complets sont dans [decision.json](decision.json), [summary.csv](summary.csv) et [quality_summary.json](quality_summary.json). La recherche primaire et les choix méthodologiques sont documentés dans [les pratiques de qualité des données](../../../docs/project/data_quality_practices.md).

## 1. Protocole exécuté

La campagne comprend **15 variantes × 3 plis × 6 têtes = 270 ajustements XGBoost** : une référence, huit représentations candidates et six ablations. Les 300 arbres sont un paramètre de chaque tête, pas un nombre de nouveaux modèles candidats.

L’évaluation utilise **66 objets, 23 dates de scrutin et 138 868 lignes communales**, de 2016 à 2022. La métrique moyenne d’abord les erreurs absolues entre communes d’un objet, puis entre objets à poids égal. Elle s’exprime en points de pourcentage ; ce n’est pas un taux d’accuracy.

| Validation | Objets d’entraînement | Objets évalués | MAE de référence |
|---|---:|---:|---:|
| 2016–2018 | 240 | 30 | 8,692125 |
| 2019–2020 | 270 | 12 | 7,329874 |
| 2021–2022 | 282 | 24 | 11,104293 |

Architecture, hyperparamètres, graine principale, reconstruction et population de scoring restent fixes. Les transformations sont ajustées sur les objets d’entraînement. La PCA historique conserve sa pondération de récence de cinq ans. Aucun sondage ni ajustement issu de sondages n’intervient dans les prédictions évaluées.

La reproduction ligne à ligne atteint un écart maximal de **1,443 × 10⁻¹⁵**, inférieur au seuil préenregistré de 2 × 10⁻⁶. Les cibles et poids de contrôle correspondent exactement. Voir [manifest.json](manifest.json).

## 2. Neuf représentations comparées

Dans les tableaux, **gain = MAE de référence − MAE de variante** : un gain positif améliore la prédiction. Les valeurs affichées sont arrondies ; les CSV conservent la précision complète.

| Représentation | MAE globale | Gain | 2016–2018 | 2019–2020 | 2021–2022 |
|---|---:|---:|---:|---:|---:|
| Référence : médiane, indicateurs, one-hot | **9,3216** | — | 8,6921 | 7,3299 | 11,1043 |
| NaN natifs numériques | 9,3746 | −0,0530 | 8,7981 | 7,5010 | 11,0319 |
| NaN natifs, sans indicateurs des numériques de base | 9,4676 | −0,1460 | 8,8482 | 7,4747 | 11,2383 |
| Recommandations catégorielles sans directions numériques | 9,4710 | −0,1494 | 8,8394 | 7,5920 | 11,2000 |
| Domaines détaillés rares regroupés, fréquence < 5 | 9,4049 | −0,0833 | 8,7847 | 7,6798 | 11,0427 |
| Catégories natives XGBoost | 11,1538 | −1,8322 | 12,1733 | 9,5426 | 10,6851 |
| Colonnes constantes sur train retirées | 9,4235 | −0,1019 | 8,7762 | 7,5628 | 11,1630 |
| NaN natifs et retrait des directions numériques | 9,4393 | −0,1177 | 8,8303 | 7,5815 | 11,1293 |
| Titres seuls, sans extrait documentaire | 9,5281 | −0,2065 | 9,3579 | 7,9678 | 10,5211 |

Source : [fold_metrics.csv](fold_metrics.csv). Les indicateurs institutionnels sont conservés dans la variante retirant les indicateurs des numériques de base.

**Aucune représentation candidate n’est retenue.** Aucun candidat ne satisfait la condition préenregistrée d’amélioration globale et dans chaque fenêtre : aucun entraînement aux graines supplémentaires n’a donc été lancé. Les catégories natives régressent particulièrement dans cette configuration. Cela ne démontre pas leur infériorité générale : le constat concerne ces données et ces paramètres fixes.

Retirer les constantes ou des encodages redondants n’améliore pas automatiquement un ensemble d’arbres. Ces modifications changent aussi la représentation accessible et l’échantillonnage des colonnes. Ici, leur justification théorique ne se traduit pas en gain mesuré.

## 3. Quelles familles contribuent réellement ?

Chaque ablation réentraîne les six têtes après retrait du bloc. Les intervalles à 95 % proviennent de 10 000 réplications appariées par date, stratifiées par fenêtre. Ils sont descriptifs et ne corrigent pas la multiplicité des comparaisons.

| Bloc retiré | MAE | Gain du retrait | Intervalle à 95 % du gain | Fenêtres améliorées |
|---|---:|---:|---:|---:|
| Bloc textuel : coordonnées et disponibilité | 9,2600 | +0,0616 | [−0,508 ; +0,586] | 2/3 |
| Quatre variables institutionnelles supplémentaires | 9,4011 | −0,0795 | [−0,301 ; +0,121] | 0/3 |
| Recommandations et directions directes des partis | 10,2098 | −0,8882 | [−1,242 ; −0,505] | 0/3 |
| Domaines des objets | 9,7309 | −0,4093 | [−0,675 ; −0,144] | 0/3 |
| Agrégats de soutien électoral national | 9,6260 | −0,3044 | [−0,730 ; +0,173] | 1/3 |
| Ensemble des variables institutionnelles | 9,4602 | −0,1386 | [−0,603 ; +0,321] | 1/3 |

Les **variables directes des partis** et les **domaines** présentent les preuves les plus nettes d’utilité conditionnelle dans cette campagne : leur retrait dégrade chaque période, avec des intervalles descriptifs entièrement défavorables. Les autres familles donnent des effets plus incertains.

Les blocs se recouvrent partiellement. L’ablation des partis conserve les agrégats de soutien national ; l’ablation institutionnelle complète inclut les quatre variables supplémentaires. **Les effets ne s’additionnent pas** et ne constituent pas des contributions causales indépendantes.

Le cas du texte illustre le risque d’une décision sur la seule moyenne. Son retrait fait passer la MAE 2016–2018 de 8,6921 à **9,5834**, mais améliore 2019–2020 à 7,2285 et 2021–2022 à 9,8715. Le gain global de 0,0616 point est fragile. Il ne justifie ni suppression immédiate, ni affirmation que le texte est inutile.

## 4. Activité interne et utilité prédictive

Sur la tête de moyenne, la part de gain d’entraînement, moyennée sur les trois plis, se répartit ainsi : **soutien national 41,78 % ; institutions 22,85 % ; texte 21,71 % ; domaines 9,65 % ; partis directs 3,82 % ; forme légale 0,19 %**. Voir [block_gain_by_head.csv](block_gain_by_head.csv).

Les sources individuelles les plus importantes pour cette tête comprennent les coordonnées textuelles (21,69 %), la part électorale du camp non (20,28 %), la fraction de soutien oui parmi les camps connus (18,17 %) et la fraction de oui au Conseil national (15,16 %). Le bloc texte inclut en plus un petit indicateur de disponibilité. Les détails figurent dans [source_importance_summary.csv](source_importance_summary.csv).

La tête de moyenne emploie dans ses splits 219/365, 226/378 puis 231/382 colonnes encodées selon le pli. Ces nombres décrivent des colonnes transformées, pas autant de données sources indépendantes. Les têtes PCA ont d’autres répartitions : voir [activity_by_head.csv](activity_by_head.csv).

**Un gain d’entraînement élevé ne garantit pas une amélioration future.** Le texte très actif et l’ablation incertaine en donnent un exemple concret. À l’inverse, les partis peuvent être essentiels aux contrastes géographiques sans dominer la tête de moyenne. Les permutations groupées sont fournies comme diagnostic supplémentaire, sans les assimiler à un réentraînement ni additionner leurs effets.

## 5. Ce que révèle l’audit de qualité

L’entrée directe comprend **46 variables structurées** : 19 numériques, 23 catégorielles et quatre institutionnelles, auxquelles s’ajoutent le texte et sa disponibilité. Les caractéristiques démographiques ne sont pas directement fournies aux six têtes. Les résultats communaux historiques interviennent dans la construction de la PCA.

Les **83 contrôles d’entrée ne présentent aucun échec**, et aucun contrat de pli n’échoue. Cela vérifie les invariants programmés ; cela ne certifie pas toutes les sources ni leur disponibilité historique.

Sur les 306 objets du corpus, les **13 recommandations politiques sont toutes renseignées**. Les **738 valeurs NaN de leurs directions numériques sont toutes structurelles** : parti inexistant, liberté de vote ou autre recommandation non binaire. Aucune incohérence recommandation–direction n’est détectée. Les remplacer par des oui/non inventés détruirait cette distinction.

Parmi les quatre variables supplémentaires, l’initiative parlementaire est complète ; les trois autres ont chacune deux valeurs manquantes. La matrice historique utilisée pour la PCA comporte respectivement **0,129 %, 0,160 % et 0,153 %** de cellules absentes par pli. Leur remplissage par un résidu nul est une règle de représentation des cibles historiques, distincte de l’imputation des prédicteurs.

Les inventaires sont disponibles dans [object_features.csv](object_features.csv), [feature_quality.csv](feature_quality.csv) et [input_audit.json](input_audit.json).

## 6. Couverture documentaire : un chantier désormais localisé

Les sources documentaires gelées sont présentes et leurs empreintes vérifiées. La réexécution de l’appariement reproduit exactement le corpus : **217 objets ont un extrait admis ; 89 utilisent leur titre**. Aucun texte n’est vide et aucun caractère d’encodage suspect recherché n’est détecté. Ces constats ne prouvent pas la justesse sémantique de chaque page.

L'entrée `document_text` contient le titre et le texte d'**une seule page sélectionnée** de la brochure, ou le titre seul en cas de repli. Le champ `usable_summary` indique cette admission ; il ne certifie ni un résumé généré ni la couverture de la brochure entière. L'audit réutilise le sélecteur [text_v108.py](../../../scripts/modeling/text_v108.py).

| Cause du repli dans les règles gelées | Objets |
|---|---:|
| Correspondance de titre bloquée par les filtres de page | 44 |
| Plusieurs correspondances de titre ambiguës | 33 |
| Aucun titre correspondant dans les en-têtes admissibles | 5 |
| Aucune page admise par les filtres de mise en page | 7 |
| **Total** | **89** |

**82 replis concernent l’historique antérieur à 2016**, contre sept pour les 66 objets évalués. Le problème documentaire est donc principalement situé dans les données d’apprentissage anciennes.

Un rejet par filtre peut être correct ; une ambiguïté peut exiger une vérification humaine. Cet audit explique l’admission du corpus existant, sans fournir un corpus corrigé ni garantir la récupération des 89 extraits. Les métadonnées de titres, non épinglées séparément dans le manifeste initial, ont une empreinte enregistrée ; la reproduction exacte est vérifiée. Voir [text_coverage_summary.json](text_coverage_summary.json) et les cas de [text_fallbacks.csv](text_fallbacks.csv).

## 7. Livrables et reproduction

Sont implémentés : contrats d’entrée, variantes ajustées sur train, mapping source–colonnes, rapports d’activité et d’ablation, explication des replis documentaires et couverture de tests intégrée au workflow de vérification. **31 tests ciblés passent** ; les contrôles Ruff passent également. Les 18 empreintes des fichiers de résultats transférés ont été vérifiées.

Depuis la racine du dépôt, avec les snapshots gelés et les dépendances compatibles :

```bash
python -m scripts.modeling.data_quality_experiment \
  --base "<dossier_dataset_et_data_manifest>" \
  --text "<dossier_text_corpus_et_manifest>" \
  --control "<dossier_predictions_structurelles_gelees>" \
  --output "<nouveau_dossier_resultats>"
```

Le dossier de sortie doit être vide. Les paramètres et conditions figurent dans [le plan préenregistré](../../../experiments/data_quality_20261201/plan.json). L’exécution principale est enregistrée au commit `34211e3bcad234487f5044f26bcbd5621dc042f6` ; les tests de compatibilité CI et l’audit documentaire ont été complétés ensuite. [manifest.json](manifest.json) décrit l’environnement exécuté, notamment Python 3.12.14, scikit-learn 1.8.0 et XGBoost 3.4.1. [report_artifacts.json](report_artifacts.json) contient les empreintes des résultats.

## 8. Limites et suite ciblée

Le benchmark a déjà été consulté : cette campagne fournit une **évidence rétrospective**, sans nouvelle période indépendante. Les 23 dates limitent la précision des comparaisons. Les éditions historiques Swissvotes et la géographie communale fixée ne sont pas certifiées comme disponibles au moment de chaque prédiction. Les intervalles individuels ne corrigent pas la sélection parmi variantes. La référence reste donc inchangée, sans revendication de validation prospective.

La suite utile est de vérifier les replis documentaires par cause, en commençant par les correspondances bloquées et ambiguës de l’historique. Toute récupération devra confirmer l’objet, les pages et leur disponibilité, puis produire une version distincte du corpus et une comparaison contrôlée. En parallèle, documenter les éditions de sources et les correspondances géographiques renforcera la validité du backtest. Ces chantiers répondent à des lacunes observées ; une nouvelle grille d’imputation ou un retrait général des variables corrélées n’est pas justifié par les résultats présents.
