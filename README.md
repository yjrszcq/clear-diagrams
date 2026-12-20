# 图序 · clear-diagrams

图序是一个绘制流程图和时序图的 Agent Skill。你可以给它一段业务需求、一篇论文、一份代码或一张难读的旧图。Agent 负责找出读者关心的问题，提炼步骤、条件和交互。Python 脚本负责布局、文字换行、连线、配色和导出。

[快速开始](#快速开始) · [内容规划方法](references/planning.md) · [流程图格式](references/flow.md) · [时序图格式](references/sequence.md) · [复杂布局](references/grid.md) · [配色与图例](references/presentation.md)

## 同一段需求，两张图回答不同的问题

> 用户在报表页面申请导出。导出服务检查权限，无权限就拒绝。有权限时，服务创建任务并把编号返回页面，再派发给后台。页面凭编号查询进度。后台完成后把结果上报给服务。页面查询到成功时显示下载链接，失败时显示原因。

这里最容易误解的是 **拿到任务编号时，文件可能还没生成**。图序会根据读者的问题，决定这条事实应该出现在哪里。

### 流程图 · 什么时候能下载报表？

流程图保留两个决定去向的条件。无权限时没有任务，生成失败时已经有了任务，但没有文件可供下载。把两种情况都缩写成“导出失败”，读者就无法知道下一步该排查哪里。

![导出流程中的权限、受理、生成与下载](docs/report_export_workflow.svg)

[查看流程图 JSON](references/report_export_workflow.json)

### 时序图 · 页面怎样得知文件已生成？

下面选取一次成功的导出。第一次查询时文件仍在生成，第二次才取得链接。后台向服务上报结果，页面向服务查询结果。图中两次查询是一次可能的经过，实际次数取决于处理进度。

![报表页面、导出服务和后台任务之间的一次交互](docs/report_export_polling_sequence.svg)

[查看时序图 JSON](references/report_export_polling_sequence.json)

## 快速开始

### 在 Codex 里使用

将包含 [SKILL.md](SKILL.md) 的整个 `clear-diagrams` 目录放在 Codex 技能目录下，默认位置为 `~/.codex/skills/clear-diagrams/`。使用自定义 `CODEX_HOME` 时，位置为 `$CODEX_HOME/skills/clear-diagrams/`。如果已安装，可直接在对话中调用。

**解释算法**

> 用 $clear-diagrams 给第一次接触这个算法的人画流程图。重点解释每轮固定什么、更新什么、何时退出。保留原文的停止条件。

**梳理一次交互**

> 用 $clear-diagrams 画一次导出报表的成功时序。第一次查询仍在处理，第二次查询成功。区分受理、生成完成和页面得知结果三个时刻。

**先看规划**

> 用 $clear-diagrams 先规划这段需求，暂不出图。列出读者问题、主线、分支出口和准备合并的细节，再举一个容易误读的反例。

### 直接运行绘图脚本

已有 JSON 时可直接出图。下列命令在仓库根目录执行。Python 3.9 及以上版本仅用标准库即可生成 SVG 和源码。PNG 另需 Node.js 与 sharp、rsvg-convert 或 CairoSVG 中的任一种，中文显示还需要可用的中文字体。

```sh
# 先用仓库自带的示例生成一张 SVG
python3 scripts/render.py references/report_export_workflow.json --formats svg --out-dir outputs

# 导出 SVG、2 倍分辨率 PNG、JSON 和 Python 源码
python3 scripts/render.py references/report_export_polling_sequence.json --out-dir outputs

# 单独导出 3 倍分辨率 PNG
python3 scripts/render.py references/kmeans.json --formats png --scale 3 --out-dir outputs
```

修改自己的图时，复制相近的 JSON，改写 `filename`、标题、节点和关系。脚本读取结构化计划，理解原文和选择内容的工作由 Agent 完成。

## 图序如何规划内容

规划的起点是读者看完能回答的问题。下面是从材料到可渲染计划的六个步骤，完整判据和案例见 [内容规划方法](references/planning.md)。

| 步骤 | 要做的判断 | 报表导出示例 |
| --- | --- | --- |
| 1. 确定问题 | 谁看、看完要做什么、场景到哪里结束 | 业务人员判断能否下载，开发者追踪页面如何得到链接 |
| 2. 还原事实 | 谁在什么条件下做了什么，之后哪个状态改变 | 提交成功只产生任务编号 |
| 3. 提炼机制 | 哪些细节可合并，哪些状态一旦删除就会误导 | 合并创建和返回编号，保留后台完成这一独立事件 |
| 4. 组织关系 | 是顺序、互斥、并行、独立输入、循环还是对照 | 权限不足提前结束，查询可重复 |
| 5. 编写节点 | 标题能否单独复述，副标题补充了什么 | 主标题写“创建任务并返回编号”，副标题说明文件尚未就绪 |
| 6. 用反例验收 | 改变一个条件，图上的结果是否仍符合材料 | 已有编号但生成失败时，不能出现下载链接 |

### 如何控制详略

- **概览**保留关键状态、决定去向的条件和各个结果。比如 [DBSCAN](references/density.json) 保留外层选点回路，把内层队列处理概括成“扩展簇”，同时写明“直到队列为空”。
- **原理讲解**保留每步改变了什么。比如 [K-means](references/kmeans.json) 的分配是“固定中心，调整分组”，更新是“固定分组，调整中心”。
- **实现或排错**展开读者需要复现的局部过程。比如追查重复提交时，必须区分“重查原任务”和“创建新任务”，并保留实际重试条件。
- **材料未说明的内容**保留其不确定性。需要用具体场景解释时明确标成示例，避免凭常识补出阈值、接口、重试次数或兜底机制。

## 布局与视觉表达

| 你要表达的关系 | 适用方式 | 可直接修改的计划 |
| --- | --- | --- |
| 判断、例外、返修和汇合 | 主线向下，回路绕外侧 | [审稿发布](references/flow.json) |
| 纯串行步骤较多 | 比较单列和折行布局，减少孤立的末行 | [馆藏数字化](references/library_digitization_workflow.json) |
| 多路工作共同完成 | 共享一条入口，汇合后只留一个出口箭头 | [并行复核](references/document_review_parallel_checks.json) |
| 两种方法对照或多份资料汇入 | 标明 comparison 或 inputs，由脚本在空间合适时使用斜线 | [检索方法对照](references/document_search_method_comparison.json) · [三路输入](references/document_revision_source_inputs.json) |
| 不同模块与辅助路径 | 模块统一配色，自动生成图例，虚线区分旁路 | [多模块裁决](references/agent_request_review_modules.json) |
| 跨角色、阶段和信任域 | 泳道、阶段分隔线、带标签的边界 | [离线与在线](references/document_search_offline_online_workflow.json) · [信任边界](references/prompt_sanitization_boundary_flow.json) |
| 解释局部过程或数值 | 带标题的横向子流程、反馈线、独立算例 | [出版复核](references/manuscript_quality_review_pipeline.json) · [计数反馈](references/safe_cam_merge_feedback_flow.json) |

时序图中，角色颜色表示谁负责，背景分组表示交互范围。短场景可用[连续白底](references/manuscript_proof_approval_sequence.json)，局部循环用[虚线框](references/sequence.json)，多轮交互用[浅灰分区](references/editorial_parallel_review_sequence.json)。切换样式时要保留消息顺序和必要条件。

## 输出与修改

同一张图的文件共用英文小写主名，通常按“主题、具体过程、用途”命名。以 `report_export_workflow` 为例。

| 文件 | 用途 |
| --- | --- |
| `report_export_workflow.svg` | 可缩放的矢量图，可编辑文字和图形 |
| `report_export_workflow.png` | 适合插入文档、幻灯片或聊天消息 |
| `report_export_workflow.json` | 内容源文件，修改流程、条件、角色和文案 |
| `report_export_workflow.py` | 完整的绘图脚本，修改渲染行为或独立重绘 |

将同名 JSON 和 Python 文件放在一起。编辑 JSON 后，在所在目录运行 `python3 report_export_workflow.py` 即可重绘，无需安装技能。若只需 SVG，在命令后加 `--formats svg`。

通过 `--out-dir` 自动命名时，内容一致就复用，修订版按整组文件递增为 `_v2`、`_v3`。显式指定单个输出文件路径会直接写入该文件。手工改动 SVG 不会同步到 JSON，后续需要重绘时应把改动保留在源文件中。

## 验收

脚本可以检查字段、引用、文字范围和部分连线冲突。它无法判断需求本身是否正确，也无法代替对实际成图的检查。交付前重点核对三件事。

1. 只读标题能否复述主线，第一次看图的人能否区分关键状态？
2. 沿正常、失败、跳过和重复路径各走一遍，结果是否符合原文？时序图中的接收方何时才知道结果？
3. 在目标尺寸下看 SVG 和 PNG，是否有文字被截断、线条歧义、模块颜色漂移或过多留白？

需要调整 Agent 的规划行为时，从 [SKILL.md](SKILL.md) 和 [内容规划方法](references/planning.md) 开始。需要调整几何布局或导出行为时，查看 [scripts/render.py](scripts/render.py)。

## 许可证

图序采用 [MIT 许可证](LICENSE)。
