#import "../style.typ": *
= Annexe technique
== Dictionnaire de construction
Le dictionnaire ci-après décrit les champs qui entrent dans les régressions. Le fichier joint #raw("tables/variables.csv") énumère leurs 48 noms exacts, leurs effectifs non renseignés et le nombre de valeurs distinctes sur les 306 objets de 1990–2022. Le fichier #raw("tables/schema_base.csv") décrit les 113 colonnes de la table préparatoire et #raw("tables/champs_sources.csv") indique les projections des cinq tables structurées.

*Consignes et directions.* Les neuf suffixes de partis PLR, PDC, PS, UDC, PEV, Verts, PVL, PBD et Centre correspondent aux codes Swissvotes fdp, cvp, sps, svp, evp, gps, glp, bdp et mitte. Le préfixe source est #raw("p-"). Les quatre institutions sont le Conseil fédéral, le Parlement, le Conseil national et le Conseil des États (br-pos, bv-pos, nr-pos, sr-pos). Pour chaque acteur, la recommandation nominale garde sa modalité et la direction numérique vaut +1 pour oui, −1 pour non, ou reste absente. Les codes partisans 1 et 2 indiquent oui et non, 3 l'absence de recommandation, 4 le bulletin blanc, 5 la liberté de vote, 8 et 9 la préférence pour un contre-projet ou une initiative, 66 la neutralité historique et 9999 une organisation inexistante. Le Centre n'hérite pas automatiquement des consignes de ses prédécesseurs. Sur 306 objets, sa direction est absente 283 fois.

*Chambres et camps.* Pour chaque chambre, oui et non sont des voix parlementaires. La fraction favorable est oui divisé par oui plus non. La fraction de sièges exprimés est ce même dénominateur divisé par 200 pour le Conseil national ou 46 pour le Conseil des États. L'écart des chambres est la valeur absolue de la différence des fractions favorables. Les champs supplémentaires exigent un vote parlementaire antérieur au scrutin, des comptes non négatifs, un total positif dans la limite des sièges et une initiative parlementaire codée 0 ou 1 pour son indicateur. Deux objets n'ont pas de paires de comptes admissibles pour les fractions de sièges. Les soutiens électoraux nationaux des camps (#raw("ja-lager"), #raw("nein-lager")) sont ramenés à l'échelle 0–1. Leur somme donne la couverture binaire et leur rapport oui / couverture donne le soutien parmi les camps connus lorsque cette somme est positive.

*Droit, thèmes et texte.* #raw("rechtsform") décrit le référendum obligatoire ou facultatif, l'initiative populaire ou le contre-projet direct. Les questions subsidiaires sont écartées. Les domaines sont les codes nominaux #raw("d1e1") à #raw("d3e3"), où le premier indice distingue trois domaines possibles et le second leur degré de détail. La troisième catégorie principale est absente pour 243 objets sur 306. Le passage documentaire concaténé au titre et l'indicateur de disponibilité entrent dans le bloc textuel. La projection des caractères génère 16 colonnes continues sans unité. Les quatre indicateurs de défaut institutionnels et les modalités résultant de l'encodage augmentent la dimension effective sans créer de nouveaux objets.

*Traçabilité.* Les fichiers joints contiennent les scores par objet, par canton et par domaine, les prédictions archivées, les scripts de génération et les instructions de compilation. Les données sont agrégées. Les procédures de contrôle scientifique et rédactionnel assisté par Codex s'appuient notamment sur Scientific Agent Skills @skills. L'audit distinct précise les vérifications automatiques et les limites de la relecture.

#pagebreak()
== Inventaire des entrées avant encodage
#let vars = csv("../tables/variables.csv").slice(1)
#let var-table(rows) = table(columns:(1fr,auto,auto),stroke:none,inset:(x:3pt,y:2pt),
 table.header([*Champ*],[*Abs.*],[*Mod.*]),table.hline(stroke:0.45pt),
 ..rows.map(r => (text(8pt, r.at(1)),r.at(3),r.at(4))).flatten())
La colonne « Abs. » compte les valeurs absentes sur 306 objets. « Mod. » compte les valeurs distinctes observées avant encodage, y compris pour les variables continues. Une direction binaire peut manquer alors que la recommandation correspondante est connue et non binaire. Les neuf suffixes de partis et les quatre institutions se lisent selon les correspondances de la page précédente.

#figure(grid(columns:(1fr,1fr),gutter:8pt,
 var-table(vars.slice(0,24)),var-table(vars.slice(24))),
 kind:table,caption:[Champs originaux du modèle sur la population d'apprentissage complète, 1990–2022. Lecture de haut en bas dans chaque colonne.]) <tab-variables>

Pour la forme juridique, quatre modalités sont observées. Les codes détaillés du premier domaine ont jusqu'à 72 valeurs distinctes. Leur expansion en colonnes indicatrices explique qu'une table de 48 champs produise plusieurs centaines de colonnes d'apprentissage. Pour le PBD ou le Centre, l'absence fréquente de direction est en partie structurelle puisque les organisations n'ont pas existé sur l'ensemble de la période. L'indicateur documentaire possède deux valeurs même lorsque le titre assure la présence d'un texte pour tous les objets.
