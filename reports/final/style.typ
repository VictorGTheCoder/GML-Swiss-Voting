#import "@preview/booktabs:0.0.4": toprule, midrule, bottomrule
#let tab(rows, widths, cap) = figure(
  table(columns: widths, stroke: none, inset: (x: 4pt, y: 3.5pt),
    toprule(), table.header(..rows.first().map(x => strong(x))), midrule(),
    ..rows.slice(1).flatten(), bottomrule()),
  kind: table, caption: cap)
#let ink = rgb("#183d52")
