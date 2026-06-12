#!/usr/bin/env python3
"""
极简版优先级推荐器 — ai-project-delivery skill

只需回答 2-3 个业务问题,即可快速给出"做不做/怎么做"的建议。
适合:用户没时间答 7 指标问卷、第一次接触方法论、需要快速对齐时。

核心 3 题:
  1. 业务紧迫度(高/中/低)
  2. 投入预算(大/中/小)
  3. 技术就绪度(高/中/低)

输出:推荐象限 + 链路层级 + 一句话理由 + 后续深入建议
"""
import argparse
import json
import sys
from dataclasses import dataclass, asdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from lib.scoring import QUADRANTS, LANE_ORDER
from lib.architecture import LAYERS


# 3 维度的语义化选项
URGENCY = {"high": "高", "medium": "中", "low": "低"}
BUDGET = {"large": "大", "medium": "中", "small": "小"}
READINESS = {"high": "高", "medium": "中", "low": "低"}


@dataclass
class QuickPickResult:
    name: str | None
    urgency: str
    budget: str
    readiness: str
    recommended_quadrant: str
    recommended_quadrant_label: str
    recommended_arch: str
    recommended_arch_label: str
    lane: int
    confidence: str  # "high" / "medium" / "low"
    one_liner: str
    next_step: str
    deep_dive_hint: str


# 决策矩阵:把 3 维业务问题映射到象限 + 链路
# 规则:
#   - 紧迫度+预算都高 + 就绪度不低 → 快速落地 + L3
#   - 紧迫度高/预算大 + 就绪度低 → 战略孵化 + L2
#   - 紧迫度低/预算大 + 就绪度高 → 适时应用 + L2
#   - 都低 → 等待观望 + L1
DECISION_MATRIX = {
    # (urgency, budget, readiness) -> (quadrant, arch, confidence, next_step)
    ("high",   "large",  "high"):   ("fast_land", "L3", "high",
                                     "立即启动 6-8 周 MVP,先做最简版本试水"),
    ("high",   "large",  "medium"): ("incubate",  "L2", "medium",
                                     "3 个月试点,先做 RAG 验证知识基础,再补 Agent 能力"),
    ("high",   "large",  "low"):    ("incubate",  "L2", "low",
                                     "3-6 个月探索,优先补技术就绪度(数据/工具)"),
    ("high",   "medium", "high"):   ("fast_land", "L3", "medium",
                                     "6-10 周 MVP,控制范围,聚焦最高价值子场景"),
    ("high",   "medium", "medium"): ("fast_land", "L2", "low",
                                     "8 周试运行,优先做 L2 RAG 解决知识问答,后续再扩"),
    ("high",   "medium", "low"):    ("incubate",  "L2", "low",
                                     "暂缓,先花 1 个月补数据/技术就绪度"),
    ("high",   "small",  "high"):   ("fast_land", "L2", "medium",
                                     "4-6 周最小化方案,用开源模型+API 调用控制成本"),
    ("high",   "small",  "medium"): ("timely",    "L2", "low",
                                     "暂缓 1 个季度,等业务预算到位或技术更成熟"),
    ("high",   "small",  "low"):    ("watch",     "L1", "low",
                                     "本季度不动,转用通用工具(Copilot 等)满足临时需求"),
    ("medium", "large",  "high"):   ("fast_land", "L3", "high",
                                     "6-8 周启动,推荐 P0 子场景,稳健推进"),
    ("medium", "large",  "medium"): ("incubate",  "L2", "high",
                                     "3 个月试点,选 1 个标杆场景验证"),
    ("medium", "large",  "low"):    ("incubate",  "L2", "medium",
                                     "3-6 个月探索,补足数据/技术就绪度是前提"),
    ("medium", "medium", "high"):   ("fast_land", "L2", "high",
                                     "6-8 周 P0 场景,先做轻量级 RAG"),
    ("medium", "medium", "medium"): ("incubate",  "L2", "medium",
                                     "3 个月验证,先小范围试点"),
    ("medium", "medium", "low"):    ("watch",     "L1", "medium",
                                     "暂缓 2 个季度,先补基础"),
    ("medium", "small",  "high"):   ("timely",    "L2", "medium",
                                     "排期下季度,先做 2-3 周 POC 验证"),
    ("medium", "small",  "medium"): ("timely",    "L1", "low",
                                     "暂缓,先用通用工具满足"),
    ("medium", "small",  "low"):    ("watch",     "L1", "medium",
                                     "本年不动,关注技术成熟度"),
    ("low",    "large",  "high"):   ("timely",    "L3", "high",
                                     "排期下季度,等业务提出需求时启动"),
    ("low",    "large",  "medium"): ("timely",    "L2", "medium",
                                     "排期下季度,先做好知识库准备工作"),
    ("low",    "large",  "low"):    ("watch",     "L1", "medium",
                                     "长期关注,等数据/技术就绪"),
    ("low",    "medium", "high"):   ("timely",    "L2", "medium",
                                     "排期下季度,等业务需求触发"),
    ("low",    "medium", "medium"): ("watch",     "L1", "medium",
                                     "本年不动,持续观察"),
    ("low",    "medium", "low"):    ("watch",     "L1", "high",
                                     "长期观望,优先级低"),
    ("low",    "small",  "high"):   ("watch",     "L2", "medium",
                                     "关注但不动,等业务或预算变化"),
    ("low",    "small",  "medium"): ("watch",     "L1", "high",
                                     "本年不动"),
    ("low",    "small",  "low"):    ("watch",     "L1", "high",
                                     "明确不做,等价值或技术就绪度提升"),
}


def quickpick(name: str | None, urgency: str, budget: str, readiness: str) -> QuickPickResult:
    """根据 3 维度推荐"""
    key = (urgency, budget, readiness)
    if key not in DECISION_MATRIX:
        raise ValueError(f"未知组合: {key}")

    quad, arch, conf, next_step = DECISION_MATRIX[key]
    q = QUADRANTS[quad]
    a = LAYERS[arch]

    one_liner = (
        f"业务{URGENCY[urgency]}紧迫、{BUDGET[budget]}投入、{READINESS[readiness]}就绪度 → "
        f"推荐【{q['name']}象限 + {a['name']}】"
    )

    deep_dive_hint = (
        f"如需更精细判断,建议进一步:\n"
        f"  1. 用 score_quadrant.py 答 7 项指标(5 分钟)\n"
        f"  2. 用 architecture_picker.py 答 3 项特征(1 分钟)\n"
        f"  3. 评估完成后再回到本方法论的 Phase 3/4"
    )

    return QuickPickResult(
        name=name,
        urgency=URGENCY[urgency],
        budget=BUDGET[budget],
        readiness=READINESS[readiness],
        recommended_quadrant=quad,
        recommended_quadrant_label=q["name"],
        recommended_arch=arch,
        recommended_arch_label=a["name"],
        lane=LANE_ORDER[quad],
        confidence=conf,
        one_liner=one_liner,
        next_step=next_step,
        deep_dive_hint=deep_dive_hint,
    )


def format_table(r: QuickPickResult) -> str:
    lines = []
    title = f"快速推荐: {r.name}" if r.name else "快速推荐"
    lines.append(f"\n{'='*70}")
    lines.append(f"  {title}")
    lines.append(f"{'='*70}")

    lines.append("\n【业务输入】")
    lines.append(f"  业务紧迫度:     {r.urgency}")
    lines.append(f"  投入预算:       {r.budget}")
    lines.append(f"  技术就绪度:     {r.readiness}")
    lines.append(f"  置信度:         {r.confidence}")

    lines.append(f"\n【推荐结果】")
    lines.append(f"  象限: 【{r.recommended_quadrant_label}】(第{r.lane}波)")
    lines.append(f"  链路: {r.recommended_arch_label}")
    lines.append(f"  一句话: {r.one_liner}")

    lines.append(f"\n【下一步行动】")
    lines.append(f"  {r.next_step}")

    lines.append(f"\n【深入评估建议】")
    for line in r.deep_dive_hint.split("\n"):
        lines.append(f"  {line}")

    lines.append(f"{'='*70}\n")
    return "\n".join(lines)


def parse_dimension(s: str, options: dict, label: str) -> str:
    s = (s or "").strip().lower()
    # 中英文兼容
    aliases = {
        "高": "high", "中": "medium", "低": "low",
        "大": "large", "小": "small",
    }
    s = aliases.get(s, s)
    if s in options:
        return s
    raise ValueError(f"{label}值 '{s}' 非法,可选: {list(options.keys())} (或中文: 高/中/低, 大/中/小)")


def main() -> int:
    p = argparse.ArgumentParser(
        description="极简版优先级推荐器 — 3 维度快速判断",
        epilog="示例: --urgency high --budget large --readiness high"
    )
    p.add_argument("--name", help="场景名称")
    p.add_argument("--urgency", help="业务紧迫度: high/medium/low (高/中/低)")
    p.add_argument("--budget", help="投入预算: large/medium/small (大/中/小)")
    p.add_argument("--readiness", help="技术就绪度: high/medium/low (高/中/低)")
    p.add_argument("--json-output", action="store_true", help="JSON 输出")
    args = p.parse_args()

    try:
        if args.urgency and args.budget and args.readiness:
            urgency = parse_dimension(args.urgency, URGENCY, "紧迫度")
            budget = parse_dimension(args.budget, BUDGET, "预算")
            readiness = parse_dimension(args.readiness, READINESS, "就绪度")
        else:
            print("请回答 3 个问题(可填 high/medium/low 或 高/中/低,large/medium/small 或 大/中/小):\n")
            urgency = parse_dimension(input("① 业务紧迫度(高/中/低)? "), URGENCY, "紧迫度")
            budget = parse_dimension(input("② 投入预算(大/中/小)? "), BUDGET, "预算")
            readiness = parse_dimension(input("③ 技术就绪度(高/中/低)? "), READINESS, "就绪度")
    except (ValueError, EOFError) as e:
        print(f"输入错误: {e}", file=sys.stderr)
        return 2

    r = quickpick(args.name, urgency, budget, readiness)

    if args.json_output:
        print(json.dumps(asdict(r), ensure_ascii=False, indent=2))
    else:
        print(format_table(r))
    return 0


if __name__ == "__main__":
    sys.exit(main())
