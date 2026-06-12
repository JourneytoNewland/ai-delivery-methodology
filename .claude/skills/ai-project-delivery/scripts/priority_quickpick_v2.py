#!/usr/bin/env python3
"""
5 维度优先级推荐器(v2) — ai-project-delivery skill

在 v1 基础上增加 2 个硬约束维度:
  - 数据敏感度:是否涉及个人隐私/医疗/金融/核心商业数据
  - 合规要求:是否需要等保/金融监管/医疗合规/HIPAA/GDPR 等

设计哲学:硬约束 > 软打分
  1. 合规要求高 → 直接"等待观望"(合规是硬门槛,不能跳过)
  2. 数据敏感度高 → 至多"战略孵化"(必须私有化+数据脱敏,需谨慎)
  3. 其他情况 → 退化为 v1 的 3 维决策(紧迫度/预算/就绪度)

用法:
    python3 priority_quickpick_v2.py --urgency 高 --budget 大 --readiness 高 --data-sensitivity 低 --compliance 低
    python3 priority_quickpick_v2.py  # 交互式问答
    python3 priority_quickpick_v2.py --json-output

参数顺序:紧迫度 / 预算 / 就绪度 / 数据敏感度 / 合规要求
"""
import argparse
import json
import sys
from dataclasses import dataclass, asdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from lib.scoring import QUADRANTS, LANE_ORDER
from lib.architecture import LAYERS


# 5 维度定义(中英文)
URGENCY = {"high": "高", "medium": "中", "low": "低"}
BUDGET = {"large": "大", "medium": "中", "small": "小"}
READINESS = {"high": "高", "medium": "中", "low": "低"}
DATA_SENSITIVITY = {"high": "高", "medium": "中", "low": "低"}
COMPLIANCE = {"high": "高", "medium": "中", "low": "低"}


# 硬约束后的 3 维决策矩阵(与 v1 一致,但不直接调 v1,保持 v2 自洽)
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
class QuickPickV2Result:
    name: str | None
    urgency: str
    budget: str
    readiness: str
    data_sensitivity: str
    compliance: str
    recommended_quadrant: str
    recommended_quadrant_label: str
    recommended_arch: str
    recommended_arch_label: str
    lane: int
    constraints_applied: list
    base_recommendation: str  # 3 维基础推荐
    final_recommendation: str  # 硬约束后的最终推荐
    next_step: str
    downgrade_reason: str  # 如果被降级,记录原因


def v1_decision(urgency: str, budget: str, readiness: str) -> tuple:
    """复用 v1 决策逻辑"""
    key = (urgency, budget, readiness)
    if key not in V1_DECISION_MATRIX:
        raise ValueError(f"未知 3 维组合: {key}")
    return V1_DECISION_MATRIX[key]


def apply_constraints(urgency: str, budget: str, readiness: str,
                      data_sensitivity: str, compliance: str) -> tuple:
    """应用硬约束,返回 (final_quadrant, final_arch, constraints_list, downgrade_reason)"""
    constraints = []
    downgrade_reason = ""

    # 硬约束 1:合规要求高
    if compliance == "high":
        constraints.append("⚠️ 合规要求高(等保/金融监管/HIPAA/GDPR)")
        return ("watch", "L1",
                constraints,
                "合规是硬门槛,需先做合规方案设计(数据本地化、审计日志、权限控制)")

    # 硬约束 2:数据敏感度高(可叠加)
    if data_sensitivity == "high":
        constraints.append("⚠️ 数据敏感度高(个人隐私/医疗/金融/核心商业数据)")
        base_q, base_a = v1_decision(urgency, budget, readiness)
        # 至多 incubate
        if base_q == "fast_land":
            return ("incubate", "L2", constraints,
                    "原推荐「快速落地」+ L3,但因数据敏感,需私有化部署+数据脱敏方案,降级为「战略孵化」+ L2 RAG(本地知识库)")
        elif base_q == "incubate":
            return ("incubate", "L2", constraints,
                    "维持「战略孵化」+ L2,需明确私有化部署架构和数据脱敏方案")
        elif base_q == "timely":
            return ("timely", "L2", constraints,
                    "维持「适时应用」+ L2,排期时同步考虑数据治理")
        else:  # watch
            return ("watch", "L1", constraints,
                    "维持「等待观望」+ L1,数据治理是前置条件")

    # 无硬约束,直接走 3 维决策
    quad, arch = v1_decision(urgency, budget, readiness)
    return (quad, arch, constraints, "未触发硬约束,采用 3 维基础推荐")


def quickpick_v2(name: str | None, urgency: str, budget: str, readiness: str,
                 data_sensitivity: str, compliance: str) -> QuickPickV2Result:
    base_q, base_a = v1_decision(urgency, budget, readiness)
    base_quad = QUADRANTS[base_q]
    base_arch = LAYERS[base_a]

    final_q, final_a, constraints, downgrade_reason = apply_constraints(
        urgency, budget, readiness, data_sensitivity, compliance
    )
    final_quad = QUADRANTS[final_q]
    final_arch = LAYERS[final_a]

    base_recommendation = f"3 维基础:【{base_quad['name']}象限 + {base_arch['name']}】"
    final_recommendation = (
        f"5 维最终:【{final_quad['name']}象限 + {final_arch['name']}】"
    )

    if constraints:
        next_step = f"硬约束下推荐:{final_quad['name']}。下一步:先解决约束条件,再启动评估。"
    else:
        next_step = f"无约束:{final_quad['action']}"

    return QuickPickV2Result(
        name=name,
        urgency=URGENCY[urgency],
        budget=BUDGET[budget],
        readiness=READINESS[readiness],
        data_sensitivity=DATA_SENSITIVITY[data_sensitivity],
        compliance=COMPLIANCE[compliance],
        recommended_quadrant=final_q,
        recommended_quadrant_label=final_quad["name"],
        recommended_arch=final_a,
        recommended_arch_label=final_arch["name"],
        lane=LANE_ORDER[final_q],
        constraints_applied=constraints,
        base_recommendation=base_recommendation,
        final_recommendation=final_recommendation,
        next_step=next_step,
        downgrade_reason=downgrade_reason,
    )


def format_table(r: QuickPickV2Result) -> str:
    lines = []
    title = f"快速推荐 v2: {r.name}" if r.name else "快速推荐 v2"
    lines.append(f"\n{'='*75}")
    lines.append(f"  {title}")
    lines.append(f"{'='*75}")

    lines.append("\n【5 维业务输入】")
    lines.append(f"  ① 业务紧迫度:     {r.urgency}")
    lines.append(f"  ② 投入预算:       {r.budget}")
    lines.append(f"  ③ 技术就绪度:     {r.readiness}")
    lines.append(f"  ④ 数据敏感度:     {r.data_sensitivity}  (高=个人隐私/医疗/金融)")
    lines.append(f"  ⑤ 合规要求:       {r.compliance}  (高=等保/金融监管/HIPAA)")

    if r.constraints_applied:
        lines.append(f"\n【触发的硬约束】")
        for c in r.constraints_applied:
            lines.append(f"  {c}")
        lines.append(f"  降级原因: {r.downgrade_reason}")
    else:
        lines.append(f"\n【硬约束】无")

    lines.append(f"\n【推荐路径对比】")
    lines.append(f"  {r.base_recommendation}")
    lines.append(f"  ↓")
    lines.append(f"  {r.final_recommendation} (第{r.lane}波)")

    lines.append(f"\n【下一步行动】")
    lines.append(f"  {r.next_step}")

    if r.constraints_applied:
        lines.append(f"\n【约束下推进路径】")
        lines.append(f"  1. 先解决约束条件(数据脱敏/合规方案/私有化部署)")
        lines.append(f"  2. 重新评估后可降级回 v1 决策")
        lines.append(f"  3. 涉及合规时建议引入外部法律/合规顾问评审")
    else:
        lines.append(f"\n【深入评估建议】")
        lines.append(f"  如需更精细判断,建议进一步:")
        lines.append(f"    1. 用 score_quadrant.py 答 7 项指标(5 分钟)")
        lines.append(f"    2. 用 architecture_picker.py 答 3 项特征(1 分钟)")
        lines.append(f"    3. 评估完成后再回到本方法论的 Phase 3/4")

    lines.append(f"{'='*75}\n")
    return "\n".join(lines)


def parse_dimension(s: str, options: dict, label: str) -> str:
    s = (s or "").strip().lower()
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
        description="5 维度优先级推荐器 v2 — 含数据敏感度/合规硬约束",
        epilog="参数顺序:① 紧迫度 ② 预算 ③ 就绪度 ④ 数据敏感度 ⑤ 合规"
    )
    p.add_argument("--name", help="场景名称")
    p.add_argument("--urgency", help="① 业务紧迫度: high/medium/low")
    p.add_argument("--budget", help="② 投入预算: large/medium/small")
    p.add_argument("--readiness", help="③ 技术就绪度: high/medium/low")
    p.add_argument("--data-sensitivity", dest="data_sensitivity",
                   help="④ 数据敏感度: high/medium/low (高=个人隐私/医疗/金融)")
    p.add_argument("--compliance", help="⑤ 合规要求: high/medium/low (高=等保/金融监管)")
    p.add_argument("--json-output", action="store_true", help="JSON 输出")
    args = p.parse_args()

    try:
        if all([args.urgency, args.budget, args.readiness,
                 args.data_sensitivity, args.compliance]):
            urgency = parse_dimension(args.urgency, URGENCY, "紧迫度")
            budget = parse_dimension(args.budget, BUDGET, "预算")
            readiness = parse_dimension(args.readiness, READINESS, "就绪度")
            data_sens = parse_dimension(args.data_sensitivity, DATA_SENSITIVITY, "数据敏感度")
            compliance = parse_dimension(args.compliance, COMPLIANCE, "合规")
        else:
            print("请回答 5 个问题(可填 high/medium/low 或 高/中/低,large/medium/small 或 大/中/小):\n")
            urgency = parse_dimension(input("① 业务紧迫度(高/中/低)? "), URGENCY, "紧迫度")
            budget = parse_dimension(input("② 投入预算(大/中/小)? "), BUDGET, "预算")
            readiness = parse_dimension(input("③ 技术就绪度(高/中/低)? "), READINESS, "就绪度")
            data_sens = parse_dimension(
                input("④ 数据敏感度(高=个人隐私/医疗/金融/中/低)? "),
                DATA_SENSITIVITY, "数据敏感度"
            )
            compliance = parse_dimension(
                input("⑤ 合规要求(高=等保/金融监管/HIPAA/中/低)? "),
                COMPLIANCE, "合规"
            )
    except (ValueError, EOFError) as e:
        print(f"输入错误: {e}", file=sys.stderr)
        return 2

    r = quickpick_v2(args.name, urgency, budget, readiness, data_sens, compliance)

    if args.json_output:
        print(json.dumps(asdict(r), ensure_ascii=False, indent=2))
    else:
        print(format_table(r))
    return 0


if __name__ == "__main__":
    sys.exit(main())
