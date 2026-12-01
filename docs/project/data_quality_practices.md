# Qualité des données et représentation : pratiques et protocole

**Recherche documentaire : 1er décembre 2026.** Projet GML-Swiss-Voting. Ce document fixe les décisions méthodologiques de la campagne ; il ne constitue pas un compte rendu d’expériences exécutées. Les résultats, anomalies mesurées et variantes effectivement lancées doivent être consignés séparément.

## Objectif et périmètre

Améliorer la fiabilité des entrées et leur utilité prédictive pour les six têtes XGBoost de la référence V24.1 : moyenne globale et cinq coordonnées de profils communaux. L’évaluation porte sur les prédictions structurelles **sans sondages**, sans ancrage national ni correction de marges issue de sondages. Les recommandations politiques disponibles avant le scrutin restent des prédicteurs admissibles.

Le grand nombre de lignes communales ne correspond pas au nombre d’exemples indépendants vus par les têtes : leurs prédicteurs sont définis au niveau de l’objet. Les statistiques de préparation doivent donc être calculées sur les objets distincts. L’inventaire distingue les entrées directes, les résultats historiques employés pour la PCA, les données de pondération et les données de scoring. Une colonne présente dans une table n’est pas nécessairement transmise au modèle.

Les bonnes pratiques constituent des hypothèses vérifiables. Elles ne promettent aucun gain. Les recherches sur les données manquantes distinguent reconstruction des valeurs et qualité de prédiction : une imputation plus précise ne produit pas automatiquement un meilleur prédicteur [5, 6].

## Décisions de la campagne

| Sujet | Décision | Mise en pratique |
|---|---|---|
| Contrat d’entrée | Implémenter | Types, domaines autorisés, clés uniques, colonnes attendues, valeurs finies ou absences autorisées. |
| Provenance | Implémenter | Hash des fichiers, versions du code et des dépendances, configuration et ordre des colonnes. |
| Disponibilité temporelle | Auditer | Date de référence, publication, acquisition et règles de retard de chaque source. |
| Complétude | Auditer | Taux avant préparation, par variable, pli et source ; distinguer observation et imputation. |
| Reproduction | Implémenter | Vérifier les prédictions de référence avant toute comparaison. |
| Numériques manquants | Tester | Médiane actuelle contre NaN natifs, puis effet des indicateurs. |
| Absences métier | Implémenter/auditer | Conserver les modalités distinctes ; aucune invention d’une recommandation. |
| Catégories rares/inconnues | Auditer/tester | Mesurer leur fréquence ; comparer un regroupement limité appris sur train. |
| Encodages politiques redondants | Tester | Ablation par famille, sans suppression automatique. |
| Documents | Auditer | Appariement objet–document, langue, extraction, couverture et repli sur titre. |
| Géographies | Auditer | Millésimes, mutations, correspondances et conservation des effectifs. |
| Imputation complexe et grande grille | Différer | Exiger d’abord un problème documenté et une hypothèse ciblée. |

## 1. Rendre les entrées vérifiables

Le contrat contrôle l’unicité de l’objet dans la table de prédicteurs et du couple objet–commune dans les résultats. Chaque jointure annonce sa cardinalité attendue et rapporte les clés non appariées. Une contradiction entre lignes d’un même objet doit provoquer un échec explicite ; prendre arbitrairement la première masquerait une anomalie.

Les fractions sont contrôlées dans leur intervalle, les effectifs sont non négatifs et les dénominateurs valides. Les codes politiques admis sont énumérés. Les valeurs infinies, types inattendus et changements d’unité sont signalés. Les bornes doivent suivre la définition de la source : un vote très déséquilibré peut être valide. Aucun plafonnement statistique automatique ne remplace ce contrôle métier.

Pandera documente les contrats de types, nullabilité, ordre, colonnes et unicité composée [7]. Une nouvelle dépendance reste facultative : des contrôles explicites déjà intégrés au pipeline conviennent s’ils échouent clairement et produisent un rapport exploitable.

Toute correction conserve la valeur source, la règle appliquée et la raison. Si une correction démontrée change les données, reproduire également la référence sur cette nouvelle version : comparer un candidat propre à une référence construite sur d’autres observations confondrait deux effets.

## 2. Préserver le sens des absences

Une absence peut signifier « information inconnue », « institution inexistante à cette date », « liberté de vote », « aucune recommandation » ou « jointure ratée ». Ces situations ne doivent pas devenir indistinctement zéro. Une direction oui/non peut rester numérique, mais ses modalités non binaires doivent conserver leur sens dans la représentation catégorielle.

Priorité à la récupération d’une donnée source authentique et disponible à la date requise. Une valeur calculable exactement à partir de composantes valides est une dérivation documentée. Une estimation statistique reste une imputation : elle ne transforme pas une case en observation vérifiée.

Comparer d’abord la médiane avec indicateurs existante aux NaN natifs de XGBoost, en conservant les autres transformations. Le booster d’arbres apprend la direction des valeurs absentes ; le zéro dense est une valeur, tandis qu’une entrée absente dans une matrice sparse reçoit le traitement du manque [2]. Ne pas modifier simultanément l’imputation et le format de toute la matrice.

Tester ensuite l’utilité des indicateurs explicites. `SimpleImputer(add_indicator=True)` ne les crée que pour les variables incomplètes dans train [3]. Un schéma d’indicateurs systématique facilite le suivi, mais une colonne constante pendant l’apprentissage ne peut apprendre l’effet d’une nouvelle absence.

KNN, MICE et modèles d’imputation restent différés. sklearn rappelle qu’une imputation simple associée à un modèle puissant peut égaler ou dépasser des méthodes complexes [3]. Les résultats théoriques favorables à certaines stratégies ne garantissent pas leur supériorité sur ce petit échantillon [5, 6].

## 3. Représentation catégorielle et texte

Mesurer les modalités rares, inconnues en validation, constantes et dupliquées après encodage. Avec `handle_unknown="ignore"`, une modalité inconnue produit des zéros pour la variable concernée ; sklearn propose aussi un regroupement des modalités peu fréquentes [12]. Tout seuil ou regroupement est ajusté sur train, sans consulter les fréquences futures.

Comparer des ablations compréhensibles des représentations redondantes : recommandations catégorielles, directions numériques, domaines détaillés ou blocs institutionnels. Une corrélation élevée peut signaler un doublon, mais ne prouve pas qu’une variable est supprimable sans perte. La représentation et l’échantillonnage de colonnes des arbres interviennent dans le résultat.

Les catégories natives de XGBoost constituent une option ultérieure : types cohérents, gestion des nouvelles modalités et sérialisation adaptée doivent être maîtrisés [10]. Elles ne sont pas un remplacement automatiquement meilleur du one-hot.

Pour le texte, contrôler le bon objet, les bonnes pages, les doublons, la longueur, les artefacts d’extraction et les frontières entre objets. Une chaîne non vide peut être seulement un titre de repli. Rapporter séparément couverture documentaire et disponibilité d’un titre. Préserver les négations, noms, montants et dispositions légales ; un nettoyage linguistique agressif peut retirer du sens.

Le vocabulaire et les pondérations TF-IDF sont appris sur les documents d’entraînement [9]. La SVD suit la même frontière. Tester une correction documentaire identifiée avant d’ajouter des embeddings ou des attributs générés. Toute extraction sémantique supplémentaire exige une provenance, une vérification et une ablation propre.

## 4. Temporalité, géographie et cibles historiques

Séparer les dates avant d’apprendre médianes, catégories, sélection, vocabulaire, SVD, standardisation ou PCA [1]. Conserver les plis chronologiques définis pour le projet et les dates complètes de scrutin ; les lignes d’un objet ne traversent pas les partitions. `TimeSeriesSplit` fournit un principe d’entraînement sur le passé, mais sa comparaison de durées suppose des observations régulièrement espacées [4]. Il ne remplace pas directement un découpage par scrutins.

Une donnée décrivant l’année passée peut avoir été publiée après la prédiction simulée. Enregistrer le délai et l’édition disponible. Si cette disponibilité ne peut être certifiée, conserver explicitement la limite rétrospective ; une date de référence ancienne ne suffit pas à démontrer l’absence de fuite.

L’OFS fournit les états et mutations historiques des communes [11]. Les correspondances doivent porter un millésime et identifier fusions, scissions et changements de territoire. Vérifier les doublons introduits et la conservation des effectifs. Pour agréger un taux, sommer les numérateurs et dénominateurs compatibles avant division ; ne pas moyenner arbitrairement des pourcentages. Une projection sur une géographie récente est une convention analytique à documenter, pas une preuve de disponibilité historique.

Auditer séparément les cellules absentes de la matrice objet–commune avant PCA. Elles concernent les cibles historiques : rapporter leur nombre et la règle de remplissage. Aucun label d’évaluation manquant ne doit être inventé pour améliorer artificiellement la couverture du scoring.

## 5. Usage, utilité et critères de rétention

Conserver, par tête et pli, les noms des colonnes encodées, leur origine, les splits et gains internes. Ces mesures décrivent l’utilisation d’un modèle ajusté. Une permutation mesure sa dépendance à une variable ; une ablation avec réentraînement mesure l’effet du retrait dans un protocole donné. Les variables corrélées peuvent se masquer dans une importance par permutation [8]. Analyser aussi les familles cohérentes, au niveau des objets.

La campagne garde fixes architecture, hyperparamètres, graine, données de scoring et plis. Les variantes prévues sont enregistrées avant lecture des scores. Une grande grille adaptative sur les mêmes quelques dates favoriserait des choix difficiles à confirmer. Différer la suppression fondée uniquement sur corrélation, les transformations systématiques et les imputations complexes évite de multiplier les hypothèses sans diagnostic.

Les règles de décision sont les suivantes :

- **Contrôle qualité :** retenir un contrôle correct et utile à la traçabilité, même s’il ne réduit pas immédiatement la MAE.
- **Correction factuelle :** retenir une correction étayée par la source ; mettre à jour aussi la référence comparable.
- **Candidat prédictif :** exiger une amélioration de la MAE communale brute globale et examiner les différences appariées par objet, chaque pli et les dates défavorables.
- **Gain fragile :** conserver comme expérimental un avantage limité à une période, sensible à quelques scrutins ou dont l’incertitude inclut zéro. Un bootstrap éventuel regroupe les observations par date et reste descriptif après sélection.
- **Promotion :** ne pas assimiler le meilleur score de la campagne à une validation indépendante. Les périodes déjà consultées restent rétrospectives ; une confirmation temporelle supplémentaire est nécessaire pour revendiquer un gain robuste.

Les métriques centrées restent diagnostiques. Le rapport final distingue les changements de fiabilité, les gains mesurés, les variantes sans bénéfice et les limites non résolues.

## Bibliographie primaire

Sources consultées le **1er décembre 2026**. Les pages `stable` évoluent ; les versions exécutées doivent figurer dans le manifeste de l’expérience.

1. scikit-learn. [Common pitfalls and recommended practices](https://scikit-learn.org/stable/common_pitfalls.html).
2. XGBoost. [Frequently Asked Questions — missing values et sparse/dense](https://xgboost.readthedocs.io/en/stable/faq.html).
3. scikit-learn. [SimpleImputer](https://scikit-learn.org/stable/modules/generated/sklearn.impute.SimpleImputer.html).
4. scikit-learn. [TimeSeriesSplit](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.TimeSeriesSplit.html).
5. Le Morvan, M., Josse, J., Scornet, E. et Varoquaux, G. (2021). [What’s a good imputation to predict with missing values?](https://arxiv.org/abs/2106.00311), NeurIPS.
6. Josse, J., Chen, J. M., Prost, N., Varoquaux, G. et Scornet, E. (2024). [On the consistency of supervised learning with missing values](https://link.springer.com/article/10.1007/s00362-024-01550-4), Statistical Papers.
7. Pandera. [DataFrame Schemas](https://pandera.readthedocs.io/en/stable/dataframe_schemas.html).
8. scikit-learn. [Permutation feature importance](https://scikit-learn.org/stable/modules/permutation_importance.html).
9. scikit-learn. [TfidfVectorizer](https://scikit-learn.org/stable/modules/generated/sklearn.feature_extraction.text.TfidfVectorizer.html).
10. XGBoost. [Categorical Data](https://xgboost.readthedocs.io/en/stable/tutorials/categorical.html).
11. Office fédéral de la statistique. [Application des communes suisses — états, mutations et répertoire historisé](https://www.agvchapp.bfs.admin.ch/fr).
12. scikit-learn. [OneHotEncoder](https://scikit-learn.org/stable/modules/generated/sklearn.preprocessing.OneHotEncoder.html).
