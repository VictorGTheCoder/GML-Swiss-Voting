# Registre de vérification du rapport communal

Audit interne du projet au commit f3b60a5. Les contrôles ci-dessous sont assistés par logiciel. Aucune approbation humaine ou éditoriale n'est présumée.

| Repère | Proposition contrôlée | Pièce ou localisation |
|---|---|---|
| E1 | Problème, seconde question sur le reste du canton et périmètre proposé | Branche origin/1-elaboration-du-cahier-des-charges, docs/cahier-des-charges.md, §§1–4. README et docs/project/model_v24.1.md pour le périmètre retenu. |
| E2 | Exploration de départ | notebooks/datasets/{ofs_votes,elections,federal_explanations}/eda.ipynb. Le notebook historique votations_fédérales_suisses.ipynb au commit 6d634d9 examine le format long, les niveaux géographiques, les absences et les doublons. Le notebook OFS décrit la source brute, le notebook élections la force partisane, celui des brochures l'extraction documentaire. |
| E3 | Périmètre des données et rejets successifs | scripts/integration/build_modeling_dataset.py, scripts/modeling/development_boundary_v292.py et replay_supplement_v294.py. evidence/base.json, audit et political. La table préparée dès 1981 inclut des colonnes auxiliaires que les têtes ne lisent pas. |
| E4 | Entrées et architecture effective | semantic_training_v5.prepare_data, enrichment_experiment_v3.baseline_features, isolated_replay_v296.run, local_profiles_v7.metric_basis, robust_v241.scaled_heads, remaining_priorities_v9.text_features et procedure_v113.encode_extra. La PCA intermédiaire de prepare_fold est remplacée par la base pondérée. Les paramètres alpha et min_samples_leaf du plan ne sont pas transmis à XGBoost. |
| E5 | Pondération, ancrage et mesure | isolated_replay_v296.isolated_contexts, enrichment_v1089.anchor, spatial_margins_v81.joint_adjust, poll_calibration_v8.prior_poll_data, expectations_v101.multiscale. En développement le niveau cible est relu via v8_reference quand le sondage est admis. |
| E6 | Développement et ablations | Exécution 46231617702, artefact 15298455821, répertoire v296_replay. Résumé versionné reports/experiments/v29_campaign/V29.6-results.json. Dans ce fichier « replay » est V24.1, « reference » un comparateur gelé. |
| E7 | Test et gel avant lecture des cibles | Exécution 46522082825, artefact 15427692970, scripts/modeling/holdout_v241_v41.py à ddfd4d96a2f6fb3704c191f9438948cd355541b1. evidence/test contient les observations scorées et le manifeste du gel. |
| E8 | Disponibilité exacte historiquement incertaine | reports/experiments/v30_campaign/README.md, documentation STATPOP et métadonnées par vague. Date annoncée, date de consultation et millésime géographique sont des notions distinctes. |

Plan établi sur E1–E8 avant rédaction : question et cible → sources et population → description empirique → modèle et calendrier → erreurs, ablations et cas locaux → limites → dictionnaire et reproduction. Analyses descriptives complémentaires prévues : distribution interobjet, comparaison au seuil fixe de 50 %, erreurs cantonales et exemples réels. Aucun test de significativité par ligne.

Le squelette Typst citait une campagne V2 à titre illustratif. Ses scores ne désignent pas le modèle retenu. La période proposée 2013–2024 du cahier des charges a cédé la place aux fenêtres enregistrées dans le plan expérimental. Les titres des branches expérimentales ne constituent pas des décisions de sélection.

## Confrontation avec le document de départ

Le fichier indiqué par l'équipe dans `notebooks/` est **rapport_GML_V1_V37.pdf**, un bilan de neuf pages daté du 30 novembre 2026. Ses pages 1–2 fixent la cible et la population, les pages 3–4 désignent l'architecture de référence et les ablations, les pages 5–6 analysent les erreurs et les effectifs thématiques, les pages 7–8 examinent des prolongements juridiques et les limites. La page 9 identifie les expériences d'origine. Les quatre MAE de développement p. 5 concordent avec les fichiers scorés. La diminution de 13,42 à 6,95 points p. 1 mêle plusieurs changements de sources et de protocole. Le rapport ne l'attribue pas à une seule technique. Les « actes soumis au vote » du tableau p. 2 concernent le programme de recherche élargi. La tête textuelle finale lit le titre et une page de brochure admise, sans encodeur de clauses juridiques. Le test 2023–2024 complète les diagnostics du bilan. Les prédictions prospectives de la campagne V2 ne le remplacent pas.

## Calculs effectivement exécutés

Les deux entraînements ont été relancés sur CPU avec Python 3.12 et les versions de requirements-experiments.txt. Les étapes et chemins relatifs sont dans scripts/replay.sh. Quatre archives auxiliaires ont été récupérées et les seize fichiers admis contrôlés par le mécanisme du projet. La reproduction utilise la branche principale pour le développement, et le code figé du test (E7) pour le réajustement final.

Le SHA-256 Parquet de la base reconstruite est `4372f3097742b5d3f11b35894918ad350dc4e97bb5fb361212224260a1fc4ec4`, identique au manifeste du test mais différent du `67ff2d33…` historique de développement. La cause de cette différence binaire n'a pas été établie. Le contrôle des clés de population, des cibles et des poids de développement retourne zéro écart. Après alignement aux clés, l'écart absolu maximal entre les prédictions V24.1 recalculées et archivées est de 5,72 × 10⁻¹⁵ en proportion sur le développement et de zéro sur le test. evidence/reproduction.json donne les écarts maximaux et les empreintes des fichiers. Le fichier des prédictions scorées du test est également identique octet par octet.

Les données des figures et les statistiques viennent de scripts/generate.py. Les voix OFS sont rejointes indépendamment par commune et objet. Les quatre métriques ont été recalculées pour chaque objet et chaque variante présentée, avec comparaison aux CSV d'expérience à 1e−8 point. Les exemples 6620 et 6630 du test et 6190 et 6210 du développement ont été confrontés à leurs titres Swissvotes. Les graphiques de profils montrent tous les couples des deux objets retenus, en cases fixes de deux points. Les fréquences de majorités opposées retranchent les voix de la commune du décompte du canton et écartent les égalités. Les données d'erreur et d'opposition se rapportent à des agrégats publics.

La variance pondérée expliquée par les cinq axes a été recalculée avec `historical_matrix`, `recency_weights` et `metric_basis` sur la base d'entraînement du test, de SHA-256 `4372f3097742b5d3f11b35894918ad350dc4e97bb5fb361212224260a1fc4ec4`. Le calcul retient 306 objets de 1990 à 2022, 2 105 communes et la coupure du 1ᵉʳ janvier 2023. Le numérateur est la somme pondérée des carrés des coordonnées de chaque axe et le dénominateur la somme pondérée des carrés de tous les contrastes centrés. Les valeurs par axe et le script figurent dans `illustre/donnees/axes_v241.csv` et `illustre/extraire.py`.

## Sources bibliographiques et présentation

Le cube OFS des voix et les notices PX-Web STATPOP et élections identifient les producteurs et unités. Le répertoire des communes confirme l'origine des typologies. Le dictionnaire officiel Swissvotes (pp. 4–10 pour les formes et les domaines), la publication gfs.bern de mars 2021 et la brochure de juin 2023 ont été confrontés aux champs et aux enregistrements utilisés. Le DOI de Chen et Guestrin a fourni l'entrée bibliographique Crossref, recoupée avec le dépôt arXiv des auteurs. La notice arXiv:2609.00065, version 2, confirme la référence logicielle des procédures de travail. Les deux exécutions expérimentales ont fourni les archives effectivement analysées. Les 11 entrées BibTeX passent le validateur bibliographique sans erreur, doublon ni avertissement. Ce contrôle syntaxique complète la vérification des sources.

Le PDF a été compilé avec Typst 0.15.1 puis rendu page par page. Le titre a été recomposé, le dictionnaire complet placé sur une page dédiée et les références réunies sur une autre. Figures vectorielles, bornes des axes, unités, échelles communes, pagination, renvois et position des légendes ont été examinés.

## Relecture indépendante de la rédaction

Une seconde lecture assistée, distincte de la rédaction, a recalculé les MAE, quartiles et diagnostics spatiaux depuis les archives. La matrice evidence/relecture.csv conserve les constats. Trois révisions en découlent : précision sur la normalisation des marges et la bissection, identification du comparateur V8.1, ajout du rapport de dispersion et de la corrélation entre profils. Il s'agit d'une relecture interne assistée, sans rapporteur humain ni décision de publication.

## Limites restant ouvertes

La preuve d'une mise à disposition historique exacte des millésimes Swissvotes, des graphiques en ligne et des typologies demeure partielle. La sélection rétrospective de la population repose en partie sur des drapeaux de dépouillement. Le test comporte seulement cinq dates déjà consultées au cours du projet. Le rapport ne mesure pas une performance prospective à horizon fixe. Les ablations présentées isolent le post-traitement par sondage. Une attribution causale aux partis, aux mots ou aux groupes linguistiques dépasserait ces résultats.
