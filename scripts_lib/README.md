# ai-delivery-lib

`ai-project-delivery` skill 的共享评分与推荐核心库。

> 7 指标评分、四象限判定、L1-L4 架构推荐 — 业务逻辑核心,可被多个 CLI 工具复用。

## 安装

### 作为 skill 内部库(默认)

无需安装。skill 的 CLI 脚本 `scripts/score_quadrant.py` 等会通过 `sys.path` 自动加载 `scripts/lib/`。

### 作为独立 Python 包(新)

```bash
# 从 ai-project-delivery 项目根目录
cd scripts_lib
pip install -e .

# 然后任意 Python 代码:
from ai_delivery_lib import compute, recommend, ScoreResult, ArchDecision
```

## 模块

### `ai_delivery_lib.scoring`

7 指标评分核心逻辑(无 CLI 依赖):

```python
from ai_delivery_lib.scoring import compute, ScoreResult

result: ScoreResult = compute(
    name="智能客服",
    scores={
        "strategic": 4, "benefit": 5, "scope": 5,
        "data": 4, "tech": 4, "org": 4, "industry": 4
    }
)
print(result.quadrant_label)  # "快速落地"
print(result.suggested_action)
```

### `ai_delivery_lib.architecture`

L1-L4 工程链路层级推荐:

```python
from ai_delivery_lib.architecture import recommend, ArchDecision

decision: ArchDecision = recommend(
    name="智能客服MVP",
    need_knowledge=True,
    need_tools=True,
    need_multi_agent=False
)
print(decision.recommended_name)  # "L3 单智能体(Agent)"
```

## 与 skill CLI 的关系

| 路径 | 用途 |
|---|---|
| `scripts/lib/scoring.py` | skill 内部共享,CLI 直接 import |
| `src/ai_delivery_lib/scoring.py` | pip 独立安装后的外部 import |
| `pyproject.toml` | 描述如何构建/安装这个包 |

两个位置的 `scoring.py` 内容相同,互为 symlink-free 副本(由打包工具维护一致性)。

## 设计原则

- **零依赖**:只用 Python 标准库,可部署到任何环境
- **dataclass 优先**:输入输出都是 dataclass,易测试、易序列化
- **决策可解释**:每个推荐都附 `rationale`/`decision_path`,不黑盒
- **可扩展**:新增维度/象限,只需修改 `QUADRANTS`/`LAYERS` 字典

## 版本历史

- **1.5.0** (2026-06-12): 拆分为独立 pip 包,新增 priority_quickpick_v3 支持
- **1.4.0**: priority_quickpick_v2 含硬约束
- **1.3.0**: 首次按 lib/CLI 拆分
- **1.0.0**: 初版(直接在 skill 内的 CLI 中)
