# 文献核验记录

本文沿用[报告](../report/report.md)的编号。直接访问 arXiv、Crossref 接口均收到 HTTP 403。会议论文使用 ACL Anthology 发布的 XML 记录核对书目与摘要，其他论文按项目作者提供的引用条目核对。没有将摘要或索引阅读表述为全文复核，未引用外部论文的定量实验结论。下列 GitHub 链接可用于复查来源。

## 正文来源

| 编号 | 核对依据和范围 | 正文使用位置 |
|---|---|---|
| 1 | OpenBMB，[Internet of Agents，快照 9d78e88](https://github.com/OpenBMB/IoA/blob/9d78e88e47160eb42ee1ee8538c05e1c2c47877a/README.md)，2025。已读 What is Internet of Agents 与 Key Features | 导论，异构协作与异步任务。软件资料的年份取快照年份 |
| 2 | [ACL Anthology 2025.findings.xml](https://github.com/acl-org/acl-anthology/blob/master/data/xml/2025.findings.xml)，naacl 卷第 54 条。核对题名、作者、页码、摘要及 [DOI](https://doi.org/10.18653/v1/2025.findings-naacl.54) | 导论，工具参与规划与编程协作 |
| 3 | [ACL Anthology 2025.acl.xml](https://github.com/acl-org/acl-anthology/blob/master/data/xml/2025.acl.xml)，industry 卷第 107 条，核对同上及 [DOI](https://doi.org/10.18653/v1/2025.acl-industry.107) | 导论，以工作流图约束对话服务 |
| 4 | [ACL Anthology 2026.acl.xml](https://github.com/acl-org/acl-anthology/blob/master/data/xml/2026.acl.xml)，long 卷第 581 条，核对同上及 [DOI](https://doi.org/10.18653/v1/2026.acl-long.581) | 导论，动态路由与本文固定工作流的区别 |
| 5 | Microsoft，[Vidur: LLM Inference System Simulator，快照 abae7f6](https://github.com/microsoft/vidur/blob/abae7f63aa857300f5cdc6f5e0d27860cd24721b/README.md)，2026。已读功能介绍及容量规划示例 | 导论，服务仿真和配置选择的背景 |
| 6 | [Ciw 作者引用说明](https://github.com/CiwPython/Ciw/blob/05f17273386032dfa9cf95b2922fd84c55c575f8/docs/Reference/citation.rst) 和项目 README。条目给出四位作者、正式题名、2019 年卷期页码和 [DOI](https://doi.org/10.1080/17477778.2018.1473909)，DOI 中的 2018 与卷期年份不同 | 导论，离散事件排队仿真 |
| 7 | [queuecomputer 的 CRAN 公开镜像](https://github.com/cran/queuecomputer/blob/6f6f845fc825b054bbc29e0dff1d834ac05e3fba/README.md)，引用段核对作者、题名、2020 年卷期页码和 [DOI](https://doi.org/10.18637/jss.v095.i05) | 导论，给定到达和服务时间的队列计算 |
| 8 | [Ciw 书目 JJ57](https://github.com/CiwPython/Ciw/blob/05f17273386032dfa9cf95b2922fd84c55c575f8/docs/Background/references.rst)。记录 J. Jackson, Networks of Waiting Lines, Operations Research, 1957 | 3.1，串联模型的历史线索。推导按本题假设展开 |
| 9 | [Imperial College London QORE Lab 的 LINE 书目](https://github.com/imperial-qore/line-solver/blob/5165bb58f5f34fb4f55cd92d4fa1d62bc3089769/BIBLIOGRAPHY.md) 与[引用映射](https://github.com/imperial-qore/line-solver/blob/5165bb58f5f34fb4f55cd92d4fa1d62bc3089769/cpp/src/io/line_citations.cpp)，核对 Little1961、Thomasian14、NguALCJ18 条目 | 3.1–3.2，Little 与 Fork-Join 的二手索引，不作为原论文全文引用 |

## 作者全名与检索提示

- [2] Wei Zhou、Mohsen Mesgar、Annemarie Friedrich、Heike Adel。2025。Efficient Multi-Agent Collaboration with Tool Use for Online Planning in Complex Table Question Answering，945–968 页。
- [3] Chiwan Park、Wonjun Jang、Daeryong Kim、Aelim Ahn、Kichang Yang、Woosung Hwang、Jihyeon Roh、Hyerin Park、Hyosun Wang、Min Seok Kim、Jihoon Kang。2025。A Practical Approach for Building Production-Grade Conversational Agents with Workflow Graphs，1508–1519 页。
- [4] Dawei Xiang、Kexin Chu、Wenyan Xu、Wenhui Zhang、Wei Zhang。2026。LLM-as-Scheduler: Agentic Workflow Dynamic Scheduling，12752–12763 页。末两位作者的英文缩写相同。
- [6] Geraint I. Palmer、Vincent A. Knight、Paul R. Harper、Asyl L. Hawa。2019。Ciw: An open-source discrete event simulation library，Journal of Simulation 13(1)，68–82 页。
- [7] Anthony Ebert、Paul Wu、Kerrie Mengersen、Fabrizio Ruggeri。2020。Computationally Efficient Simulation of Queues: The R Package queuecomputer，Journal of Statistical Software 95(5)，1–29 页。

**待补读**　教学 PDF 所提《排队系统实验》没有随附。Little、Jackson、Burke、Fork-Join 经典原文仍宜经学校图书馆复核。尤其 LINE 的 Little 条目中公式显示不完整，引用映射含 lambda，本报告以样本路径积分独立说明公式。未核实的原文 DOI 不写入正文。后续论文正式发表前应以原出版记录替换二手索引。关于 AutoGen、IoA 和 Vidur 的预印本线索保留在项目计划中，不将软件说明误计为已核实的论文。
