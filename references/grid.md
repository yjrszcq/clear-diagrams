# 多输入、分组和泳道

使用 type 为 flow 的计划。以 rows 和 links 代替 steps。适用于多来源汇合、多模块依赖、横向处理、独立旁路、上下行折返。只写逻辑行列，不指定像素坐标。

- rows 每一项是一行节点。每个节点带唯一 id 和 title，可带 detail、module 或 color。用 null 留一格空位，span 指定横跨列数，tall 指定跨行数，后续行对应位置照常用 null 占位。跨行节点用 center 为 true 保持标准高度并在跨行区域居中。见 [两路横向比较](manuscript_revision_comparison.json)。
- links 为连线列表。直接连接写 `["a","b"]`，带标注用 `{"from":"a","to":"b","label":"同意"}`。可加 line 控制线型。不要用没有流程意义的箭头连接示例。
- 用 `{"from":"a","to":["b","c"]}` 共享一个入口，用 `{"from":["b","c"],"to":"d"}` 共享一个出口。将并列节点放在同一行。相邻行同源或同目标的普通无标签连接也会自动合并。独立裁决依据需要分开的箭头时用 separate 为 true。见 [多模块裁决](agent_request_review_modules.json)。
- 顶层 groups 指定局部虚线框，例 `[{"title":"自动检查","members":["b","c"]}]`。框包围成员的最小矩形范围，避免把无关节点放进去。见 [分组与共同出口](document_review_parallel_checks.json)。
- 顶层 lanes 从左至右写各泳道标题和列数。例 `[{"title":"客户端","span":2},{"title":"服务端"}]`。行可改写为 `{"phase":"在线阶段","divider":true,"cells":[...]}`，第二行起可加实线 divider，或使用带名字的虚线 boundary。见 [离线准备与在线查询](document_search_offline_online_workflow.json)。

## 选线规则

1. 同列上下、同行左右优先直连。普通分发与汇合采用共享横线。每条分支只在进入目标时画箭头，汇合后只有一个箭头指向下一步。
2. 仅在语义为 comparison（对照）或 inputs（独立资料汇入）时考虑斜线。inputs 放在多对一的列表连接上，见 [三种独立来源](document_revision_source_inputs.json)。并行处理完成后进入下一阶段仍用 parallel。
3. 脚本只在两三路、端点齐整、端口有间距、不穿框、上下相隔 28–64 单位且横向偏移不大于纵向间距的 9 倍且不超过 300 时采用短直连。中间端口对齐时保持垂直。分组、泳道、边界、障碍物或空间不足时用正交连接。数字是本脚本的排版参数。相同计划的选线不依赖随机数。时序消息、旁路与回路均不使用斜线。
4. 单独的跨列依赖优先直连，再选较短、少折且不穿节点的路线。必要时用 route 指定 hv、vh、hvh、vhv（水平 h、垂直 v）或外侧 left、right、top、bottom。路径重叠、箭头端点过近时调整节点顺序、空列或共享连接。预览检查横竖交叉和标签是否有歧义。
