# 报告源文件和 PDF

优先在 report.md 中修改。PDF 文件从该源稿生成，图从上级 results 目录引用。HTML 注释中的 page 仅标记分页，GitHub 阅读时不显示。已验证组合为 Pandoc 3.1.11.1、Python 3.12、typst 0.15.2、Noto Sans CJK SC、Noto Serif CJK SC、Liberation Serif。排版工具单独安装，运行仿真无需安装它们。

## 版式

课程要求未指定排版模板，本报告采用常见的研究生课程论文格式。以 PDF 为排版准本，Markdown 的样式由阅读器控制。

- A4 纸，四边页边距 25 mm。页眉为课程名称，页码居中置于页脚。
- 题名为二号（22 磅），一级、二级标题分别为三号（16 磅）、四号（14 磅），中文使用 Noto Sans CJK SC 加粗。
- 正文小四（12 磅），中文用 Noto Serif CJK SC，西文和数字用 Liberation Serif。两端对齐，首行缩进两字，普通正文行距约 20 磅。摘要、关键词顶格，参考文献按编号悬挂对齐。
- 正文、标题、公式、题注、链接与页眉页脚全部使用纯黑色。两张表采用三线表，表题在上，图题在下。五张原始实验图保留彩色。表内文字、图表题注、参考文献使用五号（10.5 磅）。

## 构建

在项目根目录执行

~~~bash
python3 -m venv .venv-report
.venv-report/bin/python -m pip install typst==0.15.2
.venv-report/bin/python report/build_pdf.py
pdfinfo report/report.pdf
~~~

需系统提供 pandoc；pdfinfo 来自 Poppler，仅用于检查。修改章节长度、字体或图时，请重新检查分页和公式。配套示意图可通过 Graphviz 从 DOT 源码重新生成，例如在根目录运行

~~~bash
dot -Tpng -Gdpi=220 docs/diagrams/workflow.dot -o docs/diagrams/workflow.png
~~~

报告图来自正式实验汇总脚本。详见根目录 [README](../README.md)。组内使用 AI 辅助编程、资料整理与报告起草，请按课程要求自行核对和修订，未进行查重或提交。
