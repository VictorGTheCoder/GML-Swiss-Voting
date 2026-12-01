# Registre des versions et branches

La version de référence du projet est désormais `V2` (ancien `V24.1`), avec le replay V29.6 et l'audit partiel V30.1a/b. `main` reste stable ; `dev` rassemble les recherches. Voir le [registre des versions V2.x](versions.md).

## Historique

- PR #74–86 et #88–95 : chaîne de recherche dont les commits sont ancêtres du snapshot de référence, depuis V2 jusqu'au replay et aux audits. Les essais rejetés restent des preuves scientifiques, pas des composants actifs du modèle.
- PR #87 : benchmark externe Gradiom; branche `experiment/gradiom-benchmark-20261124`, indépendante du modèle retenu.
- PR #98–101 : V39 (compression), V40 (PLS), V41 (mélange du niveau moyen), comparaison rétrospective. La branche `evaluation/v241-v41-holdout-2023-2024` conserve toute la chaîne et le protocole. Aucun de ces modèles n'est promu.
- PR #96 : protocole prospectif V2, capture indépendante du 29 novembre 2026. Ne pas confondre avec le test V24.1.
- PR #97 : chantier de corpus juridique V36, recherche encore active; les annotations non revues ne sont pas admises automatiquement.
- PR #70 : archive personnelle intégrée dans dev ; PR #73 : contribution d’un autre membre laissée intacte.

Les branches expérimentales d'origine sont conservées. Les anciens workflows sont déplacés à l'identique dans `experiments/archive/workflows/v24.1/` afin qu'une PR ordinaire sur main ne relance pas des dizaines de campagnes historiques, souvent dépendantes d'artefacts temporaires. La CI générale et le replay de référence restent actifs. Pour reproduire une ancienne campagne, consulter sa branche, son plan et son rapport avant de réactiver son workflow.

## Règle de maintenance

Ne pas accumuler une nouvelle PR ouverte pour chaque essai terminé. Documenter le plan, le résultat (même négatif), les métriques et les limites dans la branche de recherche. Fermer les PR d'essais conclus non retenus sans supprimer leurs branches. Fusionner dans main uniquement des changements utiles et vérifiés, après revue; conserver une branche nommée pour chaque référence retenue. Les données et résultats du test rétrospectif ne servent pas à optimiser de nouvelles variantes.
