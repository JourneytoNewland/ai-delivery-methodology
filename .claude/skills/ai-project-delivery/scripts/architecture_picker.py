#!/usr/bin/env python3
"""
工程链路层级 L1-L4 推荐 — ai-project-delivery skill Phase 3 CLI 入口

薄壳 CLI,所有计算委托给 lib.architecture。
"""
import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path

# 允许从 scripts/ 目录直接 import lib
sys.path.insert(0, str(Path(__file__).parent))
from lib.architecture import ArchDecision, recommend


def format_table(d: ArchDecision) -> str:
    lines = []
    title = f"架构推荐: {d.name}" if d.name else "架构推荐"
    lines.append(f"\n{'='*70}")
    lines.append(f"  {title}")
    lines.append(f"{'='*70}")

    lines.append("\n【场景特征】")
    lines.append(f"  需要业务知识检索: {'✅' if d.need_knowledge else '❌'}")
    lines.append(f"  需要工具/API调用: {'✅' if d.need_tools else '❌'}")
    lines.append(f"  需要多智能体协作: {'✅' if d.need_multi_agent else '❌'}")

    lines.append(f"\n【决策路径】")
    for i, step in enumerate(d.decision_path, 1):
        lines.append(f"  {i}. {step}")

    lines.append(f"\n【推荐架构】: {d.recommended_name}")
    lines.append(f"  能力: {d.ability}")
    lines.append(f"  适用: {d.use_when}")
    lines.append(f"  技术栈: {d.stack}")
    lines.append(f"  复杂度: {'★' * d.complexity}{'☆' * (4-d.complexity)} (1-4)")
    lines.append(f"  运维成本: {'★' * d.cost}{'☆' * (4-d.cost)} (1-4)")

    lines.append(f"\n【推荐理由】")
    lines.append(f"  {d.rationale}")

    if d.upgrade_path:
        lines.append(f"\n【未来升级路径】")
        for step in d.upgrade_path:
            lines.append(f"  • {step}")

    lines.append(f"{'='*70}\n")
    return "\n".join(lines)


def parse_bool(s: str) -> bool:
    s = (s or "").strip().lower()
    if s in ("yes", "y", "true", "1", "是", "需要", "有"):
        return True
    if s in ("no", "n", "false", "0", "否", "不需要", "无"):
        return False
    raise ValueError(f"无法解析布尔值: {s} (应填 yes/no 或 是/否)")


def main() -> int:
    p = argparse.ArgumentParser(description="AI工程链路层级推荐器")
    p.add_argument("--name", help="场景名称")
    p.add_argument("--need-knowledge", help="是否需要业务知识检索(yes/no)")
    p.add_argument("--need-tools", help="是否需要工具/API调用(yes/no)")
    p.add_argument("--need-multi-agent", help="是否需要多智能体协作(yes/no)")
    p.add_argument("--json-output", action="store_true", help="JSON格式输出")
    args = p.parse_args()

    try:
        if args.need_knowledge is not None or args.need_tools is not None or args.need_multi_agent is not None:
            need_knowledge = parse_bool(args.need_knowledge or "no")
            need_tools = parse_bool(args.need_tools or "no")
            need_multi_agent = parse_bool(args.need_multi_agent or "no")
        else:
            print("请回答以下问题(y/n):\n")
            need_knowledge = parse_bool(input("需要引用业务知识/文档/法规? (y/n): "))
            need_tools = parse_bool(input("需要调用外部API/查询数据库? (y/n): "))
            need_multi_agent = parse_bool(input("需要多角色协作(如规划+执行+审核)? (y/n): "))
    except (ValueError, EOFError) as e:
        print(f"输入错误: {e}", file=sys.stderr)
        return 2

    d = recommend(args.name, need_knowledge, need_tools, need_multi_agent)

    if args.json_output:
        print(json.dumps(asdict(d), ensure_ascii=False, indent=2))
    else:
        print(format_table(d))
    return 0


if __name__ == "__main__":
    sys.exit(main())
