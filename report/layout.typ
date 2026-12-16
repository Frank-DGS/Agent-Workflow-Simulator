#set page(paper: "a4", margin: (x: 23mm, top: 23mm, bottom: 22mm),
  header: [
    #set text(font: "Noto Sans CJK SC", size: 8.3pt, fill: rgb("245766"))
    通信网理论基础　｜　研究报告 #h(1fr) AGENT WORKFLOW SIMULATOR
    #v(1pt)
    #line(length: 100%, stroke: 0.6pt + rgb("9fbec3"))
  ],
  footer: context [
    #set text(font: "Noto Sans CJK SC", size: 8.5pt, fill: rgb("40616b"))
    排队网络建模与性能仿真 #h(1fr) #counter(page).display("01") / #counter(page).final().first()
  ])
#set text(font: ("Libertinus Serif","Noto Serif CJK SC"), lang: "zh", size: 11.8pt, fill: rgb("182936"))
#set par(justify: true, leading: 0.71em, spacing: 0.9em)
#set heading(numbering: none)
#show heading: set text(font: "Noto Sans CJK SC", fill: rgb("144658"))
#show heading.where(level:1): it => block(width:100%, above: 0.5em, below: 1.4em)[
  #set text(size: 20pt, weight:"bold")
  #align(center)[面向多智能体工具调用工作流的\ 排队网络建模与性能仿真]
]
#show heading.where(level:2): set text(size: 15.5pt)
#show heading.where(level:3): set text(size: 12.5pt)
#show link: set text(fill: rgb("056f77"))
#set figure(numbering: none, gap: 6pt)
#show figure.caption: set text(font:"Noto Sans CJK SC", size: 9pt, fill: rgb("285568"))
#set table(stroke: (x: none, y: 0.4pt + rgb("aac1c6")), fill: (_,y)=>if y==0 {rgb("e3eff1")})
#show table: set text(size: 9pt, font:"Noto Sans CJK SC")
