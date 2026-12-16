# 阶段 2 · 五节点工作流与通信

同一技术问题可拆成独立的搜索、代码执行、数据查询。假定 Planner 已提供三路全部输入，结果只在 Summary 合并。两种拓扑都让每个请求访问每个节点一次。下图是逻辑依赖，不能据此推断物理路由或带宽。

~~~mermaid
flowchart LR
  subgraph 串行
    A[Planner] --> B[Search] --> C[Code] --> D[Data] --> E[Summary]
  end
  subgraph 并行
    P[Planner] --> S[Search] --> J{同一请求的三路结果到齐}
    P --> K[Code] --> J
    P --> R[Data] --> J
    J -->|零额外时延| M[Summary]
  end
~~~

## 事件与资源

~~~mermaid
flowchart TD
  Y[YAML 实验参数] --> G[独立随机流]
  G --> Q[泊松到达与五维服务需求]
  Q --> P[申请 Planner 资源并服务]
  P --> T{拓扑}
  T -->|串行| S[逐边传播并依次访问三个工具]
  T -->|并行| F[启动三个子进程]
  F --> B[分别传播、排队、服务并返回]
  B --> J[父请求自己的 AllOf 屏障]
  S --> M[抵达 Summary 队列]
  J --> M
  M --> E[服务结束与父请求完成]
  E --> W[按时间窗统计请求和节点]
  W --> V[逐次 CSV 和区间估计]
  E --> H[最小堆按拓扑独立复核]
~~~

- 入口 experiments/run.py 按配置选择单节点 E1 或 workflow_validation。每个进程运行独立的 SimPy 时钟。虚拟时间只受请求间隔、服务需求、队列竞争和通信事件影响。
- simulator/workload.py 的 workflow_requests 按外部到达顺序预抽五维需求。SeedSequence 键为 [seed, 2, scenario, rep, stream]，流 0 生成到达，1 至 5 生成相应节点服务。拓扑不进入键，同场景同重复共享请求到达与需求。代码按块抽样，背景流量长度可以因两种工作流的完成时间而不同。
- simulator/workflow.py 的 simulate_workflow 维护五个 Agent，每类独立共享 FCFS 队列。每次调用复用 Agent.serve，先释放资源才进入传播、下一阶段或同步。每个父请求有自己的 _Request 和子进程，按行号标识父请求，以（行号，节点列号）标识一次访问。跨运行时再加场景、拓扑和重复号。相同虚拟时刻按 SimPy 事件顺序处理。
- link_delays 可接收统一秒数，也可在 Python 中传入完整的边名到秒数的字典，例如 Planner->Search。串行四条边，并行六条边。并行工具返回边包含到 Summary 侧的传输，屏障本身无服务时间。实验 YAML 统一使用同一延迟，方便与解析基准比较。
- WorkflowTrace.visits 的 arrival、start、finish 和需求 demand 均为 N×5 矩阵，固定列序 Planner、Search、Code、Data、Summary。并行额外保存 N×3 的 returned。只按父请求行进行汇合，不按完成先后拼接。
- workflow_metrics 按进入系统的时刻选父请求时延样本，各节点则按抵达该节点的时刻选样。系统在途数按父请求占用时间积分。节点忙实例和排队积分复用阶段 1。短窗没有某站新到达时，仍统计该站吞吐和占用，基于到达的均值和分位数记为缺失。

## 同步与跨窗算法

~~~text
对按时间排序的输入，推进到下一个到达时刻 a
    若 a ≥ 观测窗末且所有窗末前到达的父请求均已完成，则停止接纳
    创建父请求，记录其是否需要追踪
    在独立进程中执行 Planner
    若并行，为当前父请求同时启动三个子进程
        各子进程先传播，再申请对应资源，服务并释放，最后传播返回
        等待本请求三个结果全部抵达
    若串行，逐边传播并依次执行各工具，最后传播至 Summary
    执行一次 Summary，完成后更新待追踪计数
输入结束后完成已接纳的任务，时间积分与吞吐只统计原窗口
~~~

当后到请求通过空闲实例超越较早请求时，直接在窗末停止输入会低估前者对后者造成的下游竞争。测试中请求 0 在 0 s 到达、11 s 抵达 Summary。请求 1 在窗末 2 s 到达，经第二个 Code 实例于 4 s 抵达 Summary，服务至 16 s。请求 0 因而在 17 s 完成，若删去请求 1 则会在 12 s 完成。该算例见 tests/test_workflow.py。

独立核查器按拓扑重建到达时刻，每站依到达排序，用最小堆重算 FCFS 开始和结束。并行取三个重算返回时刻的逐行最大值作为 Summary 到达。对连续随机到达实验，每站排序与调度共约 $O(N\log N+N\log c_i)$，轨迹空间 $O(5N)$。人工同时到达用确定性测试检查事件次序，随机核查器按父编号稳定打破并列，不用于任意同刻事件。
