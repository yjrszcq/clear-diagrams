# 图序使用指南

[English](guide.md) | 简体中文 · [项目首页](../../README_CN.md) · [Agent 安装说明（英文）](../../INSTALL.md)

[安装](#安装) · [使用示例](#使用示例) · [绘图与导出](#绘图与导出) · [内容规划](#图序如何规划内容) · [布局](#布局与视觉表达) · [修改](#输出与修改) · [验收](#验收)

## 安装

安装需要 Bash 和 Python 3.9+。远程下载还需要 `curl`。脚本只复制技能指令、渲染器、参考资料、示例计划和许可证。它不会安装 PNG 依赖或修改 Shell 配置。

### 交互菜单

在仓库根目录运行 `bash install.sh`，也可使用[首页的在线命令](../../README_CN.md#安装)。输入编号或目标名，用空格或逗号多选，例如 `2,3`。随后选 `1` 安装到用户目录，选 `2` 安装到当前项目。连续两次回车默认选 `shared` 和 `user`。选择 `custom` 时单独输入技能父目录。管道模式从终端读取选择，无终端的 Agent 和 CI 应显式传入目标。

### 参数式安装

以下命令独立使用。请将占位路径替换为实际目录。

```bash
bash install.sh --list
bash install.sh --help
bash install.sh --harness codex,claude --scope user --dry-run
bash install.sh --harness codex,claude --scope user
bash install.sh --harness shared --project "/path/to/project"
bash install.sh --skills-dir "/path/to/skills" --source .
```

- `--harness` 接受逗号分隔的目标名，也可重复传入。脚本对解析到同一目录的目标只安装一次。只传目标时默认 `--scope user`。
- `--scope project` 默认使用当前工作目录。`--project PATH` 指定已有项目根目录并启用项目范围，不能搭配 `--scope user`。
- `--skills-dir PATH` 直接指定技能父目录，可独立使用，或搭配单个目标。路径末尾无需加 `clear-diagrams`。
- `--dry-run` 只预览目录，不下载、不写入，也不校验源文件。用 `--list` 查看目标，用 `--help` 查看参数。

### 目标目录

表中均为父目录，脚本会在其下创建 `clear-diagrams/`。环境变量设置后优先于用户级默认值。项目路径相对于项目根目录。请根据 Agent 实际扫描的位置选择，避免重复加载。

| 目标 | 用户默认目录 | 用户自定义目录 | 项目目录 |
| --- | --- | --- | --- |
| `shared` | `~/.agents/skills` | — | `.agents/skills` |
| `claude` | `~/.claude/skills` | `$CLAUDE_CONFIG_DIR/skills` | `.claude/skills` |
| `codex` | `~/.codex/skills` | `$CODEX_HOME/skills` | `.codex/skills` |
| `pi` | `~/.pi/agent/skills` | `$PI_CODING_AGENT_DIR/skills` | `.pi/skills` |
| `ohmypi` | `~/.omp/agent/skills` | — | `.omp/skills` |
| `antigravity` | `~/.gemini/config/skills` | — | `.agents/skills` |
| `cursor` | `~/.cursor/skills` | — | `.cursor/skills` |
| `deepseek` | `~/.dsh/skills` | `$DSH_HOME/skills` | `.dsh/skills` |
| `gemini` | `~/.gemini/skills` | — | `.gemini/skills` |
| `opencode` | `~/.config/opencode/skills` | `$XDG_CONFIG_HOME/opencode/skills` | `.opencode/skills` |

### 安装来源与版本

在仓库中执行脚本时默认从脚本旁的 `SKILL.md` 所在目录安装。通过管道运行或脚本旁没有技能文件时，默认从 GitHub 下载 `main`。用 `--source PATH` 指定本地源码离线安装，或用 `--ref REF` 强制下载分支、标签或提交。二者互斥。

要固定版本，请在新建的临时目录执行下列命令，把 `main` 换成包含安装脚本的完整提交哈希，让安装脚本和技能文件使用同一版本。

```bash
ref=main
curl -fsSL "https://raw.githubusercontent.com/yjrszcq/clear-diagrams/$ref/install.sh" -o install-clear-diagrams.sh &&
  bash install-clear-diagrams.sh --harness codex --ref "$ref"
```

### 更新与恢复

用新版本重新运行同一目标的命令。文件相同则跳过。内容变化时，脚本先检查新副本，再把旧目录连同本地修改移到 `${XDG_STATE_HOME:-$HOME/.local/state}/clear-diagrams-installer/backups/` 下，打印实际路径。新副本不会自动合并旧修改。切换失败时尝试恢复原目录。多个目标各自独立。

若检测到符号链接目标、Git 工作副本或不相关的非空目录，脚本会停止。核实路径和原目录内容后再操作。安装完成后重新加载技能或重启 Agent。验证、手动安装与恢复见 [Agent 安装说明（英文）](../../INSTALL.md)。

## 同一段需求，两张图回答不同的问题

> 用户在报表页面申请导出。导出服务检查权限，无权限就拒绝。有权限时，服务创建任务并把编号返回页面，再派发给后台。页面凭编号查询进度。后台完成后把结果上报给服务。页面查询到成功时显示下载链接，失败时显示原因。

这里最容易误解的是 **拿到任务编号时，文件可能还没生成**。图序会根据读者的问题，决定这条事实应该出现在哪里。

### 流程图 · 什么时候能下载报表？

流程图保留两个决定去向的条件。无权限时没有任务，生成失败时已经有了任务，但没有文件可供下载。把两种情况都缩写成“导出失败”，读者就无法知道下一步该排查哪里。

![导出流程中的权限、受理、生成与下载](../images/report_export_workflow.svg)

[查看流程图 JSON](../../references/examples/flow/report_export_workflow.json)

### 时序图 · 页面怎样得知文件已生成？

下面选取一次成功的导出。第一次查询时文件仍在生成，第二次才取得链接。后台向服务上报结果，页面向服务查询结果。图中两次查询是一次可能的经过，实际次数取决于处理进度。

![报表页面、导出服务和后台任务之间的一次交互](../images/report_export_polling_sequence.svg)

[查看时序图 JSON](../../references/examples/sequence/report_export_polling_sequence.json)

## 使用示例

以下提示词可在 Codex 中使用。其他 Agent 按各自的技能调用方式指定 `clear-diagrams`。

**解释算法**

> 用 $clear-diagrams 给第一次接触这个算法的人画流程图。重点解释每轮固定什么、更新什么、何时退出。保留原文的停止条件。

**梳理一次交互**

> 用 $clear-diagrams 画一次导出报表的成功时序。第一次查询仍在处理，第二次查询成功。区分受理、生成完成和页面得知结果三个时刻。

**先看规划**

> 用 $clear-diagrams 先规划这段需求，暂不出图。列出读者问题、主线、分支出口和准备合并的细节，再举一个容易误读的反例。

## 绘图与导出

已有 JSON 时可直接出图。下列命令在仓库根目录执行。Python 3.9 及以上版本仅用标准库即可生成 SVG 和源码。PNG 另需 Node.js 与 sharp、rsvg-convert 或 CairoSVG 中的任一种，中文显示还需要可用的中文字体。

```sh
# 先用仓库自带的示例生成一张 SVG
python3 scripts/render.py references/examples/flow/report_export_workflow.json --formats svg --out-dir outputs

# 导出 SVG、2 倍分辨率 PNG、JSON 和 Python 源码
python3 scripts/render.py references/examples/sequence/report_export_polling_sequence.json --out-dir outputs

# 单独导出 3 倍分辨率 PNG
python3 scripts/render.py references/examples/flow/kmeans.json --formats png --scale 3 --out-dir outputs
```

直接打开 SVG 时，图形会随窗口等比缩放并居中显示。`viewBox` 确定图形的宽高比和 PNG 导出的基准尺寸。

只需矢量图和源码时，使用 `--formats svg,source`，即可在没有 PNG 转换工具的环境中生成 SVG、JSON 和 Python。默认格式为 `svg,png,source`。`--scale` 设置 PNG 像素倍率，取正整数，默认值为 2。省略 `--out-dir` 时输出到计划所在目录。若只想写入一个指定文件，在计划路径后直接传入以 `.svg` 或 `.png` 结尾的路径，与 `--out-dir` 互斥。

在 JSON 中用 `theme` 选择主题，可设为 `auto`（默认）、`light` 或 `dark`。默认 SVG 背景透明，配色跟随查看器，PNG 使用白底浅色主题。设置 `"background":"dark"` 可让两种格式都使用深色背景，设置 `"background":"transparent"` 可让 PNG 也保留透明背景。详见[配色与主题](../../references/guides/presentation.md)。

### 五个可编辑的例子

| 读者的问题 | 绘图计划 | 布局方法 |
| --- | --- | --- |
| 下一步做什么？ | [四步流程](../../references/examples/flow/diagram_design_steps.json) | 两到四个短步骤优先横排，文字过长时改用纵排。 |
| 什么情况需要重查？ | [数据判断](../../references/examples/flow/data_quality_check.json) | 简单重查写在侧框内，需要明确返回位置时画回路。 |
| 哪些模块属于服务器？ | [嵌套结构](../../references/examples/structure/server_login_structure.json) | 用 `parts` 表示包含关系，只有明确存在交互时才在对应层设置 `connected`。 |
| 水往哪里流？ | [分层示意图](../../references/examples/schematic/water_heater_section.json) | 描述分层、进出口和流向，脚本把标注排在同一侧。 |
| 谁收到登录结果？ | [登录时序图](../../references/examples/sequence/user_login_sequence.json) | 每条消息都有文字，实线表示请求，虚线表示回复。 |

时序图每个场景以三四个参与者、八条以内的消息为宜。保留关键交互，过长时可按完整轮次拆图。详见[时序图](../../references/guides/sequence.md)和[结构图与分层示意图](../../references/guides/illustrations.md)。

在 `references/examples/` 下，`flow/` 存放主线与分支流程，`grid/` 存放网格与泳道图，`sequence/` 存放时序图。复制相近的 JSON，改写 `filename`、标题、节点和关系。脚本读取结构化计划，理解原文和选择内容的工作由 Agent 完成。

## 图序如何规划内容

先写下读者的问题，再用一句话回答。试着删掉一个步骤，如果读者仍能解释关键变化、判断条件和最终结果，就可以合并或省略它。用同样的句式写同级动作，给陌生读者十秒钟，看他能否复述主线。

规划的起点是读者看完能回答的问题。下面是从材料到可渲染计划的六个步骤，完整判据和案例见 [内容规划方法](../../references/guides/planning.md)。

| 步骤 | 要做的判断 | 报表导出示例 |
| --- | --- | --- |
| 1. 确定问题 | 谁看、看完要做什么、场景到哪里结束 | 业务人员判断能否下载，开发者追踪页面如何得到链接 |
| 2. 还原事实 | 谁在什么条件下做了什么，之后哪个状态改变 | 提交成功只产生任务编号 |
| 3. 提炼机制 | 哪些细节可合并，哪些状态一旦删除就会误导 | 合并创建和返回编号，保留后台完成这一独立事件 |
| 4. 组织关系 | 是顺序、互斥、并行、独立输入、循环还是对照 | 权限不足提前结束，查询可重复 |
| 5. 编写节点 | 标题能否单独复述，副标题补充了什么 | 主标题写“创建任务并返回编号”，副标题说明文件尚未就绪 |
| 6. 用反例验收 | 改变一个条件，图上的结果是否仍符合材料 | 已有编号但生成失败时，不能出现下载链接 |

### 如何控制详略

- **概览**保留关键状态、决定去向的条件和各个结果。比如 [DBSCAN](../../references/examples/flow/density.json) 保留外层选点回路，把内层队列处理概括成“扩展簇”，同时写明“直到队列为空”。
- **原理讲解**保留每步改变了什么。比如 [K-means](../../references/examples/flow/kmeans.json) 的分配是“固定中心，调整分组”，更新是“固定分组，调整中心”。
- **实现或排错**展开读者需要复现的局部过程。比如追查重复提交时，必须区分“重查原任务”和“创建新任务”，并保留实际重试条件。
- **材料未说明的内容**保留其不确定性。需要用具体场景解释时明确标成示例，避免凭常识补出阈值、接口、重试次数或兜底机制。

## 布局与视觉表达

| 你要表达的关系 | 适用方式 | 可直接修改的计划 |
| --- | --- | --- |
| 判断、例外、返修和汇合 | 主线向下，回路绕外侧 | [审稿发布](../../references/examples/flow/flow.json) |
| 纯串行步骤较多 | 比较单列和折行布局，减少孤立的末行 | [馆藏数字化](../../references/examples/flow/library_digitization_workflow.json) |
| 多路工作共同完成 | 共享一条入口，汇合后只留一个出口箭头 | [并行复核](../../references/examples/grid/document_review_parallel_checks.json) |
| 两种方法对照或多份资料汇入 | 标明 comparison 或 inputs，由脚本在空间合适时使用斜线 | [检索方法对照](../../references/examples/flow/document_search_method_comparison.json) · [三路输入](../../references/examples/grid/document_revision_source_inputs.json) |
| 不同模块与辅助路径 | 模块统一配色，自动生成图例，虚线区分旁路 | [多模块裁决](../../references/examples/grid/agent_request_review_modules.json) |
| 跨角色、阶段和信任域 | 泳道、阶段分隔线、带标签的边界 | [离线与在线](../../references/examples/grid/document_search_offline_online_workflow.json) · [信任边界](../../references/examples/flow/prompt_sanitization_boundary_flow.json) |
| 解释局部过程或数值 | 带标题的横向子流程、反馈线、独立算例 | [出版复核](../../references/examples/flow/manuscript_quality_review_pipeline.json) · [计数反馈](../../references/examples/flow/safe_cam_merge_feedback_flow.json) |

时序图中，角色颜色表示谁负责，背景分组表示交互范围。短场景可用[不分组](../../references/examples/sequence/manuscript_proof_approval_sequence.json)，局部循环用[虚线框](../../references/examples/sequence/sequence.json)，多轮交互用[浅灰分区](../../references/examples/sequence/editorial_parallel_review_sequence.json)。切换样式时要保留消息顺序和必要条件。

纯串行流程默认由 `auto` 比较布局。折行时，若配色变化恰好对应每一处换行，下一阶段从左侧开始。也可用 `"layout":"row-major"` 让每行都从左到右读，或用 `"layout":"snake"` 让连续步骤在行尾就近衔接。分支和循环保留原有走向。

网格分组、结构图容器和时序图的 `group` 可以用 `style` 选择实线框 `solid`、虚线框 `dashed`、底色 `shaded` 或无框 `none`。无框时仅结构图保留容器标题。时序图也可以用顶层 `group_style` 统一设置。若线型另有含义，可用 `"line_legend":[{"color":"gray","dashed":true,"label":"仅供参考"}]` 在模块图例后追加说明。

### 右上角编号

同一项检查可以对应多个阶段，一个阶段也可以同时涉及多项检查。在矩形节点里写 `"badges":[1,2]`，两个圆形角标就会按顺序排在右上边线上。下图中，复核排版稿时要同时检查事实和版式。编号与下方的检查项目一一对应。

![稿件复核的单角标、双角标与圆形图例](../images/manuscript_review_badges.svg)

[查看示例 JSON](../../references/examples/flow/manuscript_review_badges.json) · [角标参数（英文）](../../references/guides/presentation.md#corner-badges)

角标文字保持 12 px，较宽的编号会自动扩展为胶囊形。默认角标为紫色，用 `"badge_color":"teal"` 可改为青绿色。自定义图例中加入 `{"badge":true,"color":"purple","label":"检查编号"}` 即可显示同色圆形。时序图的参与者和本地操作框也支持角标，消息仍按发生顺序单独编号。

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

用 `title` 标明主题，用 `desc` 说明关键选择和结果，让读者不看颜色也能理解图意。运行 `--check` 只输出 JSON 报告，不写入文件。缺少描述会提示警告，检查失败会返回非零退出码。自动主题会分别检查浅色和深色下文字与背景的对比度，目标至少为 4.5∶1。

```bash
python3 scripts/render.py references/examples/flow/kmeans.json --check --width-mm 170 --min-pt 8
```

这里按 170 毫米成图宽度和 8 磅最小字号验收，实际数值以投稿要求为准。只查屏幕显示时可省略两个印刷参数。固定印刷宽度后，增加 PNG 倍率不会让字变大。用 `"theme":"grayscale"` 在计划副本上生成灰度校样，按最终尺寸核对标签、线型与图注。透明背景的对比度检查采用参考底色，嵌入文档后还需复查。

脚本可以检查字段、引用、文字范围和部分连线冲突。它无法判断需求本身是否正确，也无法代替对实际成图的检查。交付前重点核对三件事。

1. 只读标题能否复述主线，第一次看图的人能否区分关键状态？
2. 沿正常、失败、跳过和重复路径各走一遍，结果是否符合原文？时序图中的接收方何时才知道结果？
3. 在目标尺寸下看 SVG 和 PNG，是否有文字被截断、线条歧义、模块颜色漂移或过多留白？

需要调整 Agent 的规划行为时，从 [SKILL.md](../../SKILL.md) 和 [内容规划方法](../../references/guides/planning.md) 开始。需要调整几何布局或导出行为时，查看 [scripts/render.py](../../scripts/render.py)。

## 许可证

图序采用 [MIT 许可证](../../LICENSE)。
