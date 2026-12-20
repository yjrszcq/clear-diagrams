# 流程图计划

复制最接近的可执行示例。选 [kmeans.json](kmeans.json) 画单循环，选 [density.json](density.json) 画侧支汇回与外层循环，选 [flow.json](flow.json) 画多结果、返修和并行任务。

顶层使用 `{"type":"flow","filename":"dbscan_cluster_expansion_flow.svg","title":"DBSCAN 如何扩展簇","steps":[...]}`。按本次内容重写 filename，规则见 [文件命名](../SKILL.md#文件命名)。图名和可选的 desc 是 SVG 无障碍说明。可选 note 显示在图底。steps 的上下顺序就是主线顺序。

- 普通节点只需 title。可选 detail、color。color 可用 white、gray、teal、purple、coral、red。需要被其他连线指向时加唯一 id。
- decision 为 true 时使用菱形，只写一个简短问题。next 是向下一节点的出线文字。loop 直接沿左侧回到较早的 id，例如 `{"title":"还要重试？","decision":true,"loop":{"when":"是","to":"send"},"next":"否"}`。aside 是节点右边的简短旁注，可交代内部循环。
- left 或 right 是同一行的侧节点，包含 when 和普通节点字段。默认到此结束。加 to 汇入后续主线节点，加 back 回到前面的节点，二选一。可加 return_label 标记返回动作。示例为 `"right":{"when":"否","title":"补全资料","back":"check","return_label":"重新提交","color":"coral"}`。同一侧、同一段高度只容纳一条绕线。中间不要插入同侧节点或分栏。
- 并排多列用一个独立的 `{"branches":[{"steps":[{"title":"核对正文"}]},{"steps":[{"title":"检查配图"}]}]}`。每列至少一个普通节点，按行对齐。前面需要一个主线节点，后面若有主线节点就会自动汇合。若前面是判断，每列用 when 标明互斥条件，前面不写 next。若部分路径终止、部分继续，不要用自动汇合，可改为侧节点。
- 标签尽量用短词，解释放进框内。上游已经说明的内容无需在副标题重复。较长的专有名词允许在自然边界加入 JSON 换行符。脚本按文字估宽，复杂文本仍需预览。

## 空间与连线

- 顶层 layout 默认为 auto。纯串行流程从 7 步起比较单列和多列折返的实测尺寸、文字换行、转折次数、末行空位与模块切换。可用 vertical 固定纵向，或 wrap 只比较折返候选。见 [馆藏数字化](library_digitization_workflow.json)。带判断和回路的图保留主线，复杂布局改用 [网格](grid.md)。
- 分支对象可加 relation。普通并行和有条件的分支默认 parallel，一条主线分发，汇回时只有一个箭头。只有明确比较两三种方案时，才标记 comparison，例如 [检索方法对照](document_search_method_comparison.json)。独立资料汇入同一步用网格的 inputs。见 [选线规则](grid.md#选线规则)。
- 在普通主线节点加 `"boundary":"信任边界"`，会在下一条竖向连接处画带右端标签的横向虚线。用 `"divider":"进入在线阶段"` 画实线。分界位于两个普通主线节点之间。见 [双信任边界](prompt_sanitization_boundary_flow.json)。
- 要把一段连续的局部流程嵌入主线，用 `{"panel":"阶段标题","steps":[...]}`，步骤在虚线框内横向顺排。见 [出版前复核](manuscript_quality_review_pipeline.json)。没有因果关系的补充流程放到 footer。
- 普通节点的 line 控制下一条竖线，loop 的 line 控制回路，侧节点的 line 控制水平连接，return_line 控制反馈或汇入线。独立侧输入可用 incoming 为 true。更多细节见 [视觉表达](presentation.md)。
