# 模块、图例与说明

两种图共用这些顶层选项。颜色可选 white、gray、teal、purple、coral、red。尽量只使用有意义的类别。

- modules 定义全图角色与颜色。例如 `"modules":{"io":{"color":"gray","label":"输入与执行"},"review":{"color":"purple","label":"审查模型"}}`。节点、参与者、本地处理或示例卡片以 `"module":"review"` 引用，省略 color。默认按定义顺序自动生成居中图例。多图共用相同映射，未出现的角色不必列出。
- `"legend":false` 隐去图例。自定义图例使用 `"legend":[{"color":"teal","label":"本地处理"},{"color":"purple","line":true,"dashed":true,"label":"计数反馈"}]`。长图例会折行。节点设置 dashed 为 true 表示虚线轮廓，例如只提供建议的旁路。
- `"line":{"color":"purple","dashed":true,"arrow":true}` 表示带箭头的紫色虚线。仅表示关联时把 arrow 设为 false。线型和模块配色分开定义。主执行链尽量保持灰色实线，避免让旁路看起来像必经步骤。
- note 是全图的一段说明。footer 是按顺序排列的补充内容，可混排短句、带标题的并排例子和独立子流程。图例位于最后。例子写成 `{"title":"两组参数","cards":[{"title":"方案甲","detail":"参数 0.1"},{"title":"方案乙","detail":"参数 0.2"}]}`。示例之间不会画箭头。见 [计数反馈与参数举例](safe_cam_merge_feedback_flow.json)。
- footer 中的 `{"panel":"独立校验","steps":[{"title":"取样"},{"title":"复核"}]}` 只连框内步骤。若整个框是主流程的一步，把该对象放在 steps 内。区分“下一步”和“补充验证”。
