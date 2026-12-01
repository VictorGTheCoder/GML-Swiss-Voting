#set document(title:"Prévoir le vote communal en Suisse — Données et résultats")
#set page(paper:"a4",margin:(x:19mm,top:20mm,bottom:19mm),numbering:"1",header:context [
  #set text(size:8pt,fill:rgb("#476060"))
  GML Swiss Voting #h(1fr) HEIG-VD · Équipe A01
])
#set text(lang:"fr",font:"Ubuntu Sans",size:12pt,fill:rgb("#193835"))
#set par(justify:false,leading:.67em)
#show heading.where(level:1): set text(font:"Libertinus Serif",size:24pt,weight:"bold",fill:rgb("#174f4d"))
#show heading.where(level:2): set text(size:14pt,weight:"bold")
#let chart(file,desc)=align(center,image("figures/"+file+".svg",width:100%,alt:desc))
#let source(body)=block(above:.5em,text(9pt,fill:rgb("#495f5e"))[Données · #body])
#let note(body)=block(above:.3em,text(10pt)[#body])

= Prévoir le vote communal en Suisse
Sur les 15 objets fédéraux soumis au vote en 2023 et 2024, la part de oui estimée par le modèle V24.1 s’écarte du résultat communal de *8,46 points de pourcentage* en moyenne. Sans les sondages nationaux, l’écart atteint 11,40 points.

== Erreur moyenne par période
#chart("performance","Erreur de trois méthodes sur les périodes 2016–2022 et 2023–2024.")
Chaque commune compte autant dans l’erreur d’un objet, puis chaque objet compte autant dans la moyenne de la période. Les 66 objets de 2016–2022 ont servi au développement. L’évaluation de 2023–2024 est rétrospective et porte sur cinq dates déjà examinées au cours du projet.

== Imposition minimale des grands groupes, 18 juin 2023
#chart("communes","Parts de oui estimées et observées à Zürich, Berne, Lugano et Lausanne.")
À Lausanne, 20 116 des 24 506 suffrages valables sont favorables, soit 82,1 % de oui. La prévision rétrospective était de 64,4 %. À Berne, pour le même objet, l’écart se limite à 2,0 points.
#source[#link("https://www.pxweb.bfs.admin.ch/pxweb/fr/px-x-1703030000_101/px-x-1703030000_101/px-x-1703030000_101.px/")[Office fédéral de la statistique (OFS)], résultats communaux et prévisions archivées du projet.]

#pagebreak()
= Les objets soumis au vote
Parmi les 306 objets retenus de 1990 à 2022, Swissvotes recense 131 initiatives populaires et 107 référendums facultatifs. Pour chaque objet, la base indique la forme juridique, les domaines concernés et les consignes des partis et des institutions fédérales.

== Formes juridiques et recommandations
#chart("politique","Répartition des objets par forme juridique et consignes nationales pour ces mêmes objets.")
#note[¹ « Autre » réunit les situations sans consigne binaire, dont la liberté de vote et l’absence du parti à la date du scrutin. Cette dernière explique l’essentiel de la barre grise du Centre.]

== Répartition par domaine principal
#chart("themes","Nombre d’objets par domaine principal Swissvotes.")
La politique sociale et les questions de société représentent 84 objets, contre 10 pour la formation et la recherche. Le graphique retient le domaine principal. Les deuxième et troisième domaines, lorsqu’ils sont renseignés, figurent aussi dans les données du modèle.
#source[#link("https://swissvotes.ch/page/dataset")[Swissvotes], Année Politique Suisse, Université de Berne. Corpus d’apprentissage de V24.1.]

#pagebreak()
= Soutiens politiques et brochures fédérales
== Initiative pour des aliments équitables, 23 septembre 2018
#chart("institutions","Répartition des votes parlementaires et poids électoral des camps favorables et opposés à l’initiative.")
L’initiative recueille 37 voix contre 139 au Conseil national et une voix contre 34 au Conseil des États. En gris figurent les sièges sans suffrage oui ou non. Les partis qui recommandent l’acceptation représentent 28,8 % du poids électoral national, contre 62,7 % pour les partis opposés. Ces parts mesurent le poids des formations ayant donné une consigne.

== Couverture des brochures en français
#chart("texte","Objets décrits par un titre seul ou par un titre accompagné d’une page de brochure.")
Le titre est disponible pour les 306 objets. Dans 217 cas, une page des explications du Conseil fédéral a pu être rattachée à l’objet. Cette couverture varie selon la période : 45 objets sur 100 dans les années 1990, puis 32 sur 33 entre 2020 et 2022. Pour les autres objets, seul le titre est retenu.
#source[Swissvotes et brochures de la Chancellerie fédérale. La dernière période du graphique couvre trois ans.]

#pagebreak()
= Les écarts de vote entre communes
#chart("historique","Part de oui observée dans six communes pour trois objets fédéraux de 2018.")
En septembre 2018, l’initiative pour des aliments équitables obtient 74,2 % de oui à Lausanne, 72,0 % à Schelten et 13,8 % à Ederswiler. Ces résultats communaux constituent l’historique utilisé pour estimer la répartition territoriale du soutien à un nouvel objet.

== Aliments équitables : prévision et dépouillement
#chart("aliments_equitables","Prévision rétrospective et part de oui observée pour l’initiative, dans les mêmes six communes.")
Sur l’ensemble des communes retenues, la part nationale estimée atteint 38,0 %, contre 38,5 % dans les urnes. Cet accord au niveau national masque deux erreurs de sens opposé. Le modèle sous-estime Lausanne (48,5 % prévus) et surestime Ederswiler (34,3 % prévus). L’erreur absolue moyenne sur l’ensemble des communes atteint 10,14 points pour cet objet.
#source[OFS et prévisions de la fenêtre de développement 2016–2018. Le modèle évalué sur ces scrutins a été entraîné sur les objets antérieurs à 2016. Les six communes illustrent la diversité des résultats.]

#pagebreak()
= De six valeurs à une carte communale
V24.1 apprend cinq profils géographiques à partir des *résultats communaux historiques*. Pour un nouvel objet, six modèles XGBoost utilisent le texte, les thèmes et les informations politiques et institutionnelles. Le premier prédit la moyenne des communes et les cinq autres prédisent la contribution des cinq profils.

== Comment sont construits les profils ?
Chaque ligne du tableau des résultats correspond à un objet et chaque colonne à une commune. Si deux communes votent à 65 % et à 45 % de oui pour un objet, leur moyenne est de 55 % et les écarts sont de +10 et −10 points. En répétant ce calcul sur les cartes historiques, l’analyse en composantes principales (ACP) repère les contrastes qui reviennent d’un objet à l’autre. Un objet vieux de cinq ans reçoit la moitié du poids d’un objet récent.

== Part des contrastes représentée par chaque axe
#chart("axes_v241","Variance pondérée expliquée par les axes 1 à 5 : 43,2 %, 13,3 %, 10,4 %, 3,9 % et 3,3 %.")
Ensemble, les cinq axes représentent *74,1 % de la variance pondérée* des contrastes historiques. Un clivage géographique inhabituel peut donc rester difficile à reproduire.

== Comment revient-on aux communes ?
Pour chaque commune, on additionne la moyenne prédite, son écart historique moyen et les contributions des cinq profils. Un coefficient négatif inverse la contribution du profil. On obtient ainsi environ *2 100 parts de oui* à partir de *six valeurs*. Les sondages disponibles servent ensuite à recaler la carte.
#source[Base V24.1 ajustée avant le test 2023–2024 sur les 306 objets de 1990 à 2022 et 2 105 communes.]

#pagebreak()
= Population et territoire
== Poids des communes dans l’estimation nationale
#chart("population","Composition démographique et poids retenu pour quatre villes lors du scrutin de juin 2023.")
Lors du recalage sur un sondage national, chaque commune reçoit un poids calculé à partir de sa population résidante permanente, multipliée par la part de ressortissants suisses puis par la part de résidents âgés de 20 ans ou plus. Ce poids approche la taille de l’électorat sans connaître la participation future.

== Régions linguistiques et types d’habitat
#chart("territoire","Répartition des 2 110 communes du référentiel OFS par région linguistique et par type d’habitat.")
L’OFS classe 1 021 communes comme rurales, 580 comme intermédiaires et 509 comme urbaines. Ces catégories et les régions linguistiques permettent de rapprocher les prévisions communales des résultats d’enquête publiés par groupe. Les résultats anciens sont rapportés aux limites communales du 1ᵉʳ janvier 2026.
#source[OFS, STATPOP 2021 pour le scrutin de juin 2023. Typologies territoriales sur le référentiel 2026.]

#pagebreak()
= L’apport des sondages
== Évolution du oui sur l’imposition minimale
#chart("vagues","Évolution du oui entre les deux vagues de sondage, estimation nationale retenue et résultat observé.")
Entre les deux vagues, le soutien déclaré passe de 84 % à 74 %. Le prolongement de cette baisse jusqu’au scrutin conduit à une estimation de 65,5 %. Le dépouillement donne 78,3 % sur le périmètre retenu : la dernière vague, prise seule, était plus proche du résultat.

== Intentions de vote selon la langue et l’habitat
#chart("marges","Oui parmi les personnes décidées pour l’initiative sur la dissimulation du visage en 2021, par région linguistique et habitat.")
Avant le vote sur la dissimulation du visage, le oui atteint 63,3 % parmi les répondants décidés en Suisse italienne et 48,4 % en Suisse romande. De tels écarts peuvent être intégrés à la prévision communale lorsque l’enquête les documente.

Sur les 66 objets de développement, 48 disposent d’un sondage national et 24 d’une ventilation géographique. Les 15 objets du test disposent tous d’un sondage national. Aucune ventilation géographique n’a été retenue sur cette période.
#source[gfs.bern pour la SSR et résultats OFS. En haut, les dates des vagues correspondent aux milieux des périodes d’enquête. En bas, dernière vague retenue avant le vote du 7 mars 2021.]

#pagebreak()
= Résultats par objet, 2023–2024
#chart("test","Erreur communale moyenne avec et sans sondage pour les quinze objets du test rétrospectif.")
L’ajustement au sondage national réduit l’erreur pour 10 des 15 objets. Le gain est particulièrement net pour la 13ᵉ rente AVS, où l’erreur passe de 28,2 à 14,0 points. L’effet s’inverse pour les conditions de sous-location : l’erreur passe de 5,5 à 9,5 points.

La loi sur le climat présente l’erreur la plus faible (3,93 points). L’imposition minimale et la 13ᵉ rente AVS se situent à l’autre extrémité, autour de 14 points. Pour chacun des quinze objets, la dispersion des parts de oui entre communes reste plus faible dans les prévisions que dans les résultats observés.
#source[Prévisions V24.1 et résultats communaux OFS, juin 2023 à novembre 2024. Classement selon l’erreur absolue moyenne du modèle avec sondage.]

#pagebreak()
= Votation fédérale du 29 novembre 2026
Le 23 novembre, le candidat V2 a estimé la part de oui pour chacun des quatre objets dans 2 105 communes. L’estimation nationale pondère ces prévisions selon la taille approximative de l’électorat communal.

== Prévisions et résultats nationaux
#chart("votation_20261129","Parts de oui prévues et observées pour les quatre objets. Le seuil de la majorité populaire est indiqué à 50 %.")
#let scrutin = csv("donnees/votation_20261129.csv").slice(1)
#block[
  #set text(size: 9.5pt)
  #table(
    columns: (1fr, auto, auto, auto, auto),
    align: (left, right, right, right, left),
    inset: (x: 6pt, y: 7pt),
    stroke: (top: none, left: none, right: none, bottom: 0.5pt + rgb("#d9e1e0")),
    fill: (x, y) => if y == 0 { rgb("#e8efee") },
    table.header([*Objet*], [*Prévu*], [*OFS*], [*Écart (pts)*], [*Issue*]),
    ..scrutin.map(row => (row.at(0), row.at(1) + " %", row.at(2) + " %", row.at(3), row.at(4))).flatten(),
  )
]
#note[L’écart est calculé en soustrayant le résultat OFS de la prévision. Les issues sont celles du dépouillement et tiennent compte de la double majorité lorsqu’elle est requise.]

La prévision et le résultat se situent du même côté des 50 % pour *trois objets sur quatre*. La loi sur le matériel de guerre franchit le seuil dans les urnes avec 54,29 % de oui, contre 49,00 % prévus. Le plus grand écart concerne la fiscalité des couples mariés, sous-estimée de 13,34 points.

#note[La prévision provient du candidat expérimental V2, réentraîné jusqu’au scrutin du 28 septembre 2025. Le score communal est réservé aux résultats définitifs.]
#source[Capture du projet du 23 novembre 2026 et #link("https://statistik.admin.ch/fr/news/2026-0370")[résultats finaux officiels provisoires de l’OFS] publiés le 29 novembre 2026.]

#pagebreak()
= Annexe · Fiche d’un objet
*Initiative pour des aliments équitables, 23 septembre 2018.* Pour chacun des 48 champs, la barre indique la proportion des 306 objets d’apprentissage pour lesquels une valeur est disponible. La colonne de droite donne la valeur enregistrée pour l’initiative.
#chart("champs","Disponibilité des 48 champs et valeurs enregistrées pour l’initiative pour des aliments équitables.")
#note[¹ Une barre entièrement colorée correspond à 306 valeurs présentes. ² Le tiret signale une valeur absente. CN : Conseil national. CE : Conseil des États. Les numéros de domaines suivent la nomenclature Swissvotes.]

Le Parti vert’libéral (PVL) a laissé la liberté de vote sur cette initiative. La consigne est donc connue, tandis que la direction oui/non reste vide. Pour le texte de l’objet, la fiche affiche la longueur du passage retenu, titre compris.
#source[Table des objets et corpus français du modèle V24.1. Les pondérations communales et les sondages interviennent séparément.]
