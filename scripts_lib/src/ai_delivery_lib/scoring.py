"""
7 指标评分核心逻辑(纯计算,无 CLI 依赖)

被 score_quadrant.py / priority_quickpick.py 等多个 CLI 复用。
"""
from dataclasses import dataclass


# 7 项指标定义(3 价值 + 4 成熟度)
VALUE_KEYS = ["strategic", "benefit", "scope"]
MATURITY_KEYS = ["data", "tech", "org", "industry"]
ALL_KEYS = VALUE_KEYS + MATURITY_KEYS

VALUE_LABELS = {
    "strategic": "AI战略契合度",
    "benefit":   "业务收益(提效/降本)",
    "scope":     "业务影响规模",
}
MATURITY_LABELS = {
    "data":     "数据可用性",
    "tech":     "技术成熟度",
    "org":      "组织流程适配度",
    "industry": "行业案例成熟度",
}

# 四象限定义
QUADRANTS = {
    "fast_land": {"name": "快速落地",   "action": "优先做,6-8周交付,建立信心"},
    "incubate":  {"name": "战略孵化",   "action": "尝试验证,3个月试点,探索建设"},
    "timely":    {"name": "适时应用",   "action": "控制投入,择机建设,等业务需求"},
    "watch":     {"name": "等待观望",   "action": "长期关注,季度复评,静待时机"},
}

# 落地波次映射
LANE_ORDER = {
    "fast_land": 1,
    "incubate":  2,
    "timely":    3,
    "watch":     4,
}


@dataclass
class ScoreResult:
    """7 指标评分结果"""
    name: str | None
    scores: dict
    total: int
    value_sum: int
    maturity_sum: int
    quadrant: str
    quadrant_label: str
    suggested_action: str
    lane: int


class ScoringError(ValueError):
    """评分参数或计算错误"""


def validate_scores(scores: dict) -> None:
    """校验评分范围 1-5"""
    for k, v in scores.items():
        if k not in ALL_KEYS:
            raise ScoringError(f"未知指标: {k},允许: {ALL_KEYS}")
        if not isinstance(v, int) or v < 1 or v > 5:
            raise ScoringError(f"评分 {k}={v} 非法,必须是 1-5 之间的整数")


def determine_quadrant(total: int, value_sum: int, maturity_sum: int,
                       value_threshold: int = 12, maturity_threshold: int = 13) -> str:
    """根据评分映射到四象限"""
    high_value = value_sum >= value_threshold
    high_maturity = maturity_sum >= maturity_threshold
    if high_value and high_maturity:
        return "fast_land"
    if high_value and not high_maturity:
        return "incubate"
    if not high_value and high_maturity:
        return "timely"
    return "watch"


def compute(name: str | None, scores: dict,
            value_threshold: int = 12, maturity_threshold: int = 13) -> ScoreResult:
    """计算总分、价值/成熟度分组、象限结论、波次"""
    validate_scores(scores)
    value_sum = sum(scores[k] for k in VALUE_KEYS)
    maturity_sum = sum(scores[k] for k in MATURITY_KEYS)
    total = value_sum + maturity_sum
    qk = determine_quadrant(total, value_sum, maturity_sum, value_threshold, maturity_threshold)
    q = QUADRANTS[qk]
    return ScoreResult(
        name=name,
        scores=scores,
        total=total,
        value_sum=value_sum,
        maturity_sum=maturity_sum,
        quadrant=qk,
        quadrant_label=q["name"],
        suggested_action=q["action"],
        lane=LANE_ORDER[qk],
    )


def parse_score_seq(raw: str) -> dict:
    """解析 '4,5,5,4,4,4,4' 顺序(战略,收益,范围,数据,技术,组织,行业)"""
    parts = [p.strip() for p in raw.split(",") if p.strip()]
    if len(parts) != 7:
        raise ScoringError(
            f"需要7个评分,得到{len(parts)}个。顺序: {ALL_KEYS}"
        )
    try:
        return {k: int(p) for k, p in zip(ALL_KEYS, parts)}
    except ValueError as e:
        raise ScoringError(f"评分必须为整数,解析失败: {e}")
