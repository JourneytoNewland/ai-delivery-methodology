#!/usr/bin/env python3
"""
7 指标评分 → 四象限判定 — ai-project-delivery skill Phase 2 CLI 入口

薄壳 CLI,所有计算委托给 lib.scoring。
"""
import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path

# 允许从 scripts/ 目录直接 import lib
sys.path.insert(0, str(Path(__file__).parent))
from lib.scoring import (
    ScoreResult, ScoringError, compute, parse_score_seq, validate_scores,
    VALUE_LABELS, MATURITY_LABELS,
)


def format_table(result: ScoreResult) -> str:
    lines = []
    title = f"场景评估: {result.name}" if result.name else "场景评估"
    lines.append(f"\n{'='*60}")
    lines.append(f"  {title}")
    lines.append(f"{'='*60}")

    lines.append("\n【价值评估】")
    for k in ["strategic", "benefit", "scope"]:
        lines.append(f"  {VALUE_LABELS[k]:<24}  {'★' * result.scores[k]:<5} ({result.scores[k]}/5)")
    lines.append(f"  {'价值小计':<24}  {result.value_sum}/15")

    lines.append("\n【成熟度评估】")
    for k in ["data", "tech", "org", "industry"]:
        lines.append(f"  {MATURITY_LABELS[k]:<24}  {'★' * result.scores[k]:<5} ({result.scores[k]}/5)")
    lines.append(f"  {'成熟度小计':<24}  {result.maturity_sum}/20")

    lines.append(f"\n{'='*60}")
    lines.append(f"  总分: {result.total}/35  |  价值: {result.value_sum}  |  成熟度: {result.maturity_sum}")
    lines.append(f"  象限: 【{result.quadrant_label}】")
    lines.append(f"  建议: {result.suggested_action}")
    lines.append(f"  落地波次: 第{result.lane}波")
    lines.append(f"{'='*60}\n")
    return "\n".join(lines)


def run_batch(args) -> int:
    """批量评估模式"""
    import csv
    results = []
    with open(args.batch, newline='', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        for row in reader:
            name = row.get("name") or row.get("场景名称") or None
            scores = {k: int(row[k]) for k in ["strategic", "benefit", "scope", "data", "tech", "org", "industry"] if k in row and row[k]}
            r = compute(name, scores, args.value_threshold, args.maturity_threshold)
            results.append(r)
    results.sort(key=lambda r: (r.lane, -r.total))
    if args.json_output:
        print(json.dumps([asdict(r) for r in results], ensure_ascii=False, indent=2))
    else:
        print(f"\n{'='*80}")
        print(f"  批量评估结果 — 按落地波次排序")
        print(f"{'='*80}\n")
        print(f"{'场景':<20} {'总分':<6} {'价值':<6} {'成熟度':<8} {'象限':<10} {'波次':<6}")
        print("-" * 80)
        for r in results:
            n = r.name or "(未命名)"
            print(f"{n:<20} {r.total:<6} {r.value_sum:<6} {r.maturity_sum:<8} {r.quadrant_label:<10} 第{r.lane}波")
        print()
        print("落地顺序建议:")
        for r in results:
            if r.lane <= 2:
                print(f"  第{r.lane}波: {r.name or '(未命名)'} — {r.suggested_action}")
    return 0


def main() -> int:
    p = argparse.ArgumentParser(description="AI场景评估 7指标 → 四象限判定")
    p.add_argument("--scores", help="7项评分(逗号分隔,顺序:战略,收益,范围,数据,技术,组织,行业)")
    p.add_argument("--name", help="场景名称")
    p.add_argument("--json", dest="json_scores", help="JSON格式评分")
    p.add_argument("--batch", help="批量模式:CSV路径(列:name,strategic,benefit,scope,data,tech,org,industry)")
    p.add_argument("--value-threshold", type=int, default=12, help="价值阈值(默认12)")
    p.add_argument("--maturity-threshold", type=int, default=13, help="成熟度阈值(默认13)")
    p.add_argument("--json-output", action="store_true", help="输出JSON格式结果")
    args = p.parse_args()

    if not any([args.scores, args.json_scores, args.batch]):
        p.print_help()
        return 1

    try:
        if args.batch:
            return run_batch(args)
        if args.json_scores:
            scores = json.loads(args.json_scores)
        else:
            scores = parse_score_seq(args.scores)
        result = compute(args.name, scores, args.value_threshold, args.maturity_threshold)
        if args.json_output:
            print(json.dumps(asdict(result), ensure_ascii=False, indent=2))
        else:
            print(format_table(result))
        return 0
    except (ScoringError, KeyError) as e:
        print(f"错误: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
