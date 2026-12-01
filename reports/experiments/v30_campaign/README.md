# V30 — Audit des marges géographiques

## V30.1a (29 novembre 2026)
Hypothèse falsifiable : les cinq catégories des graphiques linguistiques web correspondent aux graphiques du PDF du producteur gfs.bern. [PDF](https://cockpit.gfsbern.ch/wp-content/uploads/2021/02/grafiksammlung.pdf), pages 23, 40, 57 (numérotation humaine); [rapport](https://cockpit.gfsbern.ch/de/cockpit/srg_trend_032021-2/), [article daté du 24 février 2021](https://www.srf.ch/news/srg-umfrage-die-umfrageergebnisse-auf-einen-blick). Les trois graphiques ont été lus visuellement puis comparés aux lignes du CSV épinglé : 18/135 marges, 3 objets, 6 vagues, 90 valeurs et 36 totaux dérivés, zéro discordance. Six lignes dont le graphique web a été modifié après scrutin concordent avec le PDF accessible. Sur 135 lignes, 45 ont un horodatage de modification postérieur ou égal à la date du vote et aucune n'a historical_version_verified=true. La première vague est corroborée par le PDF de seconde vague, pas indépendamment à sa date de publication. Aucune empreinte binaire historique vérifiée. Licence de redistribution non vérifiée, pas de copie du PDF. Lien initial première vague redirigé vers connexion; autre [PDF repéré](https://cockpit.gfsbern.ch/wp-content/uploads/2021/01/213003_srg_trend_07.03.2021_1w.pdf) à vérifier. Cinq contrôles exécutés sur CSV épinglé : exactitude, écart, absence, doublon, date tardive. [Manifeste](V30.1a-source.json), [résultat](V30.1a-results.json), [script](../../../experiments/municipal_v30/audit_language_margins_v301a.mjs). Aucun changement d'entrée du modèle, aucun fit ou score nouveau. Meilleur exploratoire V24.1 reproduit 6,950427808889041 pp, non confirmé sur données inédites. V29.6 : [CI 3/3](https://github.com/VictorGTheCoder/GML-Swiss-Voting/actions/runs/46236137705), [replay réussi](https://github.com/VictorGTheCoder/GML-Swiss-Voting/actions/runs/46236137680). [Rapport V29](../v29_campaign/README.md).

## Backlog
P1 : marges d'agglomération du même PDF (indices 21,38,55), comparaison avec l'artefact historique. P1 : autres dates, premières vagues, éditions historiques et couverture plus ancienne. P1 : préspécifier une ablation chronologique sur couverture enrichie après admission. P2 : isolation OS et autres millésimes. Aucun test final ni promotion. Données publiques agrégées uniquement, aucun ciblage.

## V30.1b (29 novembre 2026) — Marges d'agglomération
Hypothèse : les catégories des trois graphiques du PDF de seconde vague correspondent à l'artefact historique; les données absentes peuvent être identifiées séparément. [PDF, pages 22, 39, 56](https://cockpit.gfsbern.ch/wp-content/uploads/2021/02/grafiksammlung.pdf), publié le 24.02.2021 selon la fiche technique; [artefact épinglé](https://github.com/VictorGTheCoder/GML-Swiss-Voting/actions/runs/45292731014/artifacts/14873834489). ZIP téléchargé et SHA256 contrôlé, CSV contrôlé contre son manifeste. Sur 141 lignes, les 15 disponibles du 07.03.2021 correspondent exactement (75 cellules et 30 totaux dérivés), dont 6 avec modification du graphique web postérieure au scrutin. Au total 48/141 lignes ont un tel horodatage. **Découverte : les trois lignes manquantes de la vague 2 E-ID (objet 6390)**, rejetées dans le manifeste historique faute de graphique web complet, sont lisibles dans le PDF. Valeurs consignées comme candidats, non admises dans le modèle; aucune édition archivée vérifiée. Le [PDF première vague](https://cockpit.gfsbern.ch/wp-content/uploads/2021/01/213003_srg_trend_07.03.2021_1w.pdf), pages 17, 31, 43, daté du 29.01.2021, confirme aussi 9 lignes linguistiques (45 cellules, 0 discordance, dont 3 graphiques web modifiés après vote); sa page 18 confirme 3 marges d'agglomération du premier objet. Cette comparaison ne crée pas 9 nouvelles lignes. Licence de redistribution non établie, aucun PDF copié. 7 contrôles exécutés localement sur le ZIP réel. Reproduction : python experiments/municipal_v30/audit_settlement_v301b.py /chemin/vers/artefact.zip. [Résultats et candidats](V30.1b-results.json). CI V30.1a [3/3](https://github.com/VictorGTheCoder/GML-Swiss-Voting/actions/runs/46240702459). Aucun nouveau fit, aucune cible 2023+, aucun score nouveau. Meilleur exploratoire V24.1 inchangé 6,950427808889042 pp.

### Backlog actualisé
P1 V30.2 : admission explicite et ablation chronologique des trois marges E-ID, avec attribution au PDF et sans écraser l'artefact ancien; puis extension avant 2021. P1 : autres millésimes et éditions archivées. P2 : isolation OS. Les marges de sondage restent des agrégats publics; aucune inférence individuelle ni ciblage.


## V30.3a — Récupération textuelle partielle avant 2021 (29.11.2026)

V30.2 reste suspendue : aucune preuve nouvelle de l'édition historique et des droits pour les trois marges E-ID. Pas de nouvel essai ni de changement des entrées. L'hypothèse d'acquisition est qu'une publication contemporaine à J−11 peut documenter des marges absentes du CSV historique. Deux dates différentes effectivement retrouvées : 04.03.2018 (rapport gfs.bern APS, pages imprimées 5 et 7, embargo 21.02.2018) et 27.09.2020 (article swissinfo du 16.09.2020). **9 parts d'intentions de oui et 2 de non explicitement indiquées**, sur 4 objets, 2 dates, 12 clés possibles. Les trois objets avec oui dans les trois régions sont des candidats partiels ; aucun groupe complet des cinq catégories. Ne jamais dériver les oui du seul non ni remplacer les indécis par zéro. Les 135 lignes linguistiques existantes commencent en mars 2021 ; aucun chevauchement. Les six contrôles exécutés sur les blobs historiques épinglés confirment identité/date/vague/terrain/publication, J−11, unicité, absence de recouvrement, bornes et manquants. [Manifeste des candidats et contrôles](V30.3a-candidate-evidence.json). Les deux dates appartiennent aux fenêtres de validation 2016–18 et 2019–20, pas à l'entraînement initial ; l'extension n'ajoute pas d'objets indépendants au benchmark. Elle ne constitue pas une admission ni une certification temporelle.

### Carte des sources — delta et décisions
| Source | Couverture et provenance | Coût / redondance / décision |
|---|---|---|
| APS 269382, gfs.bern 2018 vague 2 | 2 objets, 6 valeurs de oui, J−11 ; document du producteur déjà repéré en V8, texte explicite nouvellement apparié | Rendu des 4 pages en échec timeout et téléchargement local DNS ; autorisation de citation après embargo, portée de redistribution et hash binaire non certifiés ; quarantaine |
| Swissinfo 16.09.2020 | 2 objets, 5 valeurs explicites, J−11, reportage contemporain de la même enquête SRG | Source secondaire, pas une enquête indépendante du national ; absence de graphique complet, droits non établis ; quarantaine |
| APS 454896, gfs.bern 2020 vague 1 | Rapport indexé nouvellement repéré, 5 objets, horizon différent ; tableaux texte non ambigus seulement, aucun nouveau chiffre injecté | Rendu PDF 404 ; ne pas mélanger vagues ni transcrire texte de graphique ambigu. APS 454897 vague 2 toujours inaccessible (404) |
| Marges V24.1 et V30.2 | 135 lignes linguistiques et 141 habitat, 3 candidates habitat V30.1b | Aucun nouvel admis ; garder fallback et scores inchangés |

[CI du parent prospectif](https://github.com/VictorGTheCoder/GML-Swiss-Voting/actions/runs/46260570271) terminée avec succès ; ce statut ne valide pas les nouveaux candidats. Le manifeste a été relu à son commit. Aucune nouvelle cible, aucun entraînement, aucun score. Meilleur exploratoire V24.1 6,950427808889042 pp, replay V29.6 6,950427808889041 pp. Prochaine priorité : basculer vers les lacunes documentaires V12 et la couverture des objets anciens ; ne reprendre APS qu'avec un nouveau chemin d'accès concret. P0 prospectif : prévisions V2 intactes, disponibilité définitive non vérifiée sans risque d'exposition ; scoring soumis à autorisation distincte, baselines et poids encore à reconstruire. Le registre V30 est actualisé sur cette branche draft #96 ; aucune promotion ni fusion.


## V30.4a — Lever le blocage documentaire Fedlex par un contrôle spatial (29.11.2026)

**Nouvelle preuve, pas une nouvelle collecte indistincte.** [V18.2b-r1](../v18_campaign/V18.2b-r1-results.md) avait obtenu 14 PDF hachés pour 12 références sur trois dates (2016, 2017, 2021), mais aucune pagination corroborée. Un miroir distinct d'Année politique suisse a été retrouvé : [FF 2015 2487, arrêté du 20.03.2015](https://politchronik.swiss/references/827934/download?filename=FF%2C+2015%2C+p.+2487+ss._1051_20150320.pdf&inline=true&locale=fr). La première page a été inspectée visuellement : le numéro imprimé 2487 est au bord inférieur droit, sur la même ligne que l'identifiant 2013-1808 à gauche. Cette disposition explique un **mécanisme possible de faux négatif** de l'ancien test (égalité d'une ligne textuelle entière), pas encore la cause mesurée des 14 échecs. L'identité du texte et de la référence est corroborée par [l'archive parlementaire, affaire 13.091](https://www.parlament.ch/fr/services/votations-populaires/votations-populaires-archives/votations-populaires-2016/votation-populaires-2016-02-28) et les métadonnées historiques de l'acte Fedlex 2015/542 (publication 31.03.2015). Le miroir actuel n'est pas une preuve de capture contemporaine ni d'identité binaire. Les appels directs aux PDF Fedlex via navigateur n'ont pas abouti ; téléchargement local DNS curl 6.

**Expérience bornée avant mesure :** utiliser seulement les 14 URL et SHA256 de l'artefact V18.2b-r1 (blob Git 4586a1e3d2891ee3914b19ddfa6d81d8ace21f14), vérifier les octets avant extraction, puis chercher le numéro exact comme mot spatialement distinct dans les 15 % inférieurs et le quart extérieur gauche/droit de la première page. Aucun nouveau SPARQL. Comparer aussi le nouveau miroir (page, SHA256, égalité avec l'original épinglé). Un résultat positif est une corroboration de pagination seulement : le type juridique, la portée effectivement soumise au vote, l'identité objet et la preuve temporelle doivent encore être validés séparément. Pas d'admission automatique, même si la CI est verte. Aucun PDF ni texte brut exporté. [Programme](../../../experiments/municipal_v30/recheck_fedlex_footer_v304a.mjs) et [workflow ciblé](../../../.github/workflows/municipal-v304a-fedlex-footer.yml). Dix tests exécutés sur le manifeste réel et géométrie synthétique (même ligne, gauche/droite, intérieur, corps, mauvais numéro, doublon, manifeste 14 actes, hôte, date future). Résultat réseau et artefact non vérifiés lors de la rédaction. Dernière CI de #96 avant ces changements : [46265137750](https://github.com/VictorGTheCoder/GML-Swiss-Voting/actions/runs/46265137750) réussie. Le connecteur ne liste que les runs pull_request, le workflow ciblé est déclenché sur push ; ne pas conclure à un échec sur son absence de cette liste.

| Source / couverture potentielle | Nouvelle preuve et coût | Décision |
|---|---|---|
| Feuille fédérale via Fedlex | 12 objets candidats sur 3 dates de développement, 14 actes épinglés ; réutilisation des textes officiels documentée en V18.2a ; 1 miroir APS effectivement vérifié visuellement | Recheck unique, aucune admission ; redondance avec brochures et couverture train à mesurer seulement après validation |
| Brochures V12 | 25 lacunes exactes, 17 restant après V12.2c, mais toutes liées à un PDF connu | Prioriser contenu légal validé et couverture des objets historiques, pas nouveau téléchargement de brochures inchangées |
| Extension 1981–1989 | V11.5 : 55/56 objets admissibles, 6,9678 pp contre 6,9558, aucun gain | Ne pas répéter l'extension brute ; conditionner un nouvel essai à des informations objet indépendantes |
| V30.2 et V30.3a | aucune nouvelle preuve d'admission | Suspendues, fallback inchangé |
| V2 prospectif | capture intacte ; cibles réservées non consultées | Autorisation distincte avant accès et scoring, aucune réutilisation pour développement |

Meilleur comparable inchangé V24.1 6,950427808889042 pp ; replay V29.6 6,950427808889041. Aucun nouveau fit, score ou admission, aucune cible 2023+, promotion, fusion ou modification du candidat. Si ce recheck ne résout pas l'identité des actes, suspendre à nouveau Fedlex et reprendre une piste indépendante (références V2 figées / documents historiques réellement nouveaux). S'il réussit, valider le mapping juridique avant toute ablation, puis viser la couverture du train et des dates indépendantes plutôt que l'optimisation sur ces seuls objets.


## V30.4b — Dernière référence juridique ambiguë résolue au niveau métadonnées (29.11.2026)

Le [résumé parlementaire de la session d'automne 2015, première partie, p. 79](https://www.parlament.ch/centers/documents/fr/ed-pa-verhandlungen-2015-hs-1-f.pdf), page physique 79, a été inspecté visuellement. Pour l'affaire 15.021, il distingue le message du 18.02.2015 et l'arrêté adopté en vote final le 25.09.2015, référence FF 2015 6513. Ce dernier était la seule référence encore ambiguë après V18.2a. Dans le manifeste épinglé, les trois candidats sont 2015/493, 2015/494 (18.02.2015) et 2015/1695 (25.09.2015, publication 06.10.2015). Le critère documentaire exact de date d'adoption finale, indépendant de toute erreur prédictive, élimine les deux premiers pour cette référence. **12/12 références ont désormais un candidat unique au niveau métadonnées (contre 11/12), 12 actes contre 14.** Sept contrôles exécutés sur le manifeste réel : blob, référence unique, cardinalité initiale, date finale unique, publication antérieure au vote, deux documents antérieurs exclus, cardinalité globale. [Preuve et résultats](V30.4b-identity-evidence.json). Aucune modification du manifeste historique ni des entrées modèle. Le numéro imprimé et le contenu du PDF retenu ne sont pas encore confirmés. Le pilote couvre seulement trois dates de développement, aucun objet du train initial : pas de benchmark sur ce seul support.

CI générale du dernier checkpoint V30.4a [46271161737](https://github.com/VictorGTheCoder/GML-Swiss-Voting/actions/runs/46271161737) réussie. Le workflow PDF sur push n'est pas observable via le connecteur limité aux runs pull_request ; la page Actions directe est inaccessible et Desktop Commander a atteint sa limite mensuelle. Aucun rerun lancé pour éviter un doublon. Statut réel du workflow ciblé inconnu ; ne pas déduire de la CI générale un résultat documentaire. Pour V2, les deux runs [45184663188](https://github.com/VictorGTheCoder/GML-Swiss-Voting/actions/runs/45184663188) et [45182557773](https://github.com/VictorGTheCoder/GML-Swiss-Voting/actions/runs/45182557773) n'exposent aucun artefact via l'API. Dataset et poids figés toujours non récupérés ; aucune cible réservée lue.

| Source | Nouvelle preuve / couverture | Décision |
|---|---|---|
| Parlement, session automne 2015 | 1 référence auparavant ambiguë, 1 date de développement ; preuve contemporaine du vote parlementaire final, non du résultat populaire | Métadonnées seulement ; coût faible, aucun texte brut redistribué, droits Fedlex documentés précédemment ; identité PDF et portée à établir |
| Fedlex V18/V30 | 12 références uniques, 3 dates de développement, aucun objet de train initial | Attendre lecture de l'artefact V30.4a existant ; aucune nouvelle requête ni admission ; étendre à l'entraînement seulement sur preuve utile |
| V2 prévision / références | Capture inchangée ; 0 artefact exposé par les deux CI du candidat | Recherche d'un emplacement figé distinct ; pas de reconstruction à partir de données courantes |

V30.2 et V30.3a restent suspendues ; aucun fit, score ni admission. Meilleur comparable V24.1 6,950427808889042 pp, replay 6,950427808889041. Prochaine priorité indépendante : corpus officiel d'objets anciens sous-couverts (preuve nouvelle) ou accès aux références V2 figées. Pas de test final, promotion, fusion ou nouvelle cible 2023+.


## V30.5a — Accès direct aux actes juridiques historiques (29.11.2026)

Nouvelle voie concrète, distincte de Fedlex V18 et des téléchargements de brochures V12 : les liens par objet Swissvotes `/vote/{id}.00/abstimmungstext-de.pdf` donnent accès à des scans de la Feuille fédérale assortis d'une notice finale des Archives fédérales. Pilote borné aux huit numéros consécutifs 365–372, sans sélection selon les erreurs, couvrant les trois dates du 23.09.1990, 03.03.1991 et 02.06.1991. Les huit documents ont été ouverts, première page imprimée inspectée visuellement et dates, volumes, pagination et identifiants d'archive relevés dans les notices. 23 pages légales distinctes, 8 références d'archive uniques, toutes les publications antérieures aux scrutins. Le lien 371 initialement inaccessible a été récupéré via son lien PDF sur la fiche Swissvotes. Les URL ne sont pas des preuves de hash; le téléchargement local échoue (DNS curl 6). [Manifeste et sept contrôles exécutés](V30.5a-historical-legal-candidates.json). Aucun texte de résultat ni résumé rétrospectif transcrit. La source apporte potentiellement la portée exacte du oui (p.ex. distinction sortie et moratoire, textes 365 et 366) plutôt qu'un thème unique; ne pas inférer un gain sans benchmark.

| Source | Couverture, coût et redondance | Décision |
|---|---|---|
| Swissvotes, actes originaux numérisés AFS | 8 objets candidats/3 dates avant 2016, 23 pages; 8/8 identités et publications corroborées au niveau documentaire; appartenance effective au train admissible et chevauchement corpus V29.6 non mesurés | Priorité : joindre au roster historique sans cibles, hacher octets, contrôler droits des actes et qualité OCR; texte allemand, comparaison linguistique à support constant. Aucune admission |
| [ADS des Archives fédérales](https://opendata.swiss/en/dataset/ads/resource/852b3a0a-8524-4fe9-b176-2daf983a6043) | Archive ZIP 90,6 Go, 58 988 documents Feuille fédérale 1849–2008 selon fiche ressource (description générale plus large); PDF, OCR, métadonnées; conditions d'utilisation non précisées | Ne pas télécharger intégralement. Accès direct par objet plus économique; ne pas assimiler la licence CC BY du dataset Swissvotes aux pièces jointes |
| V30.4a/b | CI générale [46275989684](https://github.com/VictorGTheCoder/GML-Swiss-Voting/actions/runs/46275989684) réussie; résultat métier workflow push toujours non observé | Aucun rerun; accès artefact existant seulement |

Prochaine étape : contrôler la correspondance des huit identifiants dans le roster d'entraînement admissible V29.6 et la couverture documentaire existante, puis étendre la collecte aux dates de validation et à d'autres dates du train selon une règle de couverture fixée avant score. Comparer texte légal allemand et titre allemand à support identique, budget TF-IDF16 fixe et vocabulaire entraînement seul; aucun benchmark tant que couverture et admission insuffisantes. Les objets du pilote appartiennent à la période initiale de train mais leur admissibilité effective n'est pas établie. Sept contrôles de cohérence du manifeste passent; aucun test de modèle ni nouveau score. V30.2/3a restent suspendues; meilleur comparable V24.1 6,950427808889042 pp. Prévisions V2 non modifiées, aucune cible réservée ouverte, disponibilité OFS définitive non vérifiée. Aucun merge, promotion ou test final.


## V30.5b — Couverture documentaire réellement mesurée (29.11.2026)

Les deux ZIP historiques ont été téléchargés via GitHub Actions et leurs SHA256 recalculés, conformes aux empreintes épinglées : [replay V29.6](https://github.com/VictorGTheCoder/GML-Swiss-Voting/actions/runs/46231617702/artifacts/15298455821) et [acquisition V10.8](https://github.com/VictorGTheCoder/GML-Swiss-Voting/actions/runs/45367633898/artifacts/14906199977). Les empreintes de page_matches.csv et text_corpus.parquet concordent avec le manifeste. Seuls le roster de couverture et les correspondances de pages historiques sont analysés, aucun résultat cible. Les 217 correspondances sont uniques et concordent exactement sur objet/date avec les 217 indicateurs usable_summary=true du roster de 306 objets.

| Période | Objets | Dates | Page associée | Sans page | Dates avec lacune |
|---|---:|---:|---:|---:|---:|
| 1990–2015 (train initial) | 240 | 79 | 158 | 82 | 32 |
| 2016–2018 | 30 | 11 | 25 | 5 | 3 |
| 2019–2020 | 12 | 5 | 11 | 1 | 1 |
| 2021–2022 | 24 | 7 | 23 | 1 | 1 |

Les huit identifiants V30.5a, convertis sans arrondi (365.00→3650, etc.), appartiennent tous au train initial, avec dates exactes et aucun résumé/page associé. Leur admission éventuelle ferait passer la couverture documentaire du train de 158/240 (65,8 %) à 166/240 (69,2 %), sans augmenter le nombre d'objets. Ce n'est pas une admission ni un gain mesuré. Les 7 lacunes de validation sur 5 dates concernent les correspondances de pages V10.8, distinctes des 25 lacunes d'identité exacte de V12. La lecture des champs textuels du parquet n'a pas abouti faute de moteur local ; ne pas conclure à l'égalité entre document_text et title_text.

[Code reproductible](../../../experiments/municipal_v30/coverage_v305b.py) : exécuter avec les deux ZIP épinglés dans l'ordre replay, acquisition texte. Audit réel et test négatif (permutation des ZIP rejetée) réussis. [Résultats](V30.5b-coverage-results.json). CI du parent [46282236258](https://github.com/VictorGTheCoder/GML-Swiss-Voting/actions/runs/46282236258) réussie. Aucun entraînement.

| Source | Preuve / couverture / coût | Décision |
|---|---|---|
| Swissvotes / AFS, actes officiels | 8/8 objets du train sans page, 3 dates; potentiel sur 82 lacunes initiales et 7 validation. L'art. 5 al. 1 let. a LDA exclut les actes officiels du droit d'auteur ([texte](https://www.droit-bilingue.ch/fr-en/2/23/231.1-5-8.html), [IPI](https://www.ige.ch/en/intellectual-property/all-ip-rights-at-a-glance/copyright)). Les [AFS](https://www.bar.admin.ch/en/official-publications-and-other-digitised-documents) préviennent que leur OCR automatique peut contenir des erreurs. | Distinction texte officiel vs fichier numérisé, notice et conditions d'accès ; ne pas republier les PDF. DNS local toujours bloqué (curl 6), aucun hash PDF. Prochaine acquisition binaire/OCR bornée via runner réseau; vérifier pages et identité avant admission, langue comparable; pas d'optimisation selon erreurs. |
| Corpus V10.8 | 217/306 correspondances attestées par deux artefacts hachés ; 158/240 train, 59/66 validation ; preuve temporelle individuelle non acquise. | Conserver inchangé. Contrôle apparié texte légal vs titre, puis ajout au corpus gelé, à couverture constante, uniquement si acquisition et admission suffisantes. |

P0 V2 inchangé, pas de cible réservée ouverte ni scoring ; V30.2/3a toujours suspendues. Meilleur score exploratoire V24.1 6,950427808889042 pp, replay 6,950427808889041. Aucune modification de main, fusion, promotion ou test final.


## V30.5c–d — Acquisition binaire débloquée et résultat métier vérifié (29.11.2026)

V30.5c : [run 46292775441](https://github.com/VictorGTheCoder/GML-Swiss-Voting/actions/runs/46292775441), 8 redirections HTTP 302 rejetées sur 8 demandes, 0 PDF. V30.5d : [commit c48d2be](https://github.com/VictorGTheCoder/GML-Swiss-Voting/commit/c48d2be3da15bf57cb94d3c3c33c417cd5131327), restriction des redirections aux pièces jointes HTTPS Swissvotes et contrôle de référence d'archive avec espaces. [Run 46292917642](https://github.com/VictorGTheCoder/GML-Swiss-Voting/actions/runs/46292917642), job 141440340224 : 9 autocontrôles, acquisition et upload réussis ; CI générale [46292917769](https://github.com/VictorGTheCoder/GML-Swiss-Voting/actions/runs/46292917769) réussie. [Artefact métier 15323131248](https://github.com/VictorGTheCoder/GML-Swiss-Voting/actions/runs/46292917642/artifacts/15323131248) téléchargé et SHA256 ZIP recalculé conforme : d3ec8fa5a2550a9d2b83ff30b3d7efe7153415e411eb69ff8d6f487420ca7f85. SHA256 de manifest.json : f274de4333c298d2d02233a1cc2a97dc97ea551a8469d9440f423d4dd7d1dd48. Le manifeste contient les empreintes PDF et texte de chaque page. Les octets PDF eux-mêmes n'ont pas été exportés.

| Objet Swissvotes | SHA256 PDF mesuré par le runner | Pages légales | Contrôle mécanique |
|---|---|---:|---|
| 365.00 | 7d5e026108722a4a33b421c5a03b31d4a734004358dc93524d52f6e04018d6c4 | 1 | oui |
| 366.00 | 997104a4e721b365f9826e96d6227b325ea44fcb5a8982aec4370549aa83be2d | 1 | oui |
| 367.00 | 6e5466c9284da445586851ed02f463a823ae6b98c83e629b48a5f98d6039b9b1 | 1 | oui |
| 368.00 | 5e04eb90d5208489d65afe0b7331e6e1a25c32f2f9016b86a008f0b5b40b868d | 7 | non : 28 mots page 949 |
| 369.00 | 6ccd1577b7c729bf444e6d899426ccf3ec09cc56d14010bde1bca54221435a08 | 1 | oui |
| 370.00 | e9b4d02f3d679b1bab7378baaf89e6a7fbd31c6086f7f43c04706eae7e36bd02 | 2 | oui |
| 371.00 | 9f30e3c88324791869c48d6de17f66f0757c873e6de82c53c6abfc0d53d086d6 | 6 | oui |
| 372.00 | 9a147c347549f18d62704b0536d7b2666e096a6e872cf95aebf87aa3eb294062 | 4 | non : 27 mots page 562 |

**8/8 PDF téléchargés et extraits, 8/8 références d'archive corroborées, 23/23 numéros de page corroborés, 21/23 pages au seuil de 30 mots, 6/8 actes passent tous les contrôles mécaniques.** Sur les deux exceptions, inspection visuelle indépendante du rendu actuel : [368.00 page physique 7, imprimée 949](https://swissvotes.ch/vote/368.00/abstimmungstext-de.pdf#page=7) et [372.00 page physique 4, imprimée 562](https://swissvotes.ch/vote/372.00/abstimmungstext-de.pdf#page=4). Les deux pages sont des clôtures avec signatures parlementaires, date de publication, échéance référendaire, référence et numéro ; pas de dispositions normatives nouvelles. Les dates de publication lues sont respectivement 17.10.1989 et 16.10.1990. Le seuil uniforme de 30 mots provoque donc vraisemblablement deux faux négatifs de densité. Ne pas modifier rétroactivement le résultat 6/8, ne pas abaisser globalement le seuil ; prévoir une exception explicite limitée aux pages terminales de clôture vérifiées. Le rendu actuel ne démontre pas l'identité binaire avec le runner ; relecture sur octets épinglés requise pour admission.

### Carte des sources et backlog — décision
| Source | Couverture / coût / redondance | Décision |
|---|---|---|
| Swissvotes / AFS, actes allemands historiques | 8/8 objets du train initial sans page V10.8, 3 dates, 23 pages. Accès runner désormais démontré, OCR nécessaire pour 2 pages terminales seulement ; recouvrement sémantique avec titres non mesuré. | 0 admission à ce stade. Prochaine étape : produire texte légal exploitable sur PDF à SHA256 épinglé, conserver provenance, vérifier portée du oui et intégrité OCR, distinguer pages normatives et clôture, ne pas redistribuer les scans. Étendre ensuite aux 82 lacunes train et 7 validation selon roster historique, sans choisir sur erreurs ; ablation préspécifiée à couverture constante. |
| V30.2 / 3a | Pas de nouvelle preuve de droits/édition | Suspendues ; ne pas répéter les audits. |
| V2 prospectif | Aucun accès cible ni changement de capture | P0 parallèle : références historiques et poids figés manquants ; autorisation distincte avant ouverture. |

Pas de nouveau fit, score ni promotion. V24.1 reste à 6,950427808889042 pp (replay V29.6 6,950427808889041), descriptif sur dates réutilisées. Les dix étapes V10 restent terminées selon state.json. La couverture potentielle 166/240 du train n'est pas une couverture admise : le texte extrait n'est pas encore conservé en corpus. Aucun changement aux comparateurs, à main ou aux cibles réservées.


## V30.5e — Matérialisation des textes candidats sur octets épinglés (29.11.2026)

Le ZIP V30.5d (15323131248) et son manifeste ont été relus avec les SHA256 publiés ; le ZIP V29.6 (15298455821) et son roster sont également conformes aux empreintes publiées. Les 89 lacunes documentaires historiques sont confirmées (82 train initial / 7 validation, 32 / 5 dates), dont 8 déjà téléchargées sans export textuel. La nouvelle exécution est justifiée par ce changement de sortie : produire une table candidate de textes légaux allemands, sans PDF, sans notice d'archive, sans cibles et sans admission automatique. Les huit empreintes PDF mesurées sont épinglées ; chaque fichier changé est rejeté. Les deux pages terminales 949 et 562 ne sont exclues que si leur SHA256 textuel reproduit exactement V30.5d et que leur position terminale est vérifiée. Le seuil de 30 mots reste inchangé pour toute autre page. Le programme exporte des textes candidats et un manifeste par objet (identité, dates, source, hash, méthode, couverture) ; dix contrôles ciblés prévus. Les droits concernent le texte des actes officiels, pas la redistribution des scans ; pas d'admission sans contrôle manuel de portée et qualité.

| Source | Couverture / coût / décision |
|---|---|
| Swissvotes / AFS | 8 objets / 3 dates initiales, 23 pages, 21 pages potentiellement conservées ; re-téléchargement unique des 8 PDF nécessaire car l'artefact précédent ne contenait que des empreintes. Aucun autre objet demandé. Candidats seulement. |
| V30.2 / 3a | Suspendues faute de preuve nouvelle. |
| V2 | Aucun accès aux cibles réservées ; capture inchangée. |

[Programme](../../../experiments/municipal_v30/extract_legal_text_v305e.py) et [workflow one-shot](../../../.github/workflows/municipal-v305e-legal-text.yml). Résultat métier et tests CI à vérifier, aucun score ou document admis à la rédaction. CI générale du parent 46298220974 réussie ; le workflow V30.5d 46298220957 n'a produit aucun artefact (gate de non-répétition). Prochaine étape : vérifier la table candidate, puis élargir la collecte aux 81 autres lacunes, avec identités exactes et dates de publication, avant toute ablation ; ne pas réentraîner sur 8 objets isolés sans hypothèse de couverture. Meilleur comparable inchangé 6,950427808889042 pp.


## V30.5f — Corpus pilote effectivement matérialisé et relu (29.11.2026)

[Run V30.5e 46304087737](https://github.com/VictorGTheCoder/GML-Swiss-Voting/actions/runs/46304087737), job 141475368040 réussi ; [artefact 15327117800](https://github.com/VictorGTheCoder/GML-Swiss-Voting/actions/runs/46304087737/artifacts/15327117800) téléchargé, SHA256 ZIP recalculé et concordant avec l'API. Le ZIP contient uniquement manifest.json et candidate_legal_text.jsonl. Le SHA256 du corpus est 53238c3825f06a42d2458840cc08e35e353cd0e33a598ed03f7376474ec3bc53. Les huit textes existent, leurs empreintes individuelles et leurs nombres de mots sont recalculés, et leur jointure exacte au roster V29.6 épinglé est vérifiée. Le script [de readback](../../../experiments/municipal_v30/verify_v305f.py) a été exécuté sur les deux ZIP réels et rejette leur permutation. Dix autocontrôles du runner et les trois jobs de [CI générale 46304087757](https://github.com/VictorGTheCoder/GML-Swiss-Voting/actions/runs/46304087757) ont réussi.

| Objet | Mots (regex du programme) | Pages conservées |
|---|---:|---:|
| 365.00 | 190 | 1 |
| 366.00 | 153 | 1 |
| 367.00 | 182 | 1 |
| 368.00 | 1212 | 6 |
| 369.00 | 116 | 1 |
| 370.00 | 349 | 2 |
| 371.00 | 1266 | 6 |
| 372.00 | 641 | 3 |
| Total | 4109 | 21 |

Les deux pages de clôture ont été exclues avec les empreintes prévues ; les textes restants présentent des imperfections de reconnaissance (p.ex. numéros d'articles) et conservent des signatures et notes sur certaines pages normatives. Les en-têtes correspondent aux actes attendus. Il ne s'agit pas encore d'une validation exhaustive de la portée juridique, de la qualité de transcription ou des conditions de redistribution. Les PDF eux-mêmes ne figurent pas dans l'artefact, leurs hashes sont ceux du runner. Pas d'admission automatique, ni de réextraction de ces huit textes. La couverture V10.8 admise n'est pas modifiée.

### Carte des sources / backlog actualisé
| Source | Couverture, coût, décision |
|---|---|
| Swissvotes / AFS | 8 textes allemands candidats sur 3 dates de train, 4 109 mots, 21 pages. Artefact haché et vérifié, expirant le 27.02.2027 selon API. Aucun scan redistribué. Vérifier portée/qualité et conditions d'usage avant admission, conserver manifeste et accès reproductible. |
| Extension documentaire | Le [roster d'acquisition restant](V30.5f-readback-results.json) fixe les 81 autres objets : 74 train sur 29 dates, 7 validation sur 5 dates. Privilégier couverture de dates indépendantes, inclure les 7 lacunes de développement sans sélection par erreur, vérifier les identifiants fractionnaires au lieu de les arrondir. Collecte bornée par lots et conservation de candidats textuels pour éviter de nouveaux téléchargements. |
| V30.2 / 3a | Suspendues sans nouvelle preuve. |
| V2 prospectif | Aucun accès cible ni modification de capture ; références et poids encore manquants ; disponibilité définitive non vérifiée. |

Prochaine priorité : élargissement effectif de la collecte au roster restant, puis admission et ablation à couverture constante préspécifiée, plutôt qu'un nouvel audit des huit mêmes PDF. Aucun nouveau fit, score, admission ou promotion. Meilleur exploratoire V24.1 6,950427808889042 pp, replay V29.6 6,950427808889041, comparateurs inchangés. Aucun résultat 2023+, test final ou fusion.

## V30.5g — Extension effective des références d'archives (29.11.2026)

Head de #96 vérifié à 0a5abf16bce50dc6824fc69ea5c263331bac856d avant écriture ; #95 et #94 toujours ouverts. Les trois jobs de la CI 46309527382 sont réussis. Les workflows V30.5d/e du même head sont terminés ; aucun rerun des huit PDF du pilote.

Sur les 14 nouvelles demandes historiques ciblées dans le roster V30.5f, 7 PDF d'actes originaux ont été ouverts et leurs première page et notice AFS finale inspectées visuellement : 360, 364, 373, 382, 389, 393, 399. Jointure exacte aux lacunes du train, 6 nouvelles dates, 71 pages légales (dont 49 pour 364), publications antérieures au vote, références AFS uniques. Les sept autres URL étaient inaccessibles au lecteur web (absence de document non démontrée) ; voir [manifeste](V30.5g-expansion-candidates.json). Trois liens d'actes modernes de validation ont également répondu (5970, 6280, 6530), sans nouvelle admission ni réaudit approfondi de Fedlex. Aucun résultat électoral lu.

| Source | Couverture / coût / redondance | Décision |
|---|---|---|
| Swissvotes / AFS | 8 textes pilotes vérifiés + 7 nouvelles références sur 6 dates distinctes, dont 71 pages à acquérir ; potentiel 173/240 train si tous les 15 textes sont admis (72,1 %), contre 158/240 existants. | Candidats uniquement, textes binaires non encore acquis pour les sept nouveaux. Réutiliser l'extracteur existant, conserver les échecs de pagination/densité en quarantaine, aucune exception automatique. Vérifier portée, droits, qualité et redondance avant ablation. |
| Autres lacunes | 67 train hors des 7 nouvelles références et 7 validation ; 7 URL inaccessibles au lecteur web parmi les demandes ci-dessus. | Priorité à d'autres dates et à l'acquisition par runner des URL manquantes, sans boucles de requêtes identiques ; validation moderne : confronter aux références V30.4 avant nouveau téléchargement. |
| V30.2 / 3a | Aucun élément nouveau | Suspendues. |
| V2 | Aucun accès à une cible réservée ; capture non modifiée. | Références et poids historiques encore manquants ; disponibilité définitive non vérifiée. |

[Programme](../../../experiments/municipal_v30/acquire_legal_expansion_v305g.py) : acquisition bornée des sept nouveaux PDF via les mêmes restrictions de redirection ; contrôle du roster, date de publication dans la notice, nombre de pages et référence AFS ; empreintes PDF et textuelles, export candidat uniquement, y compris signalement des pages insuffisantes. Aucun texte de notice exporté au corpus. Résultat du workflow one-shot à vérifier sur artefact, pas de score ni admission. Prochaine priorité : lire le résultat réel et élargir par date les références, puis admission et ablation appariée à couverture égale. Meilleur score exploratoire inchangé 6,950427808889042 pp ; replay 6,950427808889041. Aucun fit, test final, accès 2023+, promotion ou fusion.


## V30.5h — Sept textes supplémentaires relus, six numéros de page corroborés (30.11.2026)

Head initial c99eb4e47c261abdfc77b8acc98cbedc8717df13, PR #96 ouverte et draft, #95 et #94 ouvertes. [Run V30.5g 46315590953](https://github.com/VictorGTheCoder/GML-Swiss-Voting/actions/runs/46315590953) terminé, [artefact 15331722870](https://github.com/VictorGTheCoder/GML-Swiss-Voting/actions/runs/46315590953/artifacts/15331722870) téléchargé et SHA256 recalculé conforme à l'API. Les trois jobs de [CI 46315590895](https://github.com/VictorGTheCoder/GML-Swiss-Voting/actions/runs/46315590895) ont réussi; les deux anciens workflows ont ignoré les acquisitions grâce à leurs gates. Sept contrôles de readback réels réussis (ZIP, corpus, unicité, hashes individuels, compte de mots et somme des pages, cohérence des métadonnées et chronologie, jointure exacte au roster V30.5f). [Résultats et empreintes](V30.5h-readback-results.json).

**7/7 textes candidats récupérés, 12 890 mots, 71 pages, 5/7 contrôles mécaniques complets.** Les sept appartiennent exclusivement au train initial. Les six échecs de pagination sont expliqués par inspection visuelle du rendu actuel: [364.00](https://swissvotes.ch/vote/364.00/abstimmungstext-de.pdf), pages physiques 9, 15, 17, 18, 44 (numéros imprimés 880, 886, 888, 889, 915), contiennent bien les numéros attendus et du contenu normatif; quatre numéros manquent dans le texte incorporé et 915 y est lu 315. [399.00 p. 5](https://swissvotes.ch/vote/399.00/abstimmungstext-de.pdf#page=5), imprimée 881, contient la clause de soumission au vote populaire et cantonal, puis les signatures; numéro omis par OCR. Conserver cette page et les cinq autres, ne pas appliquer l'exception V30.5e de clôture. Les rendus actuels ne prouvent pas l'identité binaire avec le runner. Les chiffres mécaniques d'origine restent 5/7, les deux actes restent en quarantaine et les cinq autres en statut candidat. La lecture des débuts et fins confirme les thèmes attendus, sans constituer une validation exhaustive des transcriptions.

| Source / chantier | Couverture et coût | Décision |
|---|---|---|
| Actes Swissvotes / AFS | 15 textes candidats récupérés sur 9 dates distinctes du train, 16 999 mots et 92 pages conservées (dont 71 nouvelles). Couverture potentielle 173/240, effective inchangée 158/240. Aucun gain mesuré. | Ne pas retélécharger ces 15 actes. Conserver hashes et artefacts. Vérifier portée, transcription et droits avant admission. Les 5 pages normatives de 364.00 doivent rester dans le corpus. |
| Extension documentaire | 67 objets train non acquis sur 28 dates, 7 objets validation sur 5 dates, soit 74 non acquis. | Prochaine priorité: acquisition bornée multi-dates via runner, avec notices AFS et provenance indépendantes, plutôt que répétition manuelle des sept contrôles résolus. Préparer la règle d'admission et l'ablation appariée TF-IDF16/titre à couverture identique avant tout score. |
| V30.2 / V30.3a | Pas de nouvelle preuve | Suspendues. |
| V2 prospectif | Pas de nouvelle vérification de publication définitive; références et poids historiques toujours manquants | Capture non touchée, aucune cible ouverte; autorisation distincte indispensable. |

Meilleur comparable V24.1 6,950427808889042 pp; replay V29.6 6,950427808889041. Aucun fit, score, admission, promotion, fusion, modification du test final ni accès aux cibles réservées.


## V30.5i — Acquisition systématique des lacunes du train (30.11.2026)

Head #96 a269fc7c8e22ae9af9c41fc29d38d50f7e46bcc2 vérifié, draft ouverte; #95/#94 ouvertes. Les quatre workflows du head (46326814099, 46326814089, 46326814171, 46326814177) sont terminés avec succès; cela ne signifie pas que de nouveaux textes ont été produits. Aucun rerun demandé. Le plan exhaustif [V30.5i](V30.5i-batch-plan.json) couvre 67 objets du train initial sur 28 dates, en quatre lots de 16–17, sans accès aux scores, excluant les 15 candidats déjà acquis. Les 7 lacunes de validation restent hors de ce lot. L'acquisition bornée réutilise l'extracteur, vérifie notice AFS, chronologie et pagination, conserve échecs et hashes, sans admission automatique. Les documents sans notice AFS ne sont pas exportés dans le corpus et restent en quarantaine pour preuve de publication indépendante. Les dates d'acte ne remplacent pas les dates de publication.

Deux nouvelles notices AFS inspectées visuellement et épinglées indépendamment : [405.00](https://swissvotes.ch/vote/405.00/abstimmungstext-de.pdf#page=3), AFS 10052666, publié 06.07.1993, p. 892–893; [427.00](https://swissvotes.ch/vote/427.00/abstimmungstext-de.pdf#page=2), AFS 10053390, publié 04.04.1995, p. 369. Deux dates supplémentaires du roster. [489.10](https://swissvotes.ch/vote/489.10/abstimmungstext-de.pdf#page=1) contient à la fois initiative et contre-projet, sans notice AFS; interdit d'affecter le texte complet à chaque objet comme s'il décrivait uniquement son oui. Vérifier publication et segments Art. 1/2 séparément, et dédupliquer les PDF par hash entre lots avant admission. 416.00/459.00 inaccessibles au lecteur web, pas preuve d'absence. Les preuves visuelles ne certifient pas l'identité des octets runner.

| Source / priorité | Couverture, coût, redondance | Décision |
|---|---|---|
| AFS / Swissvotes V30.5i | 67 objets / 28 dates du train à demander une fois, quatre shards bornés; deux notices supplémentaires confirmées, 3 pages. | Aucun résultat binaire encore mesuré à la rédaction. Readback par shard, déduplication inter-lots (hash PDF/AFS), contrôle identité et droits, puis admission. Les 15 textes précédents non retéléchargés. |
| Fedlex / actes sans notice AFS | Un exemple multi-objet confirmé; 7 lacunes validation non demandées | Séparer les articles par objet et corroborer publication avant usage. Pas de score. |
| V30.2/3a | Pas de nouvelle preuve | Suspendues. |
| V2 prospectif | Pas de nouvelle preuve disponibilité définitive; références historiques/poids manquants | Aucun accès réservé ni modification. |

Préspécification de l'ablation (avant tout score) : figer le manifeste des seuls textes admis, conserver les 66 objets/23 dates et les trois fenêtres V29.6; même vocabulaire ajusté sur le train strictement passé, budget TF-IDF16, mêmes hyperparamètres, mêmes lignes et fallback titre sur les objets non couverts; comparer titre allemand à texte légal allemand sur support identique, puis ajout au corpus historique gelé contre fallback à population complète. Rapport MAE macro, centrée, cantonale, nationale et delta apparié par date; pas de sélection des objets d'après erreurs. Aucun fit avant admission et contrôle d'identité. Meilleur comparable V24.1 6,950427808889042 pp inchangé. Aucun score, cible réservée, test final, promotion ni fusion.


## V30.5j — Readback complet des quatre lots (30.11.2026)

Head initial c3805a26baa1f718c403cdbc6aa07ba1964e80a9, #96/#95/#94 ouvertes et draft. [Run 46332394050](https://github.com/VictorGTheCoder/GML-Swiss-Voting/actions/runs/46332394050) : quatre jobs terminés avec succès. Les trois jobs de CI générale 46332394001 sont également réussis. Les quatre ZIP ont été réellement téléchargés et leurs SHA256 recalculés conformes à l'API. Les corpus et manifestes ont été relus, les hashes textuels recalculés, les 67 identités/dates/shards rapprochés exactement du plan, sans doublon ni objet postérieur à 2015. La cohérence des métadonnées, pages et flags mécaniques a été contrôlée. Le décompte de mots par page reste celui du runner, pas une retokenisation indépendante. Les PDF eux-mêmes ne sont pas dans les ZIP ; leurs empreintes ne sont donc pas recalculées ici.

| Lot | Objets demandés | Textes candidats | Mécanique complète | Mots (runner) | Pages |
|---|---:|---:|---:|---:|---:|
| 0 | 17 | 11 | 9 | 3123 | 20 |
| 1 | 17 | 11 | 8 | 13022 | 57 |
| 2 | 17 | 8 | 8 | 10849 | 46 |
| 3 | 16 | 10 | 8 | 23724 | 105 |
| Total | 67 | 40 | 33 | 50718 | 228 |

Les 67 requêtes ont produit une empreinte PDF, soit 65 empreintes distinctes. Les 27 sans notice AFS n'ont pas été exportés comme texte ; ce n'est pas un échec de téléchargement. Deux paires partagent exactement le même PDF (4651/4652, 4891/4892), toutes en quarantaine. Aucune fusion de texte multi-objet ni assimilation de date d'acte à publication. Sept candidats présentent huit pages avec anomalie de densité/pagination ; ne pas abaisser les seuils automatiquement. [Résultats et identités](V30.5j-readback-results.json), [vérificateur hors ligne](../../../experiments/municipal_v30/verify_v305j.py) (équivalent exécuté localement sur les quatre ZIP, version publiée à rejouer séparément).

| Source / priorité | Couverture, coût et redondance | Décision |
|---|---|---|
| Actes Swissvotes / AFS | 40 nouveaux textes sur 15 dates, 33 mécaniquement conformes ; cumul 55 textes candidats, 67 717 mots et 320 pages. Couverture potentielle du train 213/240 (88,75 %), réelle 158/240. | P1 immédiate : validation de portée, transcription, provenance et droits sur textes déjà récupérés, admission explicite des seuls cas démontrés. Pas de re-téléchargement global. |
| Actes sans notice AFS | 27 objets / 16 dates, 25 PDF distincts ; deux paires multi-objets. | Suspendre la même voie d'extraction. Rechercher une preuve Fedlex/Feuille fédérale contemporaine et des segments normatifs spécifiques uniquement sur source nouvelle. |
| Validation documentaire | 7 lacunes sur 5 dates non demandées ; 59/66 couverts historiquement. | Récupération ciblée avec preuves antérieures au vote et identité, sans consulter les erreurs. Puis ablation TF-IDF16 préspécifiée à couverture constante ; ne pas confondre enrichissement du train avec disponibilité en validation. |
| V30.2/3a | Pas de nouvelle preuve | Suspendues. |
| V2 prospectif | Pas d'ouverture des cibles, pas de vérification nouvelle de publication définitive | Références et poids ex ante restent à compléter ; autorisation distincte avant ouverture. |

Aucun nouveau document admis, fit, score, promotion ou fusion. V24.1 inchangée 6,950427808889042 pp (replay V29.6 6,950427808889041), résultat exploratoire et non prospectif. Prochaine priorité : convertir le volume candidat existant en corpus réellement admissible, avec règle de contrôle préalable et traitement explicite des sept lacunes de validation, plutôt que poursuivre des collectes indéfinies. Aucun accès aux cibles réservées, aucun test final.


## V30.5k — Couverture des sept lacunes de validation, voie BBl (30.11.2026)

Head initial 57e759922639c9b1265ffed7c58168c965bad8ee, #96 draft ouverte, #95/#94 ouvertes. Les cinq workflows du head (46338989030, 46338988933, 46338989442, 46338988937, 46338989007) terminés avec succès. Les anciens runs d'acquisition n'ont pas été relancés. Le roster V30.5f et la table Fedlex V18.2b-r1 ont été relus sur blobs épinglés et comparés au nouveau manifeste. Les 7/7 PDF allemands des lacunes de validation sur 5 dates ont répondu au lecteur web ; première page inspectée visuellement pour chacun. Quatre dates de publication rapprochées du manifeste français existant, dont celle de 6150 également imprimée dans le PDF ; deux autres dates imprimées vérifiées (6280 et 6530). 6170 : date précise non établie, en quarantaine. Ces rapprochements ne prouvent pas encore l'identité binaire ou la conformité intégrale des transcriptions.

| Objet | BBl | Acte | Publication candidate | Pages |
|---|---|---|---|---:|
| 5970 | 2015 2701 | 20.03.2015 | 31.03.2015 (Fedlex 2015/542, FF 2487) | 6 |
| 6130 | 2017 2383 | 14.03.2017 | 28.03.2017 (2017/464, FF 2207) | 2 |
| 6140 | 2017 2381 | 17.03.2017 | 28.03.2017 (2017/463, FF 2205) | 2 |
| 6150 | 2017 2393 | 17.03.2017 | 28.03.2017 (2017/469, FF 2217 et p. physique 35) | 36 |
| 6170 | 2017 6237 | 29.09.2017 | inconnue | 2 |
| 6280 | 2018 6085 | 28.09.2018 | 09.10.2018 (p. physique 2) | 10 |
| 6530 | 2021 1494 | 18.06.2021 | 29.06.2021 (p. physique 3) | 4 |

Trois pages finales sans dispositions (5970 p. 6, 6280 p. 10, 6530 p. 4) inspectées visuellement : simples en-têtes/pagination. En revanche, 6150 p. 36 contient un appendice normatif ; le conserver. Les deux objets AVS 6140/6150 sont distincts et juridiquement liés : ne pas les fusionner. Les 62 pages restent intégralement conservées dans la sortie candidate (y compris pages blanches, signalées uniquement). La preuve de publication de trois actes repose sur un rapprochement interlangue, pas sur une signature certifiée. Les résultats historiques apparus fortuitement dans les snippets de recherche ne sont pas utilisés, ni enregistrés comme variables. Aucun résultat 2023+ consulté. DNS local de nouveau bloqué (curl 6), donc acquisition réseau bornée via runner, sans nouveau téléchargement des 55 textes de train.

[Manifeste](V30.5k-validation-candidates.json) avec URL et routes observées, chronologie, provenance et preuves ; [extracteur](../../../experiments/municipal_v30/acquire_validation_v305k.py) limité au roster 2016–22, vérifie identité, pagination, dates et SHA256, conserve tous les textes candidats et les échecs. Les routes d'attachement ne sont pas supposées être le SHA256 des octets. Résultat d'exécution et tests à vérifier sur artefact ; aucun texte nouveau admis ou score à la rédaction.

| Source / priorité | Couverture, coût, décision |
|---|---|
| Validation documentaire | 7/7 références légales visuellement confirmées, 5 dates, 62 pages, 6 dates de publication candidates, 3 pages terminales sans dispositions. Potentiel 66/66, couverture existante 59/66. Acquisition unique puis readback/admission, 6170 en quarantaine jusqu'à preuve. |
| Train Swissvotes / AFS | 55 textes candidats préservés (213/240 potentiel, 158/240 existants). Priorité suivante : admission effective sur artefacts existants, revue portée/qualité et droit, pas de collecte supplémentaire avant ablation. |
| Actes sans notice / V30.2 / V30.3a | Suspendus sans preuve nouvelle. |
| V2 prospectif | Aucune cible réservée ouverte, capture non modifiée ; disponibilité définitive non vérifiée et poids/références encore manquants. |

Aucun fit, score, admission, fusion ou promotion. Meilleur comparable V24.1 6,950427808889042 pp. Prochaine priorité : readback de ce lot, admission du corpus candidat, puis ablation appariée figée V30.5i.


## V30.5l — Readback et première admission explicite de validation (30.11.2026)

Head initial e7865142402f245478dffff00a062ac24a68dc09, #96 draft ouverte, #95/#94 ouvertes. [Run 46344308457](https://github.com/VictorGTheCoder/GML-Swiss-Voting/actions/runs/46344308457) terminé; [ZIP 15343263047](https://github.com/VictorGTheCoder/GML-Swiss-Voting/actions/runs/46344308457/artifacts/15343263047) téléchargé et SHA256 recalculé, concordant avec API. Les sept textes sont présents, 12 864 mots (compte runner), 62 pages, sept empreintes textuelles recalculées, sept PDF distincts d'après les empreintes du runner, jointure exacte avec le roster V30.5f (sept lacunes, cinq dates), cohérence des métadonnées entre corpus et manifeste. 7/7 contrôles mécaniques, 8 autocontrôles runner, trois jobs CI 46344308451 réussis. Pas de scans dans le ZIP; empreintes PDF non recalculées. Le corpus candidat est inchangé.

**Admission documentaire limitée à l'ablation exploratoire historique : 6130, 6140, 6530 (trois objets, deux dates, 750 mots).** Les huit pages de ces trois actes ont été comparées visuellement à la transcription récupérée. Pas de page normative manquante détectée; pour 6140 la coupure de mot entre pages et les notes sont conservées; pour 6530 la page 4 contient uniquement l'en-tête et la pagination, la publication est imprimée p. 3. Pour 6130 et 6140, date de publication corroborée par la version française déjà rapprochée dans V18.2b-r1. Le contenu est un acte publié et non une loi consolidée; les limites lexicales des renvois juridiques subsistent. La [règle d'admission et les empreintes autorisées](V30.5l-validation-admission.json) fixent un overlay séparé : ne charger que les trois clés et empreintes exactes après vérification du ZIP et du corpus. Aucun remplacement de la table historique gelée. Ne pas traiter les sept candidats comme tous admis.

Droits : [conditions Swissvotes](https://swissvotes.ch/page/disclaimer) permettent la réutilisation avec attribution; art. 5 LDA (RS 231.1) exclut les actes officiels de la protection. Attribution Swissvotes (2026), Année Politique Suisse, Université de Berne, consulté le 30.11.2026. Les extraits de Feuille fédérale sur Swissvotes ne sont pas des publications authentiques au sens de l'art. 49 OPubl. Ne pas redistribuer scans, logos, notices ou résumés tiers. Cette revue de contenu sur la route d'attachement observée ne certifie ni la signature électronique ni l'identité binaire entre le rendu web et les octets runner, ni une disponibilité indépendante de chaque version numérisée à la date historique.

6170 : nouvelle preuve indépendante [communiqué du Conseil fédéral du 18.10.2017](https://www.admin.ch/fr/nsb?id=68443) citant FF 2017 5883, rapproché de [BBl 2017 6237 au Parlement](https://www.parlament.ch/de/services/volksabstimmungen/fruehere-volksabstimmungen/volksabstimmungen-2018/volksabstimmung-2018-03-04). Date exacte de publication de l'acte non retrouvée; conserver en quarantaine, ne pas remplacer par la date du communiqué. Les recherches historiques ont pu afficher des snippets d'anciens résultats, non enregistrés ni utilisés. 5970 comporte une disposition citée mais invalidée : définir la portée avant admission; 6150 et 6280 nécessitent encore revue complète/portée. Ne pas refaire les téléchargements.

| Source / priorité | Couverture et décision |
|---|---|
| Validation juridique | 7/7 candidats acquis sur 5 dates; 3 admis sur 2 dates pour overlay exploratoire, potentiel admissible à ce stade 62/66 contre 59/66 gelés, 4 restent en quarantaine/revue. Aucun score. |
| Train juridique | 55 candidats sur artefacts existants; 158/240 gelés, 213/240 potentiel. Priorité immédiate à la revue et à l'allowlist du train, par dates, en séparant les actes multi-objets et anomalies. |
| V30.2/3a et actes sans notice | Suspendus sans preuve nouvelle; pas de rerun de collecte. |
| V2 prospectif | Capture non modifiée, aucune cible réservée ouverte, statut de publication définitive non vérifié. |

Prochaine priorité : matérialiser l'overlay des textes admis sans re-téléchargement de PDF (artefacts épinglés), terminer la revue des candidats du train, puis exécuter l'ablation appariée déjà préspécifiée V30.5i. Le taux 62/66 décrit une admission documentaire, pas une couverture déjà mesurée dans le pipeline. Aucun fit, score, test final, promotion ou fusion. Meilleur score comparable V24.1 inchangé 6,950427808889042 pp, replay V29.6 6,950427808889041.


## V30.5m — Premier overlay historique matérialisé (30.11.2026)

Head initial 8d98173d4d81789b6f5b7cfd0d9aa03ff20e745f, #96 ouverte draft, #95/#94 ouvertes. Six workflows du head (46350653983, 46350653977, 46350653988, 46350653975, 46350653990, 46350653992) terminés avec succès ; aucun nouveau rerun demandé. Deux ZIP existants téléchargés sans nouvelle acquisition de PDF : [train shard 0](https://github.com/VictorGTheCoder/GML-Swiss-Voting/actions/runs/46332394050/artifacts/15338522806) et [validation](https://github.com/VictorGTheCoder/GML-Swiss-Voting/actions/runs/46344308457/artifacts/15343263047). SHA256 des deux ZIP, manifestes, corpus et cinq textes vérifiés localement.

**Deux admissions nouvelles du train initial, sur deux dates :**
- 4050 (1994-02-20), [acte et notice AFS](https://swissvotes.ch/vote/405.00/abstimmungstext-de.pdf), publié le 06.07.1993, AFS 10052666, BBl II 892–893. Les deux pages légales et notice comparées visuellement aux métadonnées et à la transcription acquise ; maintien de la vignette à 40 CHF et disposition transitoire présents. Bruit OCR dans numéro d'article et en-tête ; aucune disposition manquante détectée.
- 4270 (1996-03-10), [acte et notice AFS](https://swissvotes.ch/vote/427.00/abstimmungstext-de.pdf), publié le 04.04.1995, AFS 10053390, BBl II 369. Page légale et notice comparées visuellement ; abrogation de la compétence cantonale et date d'effet présentes. Bruit mineur en marge/notes ; aucune disposition manquante détectée.
- 4010 et 4690 : lecteur web inaccessible, aucune admission ni nouvel essai identique. Les deux admissions correspondent exactement aux clés/date du roster V30.5f, non choisi d'après scores. Attribution et restrictions V30.5l inchangées. Identité des routes d'attachement avec les routes enregistrées du runner, pas de certification binaire des rendus ni de signature électronique. Admission uniquement pour ablation lexicale exploratoire historique.

[Matérialiseur hors ligne](../../../experiments/municipal_v30/materialize_v305m.py) : allowlist de cinq clés et empreintes (deux nouvelles + trois admissions V30.5l), validation stricte de dates, langue, doublons, hashes ZIP/membres/texte, statut mécanique et correspondance manifeste/corpus. N'exporte que les textes autorisés, sans notice ni résultats. Exécution réelle locale sur les deux ZIP : cinq lignes, SHA256 de l'overlay JSONL **9ff579f157bc6b30074d0d5b6ee7a0607f3634b6713ba35cf401b32a0e914348** ; quatre contrôles supplémentaires réussis (déterminisme/readback, partition 2+3, altération de chacun des deux ZIP rejetée). Aucun remplacement du corpus gelé, aucun accès à un fichier cible. Code versionné 9c758e68d0cde81d4578b0165622781ce5be972b et readback distant identique au contenu envoyé. Le JSONL n'est pas encore versionné, dépendance aux artefacts GitHub à traiter avant expiration. Reproduction : python experiments/municipal_v30/materialize_v305m.py --train-zip github-actions-artifact-15338522806.zip --validation-zip github-actions-artifact-15343263047.zip --output overlay.jsonl.

| Source / priorité | Couverture, coût, décision |
|---|---|
| Train juridique | 2/55 candidats admis (2 dates), 160/240 avec overlay contre 158/240 gelés ; 53 candidats restants en revue/quarantaine. Pas de nouveau téléchargement. |
| Validation juridique | 3/7 admis et désormais matérialisés, 62/66 avec overlay contre 59/66 gelés. 4 non admis. |
| V30.2/3a et actes sans notice | Suspendus en absence de preuve nouvelle. |
| V2 | Capture intacte, aucune cible réservée consultée, disponibilité définitive non vérifiée. |

Prochaine priorité : raccorder l'overlay à une copie isolée du corpus V29.6 en contrôlant les clés et les collisions, préserver le JSONL admis durablement, puis exécuter l'ablation préspécifiée V30.5i avec couverture explicitement limitée ; poursuivre la revue par lots seulement sur nouvelles preuves, sans attendre une couverture parfaite. Aucun fit ni score, aucune promotion, fusion ou test final. V24.1 meilleur comparable exploratoire inchangé 6,950427808889042 pp (replay 6,950427808889041).


## V30.5n — Ablation documentaire appariée effectivement exécutée (30.11.2026)

Head initial fcfc28f320ed00999c44fb0cb7d84b91c5526f44, #96 draft ouverte. Les six workflows précédents terminés avec succès. [Run 46363788794](https://github.com/VictorGTheCoder/GML-Swiss-Voting/actions/runs/46363788794), [artefact 15350699922](https://github.com/VictorGTheCoder/GML-Swiss-Voting/actions/runs/46363788794/artifacts/15350699922), [résultats vérifiés](V30.5n-results.json). Code séparé de V29.6, quatre bras fixes et référence gelée : replay, matched_title (titre gelé pour les cinq nouvelles clés, même indicateur de disponibilité que enriched), enriched (actes allemands), title_only (titres gelés pour tout le corpus avec indicateur de disponibilité identique à enriched). Aucun changement d'hyperparamètre, dimension TF-IDF16, fit sur passé uniquement, même ancrage. La langue de chaque titre gelé n'a pas été recertifiée dans ce passage.

Readback local : quatre ZIP d'entrée et ZIP résultat vérifiés, corpus gelé et page_matches hachés, correspondance exacte des cinq nouvelles clés au roster non couvert et dates, overlay SHA256 inchangé. Runner : 16 fichiers auxiliaires vérifiés, dataset binaire identique V29.2, 138868 lignes/66 objets/23 dates, 3 fenêtres 240/30, 270/12, 282/24. Gate de prédictions gelées passé. 330 lignes de métriques uniques relues localement, moyennes et bootstrap apparié par date recalculés, empreinte du parquet des prédictions concordante (pas de lecture des lignes parquet locale faute de moteur). Couverture documentaire du train initial 158→160/240, validation 59→62/66, par pli 25→27/30, 11→11/12, 23→24/24. L'indicateur de couverture de ce rapport est documentaire, pas la couverture sondages V29.6.

| Bras | MAE macro | Centrée | Cantonale | Nationale |
|---|---:|---:|---:|---:|
| V8.1 référence | 7,2295 | 5,3701 | 5,7037 | 3,7757 |
| V24.1 replay | 6,9504 | 5,2893 | 5,4938 | 3,7724 |
| matched_title | 6,9311 | 5,2859 | 5,4754 | 3,7470 |
| enriched | 6,9833 | 5,4009 | 5,5245 | 3,7264 |
| title_only | 7,3929 | 5,3743 | 5,8927 | 4,0445 |

Gain positif replay moins enriched : -0,0328 pp, intervalle bootstrap descriptif 95 % [-0,1147 ; +0,0506]. Enriched moins performant que matched_title à support égal : gain -0,0521 [-0,1339 ; +0,0213]. Sur les trois nouvelles clés validation (deux dates), MAE replay 6,8751, matched_title 6,8572, enriched 7,0228. Le petit avantage national d'enriched ne compense pas l'erreur locale. matched_title obtient le minimum numérique 6,9311, soit +0,0193 pp de gain vs replay, intervalle [-0,0022 ; +0,0445] ; pas de promotion ni de nouvelle référence, ni d'optimisation de cet indicateur. Le test est exploratoire sur dates réutilisées, non prospectif. Le titre seul global dégrade le score ; ne pas conclure que les documents historiques existants sont inutiles.

CI générale initiale : lint F841 (variable de l'ancienne ablation inutilisée) sur Linux/Windows, job municipal réussi ; correction exclusivement lint 454cddb99b9ee285a330858910ee8ce8a00bc24e. Gate one-shot ajouté pour éviter de recalculer sur les commits de registre. L'exécution scientifique initiale a réussi indépendamment du lint.

| Source / priorité | Couverture et décision |
|---|---|
| Overlay juridique V30.5m | 5 textes/4 dates, 2 train et 3 validation; évalué, pas de gain pertinent. Suspendre répétition de cette configuration sans enrichissement substantiel, pas de sélection d'après les erreurs. Les 53 candidats train et 4 validation non admis restent candidats. |
| Corpus gelé | Replay exact; titre seul global plus faible, conserver le corpus et les comparateurs. |
| V30.2/3a et autres actes | Quarantaine inchangée; reprendre sur preuve nouvelle ou gain de couverture réellement distinct. |
| V2 prospectif | Priorité P0 : retrouver référence et poids historiques vérifiables, vérifier uniquement statut de publication sans ouvrir les cibles; autorisation distincte obligatoire. |

Prochaine priorité : revenir à P0 (référence et poids V2, protocole reproductible) et à des sources agrégées nouvelles ou admissions historiques substantielles avec hypothèse distincte, plutôt que micro-gains TF-IDF. L'overlay est conservé dans l'artefact de 90 jours et reproductible par les ZIP épinglés; pérennisation indépendante des artefacts à compléter. Meilleur comparateur conservé V24.1 6,950427808889042 pp ; minimum exploratoire numérique 6,931133515773178 non promu. Aucune cible réservée, aucun test final, fusion ni promotion.


## V30.6a — Préflight prospectif : incompatibilité d'identifiants levée (30.11.2026)

Head initial cef75008f98971399c2890aca35a54f53d9ebb24 ; #96 draft ouverte, #95/#94 ouvertes. [CI générale 46364321272](https://github.com/VictorGTheCoder/GML-Swiss-Voting/actions/runs/46364321272) : 3/3 jobs réussis, correction lint V30.5n vérifiée ; l'ablation précédente n'a pas été relancée.

Retour à P0 : sur le vrai blob de capture V2, **1956 lignes sur 8420 utilisent des codes OFS à zéro initial (489 communes)**, incompatibles tels quels avec le noyau de scoring strict §6. Un [adaptateur de capture seul](../../../experiments/prospective/preflight_v2_capture.mjs) a été implémenté et exécuté sur les deux blobs épinglés (prévisions et résumé pré-scrutin). 8420 clés canoniques distinctes, quatre objets et 2105 communes, aucune collision ni différence de canton/panel. Les quatre moyennes non pondérées du résumé ont été recalculées (écart max 6,661338147750939e-16 en proportion), 14 tests synthétiques réussis dans l'environnement JS, readback du code distant identique. Le wrapper Node vérifie les deux SHA256 historiques avant lecture logique, non exécuté avec I/O durant ce passage. Les trois blobs de prévision/résumé/manifeste sont identiques à ceux épinglés au parent. [Protocole actualisé §7](../prospective/V2-20261129-protocol.md).

| Source / priorité | Couverture, coût, décision |
|---|---|
| Capture V2 | 8420/8420 clés normalisées injectivement en mémoire, 4 objets ; capture intacte. Côté résultats et géographie officielle non vérifiés, aucune cible ouverte. |
| Résumé V2 / poids | 4/4 moyennes non pondérées concordantes, 8420 poids déclarés mais 0 vérifiés individuellement ; pas de recalcul pondéré ni d'inférence de poids. |
| Archive binaire V2 | Manifeste #74 identifie GML_municipal_v2_20261123.zip, 25 016 574 octets, SHA256 072f4bdea6fbab398fa9b4f17fd25ca051d0d02720fde5ca849cefacc96bc37e ; deux membres attendus hachés dans le protocole. Pas de résultat de recherche bibliothèque, accès serveur suspendu par quota ; deux runs déjà vérifiés sans artefact. Référence historique du train non reconstruite. |
| V30.5n | Ablation juridique terminée, faible overlay négatif, pas de nouveau réglage. CI correction confirmée. |
| V30.2/3a | Quarantaine inchangée, aucune preuve nouvelle ; pas de répétition. |

Priorité P0 : récupérer l'archive exacte par un autre emplacement vérifiable ou après rétablissement de l'accès distant ; ne pas régénérer les prévisions ni assimiler l'historique cumulatif au train V2. Préparer le côté résultats uniquement après autorisation distincte, source officielle définitive et correspondance géographique. Disponibilité définitive non vérifiée par canal statut seul. En parallèle, privilégier une source indépendante historique ou une admission substantielle de couverture sur plusieurs dates, pas de micro-réglage. V24.1 conservée 6,950427808889042 pp, minimum numérique V30.5n 6,931133515773178 non promu. Aucun nouveau fit, score, test final, fusion ou promotion.


## V30.6b — Extension nationale J−11 sur trois dates anciennes (30.11.2026)

Head initial a7f903486039d1f80f36f341b40b7a58133086d6, #96 ouverte draft, #95/#94 ouvertes. Au head initial, CI générale 46371355310 et cinq workflows documentaires terminés avec succès; ablation V30.5n 46371355463 ignorée par son gate, aucun rerun demandé. V2 : archive originale toujours non récupérée, accès distant précédemment bloqué; pas de reconstruction artificielle, pas d'ouverture des cibles. V30.2/3a restent en quarantaine sans nouvelle preuve. Piste indépendante : compléter les sondages nationaux sur des dates entièrement absentes de l'archive nationale historique, à J−11 fixe.

**Résultat concret : 10 nouveaux triplets nationaux d'intentions oui/non/indécis (30 valeurs, 3 dates), dont 6 objets antérieurs à 2016 et 4 en 2016.** Les dates étaient absentes des 48 vagues / 24 objets du CSV national historique V3, blob 83508cc221bcc2f0ad8673ca7936a5e67f3f988e. Les titres, numéros et dates sont rapprochés des fiches Swissvotes et des clés du blob object_features épinglé. Ne pas assimiler ces dix objets historiques à dix nouveaux objets du benchmark. Leur appartenance exacte aux fenêtres V29.6 et l'absence de chevauchement avec toute autre source restent à contrôler avant admission; les trois dates précèdent le corpus national courant 2021–22. [Manifeste candidat et contrôles](V30.6b-national-poll-candidates.json), commit e6c55e155b408c2bbbee15e769dc6c7e575dfc7c, readback distant identique. Neuf contrôles exécutés en JS sur les deux blobs réels (empreintes Git, identité, unicité, absence de recouvrement historique, horizon, chronologie, sommes, quarantaine).

| Date du scrutin | Publication | Objets candidats | Provenance / limites |
|---|---|---:|---|
| 28.09.2014 | 17.09.2014 | 2 | Articles SRF par objet et [fiche méthode](https://www.srf.ch/news/schweiz/mwst-initiative-die-eckwerte-der-srg-umfrage), 1421 enquêtés |
| 14.06.2015 | 03.06.2015 | 4 | Articles SRF et [Watson contemporain](https://www.watson.ch/schweiz/pro-und-contra/757980392-srg-abstimmungs-umfrage-gegner-der-billag-vorlage-holen-auf-erbschaftssteuer-chancenlos), terrain 22–30 mai, 1405 enquêtés |
| 28.02.2016 | 17.02.2016 | 4 | [Rapport du producteur gfs.bern](https://www.igk-cic.ch/file/Aktuell/SRG_Trend_28%2002%202016.pdf), tableaux p.2 et p.12 contrôlés visuellement, 1411 enquêtés dont n=1167 pour le tableau national |

Deux anomalies concrètes de la presse actuelle : l'encadré méthode de l'article PID du 03.06.2015 affiche à tort un terrain de février 2016, tandis que l'article SRF Gotthard du 17.02.2016 affiche un triplet totalisant 104 %. Le manifeste n'utilise pas le premier encadré, et conserve les valeurs du rapport du producteur pour le second, sans renormalisation. Les dix triplets totalisent 100 %. Les dates d'embargo et de publication imprimées au rapport 2016, ainsi que l'autorisation d'utiliser le rapport/résultats après embargo avec attribution, sont visibles p.12. Ce n'est pas une preuve d'archivage immuable, de droits de redistribution des données dérivées pour toutes les sources, ni d'identité binaire. Les chiffres sont exclusivement des intentions de vote nationales incluant les indécis, pas des projections de résultat ou probabilités d'acceptation. Les résultats historiques affichés fortuitement sur les fiches d'identité ne sont ni transcrits ni utilisés. Aucune cible réservée consultée.

| Source / priorité | Couverture, coût et redondance | Décision |
|---|---|---|
| National J−11 V30.6b | 10 candidats/3 dates, 6 avant 2016; potentiel 58 objets nationaux contre 48 au registre V29.5a si admissibles; coût faible (11 pages web et rapport, pas de collecte massive); aucune redondance de clé avec V3 historique, redondance statistique non mesurée | P1 : confirmer roster V29.6, provenance binaire, droits et éditions, traiter discordances explicitement. Aucun usage modèle, fallback inchangé. Étendre à plusieurs dates du train initial avant ablation appariée fixe, sans sélection par erreurs. |
| V2 prospectif | Archive exacte manquante, capture intacte | P0 : autre emplacement vérifiable ou rétablissement de l'accès; autorisation distincte avant cibles, disponibilité définitive non vérifiée. |
| V30.2/3a et textes juridiques V30.5n | Pas de nouvelle preuve d'admission; ablation faible overlay déjà négative | Suspendus sans preuve nouvelle; pas de rerun. |

Aucun nouveau fit, score, document admis, promotion, fusion, test final ou modification des candidats gelés. Meilleur comparable conservé V24.1 6,950427808889042 pp, minimum numérique exploratoire non promu 6,931133515773178. Prochaine priorité : consolider une extension nationale réellement utile couvrant davantage le train pré-2016, établir la provenance et les droits, puis préspécifier une ablation source vs fallback sur population complète et support couvert, avec horizon fixe, les trois fenêtres et le magasin isolé V29.6 inchangés.


## V30.6c — Extension J−11 de quatre dates du train ancien (30.11.2026)

Head initial 4e7869bfff1299a1e92be276adb7e74cf444be10, #96 ouverte draft, #95/#94 ouvertes. Sept workflows au head initial : six réussis (CI générale 46378029930 et cinq acquisitions), ablation documentaire 46378029747 ignorée par son gate. Pas de rerun demandé.

[Manifeste candidat V30.6c](V30.6c-national-poll-candidates.json), commit cd5c83f51cdd6be7674df1507cc8252235ccb7af, readback exact. **Douze nouveaux objets sur quatre dates pré-2016, tous J−11.** Neuf contrôles sur les blobs historiques épinglés et le manifeste V30.6b : identité clé/date, absence de chevauchement, unicité, horizon, date historique, chronologie, sommes des triplets explicites, valeurs manquantes préservées, quarantaine. Pas de vérification des octets originaux des pages ni de preuve d'édition immuable. Les dates et titres ont été vérifiés par fiches Swissvotes d'identité historiques exactes.

| Date | Publication | Objets candidats | Triplets explicites | Reste arithmétique seul | Partiel/conflit |
|---|---|---:|---:|---:|---:|
| 09.02.2014 | 29.01.2014 | 3 | 2 | 1 | 0 |
| 18.05.2014 | 07.05.2014 | 4 | 2 | 1 | 1 |
| 30.11.2014 | 19.11.2014 | 3 | 2 | 0 | 1 |
| 08.03.2015 | 25.02.2015 | 2 | 1 | 1 | 0 |

Sources contemporaines : [méthode février 2014](https://www.srf.ch/news/schweiz/masseneinwanderungs-initiative-die-eckwerte-der-srg-umfrage), [méthode mai 2014](https://www.srf.ch/news/schweiz/gripen-die-eckwerte-der-srg-umfrage-1), [RSI mai](https://www.rsi.ch/info/svizzera/Ali-meno-pesanti-per-i-Gripen--804525.html), [SWI novembre](https://www.swissinfo.ch/ger/politik/ecopop-initiative-kaum-mehrheitsfaehig-aber-ja-lager-legt-zu/41124656), [RSI novembre](https://www.rsi.ch/info/svizzera/Verso-un-triplice-rifiuto--845676.html), [Le Temps février 2015](https://www.letemps.ch/suisse/forte-chute-linitiative-pdc-aider-familles). Le manifeste distingue les indécis effectivement publiés du complément arithmétique (non substitué au champ manquant). L'objet 5820 est partiel et 5870 présente deux triplets incohérents (sommes 102 et 103) : aucune renormalisation, valeurs contradictoires conservées en note uniquement. L'encadré SRF mai affiche n=1413 mais un exemple d'intervalle hérité de la première vague n=1209 ; ne pas utiliser ce dernier comme effectif. Dates de terrain et n de mars 2015 non établis. L'univers du tableau national (participants probables vs ensemble des éligibles) reste à confirmer sur les rapports producteurs, et les droits/éditions/hashes binaires ne sont pas certifiés.

**Incident de séparation :** lors d'une recherche web d'identifiants historiques, un extrait de liste Swissvotes contenant fortuitement un résultat national de la date réservée a été retourné. Aucun lien cible ouvert, aucune valeur transcrite dans le projet ou utilisée, aucun fit/calibration/score effectué. Ne pas certifier une absence totale d'exposition de l'agent. Pour la suite, proscrire les recherches de listes Swissvotes non bornées ; utiliser les blobs historiques ou des URL exactes historiques. Scoring prospectif à isoler, autorisation distincte obligatoire. La capture V2 et ses baselines n'ont pas été modifiées.

| Source / priorité | Couverture et décision |
|---|---|
| National J−11 V30.6b+c | 22 objets candidats/7 dates, dont 18 pré-2016 ; 17 triplets explicitement documentés, 3 restes arithmétiques, 2 partiels/conflits. Potentiel strict de 65 objets contre 48 au registre si les 17 triplets sont tous admissibles et distincts sur le registre complet ; exact recouvrement des autres sources et support des fenêtres à établir. Coût faible, redondance statistique non mesurée. 0 admis. |
| National J−11 — prochaine priorité | Arrêter la simple accumulation de candidats ; établir le support réel par fenêtre à partir du roster V29.6, confirmer l'univers et les droits via rapports du producteur, admettre un lot homogène et préspécifier source vs fallback à hyperparamètres fixes sur population complète et support couvert. Ne pas imputer les cas contradictoires. |
| V2 | Archive exacte toujours non récupérée ; statut de publication définitive non vérifié. Ne pas reconstruire de poids ni ouvrir les cibles sans autorisation. |
| V30.2/3a, textes juridiques | Quarantaine/suspension inchangées, aucune preuve nouvelle. |

Meilleur comparateur conservé V24.1 6,950427808889042 pp ; minimum numérique exploratoire non promu 6,931133515773178. Aucun nouvel entraînement, score, admission, promotion, fusion, test final ni modification des candidats gelés.


## V30.6d — Support national réel et redondance avec V8 (30.11.2026)

Head initial 5e3ad7443d39f4f50b999c77c95abd38906cd670 ; #96 ouverte draft, #95 et #94 ouvertes. Sept workflows du head initial : six réussis dont CI 46387743400, ablation V30.5n ignorée. Pas de rerun. [Résultats](V30.6d-national-support-results.json) : deux ZIP historiques réellement téléchargés, SHA256 concordants avec pins V29.6 et V8.1 ; roster 306 objets, 66 validation/23 dates, contrôle des clés/dates et des deux CSV nationaux avec manifeste. Les 22 candidats des deux manifestes épinglés ont été projetés sur les seuls champs utiles, transférés manuellement vers le script Python exécuté sur ces ZIP. Seuls identité, date, pli et disponibilité ont été exploités dans le CSV de métriques historiques, aucun résultat ou erreur par objet utilisé pour choisir la suite.

**Correction importante :** 48 n'est pas la taille d'un registre de train, mais la couverture nationale effective des 66 objets de validation V29.6. Les 17 triplets candidats explicites représentent 13 objets du train initial et 4 de validation (une seule date). Support candidat complet dans les trois trains cumulatifs : 13/240, 17/270, 17/282. Couverture validation conditionnelle 52/66, et non 65/66. Les quatre objets ne sont pas une information nationale oui nouvelle : l'artefact [acquisition V8](https://github.com/VictorGTheCoder/GML-Swiss-Voting/actions/runs/45292731014/artifacts/14873834489) contient déjà les mêmes quatre oui J−11, la même publication et la même source PDF, ainsi que les premières vagues, dans national_pairs.csv. L'artefact contient 66 entrées national_latest et 17 paires. Les huit valeurs non/indécis sont supplémentaires par rapport à ces tables oui-seul, mais ne constituent pas une nouvelle date de validation et n'ont pas été admises. Les rapports de fusion V8 avaient déjà testé les variantes d'extension nationale : ne pas réessayer sous un nouveau nom sans hypothèse distincte.

| Fenêtre | National gelé | Potentiel V30.6b+c |
|---|---:|---:|
| 2016–2018 | 13/30 | 17/30 |
| 2019–2020 | 11/12 | 11/12 |
| 2021–2022 | 24/24 | 24/24 |
| Total | 48/66 | 52/66 |

Le [rapport producteur](https://www.igk-cic.ch/file/Aktuell/SRG_Trend_28%2002%202016.pdf), pages imprimées 2 et 12, confirme le sous-échantillon d'intention parmi les participants certains (n=1167, enquête complète n=1411), la publication du 17.02.2016 à 17h et l'autorisation d'utiliser rapport et chiffres après embargo avec attribution. Accès web visuel seulement : récupération directe des octets échouée, édition historique immuable non prouvée, aucune admission.

**Blocage de conception résolu :** dans [V29.6](../../../scripts/modeling/isolated_replay_v296.py), les variables sondage sont explicitement exclues du fit structurel. L'ancrage national est appliqué aux seuls cas de validation sur la prévision V8 gelée ([anchor](../../../scripts/modeling/enrichment_v1089.py)). Ajouter les 13 anciens triplets au CSV ne change donc pas le fit ni cet ancrage dans le replay inchangé. Pour tester leur valeur, il faudrait une hypothèse distincte de calibration nationale sur passé strict, avec cohortes homogènes et comparaison à l'extension V8 déjà évaluée ; ne pas réintroduire une calibration redondante sans preuve de couverture. Pas de changement de modèle.

| Source / priorité | Couverture et décision |
|---|---|
| V30.6b+c national | 22/22 clés historiques, 17 explicites : 13 train initial, 4 validation redondants avec V8 oui-seul. 0 admis. Prioriser provenance du national déjà utilisé, vérifier univers, dates de terrain et droits pour train ancien, suspendre collecte répétée de oui déjà disponibles. |
| V8 national | 17 paires déjà récupérées sur validation ; quatre doublons démontrés. Les 18 objets sans ancrage V24.1 ne sont pas équivalents à 18 sondages introuvables. |
| V2 prospectif | Archive originale non récupérée précédemment ; pas de nouvelle tentative identique ni ouverture des cibles. |
| V30.2/3a, textes juridiques | Suspension inchangée. |

Prochaine priorité : provenance des ancrages nationaux existants sur plusieurs dates et recherche de preuves réellement nouvelles (notamment train pré-2016), avant toute nouvelle calibration. Les résultats d'acquisition V30.6b+c restent candidats ; pas de nouvelle ablation portant uniquement sur les quatre oui redondants. Aucun fit, score, admission, promotion, fusion ou accès aux cibles réservées. V24.1 conservée 6,950427808889042 pp ; minimum exploratoire numérique 6,931133515773178 non promu.


## V30.6e — Corroboration des sondages nationaux utilisés (30.11.2026)

Head initial 74d53daf6682b6243b125ba999d9c45ed891eb66 ; PR #96 draft, #95/#94 ouvertes. CI générale 46397331280 et cinq workflows d'acquisition réussis, ablation documentaire 46397331198 ignorée par son gate. [Manifeste de preuve et comparaisons](V30.6e-national-provenance.json), commit b1f0a04bc2372a6797c601413d6228041872a628, readback exact. Comparaison exécutée en JS sur le blob national épinglé 189eec60cf9fff2f46c2afc4550c44fdf93c26c0, projection de trois dates historiques uniquement : 10 objets / 3 dates, 12 lignes objet-vague, 51 cellules concordantes, zéro écart, 7 lignes avec mise à jour du graphique le jour du vote ou après. Les 10 lignes de vague 2 sont à J−11 ; les deux vagues 1 de septembre sont corroborées au plus tard à la vague 2 et non au jour de leur publication initiale.

| Date | Preuve | Résultat |
|---|---|---|
| 07.03.2021 | Trois articles SRF du 24.02.2021 | 3 lignes vague 2, oui/non uniquement, 6 cellules |
| 13.06.2021 | [PDF producteur](https://cockpit.gfsbern.ch/wp-content/uploads/2021/05/213004_srg_trend_13.06.2021_w2_vollerversion.pdf), p. physiques 4–5 ; [SDA contemporain](https://www.watson.ch/schweiz/umwelt/119080161-abstimmung-mehrheiten-bei-agrarinitiativen-gekippt-co2-gesetz-umkaempft) | 5 lignes vague 2, 25 cellules (texte extrait du PDF et inspection visuelle partielle, triplets corroborés par SDA) |
| 26.09.2021 | [PDF producteur](https://cockpit.gfsbern.ch/wp-content/uploads/2021/09/213005_srg_trend_26.09.2021_vollversion-1.pdf), p. physiques 4–5 | 4 lignes sur deux vagues, 20 cellules visuellement vérifiées |

Les deux PDF confirment la date et l'heure de publication, les trois dates de terrain (début, fin, milieu) et le sous-univers des personnes certaines de participer. Juin : n enquête 17959, n graphique 17202 ; septembre : 13261 et 12375. Le compte rendu SDA de juin indique 17050 et fin de terrain 26 mai plutôt que 27 mai ; conserver cette divergence, ne pas inventer sa cause. Les intentions ne sont pas des anticipations du résultat. Les octets historiques immuables et les droits de redistribution ne sont pas établis ; aucune admission ni modification des drapeaux temporels. Les sept mises à jour tardives ne constituent pas une preuve de fuite. Cette vérification porte sur les entrées SRG, pas sur la totalité de la fusion nationale gelée.

| Source / priorité | Couverture et décision |
|---|---|
| National SRG V30.6e | 10/48 objets à ancrage national couvert documentés numériquement à J−11 dans ce passage, trois dates ; 2 vagues 1 corroborées plus tard. Coût faible : deux PDF producteurs et presse contemporaine, pas de nouvel apprentissage. Provenance partielle, aucune certification binaire. |
| National V30.6b+c | 22 candidats, redondance de quatre oui démontrée V30.6d ; suspension de la collecte répétitive. |
| V2 prospectif | Archive originale manquante, pas de nouvel accès ni de scoring ; autorisation distincte indispensable. |
| V30.2/3a et textes juridiques | Quarantaine/suspension inchangée. |

Prochaine priorité : élargir la preuve aux autres dates et aux entrées de fusion réellement utilisées, notamment avant 2021, ou retrouver l'archive V2 par un chemin distinct. Ne pas répéter les comparaisons déjà réalisées ni relancer un benchmark sans information nouvelle. Meilleur comparable conservé 6,950427808889042 pp ; minimum numérique exploratoire 6,931133515773178 non promu. Aucun fit, nouveau score, admission, promotion, fusion, accès aux cibles réservées ni modification des candidats gelés.


## V30.6f — Corroboration indépendante des deux vagues, deux dates 2022 (30.11.2026)

Head initial 5a2fb221c2f2254685493999f33418f04c8dce20 ; #96 draft ouverte, #95/#94 ouvertes, sept workflows au head : six réussis (CI générale 46405902705), ablation V30.5n 46405902696 ignorée. [Manifeste V30.6f](V30.6f-national-provenance.json), commit 46335119ec926ba3b8b51fd7aedc2d110ba09c51, readback exact. Quatre rapports producteurs retrouvés via les liens officiels des pages d'enquête historiques, quatre graphiques inspectés visuellement, comparaison exécutée en JS sur projection de deux dates exactes du blob SRG 189eec60cf9fff2f46c2afc4550c44fdf93c26c0. 7 objets, 2 dates, 14 lignes objet-vague, 70/70 cellules et 14/14 lignes de métadonnées (publication et trois dates terrain) concordantes ; une ligne mise à jour après le scrutin. Contrairement à une simple corroboration rétrospective dans le rapport de vague 2, les deux premières vagues disposent ici de leur propre rapport daté.

| Scrutin | Vague | Publication | Enquête / graphique n | Rapport |
|---|---:|---|---|---|
| 13.02.2022 | 1 | 07.01.2022 | 10083 / 8819 | [PDF](https://cockpit.gfsbern.ch/wp-content/uploads/2022/01/223116_srg_trend_13.02.2022_vollversion.pdf) |
| 13.02.2022 | 2 | 02.02.2022 | 7660 / 6976 | [PDF](https://cockpit.gfsbern.ch/wp-content/uploads/2022/01/223116_srg_trend_praesentation_vollversion.pdf) |
| 15.05.2022 | 1 | 01.04.2022 | 6728 / 5786 | [PDF](https://cockpit.gfsbern.ch/wp-content/uploads/2022/03/223117_srg_trend_15.05.2022_vollversion-1.pdf) |
| 15.05.2022 | 2 | 04.05.2022 | 6315 / 5657 | [PDF](https://cockpit.gfsbern.ch/wp-content/uploads/2022/05/223117_srg_trend_15.05.2022_vollversion_w2___k.pdf) |

Anomalies documentaires conservées : le total n de la première vague de février diffère de la somme CATI+online de 35 ; un pied de page du rapport de première vague de mai indique le 27 mars alors que le tableau technique et le graphique indiquent le 28. Pas de correction des sources ni de supposition sur l'origine. Les pages techniques V2 ont été lues en texte extrait, la requête de rendu visuel a dépassé le délai. Les quatre graphiques portent sur les intentions nationales des personnes certaines de participer ; aucune participation observée, attente ou probabilité confondue avec intention. Les éditions binaires historiques et droits de redistribution restent non certifiés.

| Source / priorité | Couverture, coût, décision |
|---|---|
| National SRG V30.6e/f | 17 objets distincts / 5 dates / 121 cellules corroborées sur les deux passages ; 7 objets supplémentaires ici, 14 lignes de métadonnées. Coût faible, preuves producteurs directes pour les deux vagues sur ces deux dates. Couverture de corroboration, pas d'augmentation du support ni certification de la fusion. 0 admis. |
| National V30.6b/c | 22 candidats, redondance partielle démontrée ; collecte répétée de mêmes oui suspendue. |
| V2 prospectif | Archive originale manquante, aucune ouverture des cibles ; priorité P0 inchangée. |
| V30.2/3a, corpus juridique | Quarantaine/suspension inchangées ; pas de nouvelle preuve. |

Prochaine priorité : privilégier les sources de fusion réellement utilisées avant 2021 et une preuve binaire ou de droits distincte, plutôt que poursuivre indéfiniment des comparaisons de cellules concordantes. Pour augmenter le nombre d'objets indépendants, établir une hypothèse et une source distinctes de l'ancrage national V8 avant nouveau fit. Pas de gain prédictif mesuré, V24.1 6,950427808889042 pp conservée ; minimum numérique non promu 6,931133515773178. Aucun nouveau score, fit, admission, accès aux cibles réservées, modification des candidats gelés, fusion ou promotion.


## V30.6g — Date médiane documentée et chaîne nationale réellement active (30.11.2026)

Head initial c1dbead89303090bbb65931ee7c79614231d0e6a ; PR #96 ouverte draft, #95/#94 ouvertes. Sept workflows du head : six réussis (CI générale 46414509245), ablation documentaire 46414509415 ignorée. Pas de rerun. [Manifeste V30.6g](V30.6g-midpoint-provenance.json), commit f6df2ce483a24dbd54d3d388f849d4d25eeca3e2, readback exact.

**Nouvelle preuve de métadonnée :** le [rapport court des cinq objets de la vague 1](https://de.readkong.com/page/zu-beginn-der-hauptkampagnenphase-begrenzungsinitiative-7626757), daté du 19.08.2020, p. imprimée 4, indique le 09.08.2020 comme jour médian des entretiens, alors que les cinq lignes historiques épinglées utilisent le 10.08, milieu arithmétique marqué approximatif. Le [rapport de vague 2](https://de.readkong.com/page/vor-der-schlussmobilisierung-der-hauptkampagnenphase-3020611), p. 4, confirme le 06.09.2020 déjà enregistré. Les deux périodes de terrain concordent. Échantillons enquête/graphique : 29540/26686 et 17909/16684. Les transcriptions HTML sont des miroirs, pas les octets historiques du PDF. Les rapports autorisent l'usage après embargo avec attribution ; dates d'embargo et publications des articles sont distinctes et ne doivent pas être substituées. Le rapport long de vague 1 sur seulement deux objets indique un autre embargo, à conserver séparément. APS 454897 reste bloqué : rendu 404/timeout, téléchargement local DNS. Le nouveau chemin HTML fournit une preuve textuelle de métadonnée, pas une preuve visuelle des marges ni une édition certifiée.

Diagnostic exécuté sur les dix lignes historiques du blob 83508cc221bcc2f0ad8673ca7936a5e67f3f988e, clés 6310–6350, sans cibles ni changement du magasin. Formule du niveau national brut de prior_poll_data reproduite en JS avec bornes de transfert, parts de oui/non inchangées : quatre ancrages sur cinq changent, variation absolue moyenne 0,111111 pp, maximale 0,222222 pp. **Ce n'est ni une MAE, ni une prédiction communale, ni un gain.** Ne pas corriger isolément la date dans V24.1, ni lancer une nouvelle ablation pour cette seule métadonnée. Préserver les deux versions et attendre une procédure homogène de correction sur toutes les dates approximatives.

**Correction de priorité de provenance :** [anchor](../../../scripts/modeling/enrichment_v1089.py) n'utilise que f.v8_reference lorsque poll_available est vrai ; [replay](../../../scripts/modeling/isolated_replay_v296.py) ne projette que cette colonne nationale. Dans [le code producteur V8.1 épinglé](https://github.com/VictorGTheCoder/GML-Swiss-Voting/blob/dee307b28d4304077a17b6bf41f421455930144b/scripts/modeling/national_fusion_v81.py), v8_reference = p.copy() (prévision V7 gelée déjà ancrée), tandis que Tamedia et les variantes adaptatives constituent des colonnes alternatives. Le nom de l'artefact de fusion ne signifie donc pas que Tamedia influence directement l'ancrage national V24.1. Prioriser SRG historique, chronologie des deux vagues et preuve des marges, plutôt que certifier des entrées de variantes inactives. Cette lecture du code ne certifie pas temporellement l'artefact.

| Source / priorité | Couverture, coût, décision |
|---|---|
| National SRG historique | 5 objets / 1 date, 10 lignes de terrain comparées, 5 dates médianes approximatives contredites par un rapport producteur transcrit. 0 admission ; pas de nouveau support, effet sur ancrage brut faible. Coût faible, preuve de version encore manquante. |
| Tamedia/LeeWas V8 | Non directement utilisé par la colonne nationale active de V24.1 ; déprioriser son audit pour ce candidat. |
| APS 454897 / miroirs | Graphiques agrégés région/habitat documentés dans le texte indexé, pas de lecture visuelle ni extraction admissible ; 0 nouvel objet admis. Ne pas relancer le même endpoint sans preuve d'accès. |
| V2 prospectif | Archive originale toujours manquante ; ne pas ouvrir les cibles, scoring soumis à autorisation séparée. |

Prochaine priorité : retrouver une source réellement nouvelle sur plusieurs dates pour les marges agrégées, ou une extension historique d'objets indépendants ; suspendre les comparaisons répétitives de sondages déjà disponibles. Si une preuve d'accès binaire distincte apparaît, récupérer le rapport complet et examiner en lot les dates médianes approximatives. V24.1 conservée à 6,950427808889042 pp ; minimum numérique exploratoire non promu 6,931133515773178. Aucun nouveau fit, score, admission, modification d'un gel, fusion, promotion ou accès aux cibles réservées.


## V30.6h — Blocage du PDF de septembre 2020 levé par le miroir APS (30.11.2026)

Head initial 582bd2b3f6a7f860c9db31ff9dc9dc0cf99bef25 ; #96 draft ouverte, #95/#94 ouvertes ; sept workflows du head : six réussis (CI générale 46424463574), ablation documentaire 46424463575 ignorée. Aucun rerun. **Nouveau chemin effectif** : [PDF APS 454897 via politchronik.swiss](https://politchronik.swiss/references/454897/download?filename=SRG-Umfrage+vom+14.9.20_142_20200914.pdf&inline=true&locale=fr), 85 pages. Les huit pages imprimées 4, 36, 45, 46, 56, 57, 68 et 75 sont rendues et inspectées visuellement ; contrairement aux échecs antérieurs, les dix graphiques langue/habitat sont lisibles. Rapport du 14.09.2020, embargo 16.09 à 06h, terrain 02–10.09, médiane 06.09, n enquête 17909 / n graphique 16684. Intentions parmi les personnes certaines de participer, non résultats. La page 4 autorise l'utilisation après embargo avec attribution ; portée de redistribution, octets et édition historique immuable non certifiés. Seules les colonnes du 06.09 sont transcrites (vague 2, J−11).

[Manifeste candidat](V30.6h-geographic-candidates.json), commit 4bceea48942aefc914b8d4e743af10bdf658f460, relecture distante exacte. 30 lignes complètes (15 langue, 15 habitat), 150 valeurs explicites, sommes brutes exactement 100 pour les 30 lignes, sans renormalisation. Sept contrôles exécutés en JS sur le manifeste et les blobs historiques : cinq identités/date/vague/titre/terrain et publication concordantes, J−11, unicité, bornes, sommes, absence de recouvrement des 15 lignes linguistiques avec le blob historique 135 lignes, cinq totaux partiels V30.3a concordants. L'absence de chevauchement habitat avec le ZIP V8 n'a pas été recontrôlée dans ce passage ; le nombre de nouvelles clés habitat réellement distinctes reste donc conditionnel. Une seule date dans le pli 2019–2020, aucun objet supplémentaire du train initial ni nouvelle date indépendante du benchmark. Les trois catégories historiques rural/petite-moyenne/grande agglomération sont explicites, mais leur correspondance avec la géographie rétrospective de 2026 n'est pas certifiée.

| Source / priorité | Couverture, coût, décision |
|---|---|
| APS 454897 / miroir Politchronik | 5 objets / 1 date, 30 lignes candidates complètes et 150 valeurs ; coût faible, huit pages vérifiées ; 15 clés langue effectivement absentes du blob gelé. Information nouvelle par rapport aux candidats partiels ; même enquête que le national, pas une enquête indépendante. 0 admis. |
| APS 269382, mars 2018 | Même stratégie avec URL et nom de fichier exacts en échec ; conserver les six valeurs de prose en quarantaine, ne pas répéter cette requête. |
| V30.2 habitat E-ID | Quarantaine inchangée, pas de nouvelle preuve d'édition. |
| V2 prospectif | Archive originale non récupérée ; autorisation séparée avant ouverture des cibles, statut OFS définitif non vérifié. |

**Backlog :** P1 récupérer les octets et SHA256 du PDF 454897 via runner borné sur cette URL désormais lisible, vérifier l'identité et les graphiques contre les pages ci-dessus et le ZIP V8 épinglé ; comparer la définition habitat au crosswalk avant toute admission. Étendre à plusieurs dates avec un nouveau chemin probant plutôt que lancer une ablation sur une seule date. P0 V2 inchangé ; P1 extension d'objets indépendants conditionnée à une nouvelle source ex ante utile. Pas de fit, score ou admission. V24.1 conservée 6,950427808889042 pp, minimum exploratoire numérique non promu 6,931133515773178. Aucun accès aux cibles réservées, changement des candidats gelés, fusion ou promotion.
