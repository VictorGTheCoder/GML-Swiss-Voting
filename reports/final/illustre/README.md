# Prévoir le vote communal en Suisse

[Ouvrir le guide illustré (PDF)](guide.pdf) · [Version scientifique détaillée](../main.pdf)

Dix pages, seize figures SVG. La page 5 présente les cinq profils géographiques de V24.1. La page 9 compare les quatre prévisions archivées du candidat V2 aux résultats nationaux du 29 novembre 2026. La dernière page sert de fiche de référence pour les 48 champs d'objet, illustrés par l'initiative « Pour des aliments équitables ». Les voix passées, les poids démographiques et les marges de sondage interviennent à d'autres étapes.

## Compilation

Depuis la racine du dépôt, avec Typst 0.15.1 et la police Ubuntu Sans :

```bash
typst compile --root . reports/final/illustre/guide.typ reports/final/illustre/guide.pdf
```

Les SVG fournis suffisent à compiler le PDF. Pour les régénérer, utiliser l'[environnement Python du rapport long](../README.md) :

```bash
python reports/final/illustre/graphiques.py
```

## Origine des graphiques

| Pages | Sources | Lecture |
|---|---|---|
| 1 et 8 | Tables de scores, exemples communaux et erreurs par objet dans le rapport long, V24.1. | Les deux configurations du test couvrent les mêmes communes. L'écart est d'abord moyenné par objet. |
| 2 et 3 | Table d'entraînement reconstruite, Swissvotes, archive française de brochures. | Un objet compte une fois. Pour les chambres, les barres incluent tous les sièges. |
| 4 | Résultats OFS et prévisions communales archivées de développement (objet 6210). | Comparaison des parts prédites et dépouillées dans six communes, puis comparaison nationale sur le périmètre évalué. La prévision de 2018 provient du modèle ajusté sur les objets antérieurs à 2016. |
| 5 | [Base et méthode de V24.1](../../../docs/project/model_v24.1.md), 306 objets de 1990 à 2022. | La variance pondérée expliquée divise l’énergie projetée sur chaque axe par l’énergie totale des contrastes centrés, avec les poids de récence de V24.1. |
| 6 | STATPOP 2021, classifications OFS au 1er janvier 2026. | Les poids calculés pour les quatre villes sont comparés aux poids réellement utilisés le 18 juin 2023. |
| 7 | SSR/gfs.bern, vagues nationales 2023, marges linguistiques et d'habitat de la deuxième vague pour l'objet 6380. | Sondage national en pourcentage de oui déclaré. Marges régionales rapportées aux seuls oui et non. |
| 9 | [Capture V2 du 23 novembre 2026](../../datasets/municipal_v2_20261123/forecast_20261129_provenance.json), [résumé archivé](../../datasets/municipal_v2_20261123/forecast_20261129_summary.csv) et [résultats provisoires de l’OFS](https://statistik.admin.ch/fr/news/2026-0370). | Comparaison descriptive des parts nationales de oui pour les objets 6900, 6910, 6920 et 6930. La prévision utilise la moyenne pondérée archivée et l’OFS rapporte les suffrages valables. |
| 10 | Valeurs préparées pour l'objet 6210, inventaire des absences sur 306 objets. | Les nombres récapitulent les champs avant encodage. Le champ texte est représenté par sa longueur pour tenir sur la page. |

La [table de la page 9](donnees/votation_20261129.csv) reprend `weighted_yes_share_proxy` (multiplié par 100) du résumé V2 et `schweiz.vorlagen[].resultat.jaStimmenInProzent` du [JSON OFS](https://dam-api.bfs.admin.ch/hub/api/dam/assets/37065961/master). Le fichier OFS porte l’horodatage `2026-11-29T15:25:56` et le SHA-256 `c38c8c0eadb4d069d80c008b77a0b86ef9e43c608bc52b0d76d8c2038827981e`. L’écart (prévision moins résultat) est calculé avant arrondi.

Les extraits nécessaires sont dans [donnees/](donnees/). Leur régénération complète est facultative. Après avoir exécuté le [replay du rapport long](../scripts/replay.sh), utiliser le répertoire de travail qu'il affiche :

```bash
python reports/final/illustre/extraire.py "$work/base" "$work/store"
python reports/final/illustre/graphiques.py
```

Dans cette commande, définir `work` comme le chemin du répertoire de travail du replay. Les références aux producteurs, aux publications et à Scientific Agent Skills figurent dans la [bibliographie vérifiée](../references.bib). Les limites temporelles sont documentées dans l'[audit scientifique](../AUDIT.md).
