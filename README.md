# AI 项目落地交付方法论

> 企业级大模型项目从 0 到 1 落地的完整方法论与配套工具集。

本仓库封装了一个 Claude Skill —— **`ai-project-delivery`**,将分散在各行业大模型项目落地交付实践中的方法论固化为可复用、可触发、可工具化的资产。

## 项目结构

```
ai-project-delivery/
├── README.md                                  # 本文件(项目使用说明)
├── VERSION.md                                 # 版本记录
└── .claude/
    └── skills/
        └── ai-project-delivery/               # Skill 主目录
            ├── SKILL.md                       # Skill 主体(Phase 1-5 方法论)
            ├── references/                    # 按需加载的参考文档
            │   ├── evaluation-matrix.md       # 7 指标详细评分标准
            │   ├── delivery-artifacts.md      # 交付物清单 + 质量门禁
            │   ├── contract-review-example.md # 合同审查场景全流程示例(L2)
            │   ├── production-planning-example.md # 生产计划场景示例(L3-L4)
            │   ├── customer-service-example.md  # 智能客服场景示例(L2-L3)
            │   └── bad-case-taxonomy.md       # Bad Case 分类与修复动作表
            └── scripts/                       # 可执行工具
                ├── lib/                       # 共享计算层(无 CLI 依赖)
                │   ├── scoring.py            #   7 指标评分核心
                │   └── architecture.py       #   L1-L4 链路推荐核心
                ├── priority_quickpick.py     # 极简 3 问快速推荐(场景入口)
                ├── priority_quickpick_v2.py  # 5 维推荐器(含数据/合规硬约束)
                ├── score_quadrant.py          # 7 指标评分 → 四象限判定
                └── architecture_picker.py     # 工程链路层级 L1-L4 推荐
```

## 适用场景

当你需要**做以下事情之一**时,Claude 会自动加载此 skill:

- 企业 AI 转型从零起步
- 识别 AI 落地场景 / 排序候选场景
- 评估 AI 场景优先级(7 指标 + 四象限)
- 设计 AI 工程架构(从 L1 Prompt 到 L4 多智能体)
- 实施五阶段交付(场景驱动 → 基础准备 → 模型训练 → Agent 开发 → 运营)
- 合同审查、生产计划优化等专项场景落地

## 不适用场景

- 纯技术选型咨询(模型 API 对比、向量库选型)
- 代码开发、Debug、Bug 修复
- 非 AI 类的项目管理
- 模型算法本身的研究与训练

## 核心方法论:五阶段闭环

| Phase | 名称 | 目标 | 关键产出 |
|---|---|---|---|
| **Phase 1** | AI 场景识别 | 从业务/AI 双驱动找出 10-30 个候选场景 | 场景长清单 |
| **Phase 2** | 场景评估与优先级排序 | 7 指标打分,映射到四象限,确定第一波 | 象限分类 + 落地顺序 |
| **Phase 3** | AI 工程架构设计 | 简单原则逐层升级,确定链路层级 | 架构方案 + 选型决策 |
| **Phase 4** | 五阶段落地实施 | 场景驱动 → 基础准备 → 模型训练 → Agent 开发 → 运营 | 5 大交付物体系 |
| **Phase 5** | AI 应用运营迭代 | 模型/知识/算力三维迭代 | 持续运营 SOP |

**关键决策点**: 每个 Phase 结束都有"确认门"——用户确认方向后再推进,避免选错场景浪费数月。

## 快速使用

### 方式 1:在 Claude 中直接触发

向 Claude 提出包含下列关键词的请求,skill 会自动激活:

> "帮我做 AI 项目落地""AI 项目怎么交付""大模型怎么落地""AI 场景怎么选""帮我评估 AI 场景优先级""AI 项目如何立项""哪个 AI 场景先做"

### 方式 2:手动调用工具脚本

即使不通过 Claude,也可直接使用评分和架构推荐工具:

```bash
# === 极简 3 问快速推荐(场景入口)===
python3 .claude/skills/ai-project-delivery/scripts/priority_quickpick.py \
  --name "智能客服MVP" --urgency 高 --budget 大 --readiness 高

# === 5 维推荐器(含数据敏感度/合规硬约束)===
python3 .claude/skills/ai-project-delivery/scripts/priority_quickpick_v2.py \
  --name "金融信贷AI" --urgency 高 --budget 大 --readiness 高 \
  --data-sensitivity 高 --compliance 高
# 输出: 触发合规硬约束 → 直接 watch(合规是硬门槛)

# === 7 指标评分(Phase 2)===
# 单场景评估
python3 .claude/skills/ai-project-delivery/scripts/score_quadrant.py \
  --scores "4,5,5,4,4,4,4" --name "智能客服"

# 批量评估(从 CSV)
python3 .claude/skills/ai-project-delivery/scripts/score_quadrant.py --batch scenarios.csv

# JSON 输出(用于二次开发)
python3 .claude/skills/ai-project-delivery/scripts/score_quadrant.py \
  --json '{"strategic":4,"benefit":5,"scope":5,"data":4,"tech":4,"org":4,"industry":4}' \
  --name "智能客服" --json-output

# === 工程链路层级推荐(Phase 3)===
python3 .claude/skills/ai-project-delivery/scripts/architecture_picker.py \
  --name "智能客服" --need-knowledge yes --need-tools yes --need-multi-agent no
```

**评分顺序**(逗号分隔 7 个数字,1-5 星):

| # | 维度 | 指标 |
|---|---|---|
| 1 | 价值 | AI 战略契合度 |
| 2 | 价值 | 业务收益(提效/降本) |
| 3 | 价值 | 业务影响规模 |
| 4 | 成熟度 | 数据可用性 |
| 5 | 成熟度 | 技术成熟度 |
| 6 | 成熟度 | 组织流程适配度 |
| 7 | 成熟度 | 行业案例成熟度 |

## 三个工作流示例

### 示例 A:企业 AI 转型从零开始

```
用户: "我们公司想搞 AI 转型,但不知道从哪下手"
Claude: 进入 Phase 1 → 引导业务链路梳理 → 输出 20+ 候选场景
       → Phase 2 → 7 指标评估 → 输出四象限图
       → 用户确认"快速落地"场景 → Phase 3+4 → 8 周交付首个场景
```

### 示例 B:已有候选场景需要排序

```
用户: "我们有 5 个 AI 场景候选,帮我排个序"
Claude: 跳过 Phase 1,直接 Phase 2 → 对 5 个场景逐项打 7 指标
       → 调用 score_quadrant.py 批量计算 → 输出四象限 + 落地顺序
```

### 示例 C:合同审查专项落地

```
用户: "帮我们做法务合同审查的 AI 项目"
Claude: 加载 contract-review-example.md 专项参考
       → 按 5 阶段推进(快速筛查 + 深度审查 + 合同对比 + NDA 快筛 + 法条速查)
       → 关键决策点确认:P0 场景、12 类条款范围、技术选型
```

## 评估框架(7 指标 + 四象限)

| 象限 | 价值 | 成熟度 | 建议 | 落地周期 |
|---|---|---|---|---|
| **快速落地** | 高 | 高 | 优先做 | 6-8 周 |
| **战略孵化** | 高 | 低 | 尝试验证 | 3 个月 |
| **适时应用** | 低 | 高 | 控制投入,择机 | 持续观察 |
| **等待观望** | 低 | 低 | 长期关注 | 季度复评 |

详细评分标准见 [`references/evaluation-matrix.md`](./.claude/skills/ai-project-delivery/references/evaluation-matrix.md)。

## 资源清单

| 类型 | 文件 | 用途 |
|---|---|---|
| 主文档 | `SKILL.md` | Claude 加载时读取,5 阶段方法论 |
| 参考 | `references/evaluation-matrix.md` | 7 指标 1-5 星详细评分标准 |
| 参考 | `references/delivery-artifacts.md` | 各阶段交付物清单 + 5 个质量门禁 |
| 参考 | `references/contract-review-example.md` | 合同审查场景全流程落地步骤(内容理解类,L2) |
| 参考 | `references/production-planning-example.md` | 生产计划场景全流程(多约束调度类,L3-L4) |
| 参考 | `references/customer-service-example.md` | 智能客服场景全流程(对话交互类,L2-L3) |
| 参考 | `references/bad-case-taxonomy.md` | Bad Case 分类与修复动作表(Phase 5 运营) |
| 工具 | `scripts/priority_quickpick.py` | 极简 3 问快速推荐(场景入口) |
| 工具 | `scripts/priority_quickpick_v2.py` | 5 维推荐器(含数据敏感度/合规硬约束) |
| 工具 | `scripts/score_quadrant.py` | 7 指标评分 → 四象限自动判定 |
| 工具 | `scripts/architecture_picker.py` | 工程链路层级 L1-L4 推荐(决策树式) |
| 库 | `scripts/lib/scoring.py` | 7 指标评分核心逻辑(被 CLI 复用) |
| 库 | `scripts/lib/architecture.py` | L1-L4 链路推荐核心逻辑(被 CLI 复用) |

## 安装与分发

### 安装到 Claude Code

```bash
# 整个项目可作为 Claude 项目根目录
cd /Users/wangzheng/Downloads/ai-project-delivery
claude .

# 或只把 skill 软链到全局
ln -s $(pwd)/.claude/skills/ai-project-delivery ~/.claude/skills/ai-project-delivery
```

### 打包成 .skill 文件

```bash
# 使用 skill-creator 的打包脚本
python3 ~/.claude/skills/skill-creator/scripts/package_skill.py \
  .claude/skills/ai-project-delivery
```

## 版本

见 [`VERSION.md`](./VERSION.md)。当前最新: **v1.5.0**。

## 贡献

- 反馈问题:在企业实践中遇到方法论不适用、工具报错等情况,记录场景与具体步骤
- 提交改进:扩展 references 文档(其他专项场景)、新增 scripts 工具(其他阶段的可工具化部分)

## 许可

本项目方法论源自企业 AI 项目落地交付实践,可用于内部培训与项目实施参考。
