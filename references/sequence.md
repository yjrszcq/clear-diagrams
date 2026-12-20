# 时序图计划

复制 [sequence.json](sequence.json)。顶层 type 为 sequence，必填 filename、title、actors、events。按本次内容重写 filename，例如 `manuscript_revision_sequence.svg`，规则见 [文件命名](../SKILL.md#文件命名)。title 和可选的 desc 供屏幕阅读器使用。note 可在图底补充前提。默认只给消息编号，可用 `"numbered":false` 关闭。

actors 按从左到右的顺序列出至少两个参与者，每个有唯一 id、title，可选 detail、color。角色配色可选 white、gray、purple、teal、coral、red。本地处理默认继承所在角色的配色。

events 按时间顺序排列，每项选择一种形式。

| 含义 | JSON |
| --- | --- |
| 发送消息 | `{"from":"app","to":"service","text":"请求订单明细"}` |
| 返回结果 | `{"from":"service","to":"app","text":"返回订单明细","reply":true}` |
| 角色内部动作 | `{"at":"service","title":"读取订单","detail":"按订单号查询"}` |
| 阶段标题 | `{"phase":"确认订单"}` |
| 分组或循环 | `{"frame":"逐项核验，直到清单为空","events":[{"at":"service","title":"核对下一项"}]}` |

## 选择分组方式

按情境使用以下三种模式。分组只描述交互阶段，不改变参与者或消息顺序。

- **不分组**。短而连续的一次请求直接写 events，保持白底。见 [校样确认](manuscript_proof_approval_sequence.json)。
- **虚线框**。一次循环、重试、可选片段或需要强调范围的局部交互，使用 `"group_style":"dashed"`。标题简明说明范围或退出条件。见 [返修循环](sequence.json)。
- **浅灰底**。连续多个阶段或多轮交互，使用 `"group_style":"gray"`。每个阶段用一条浅灰色背景，标题居中，阶段之间留白。见 [并行核稿](editorial_parallel_review_sequence.json)。

分组事件写成 `{"group":"第 1 轮 · 核对原文","events":[...]}`。顶层 group_style 可取 dashed、gray、none。none 隐去标题与外框，保留全部交互。组内可加 style 单独指定。若标题含关键条件，切换为 none 时将条件移入消息、caption 或 note。旧写法 frame 与 band 分别固定为虚线框和灰底。

## 复杂交互

- 消息的 from、to 和本地操作的 at 都引用 actor id。顶层 numbered 默认为 true，只编号消息。用 false 关闭编号，或用 "all" 将串行的本地动作一起编号。
- `{"parallel":[{"at":"a","title":"检查正文"},{"at":"b","title":"检查配图"}]}` 同一行排列独立本地处理。在一条消息上加 `"alongside":{"at":"c","title":"等待结果"}`，可使用消息经过范围外的空闲列。仅在原文说明同时发生时并排。
- `{"end":"service"}` 提前结束该角色生命线。结束后不可再收发消息。用 `{"caption":"双方已确认"}` 添加说明。用 line 设置个别箭头颜色。角色标题可带 detail 说明职责。
- 交互箭头始终水平，时间从上到下。先考虑调整角色顺序，让频繁交互的角色相邻。消息写动作和关键对象，较长字段放入处理框或图注。长序列自动缩短垂直间隔。超过阅读范围时按完整轮次拆图，并保持角色顺序。
