#let serif = ("Liberation Serif", "Noto Serif CJK SC")
#let heading-font = ("Liberation Serif", "Noto Sans CJK SC")
#set text(font: serif, lang: "zh", size: 12pt, fill: black)
#set page(
  paper: "a4", margin: (x: 25mm, y: 25mm),
  header: [
    #set text(size: 9pt)
    #align(center)[通信网理论基础（研）课程研究报告]
    #v(2pt)
    #line(length: 100%, stroke: 0.5pt + black)
  ],
  footer: context align(center, text(size: 10.5pt, counter(page).display("1"))),
)
#set par(justify: true, first-line-indent: (amount: 2em, all: true),
         leading: 11.25pt, spacing: 11.25pt)
#set heading(numbering: none)
#show heading: set text(font: heading-font, weight: "bold")
#show heading: set par(first-line-indent: 0pt, justify: false)
#show heading.where(level: 1): it => block(width: 100%, below: 16pt)[
  #set text(size: 22pt)
  #set par(leading: 8pt)
  #align(center, it.body)
]
#show heading.where(level: 2): set text(size: 16pt)
#show heading.where(level: 3): set text(size: 14pt)
#show heading.where(level: 2): set block(above: 14pt, below: 10pt)
#show heading.where(level: 3): set block(above: 12pt, below: 8pt)
#show math.equation.where(block: true): set block(above: 8pt, below: 8pt)
#show link: set text(fill: black)
#set figure(numbering: none, gap: 6pt)
#show figure: set par(first-line-indent: 0pt, leading: 5pt, justify: false)
#show figure.caption: set text(size: 10.5pt)
#show figure.where(kind: table): set figure.caption(position: top)
#set table(stroke: (x, y) => (
  top: if y == 0 { 1pt } else if y == 1 { 0.5pt },
))
#show table: set text(size: 10.5pt)
#show table.cell.where(y: 0): set text(weight: "bold")
#let abstract-line(body) = block(width: 100%)[
  #set par(first-line-indent: 0pt)
  #show strong: set text(font: heading-font)
  #body
]
#let reference(label, body) = block(width: 100%, above: 7pt, below: 7pt)[
  #set text(size: 10.5pt)
  #set par(first-line-indent: 0pt, leading: 8pt, justify: false)
  #grid(columns: (1.8em, 1fr), label, body)
]
