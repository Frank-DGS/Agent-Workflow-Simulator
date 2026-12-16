# Agent Workflow Simulator

面向多智能体工具调用工作流的排队网络建模与性能仿真。已完成阶段 1 单节点 E1 和阶段 2 五节点工作流验证。支持串行、Fork-Join、多实例和固定传播时延。阶段 3 已完成工作流比较、瓶颈迁移、整数资源分配和服务分布敏感性实验。全部负载与服务需求为合成输入。

- [公式推导与统计口径](docs/mathematical_model.md)
- [E1 结果与偏差复查](docs/experiment_analysis.md)
- [正式结果表](results/exp1/processed/summary.csv) · [单实例](results/exp1/figures/mm1.png) · [三实例](results/exp1/figures/mm3.png) · [误差图](results/exp1/figures/errors.png)
- [五节点架构与时序](docs/architecture.md) · [阶段 2 验证表](results/workflow_validation/processed/summary.csv)

- [阶段 3 设计](docs/experiment_design.md) · [E2–E5 分析](docs/experiment_analysis.md) · [配对结果](results/study/processed/paired.csv) · [策略评价](results/study/processed/allocation.csv)

## 阶段 4 · 研究报告与交接

[中文报告 PDF](report/report.pdf) · [Word DOC](report/report.doc) · [Word DOCX](report/report.docx) · [Markdown 源稿](report/report.md) · [构建说明](report/README.md) · [资料核验](docs/references.md)

下载压缩包　[课程提交包（学号-姓名.zip）](packages/学号-姓名.zip) · [组员交接包](packages/Agent-Workflow-Simulator-handoff.zip)

组内资料包括[研究方案和课程验收](docs/project_plan.md)、[开发日志](docs/development_log.md)、[汇报指南](docs/presentation_guide.md)与[交接清单](docs/delivery.md)。

完整逐请求轨迹在实验工作区保留，Git 与压缩包中的逐次 CSV 可直接重绘。

## 安装和测试

在仓库根目录使用 Python 3.12，已在 Linux x86_64、Python 3.12.14 验证。以下为 Bash 命令。requirements.in 列直接依赖，requirements.txt 固定本次运行的完整依赖版本。

~~~bash
python3 -m venv .venv
source .venv/bin/activate
export XDG_CACHE_HOME="$PWD/.cache" MPLCONFIGDIR="$PWD/.cache/mpl" MPLBACKEND=Agg OPENBLAS_NUM_THREADS=1
python -m pip install -r requirements.txt
python -m pip check
python -m pytest -q
~~~

## 阶段 3 · 查看与复现实验

仓库已有完整的逐次指标、配置、筛选结果和汇总表。只重绘 E2–E5 时，在安装依赖后执行 python -m experiments.analyze results/study，无需 NPZ。生成 [E2 工作流](results/study/figures/e2_workflow.png)、[E3 瓶颈](results/study/figures/e3_migration.png)、[E4 分配](results/study/figures/e4_allocation.png)、[E5 敏感性](results/study/figures/e5_variance.png) 的 PNG 与 PDF。

从头运行请使用新目录，预留至少 15 GiB 空间。四个进程在当前 Linux 环境中完成试跑约 11 秒，完成正式仿真与筛选约 149 秒，分析和验证另计。

~~~bash
python -m experiments.run --config configs/pilot3.yaml --output results/replay_pilot3 --workers 4
python -m experiments.analyze results/replay_pilot3
python -m experiments.verify results/replay_pilot3

python -m experiments.run --config configs/study.yaml --output results/replay_study --workers 4
python -m experiments.analyze results/replay_study
python -m experiments.verify results/replay_study
python -m experiments.spot_check results/replay_study --workers 4
~~~

- simulator/batch.py 按拓扑批量计算 FCFS 事件，simulator/allocation.py 提供四类资源分配算法。experiments/study.py 编排独立筛选与评价，study_analysis.py 计算区间，study_figures.py 绘制本设计的四组图，spot_check.py 用阶段 2 SimPy 引擎作独立重放。更改场景次序或删减实验组时应同步调整依赖固定 case 编号的图表。
- raw/runs.csv 使用 phase 区分试跑、筛选和独立评价。过载轨迹每个时间点一行，统计运行次数按 trace 去重。每个 NPZ 存一维 arrival、五列 demand 与 start，按请求行号对齐。各文件的 SHA-256 在逐次 CSV 中，NPZ 只在运行机器保存。verify 需要原始文件，会检查摘要、种子、重复、流量平衡和指标边界。spot_check 会在 processed 目录生成 SimPy 时序复核表。
- raw/candidates.csv 含所有整数配置、稳定性和筛选得分，raw/choices.csv 含所选向量与算法耗时。processed/steady.csv 和 transient.csv 分别保存稳态与有限窗统计；paired.csv 保存拓扑配对差值和加速比；allocation.csv 保存策略与独立评价的映射。运行耗时 seconds 会随机器变化。详细列定义见[实验设计](docs/experiment_design.md)。

## 阶段 1 · 复现实验

~~~bash
# 先试跑 16 组 × 5 次
python -m experiments.run --config configs/pilot.yaml --output results/replay --workers 4
python -m experiments.analyze results/replay
python -m experiments.verify results/replay

# 正式 E1，16 组 × 20 次
python -m experiments.run --config configs/exp1.yaml --output results/reproduction --workers 4
python -m experiments.analyze results/reproduction
python -m experiments.verify results/reproduction
~~~

运行器要求新目录，避免覆盖旧数据。处理命令会重新生成指定目录下的汇总和图片。复查使用 configs/check6.yaml 和 configs/check9.yaml，各自换用独立输出路径。CPU 较少可降低 workers，任务按重复并行，随机流不依赖进程数。正式 E1 仿真在本机 4 个工作进程约 110 秒，另计分析与校验，预留约 1 GiB 磁盘。无需 GPU、服务端进程或模型密钥。

Git 仓库保留逐次 CSV、配置、图和轨迹摘要，阶段 1 约 849 MiB、阶段 2 约 317 MiB 的逐请求 NPZ 留在实验机器。新克隆请先按上述命令在新目录重跑再验证。对同版本环境生成的轨迹，可在 results/reproduction 内执行 sha256sum -c ../exp1/raw/SHA256SUMS 检查。已有原始数据时可直接运行 python -m experiments.analyze results/exp1 或 python -m experiments.verify results/exp1。跨平台浮点结果和绘图文件可能存在细微差异，比较优先看数值表。

## 复现阶段 2 工作流验证

~~~bash
python -m experiments.run --config configs/workflow_validation.yaml --output results/network_replay --workers 4
python -m experiments.analyze results/network_replay
python -m experiments.verify results/network_replay
(cd results/network_replay && sha256sum -c --quiet ../workflow_validation/raw/SHA256SUMS)
~~~

同一套命令按配置分派到不同实验。阶段 2 使用 simulator/workflow.py 和 experiments/workflow_validation.py，执行三种稳定场景、两种拓扑和 20 次重复。网络验证汇总为 CSV，理论适用范围见 docs/mathematical_model.md。已提交的结果可用 python -m experiments.analyze results/workflow_validation 从 CSV 重新汇总。verify 还需要原始 NPZ，克隆后请先按上面命令重跑。

阶段 2 的 NPZ 按父请求行和节点列存储，另有并行返回时间矩阵。runs.csv 中系统指标无前缀，节点指标以节点名开头，slow 为关键分支权重均值，gap 为结果同步间隙均值。summary.csv 的 isolated_limit 是无排队极限。具体字段和种子规则见 docs/architecture.md。

## 阶段 1 代码导航与数据格式

| 文件 | 作用 |
|---|---|
| theory/queueing.py | mmc 计算稳定节点的 Erlang C 和理论指标 |
| simulator/workload.py | poisson_workload 分别预抽到达间隔和服务需求 |
| simulator/engine.py | Agent.serve 申请、占用并释放 SimPy Resource，simulate 推进虚拟时钟 |
| simulator/metrics.py | area 计算与观测窗的交集，measure 计算请求级和时间加权指标 |
| experiments/run.py | 从 YAML 读取参数网格，生成运行清单、轨迹和逐次数据 |
| experiments/analyze.py | 聚合独立重复，计算逐点 95% t 区间及相对误差，绘制 PNG 和 PDF |
| experiments/verify.py | 校验参数文件摘要、随机输入、最小堆调度时序及逐次主窗指标 |
| tests/ | 理论特例、时序、统计边界、可复现性和实验配置测试 |

每个结果目录包括以下内容。

- config.yaml 和 manifest.json 保存参数快照、软件版本及执行时的源文件 SHA-256。scenario 从 0 开始，依次按 servers、mu、rho 三重循环枚举。每个重复用 NumPy PCG64，SeedSequence 键为 [seed, 1, scenario, rep, stream]，stream 为 0 表示到达，为 1 表示服务。调整列表顺序也会调整场景映射。
- raw/sXX_rYYY.npz 存 arrival、demand、start、finish 四列，行号是该次运行的请求 ID，单位 s。含预热和预热对照所需的延长部分。用 numpy.load 打开，主窗按 begin ≤ arrival < end 选取。
- raw/runs.csv 每行一次独立重复。initial、remaining 是窗两端左极限在站数，arrivals、departures 为窗内到达和离开数。queue_area、busy_area 是等待任务秒和忙实例秒。little_q、little_n 是平均等待数、在站数的 Little 残差。later_ 前缀为双倍预热的同长度窗口，queue_part0 至 queue_part4 为主窗五等分平均队长。
- processed/summary.csv 每行一个场景和指标，mean、low、high、half_width 对应重复均值和区间，rel_error 是绝对相对误差比例，乘 100 得百分数。无理论值或零分母留空。p50、p95、p99 为各次运行样本分位数的平均。
- figures/ 保存每类服务池的理论曲线和误差图。只有一个负载点的诊断配置以对应 summary.csv 为准。

保留本地原始轨迹供复核，体积较大。小组交换可优先发送源码、配置、逐次 CSV、汇总表和图，轨迹另行归档或按相同种子再生成。
