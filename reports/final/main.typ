#import "style.typ": *
#set document(title: "Prédire la part de oui dans les communes suisses", description: "Évaluation temporelle du modèle communal V24.1")
#set page(paper:"a4",margin:(left:24mm,right:24mm,top:23mm,bottom:23mm),numbering:"1", header: align(right,text(8pt,fill:ink)[GML Swiss Voting · Rapport scientifique]))
#set text(lang:"fr",font:"Libertinus Serif",size:11pt)
#set par(justify:true,leading:.66em)
#set heading(numbering:"1.1")
#set math.equation(numbering:"(1)")
#show heading: set text(fill:ink)
#show figure.caption: set text(size:9.5pt)
#show table: set text(size:9.5pt)
#text(10pt,fill:ink)[HEIG-VD · Gestion et valorisation de projet ML · Équipe A01]
#v(11mm)
#align(left, text(25pt,weight:"bold",fill:ink,hyphenate:false)[Prédire la part de oui\ dans les communes suisses])
#v(2mm)
#text(15pt)[Profils territoriaux et intentions de vote lors des votations fédérales]
#v(8mm)
*Résumé.* Pour prévoir le vote d'une commune, V24.1 apprend d'abord cinq profils géographiques à partir des résultats communaux historiques. Pour un nouvel objet, six régressions XGBoost prédisent un niveau moyen et cinq coefficients à partir de ses caractéristiques politiques, institutionnelles et textuelles. La combinaison des cinq profils avec le niveau moyen restitue une part de oui dans chaque commune. Lorsque des enquêtes préélectorales sont disponibles, leurs résultats ajustent le niveau national et certains écarts régionaux.

Sur 66 objets répartis entre 2016 et 2022, l'erreur absolue communale moyenne est de 6,95 points de pourcentage, chaque objet pesant autant dans le score. Elle atteint 8,46 points sur 15 objets de 2023–2024, contre 11,40 pour le profil sans sondage. La médiane interobjet sur cette seconde période est de 8,04 points. L'imposition minimale de l'OCDE illustre la principale difficulté observée en test : un niveau national sous-estimé peut décaler toute la carte malgré des contrastes locaux relativement bien reproduits. Le faible nombre de dates, leur consultation antérieure et l'incertitude sur les millésimes des sources limitent l'interprétation prospective.

*Mots-clés* · démocratie directe suisse, résultats communaux, analyse en composantes principales, sondages préélectoraux, validation chronologique.
#v(3mm)
#outline(depth:1,indent:0pt)
#pagebreak()
#include "sections/donnees.typ"
#pagebreak()
#include "sections/modele.typ"
#pagebreak()
#include "sections/resultats.typ"
#pagebreak()
#include "sections/annexe.typ"
#pagebreak()
#bibliography("references.bib",style:"ieee",title:"Références")
