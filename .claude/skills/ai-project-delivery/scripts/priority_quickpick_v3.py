#!/usr/bin/env python3
"""
6 维度优先级推荐器(v3) — ai-project-delivery skill

在 v2 的 5 维基础上增加第 6 维:
  ⑥ 团队 AI 能力:高=有内部 AI 团队可自主迭代 / 中=有 1-2 个 AI 工程师 / 低=无 AI 团队

设计哲学:
  - 第 6 维是"链路调节器"而非"象限调节器" — 影响 L1/L2/L3 选型,不改变四象限
  - 低团队能力 → 链路降级(避免 L3/L4,因运维成本高)
  - 团队能力与硬约束解耦:硬约束先于软打分,软打分后于团队能力

完整 6 维:
  ① 紧迫度 / ② 预算 / ③ 就绪度 / ④ 数据敏感度 / ⑤ 合规要求 / ⑥ 团队 AI 能力

用法:
    python3 priority_quickpick_v3.py --urgency 高 --budget 大 --readiness 高 \
      --data-sensitivity 低 --compliance 低 --team-ai 高
    python3 priority_quickpick_v3.py  # 交互式问答
    python3 priority_quickpick_v3.py --json-output
"""
import argparse
import json
import sys
from dataclasses import dataclass, asdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from lib.scoring import QUADRANTS, LANE_ORDER
from lib.architecture import LAYERS


# 6 维度定义(中英文)
URGENCY = {"high": "高", "medium": "中", "low": "低"}
BUDGET = {"large": "大", "medium": "中", "small": "小"}
READINESS = {"high": "高", "medium": "中", "low": "低"}
DATA_SENSITIVITY = {"high": "高", "medium": "中", "low": "低"}
COMPLIANCE = {"high": "高", "medium": "中", "low": "低"}
TEAM_AI = {"high": "高", "medium": "中", "low": "低"}


# v2 决策矩阵(3 维)
V1_DECISION_MATRIX = {
    ("high",   "large",  "high"):   ("fast_land", "L3"),
    ("high",   "large",  "medium"): ("incubate",  "L2"),
    ("high",   "large",  "low"):    ("incubate",  "L2"),
    ("high",   "medium", "high"):   ("fast_land", "L3"),
    ("high",   "medium", "medium"): ("fast_land", "L2"),
    ("high",   "medium", "low"):    ("incubate",  "L2"),
    ("high",   "small",  "high"):   ("fast_land", "L2"),
    ("high",   "small",  "medium"): ("timely",    "L2"),
    ("high",   "small",  "low"):    ("watch",     "L1"),
    ("medium", "large",  "high"):   ("fast_land", "L3"),
    ("medium", "large",  "medium"): ("incubate",  "L2"),
    ("medium", "large",  "low"):    ("incubate",  "L2"),
    ("medium", "medium", "high"):   ("fast_land", "L2"),
    ("medium", "medium", "medium"): ("incubate",  "L2"),
    ("medium", "medium", "low"):    ("watch",     "L1"),
    ("medium", "small",  "high"):   ("timely",    "L2"),
    ("medium", "small",  "medium"): ("timely",    "L1"),
    ("medium", "small",  "low"):    ("watch",     "L1"),
    ("low",    "large",  "high"):   ("timely",    "L3"),
    ("low",    "large",  "medium"): ("timely",    "L2"),
    ("low",    "large",  "low"):    ("watch",     "L1"),
    ("low",    "medium", "high"):   ("timely",    "L2"),
    ("low",    "medium", "medium"): ("watch",     "L1"),
    ("low",    "medium", "low"):    ("watch",     "L1"),
    ("low",    "small",  "high"):   ("watch",     "L2"),
    ("low",    "small",  "medium"): ("watch",     "L1"),
    ("low",    "small",  "low"):    ("watch",     "L1"),
}


@dataclass
class QuickPickV3Result:
    name: str | None
    urgency: str
    budget: str
    readiness: str
    data_sensitivity: str
    compliance: str
    team_ai: str
    recommended_quadrant: str
    recommended_quadrant_label: str
    recommended_arch: str
    recommended_arch_label: str
    lane: int
    constraints_applied: list
    arch_adjustment: str  # 团队 AI 能力对链路的调节结果
    base_recommendation: str
    final_recommendation: str
    next_step: str
    downgrade_reason: str


def v1_decision(urgency: str, budget: str, readiness: str) -> tuple:
    """3 维基础决策(同 v1)"""
    return V1_DECISION_MATRIX[(urgency, budget, readiness)]


def apply_v2_constraints(urgency: str, budget: str, readiness: str,
                          data_sensitivity: str, compliance: str) -> tuple:
    """v2 硬约束(合规/数据敏感),返回 (final_quadrant, final_arch, constraints, downgrade_reason)"""
    constraints = []
    downgrade_reason = ""

    if compliance == "high":
        constraints.append("⚠️ 合规要求高(等保/金融监管/HIPAA/GDPR)")
        return ("watch", "L1", constraints,
                "合规是硬门槛,需先做合规方案设计(数据本地化、审计日志、权限控制)")

    if data_sensitivity == "high":
        constraints.append("⚠️ 数据敏感度高(个人隐私/医疗/金融/核心商业数据)")
        base_q, base_a = v1_decision(urgency, budget, readiness)
        if base_q == "fast_land":
            return ("incubate", "L2", constraints,
                    "原推荐「快速落地」+ L3,但因数据敏感,需私有化部署+数据脱敏方案,降级为「战略孵化」+ L2 RAG(本地知识库)")
        elif base_q == "incubate":
            return ("incubate", "L2", constraints,
                    "维持「战略孵化」+ L2,需明确私有化部署架构和数据脱敏方案")
        elif base_q == "timely":
            return ("timely", "L2", constraints,
                    "维持「适时应用」+ L2,排期时同步考虑数据治理")
        else:
            return ("watch", "L1", constraints,
                    "维持「等待观望」+ L1,数据治理是前置条件")

    return v1_decision(urgency, budget, readiness) + ([], "未触发硬约束,采用 3 维基础推荐")


def apply_team_ai_adjustment(quadrant: str, arch: str, team_ai: str) -> tuple:
    """第 6 维团队 AI 能力调节(链路层级)

    原则:
    - 高团队能力:无需调整(可支撑 L3/L4)
    - 中团队能力:L4 → L3(避免需要多 Agent 编排的高运维)
    - 低团队能力:L3/L4 → L2(避免 Agent 工具调用的高运维)
    """
    if team_ai == "high":
        return (arch, "✅ 团队能力充足,可支撑推荐链路")
    elif team_ai == "medium":
        if arch == "L4":
            return ("L3", "⚠️ 团队能力中等,多智能体(L4)运维成本高,降级为单智能体(L3)")
        return (arch, "✅ 团队能力中等,可支撑当前链路")
    else:  # low
        if arch in ("L3", "L4"):
            return ("L2", f"⚠️ 团队 AI 能力低,L3/L4 的 Agent 工具调用/多智能体运维成本高,降级为 L2 RAG(只需维护知识库)")
        return (arch, "✅ 团队能力虽低,但当前链路简单(L1/L2)可支撑")


def quickpick_v3(name: str | None, urgency: str, budget: str, readiness: str,
                 data_sensitivity: str, compliance: str, team_ai: str) -> QuickPickV3Result:
    # 步骤 1:3 维基础决策
    base_q, base_a = v1_decision(urgency, budget, readiness)
    base_quad = QUADRANTS[base_q]
    base_arch = LAYERS[base_a]

    # 步骤 2:v2 硬约束(合规/数据敏感)
    v2_q, v2_a, v2_constraints, v2_reason = apply_v2_constraints(
        urgency, budget, readiness, data_sensitivity, compliance
    )

    # 步骤 3:v3 团队 AI 能力调节
    final_a, adjustment_note = apply_team_ai_adjustment(v2_q, v2_a, team_ai)
    final_q = v2_q

    final_quad = QUADRANTS[final_q]
    final_arch = LAYERS[final_a]

    # 拼接调整记录
    all_constraints = list(v2_constraints)
    if "降级" in adjustment_note or "⚠️" in adjustment_note:
        all_constraints.append(f"⚠️ 团队能力调节:{adjustment_note}")

    # 输出组装
    base_recommendation = f"3 维基础:【{base_quad['name']}象限 + {base_arch['name']}】"
    after_v2 = f"v2 硬约束后:【{QUADRANTS[v2_q]['name']}象限 + {LAYERS[v2_a]['name']}】"
    final_recommendation = f"6 维最终:【{final_quad['name']}象限 + {final_arch['name']}】"

    if final_q == "watch" and not all_constraints:
        next_step = f"无约束:{final_quad['action']}"
    else:
        next_step = f"约束/调节下推荐:{final_quad['name']}。下一步:先解决约束,再启动评估。"

    return QuickPickV3Result(
        name=name,
        urgency=URGENCY[urgency],
        budget=BUDGET[budget],
        readiness=READINESS[readiness],
        data_sensitivity=DATA_SENSITIVITY[data_sensitivity],
        compliance=COMPLIANCE[compliance],
        team_ai=TEAM_AI[team_ai],
        recommended_quadrant=final_q,
        recommended_quadrant_label=final_quad["name"],
        recommended_arch=final_a,
        recommended_arch_label=final_arch["name"],
        lane=LANE_ORDER[final_q],
        constraints_applied=all_constraints,
        arch_adjustment=adjustment_note,
        base_recommendation=base_recommendation,
        final_recommendation=final_recommendation,
        next_step=next_step,
        downgrade_reason=v2_reason if v2_reason != "未触发硬约束,采用 3 维基础推荐" else "",
    )


def format_table(r: QuickPickV3Result) -> str:
    lines = []
    title = f"快速推荐 v3: {r.name}" if r.name else "快速推荐 v3"
    lines.append(f"\n{'='*78}")
    lines.append(f"  {title}")
    lines.append(f"{'='*78}")

    lines.append("\n【6 维业务输入】")
    lines.append(f"  ① 业务紧迫度:     {r.urgency}")
    lines.append(f"  ② 投入预算:       {r.budget}")
    lines.append(f"  ③ 技术就绪度:     {r.readiness}")
    lines.append(f"  ④ 数据敏感度:     {r.data_sensitivity}  (高=个人隐私/医疗/金融)")
    lines.append(f"  ⑤ 合规要求:       {r.compliance}  (高=等保/金融监管/HIPAA)")
    lines.append(f"  ⑥ 团队 AI 能力:   {r.team_ai}  (高=有 AI 团队/中=1-2 AI 工程师/低=无)")

    if r.constraints_applied:
        lines.append(f"\n【触发的约束/调节】")
        for c in r.constraints_applied:
            lines.append(f"  {c}")
        if r.downgrade_reason:
            lines.append(f"  降级原因: {r.downgrade_reason}")
    else:
        lines.append(f"\n【约束】无")

    lines.append(f"\n【推荐路径对比】")
    lines.append(f"  {r.base_recommendation}")
    lines.append(f"  ↓ (v2 硬约束)")
    lines.append(f"  v2 调整后:【{r.recommended_quadrant_label}象限 + v2 链路】")
    lines.append(f"  ↓ (v3 团队能力调节)")
    lines.append(f"  {r.final_recommendation} (第{r.lane}波)")

    lines.append(f"\n【架构调整说明】")
    lines.append(f"  {r.arch_adjustment}")

    lines.append(f"\n【下一步行动】")
    lines.append(f"  {r.next_step}")

    lines.append(f"{'='*78}\n")
    return "\n".join(lines)


def parse_dimension(s: str, options: dict, label: str) -> str:
    s = (s or "").strip().lower()
    aliases = {"高": "high", "中": "medium", "低": "low", "大": "large", "小": "small"}
    s = aliases.get(s, s)
    if s in options:
        return s
    raise ValueError(f"{label}值 '{s}' 非法,可选: {list(options.keys())}")


def main() -> int:
    p = argparse.ArgumentParser(
        description="6 维度优先级推荐器 v3 — 含团队 AI 能力调节",
        epilog="参数顺序:① 紧迫度 ② 预算 ③ 就绪度 ④ 数据敏感度 ⑤ 合规 ⑥ 团队 AI 能力"
    )
    p.add_argument("--name", help="场景名称")
    p.add_argument("--urgency", help="① 业务紧迫度: high/medium/low")
    p.add_argument("--budget", help="② 投入预算: large/medium/small")
    p.add_argument("--readiness", help="③ 技术就绪度: high/medium/low")
    p.add_argument("--data-sensitivity", dest="data_sensitivity",
                   help="④ 数据敏感度: high/medium/low")
    p.add_argument("--compliance", help="⑤ 合规要求: high/medium/low")
    p.add_argument("--team-ai", dest="team_ai",
                   help="⑥ 团队 AI 能力: high/medium/low (高=有 AI 团队)")
    p.add_argument("--json-output", action="store_true", help="JSON 输出")
    args = p.parse_args()

    try:
        if all([args.urgency, args.budget, args.readiness,
                 args.data_sensitivity, args.compliance, args.team_ai]):
            urgency = parse_dimension(args.urgency, URGENCY, "紧迫度")
            budget = parse_dimension(args.budget, BUDGET, "预算")
            readiness = parse_dimension(args.readiness, READINESS, "就绪度")
            data_sens = parse_dimension(args.data_sensitivity, DATA_SENSITIVITY, "数据敏感度")
            compliance = parse_dimension(args.compliance, COMPLIANCE, "合规")
            team_ai = parse_dimension(args.team_ai, TEAM_AI, "团队 AI 能力")
        else:
            print("请回答 6 个问题:\n")
            urgency = parse_dimension(input("① 业务紧迫度(高/中/低)? "), URGENCY, "紧迫度")
            budget = parse_dimension(input("② 投入预算(大/中/小)? "), BUDGET, "预算")
            readiness = parse_dimension(input("③ 技术就绪度(高/中/低)? "), READINESS, "就绪度")
            data_sens = parse_dimension(
                input("④ 数据敏感度(高/中/低,高=隐私/医疗/金融)? "),
                DATA_SENSITIVITY, "数据敏感度"
            )
            compliance = parse_dimension(
                input("⑤ 合规要求(高/中/低,高=等保/金融监管)? "),
                COMPLIANCE, "合规"
            )
            team_ai = parse_dimension(
                input("⑥ 团队 AI 能力(高/中/低,高=有 AI 团队)? "),
                TEAM_AI, "团队 AI 能力"
            )
    except (ValueError, EOFError) as e:
        print(f"输入错误: {e}", file=sys.stderr)
        return 2

    r = quickpick_v3(args.name, urgency, budget, readiness, data_sens, compliance, team_ai)

    if args.json_output:
        print(json.dumps(asdict(r), ensure_ascii=False, indent=2))
    else:
        print(format_table(r))
    return 0


if __name__ == "__main__":
    sys.exit(main())
