# 版本记录 (VERSION.md)

本文件记录 `ai-project-delivery` skill 与项目整体的版本演进历史。版本号遵循 [Semantic Versioning](https://semver.org/) 规范:MAJOR.MINOR.PATCH。

## 版本号规则

- **MAJOR**:不兼容的方法论结构调整,或 skill 触发逻辑变化
- **MINOR**:新增 references 文档、新增 scripts 工具、扩展触发场景
- **PATCH**:bug 修复、文本润色、引用修正、文档小补

---

## v1.5.0 (2026-06-12) — 当前版本

### 新增

- **`scripts/priority_quickpick_v3.py`** — 6 维推荐器(在 v2 基础上增加"团队 AI 能力")
  - 第 6 维(团队 AI 能力)是"链路调节器"非"象限调节器"
  - 低团队能力 → L3/L4 降级为 L2(避免 Agent 工具调用的高运维)
  - 中等团队能力 → L4 降级为 L3(避免多智能体编排)
  - 高团队能力:无调整
  - 输出"3 维基础 → v2 硬约束 → v3 团队能力调节"三段式对比
- **`scripts/export_report.py`** — HTML 报告导出工具
  - 接收任意 CLI 工具的 `--json-output` 结果
  - 自动检测类型(score_quadrant/architecture_picker/quickpick v1-v3)
  - 单文件 HTML(零依赖,无 JS 框架)
  - 内置打印样式(`window.print()` → PDF)
  - 响应式布局(桌面/移动)
- **`scripts_lib/`** — 独立 pip 包(`pip install -e .` 即可外部使用)
  - `pyproject.toml` (PEP 621 标准)
  - `src/ai_delivery_lib/` 标准包结构(包名 `ai-delivery-lib`)
  - README 包含从 skill 内部库到独立包的迁移说明
  - 与 `scripts/lib/` 双形态共存(skill 内部用 scripts/lib,外部用户用 scripts_lib)
- **`references/industry-templates.md`** — 行业模板独立参考
  - 从 SKILL.md Phase 1 段拆分(7 行业 × 4 列表格)
  - SKILL.md 主体瘦身 90 行(从 384 → 307)
  - 主体只留索引+速查表,详细表格按需加载

### 优化

- SKILL.md Phase 1 段从 7 行业详细表格精简为索引+速查表
- SKILL.md 资源目录新增 priority_quickpick_v3 和 export_report
- lib 改造为"双形态"(scripts/lib 内部 + scripts_lib 外部),打破内外部壁垒

### 文档

- README.md 同步 v1.5.0
- 新增 scripts_lib/README.md(独立 pip 包使用文档)
- VERSION.md 同步 v1.5.0

### 测试覆盖

- ✅ v3 全部高(无调整)
- ✅ v3 团队能力低(L3 → L2 降级)
- ✅ v3 团队能力中(L4 → L3 降级,本例无 L4 所以无变化)
- ✅ v3 中文/英文输入
- ✅ v3 JSON 输出(字段 ASCII)
- ✅ v3 全部低(都低 → watch)
- ✅ export_report:CLI → JSON → HTML 端到端
- ✅ export_report:自动检测 5 种输入类型
- ✅ export_report:HTML 包含中文/数字/表格/CSS
- ✅ pip 包:PYTHONPATH=src import 成功,所有函数可调用
- ✅ 全部 7 个 Python 脚本语法编译通过

---

## v1.4.0 (2026-06-12) — 历史版本

### 新增

- **`scripts/priority_quickpick_v2.py`** — 5 维推荐器(含数据敏感度/合规硬约束)
  - 在 v1 的 3 维基础上增加 ④ 数据敏感度 + ⑤ 合规要求
  - 设计哲学:硬约束 > 软打分
    - 合规要求高 → 直接"等待观望"(合规是硬门槛)
    - 数据敏感度高 → 至多"战略孵化"(必须私有化+数据脱敏)
    - 其他情况 → 退化为 v1 的 3 维决策
  - 自动给出"3 维基础推荐"和"5 维最终推荐"对比 + 降级原因
  - 复用 lib.scoring(QUADRANTS/LANE_ORDER)和 lib.architecture(LAYERS)
- **SKILL.md Phase 1 "按行业的 AI 场景识别模板"**
  - 7 个 B 端常见行业(金融/医疗/制造/零售/教育/政务/物流)
  - 每个行业 1 表格:业务链路 × 典型痛点 × AI 能力映射 × 候选场景
  - 每个行业附:合规要求、数据敏感度、建议链路
  - Claude 在 Phase 1 引导时可直接对照表格提问用户
  - 跨行业场景(如智能客服、生产计划)可复用专项示例文档

### 修复

- `priority_quickpick_v2.py` 修复 JSON 输出字段名拼写问题
  - 原 `recommended_arch`(含中文字符) → 修正为 `recommended_arch`
  - 与其他 ASCII 字段名保持一致,便于二次开发 JSON 解析

### 文档

- SKILL.md 资源目录新增 priority_quickpick_v2
- README.md 工具使用示例新增 v2 调用
- README.md 资源清单新增 v2 一行
- VERSION.md 同步 v1.4.0

### 测试覆盖

- ✅ 5 维输入(中英文双语)
- ✅ 无硬约束场景(等价 v1)
- ✅ 数据敏感度高强刹车(fast_land → incubate 降级)
- ✅ 合规要求高硬刹车(任意 → watch 降级)
- ✅ 双重硬约束(数据敏感 + 合规都高)
- ✅ 3 维基础 vs 5 维最终对比展示
- ✅ JSON 输出(字段名全部 ASCII)
- ✅ 参数错误处理(无效枚举值)

---

## v1.3.0 (2026-06-12) — 历史版本

### 新增

- **`scripts/priority_quickpick.py`** — 极简版 3 问快速推荐器(场景入口)
  - 只需 3 个业务问题(紧迫度/预算/就绪度),27 种组合全覆盖
  - 内置决策矩阵:同时给出推荐象限 + 链路层级 + 下一步行动
  - 中英文输入兼容(高/中/低,大/中/小)
  - JSON 输出模式便于二次开发
- **`scripts/lib/` 共享计算层**
  - `scoring.py` — 7 指标评分核心(compute/determine_quadrant),被 2 个 CLI 复用
  - `architecture.py` — L1-L4 链路推荐核心(pick_layer/recommend),被 2 个 CLI 复用
- **`references/customer-service-example.md`** — 第三专项场景
  - 智能客服(典型 L2/L3,对话交互类),与合同审查(L2)、生产计划(L3-L4)互补
  - 覆盖 L1-L4 全层级典型案例
  - 包含高频问题分类、转人工触发条件、KPI 体系(月度自助率)
  - 8 项可复用模式(转人工规则/工具集设计/情绪识别等)

### 重构(架构层面)

- **scripts 拆分**:从"CLI 内含全部逻辑" → "lib/ 共享层 + CLI 薄壳"
  - score_quadrant.py:从 225 行(原) → 112 行(新),逻辑委托给 lib.scoring
  - architecture_picker.py:从 237 行(原) → 95 行(新),逻辑委托给 lib.architecture
  - 复用率:lib.scoring 同时被 score_quadrant + priority_quickpick 引用
  - 复用率:lib.architecture 同时被 architecture_picker + priority_quickpick 引用
  - 净代码量减少,但可读性、可测试性、可扩展性大幅提升

### 优化

- **SKILL.md "你的工作方式"段**:新增"模糊用户优先调用 quickpick"指引
- **SKILL.md 资源目录**:新增 lib/ 段说明,scripts 段按"先 quickpick → score → picker"排序
- **README.md 目录结构**:更新 lib/ 子目录
- **README.md 工具使用示例**:新增 priority_quickpick 调用示例
- **README.md 资源清单**:新增 3 行(quickpick + 2 个 lib)

### 文档

- VERSION.md 同步 v1.3.0
- 未来规划:替换 v1.3.0 候选为 v1.4.0 候选

### 测试覆盖

- ✅ scripts/lib/scoring.py 语法 + 可被 CLI 引用
- ✅ scripts/lib/architecture.py 语法 + 可被 CLI 引用
- ✅ 拆分后 score_quadrant.py 回归(原 L1-L4 场景结果一致)
- ✅ 拆分后 architecture_picker.py 回归(原 4 种象限结果一致)
- ✅ priority_quickpick 中文输入(高/中/低,大/中/小)
- ✅ priority_quickpick 英文输入(high/medium/low,large/medium/small)
- ✅ priority_quickpick 27 种组合全覆盖
- ✅ JSON 输出模式(3 个工具)
- ✅ 参数错误处理(无效枚举值拒绝)

---

## v1.2.0 (2026-06-12) — 历史版本

### 新增

- **`scripts/architecture_picker.py`** — 工程链路层级 L1-L4 推荐器(Phase 3 使用)
  - 交互式问答:3 个 yes/no(知识检索/工具调用/多智能体)
  - 命令行直接传参:`--need-knowledge yes --need-tools yes --need-multi-agent no`
  - JSON 输出模式,便于二次开发
  - 决策路径可视化 + 升级路径建议
- **`references/bad-case-taxonomy.md`** — Bad Case 分类与修复动作表
  - 3 大维度(输入质量/知识覆盖/模型能力)× 9 个类别
  - 每个类别含:症状→根因→修复动作映射
  - 优先级矩阵、季度复盘 SOP、Bad Case 记录单模板
- **`references/production-planning-example.md`** — 第二专项场景(多约束调度类)
  - 与合同审查(内容理解类)互补,覆盖方法论另一极
  - 4 Agent 分工协作架构(订单解析/约束建模/排产求解/异常调度)
  - 排产效果评估 6 项指标 + 数据脱敏规则

### 优化

- **SKILL.md Phase 3 增强**:
  - 新增"链路层级选择辅助工具"段,引用 `architecture_picker.py`
  - 模型选型三步法扩展为"5 类核心能力需求 + 3 层评测 + 性能×成本矩阵"
  - 链路选择辅助工具段让 L1-L4 选择从"经验判断"变为"决策树式"
- **SKILL.md 资源目录**:
  - references 段新增 bad-case-taxonomy.md 和 production-planning-example.md
  - scripts 段新增 architecture_picker.py

### 修复

- `architecture_picker.py` 修复 rationale 文案 bug(原版 L3 场景错误显示"不需业务知识")
  - 重构为"列出不需要的能力"模式,准确反映场景

### 文档

- README.md 同步更新:目录结构、工具使用示例、资源清单
- VERSION.md 同步更新(本文档)

### 测试覆盖

- ✅ L1 场景(公众号文案生成)
- ✅ L2 场景(合同审查,需知识)
- ✅ L3 场景(智能客服,需知识+工具)
- ✅ L4 场景(生产计划,需知识+工具+多智能体)
- ✅ JSON 输出模式
- ✅ 参数错误处理(yes/no 解析)
- ✅ rationale 文案准确性

---

## v1.1.0 (2026-06-12) — 历史版本

### 新增

- **`scripts/score_quadrant.py`** — 7 指标评分计算与四象限判定器(Phase 2 使用)
  - 支持单场景、批量 CSV、JSON 三种输入模式
  - 支持自定义价值/成熟度阈值
  - 内置评分范围校验(1-5 星)和参数错误提示
  - 表格化输出,易于阅读

### 优化

- **SKILL.md description 触发器** 扩展,新增 5+ 触发短语:
  - "AI 工程化落地""企业 AI 转型""智能体项目实施"
  - "AI 项目如何立项""哪个 AI 场景先做"
  - 补充了完整的"不适用"边界
- **Phase 2 主体** 增加 `scripts/score_quadrant.py` 调用指引
- **资源目录** 新增 `scripts/` 说明小节

### 修复

- 修复 SKILL.md 中"小步快跑"行存在的隐藏 ESC 控制字符(`\x1b`)
- SKILL.md 末尾追加 scripts 段与 references 段并列展示

### 文档

- 新增项目级 `README.md`(使用说明、目录结构、快速开始)
- 新增项目级 `VERSION.md`(本文档)

### 测试覆盖

- ✅ 快速落地象限(智能客服 30 分)
- ✅ 战略孵化象限(AI 战略决策 22 分)
- ✅ 适时应用象限(智能排产 22 分)
- ✅ 等待观望象限(智能问答应答 12 分)
- ✅ 参数错误(评分数量不足)
- ✅ 评分越界(>5)
- ✅ 批量 CSV 模式
- ✅ JSON 输出模式

---

## v1.0.0 (2026-06-11) — 初版

### 包含

- `SKILL.md` — 5 阶段(Phase 1-5)方法论主体,包含:
  - Phase 1:场景识别(业务+AI / AI+业务 双驱动)
  - Phase 2:7 指标评估 + 四象限分类
  - Phase 3:工程链路四层模型(L1-L4) + 模型选型 + 算力规划
  - Phase 4:五阶段落地实施(场景驱动 → 基础准备 → 模型训练 → Agent 开发 → 运营)
  - Phase 5:运营迭代三维度(模型/知识/算力)
- `references/evaluation-matrix.md` — 7 指标详细评分标准(1-5 星)
- `references/delivery-artifacts.md` — 5 阶段交付物清单 + 5 个质量门禁 + Bad Case 三维迭代机制
- `references/contract-review-example.md` — 合同审查场景完整示例(5 子场景 + 12 类审查条款 + 红黄绿三级风险 + 三梯队谈判策略)
- 3 个工作流示例(企业从零开始 / 候选场景排序 / 合同审查专项)

### 触发器

- "AI 项目落地""大模型交付""AI 场景识别""AI 场景评估"
- "AI 项目实施""AI 工程化落地""大模型项目交付"
- "AI 落地方法论""AI 场景优先级排序""AI 项目从 0 到 1 落地"
- "大模型项目实施步骤""帮我做 AI 项目落地""AI 项目怎么交付"
- "大模型怎么落地""AI 场景怎么选""帮我评估 AI 场景优先级"

---

## 未来规划

### v1.6.0 候选

- 行业模板扩展:加能源/法律/物流 3 个行业
- `export_report.py` 增强:支持 Markdown 输出 + 多场景汇总页
- 给 priority_quickpick_v3 加 CSV 批量模式(沿用 score_quadrant 的 batch 模式)
- pip 包发布到 PyPI(或公司内网 pypiserver)
- 给 lib/ 加单元测试(覆盖象限判定、维度调节等核心逻辑)
- 增加 `scripts/diff_scenarios.py` — 对比 2 个场景的评分/推荐差异

### v2.0.0 候选(Major)

- 拆分为多 skill 家族:
  - `ai-scenario-discovery` (Phase 1)
  - `ai-scenario-evaluation` (Phase 2)
  - `ai-architecture-design` (Phase 3)
  - `ai-delivery-execution` (Phase 4)
  - `ai-operations-iteration` (Phase 5)
- 提供跨 phase 的工作流编排模板
