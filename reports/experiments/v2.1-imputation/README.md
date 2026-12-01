# V2.1 — Imputation des directions politiques
Référence V2 : ancien identifiant V24.1, MAE macro-objet 6,950427808889042 pp. Seules les 13 colonnes numériques de direction politique changent d'imputation avant standardisation. Les catégories, indicateurs de manque, matrices, 3 fenêtres, PCA et ancrages sondages restent identiques.

Mesures sur 66 objets / 138 868 lignes : médiane 6,950428 ; moyenne 6,945022 ; zéro 6,945022 ; NaN natif 6,954661 pp. Delta zéro −0,005406 pp, IC bootstrap apparié par date [−0,035071 ; +0,034299]. Aucun gain robuste démontré. Choix de zéro pour cohérence sémantique ; aucune promotion sur main, aucun nouveau test 2023–2024. Le notebook V2.1 utilise zéro par défaut.

Reproduction : extraire le paquet académique V24.1 original (matrices fold_*.npz, fichiers CSV et sources archivées). Installer les versions de Python et dépendances utilisées par le notebook, dont XGBoost 3.4.1. Depuis le dossier extrait, exécuter `python /chemin/vers/measure.py` ; le script vérifie les empreintes et le replay médian avant de produire les scores. Les CSV de ce dossier sont les mesures exécutées.
