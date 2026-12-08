# Versions du modèle GML

À partir du 1er décembre 2026, utiliser V2 comme référence stable (ancien V24.1), puis V2.1, V2.2, etc. Les numéros V2.x identifient les lots de recherche, pas une garantie de gain ni une suite de modèles promus. V3 est réservé à une décision explicite de nouvelle version majeure.

- `main` : stable V2 ; aucune variante expérimentale fusionnée sans décision.
- `V2` : branche nommée de la référence stable ; `v2.0` : tag immuable.
- `dev` : intégration des travaux en cours, y compris résultats négatifs et annotations candidates. Toute nouvelle PR personnelle cible dev ; ne pas modifier les PR des autres contributeurs.
- Créer une branche `experiment/V2.N-description` depuis dev pour un nouveau chantier, utiliser le prochain entier libre, conserver les preuves et identifiants historiques. Les sous-lots gardent un suffixe (V2.3.1, etc.).
- Un numéro d'expérience attribué n'implique ni promotion, ni admission automatique de données, ni validation prospective.

| Nouveau nom | Ancien identifiant | Travail | Statut |
|---|---|---|---|
| V2 | V24.1 / replay V29.6 | Référence PCA + XGBoost + sondages | Stable ; MAE développement 6,950428 pp |
| V2.1 | V24.1-zero | Imputation zéro | Mesuré, 6,945022 pp, gain non significatif ; notebook candidat |
| V2.2 | P0 / V30.2–V30.6 | Protocole prospectif et sources | Dev, PR #96 |
| V2.3 | V36 | Corpus juridique | Dev, PR #97 ; annotations candidates, admission non achevée |
| V2.4 | V39 | Compression des entrées | Archive, PR #98 |
| V2.5 | V40 | PLS supervisé | Archive, PR #99 |
| V2.6 | V41 | Tête de niveau PLS ; comparaison rétrospective séparée #101 | Archive, PR #100 ; pas de promotion |
| V2.7 | V42 | Effets juridiques | Archive, PR #103 |
| V2.8 | V43 | Thèmes et sous-thèmes signés | Archive, PR #104 |
| V2.9 | V44 | Ablation signe × recommandations | Archive, PR #105 |
| V2.10 | V45 | Corrélations des signes et des partis | Archive, PR #106 |
| V2.11 | Municipal independent | Modèles par commune | Dev, PR #107 |
| V2.12 | Output geometry | PCA, rang, résidus | Dev, PR #108 |
| V2.13 | Poll tail risk | Robustesse des sondages | Dev, PR #109 |
| V2.14 | Optuna | Erreurs communales et recherche d'hyperparamètres (négatif) | Dev |

Prochain nouveau chantier : V2.15 (ou suite du chantier existant, sans nouveau numéro). PR #70 est un travail pré-V2 archivé dans dev. La PR #73 d'un autre contributeur reste inchangée.

Les noms historiques dans les chemins, scripts, manifestes, empreintes et protocoles restent inchangés pour la reproductibilité. En particulier, le candidat prospectif appelé « V2 » le 23 novembre (capture antérieure au 29 novembre) est une ancienne référence distincte de la nouvelle V2. Les archives V39–V45 restent séparées de la référence stable et de dev ; leurs tags et nouvelles branches permettent de retrouver les essais. La comparaison réservée #101 ne doit pas servir à optimiser de nouvelles variantes.
