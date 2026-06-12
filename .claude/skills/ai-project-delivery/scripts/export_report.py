#!/usr/bin/env python3
"""
评估报告导出工具 — ai-project-delivery skill

将 CLI 工具的 JSON 结果(评分/推荐)导出为单文件 HTML 报告。
用户可浏览器打开查看,或调用"打印为 PDF"另存。

支持输入:
  - 任意 CLI 工具的 --json-output 结果(score_quadrant / architecture_picker /
    priority_quickpick / priority_quickpick_v2 / priority_quickpick_v3)
  - 批量模式:接收 score_quadrant 的 --batch 模式输出(数组)

设计:零依赖(无 pip 包)、单文件、响应式布局、内置打印样式
"""
import argparse
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Any


# 象限中文标签映射
QUADRANT_LABELS = {
    "fast_land": "快速落地",
    "incubate": "战略孵化",
    "timely": "适时应用",
    "watch": "等待观望",
}

# 架构层级中文标签
ARCH_LABELS = {
    "L1": "L1 交互式生成(LLM)",
    "L2": "L2 知识检索增强(RAG)",
    "L3": "L3 单智能体(Agent)",
    "L4": "L4 多智能体网络(Agentic AI)",
}


def html_escape(s: Any) -> str:
    """HTML 转义"""
    if s is None:
        return ""
    s = str(s)
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def render_score_quadrant_single(data: dict) -> str:
    """渲染 score_quadrant 单场景报告"""
    name = data.get("name") or "(未命名场景)"
    scores = data.get("scores", {})
    total = data.get("total", 0)
    value_sum = data.get("value_sum", 0)
    maturity_sum = data.get("maturity_sum", 0)
    quad = data.get("quadrant_label", "?")
    lane = data.get("lane", "?")
    action = data.get("suggested_action", "")

    # 评分详情
    score_rows = ""
    star_labels = {
        "strategic": "AI 战略契合度",
        "benefit":   "业务收益(提效/降本)",
        "scope":     "业务影响规模",
        "data":      "数据可用性",
        "tech":      "技术成熟度",
        "org":       "组织流程适配度",
        "industry":  "行业案例成熟度",
    }
    for k, label in star_labels.items():
        v = scores.get(k, 0)
        stars = "★" * v + "☆" * (5 - v)
        score_rows += f'<tr><td>{html_escape(label)}</td><td><span class="stars">{stars}</span></td><td>{v}/5</td></tr>'

    return f"""
    <section class="scenario">
        <h2>📊 {html_escape(name)}</h2>
        <div class="kpi-row">
            <div class="kpi"><div class="kpi-label">总分</div><div class="kpi-value">{total}/35</div></div>
            <div class="kpi"><div class="kpi-label">价值小计</div><div class="kpi-value">{value_sum}/15</div></div>
            <div class="kpi"><div class="kpi-label">成熟度小计</div><div class="kpi-value">{maturity_sum}/20</div></div>
            <div class="kpi primary"><div class="kpi-label">象限</div><div class="kpi-value">{html_escape(quad)}</div></div>
            <div class="kpi"><div class="kpi-label">落地波次</div><div class="kpi-value">第 {lane} 波</div></div>
        </div>
        <div class="action-box">
            <strong>建议:</strong>{html_escape(action)}
        </div>
        <h3>7 项指标评分明细</h3>
        <table class="score-table">
            <thead><tr><th>指标</th><th>星级</th><th>得分</th></tr></thead>
            <tbody>{score_rows}</tbody>
        </table>
    </section>
    """


def render_arch_single(data: dict) -> str:
    """渲染 architecture_picker 推荐报告"""
    name = data.get("name") or "(未命名场景)"
    rec = data.get("recommended", "?")
    rec_name = data.get("recommended_name", "?")
    ability = data.get("ability", "")
    stack = data.get("stack", "")
    use_when = data.get("use_when", "")
    rationale = data.get("rationale", "")
    decision_path = data.get("decision_path", [])
    upgrade_path = data.get("upgrade_path", [])

    # 场景特征
    features = [
        ("需要业务知识检索", data.get("need_knowledge", False)),
        ("需要工具/API 调用", data.get("need_tools", False)),
        ("需要多智能体协作", data.get("need_multi_agent", False)),
    ]
    feature_html = "".join(
        f'<li>{"✅" if v else "❌"} {html_escape(label)}</li>'
        for label, v in features
    )

    decision_html = "".join(
        f'<li>{html_escape(step)}</li>' for step in decision_path
    )
    upgrade_html = "".join(
        f'<li>{html_escape(step)}</li>' for step in upgrade_path
    )

    return f"""
    <section class="scenario">
        <h2>🏗️ {html_escape(name)}</h2>
        <div class="kpi-row">
            <div class="kpi primary"><div class="kpi-label">推荐架构</div><div class="kpi-value">{html_escape(rec)}</div></div>
            <div class="kpi"><div class="kpi-label">复杂度</div><div class="kpi-value">{"★" * data.get("complexity", 0) + "☆" * (4 - data.get("complexity", 0))}</div></div>
            <div class="kpi"><div class="kpi-label">运维成本</div><div class="kpi-value">{"★" * data.get("cost", 0) + "☆" * (4 - data.get("cost", 0))}</div></div>
        </div>
        <h3>场景特征</h3>
        <ul class="feature-list">{feature_html}</ul>
        <h3>决策路径</h3>
        <ol>{decision_html}</ol>
        <h3>推荐架构说明</h3>
        <table class="info-table">
            <tr><th>能力</th><td>{html_escape(ability)}</td></tr>
            <tr><th>适用场景</th><td>{html_escape(use_when)}</td></tr>
            <tr><th>技术栈</th><td>{html_escape(stack)}</td></tr>
        </table>
        <h3>推荐理由</h3>
        <p>{html_escape(rationale)}</p>
        {f'<h3>未来升级路径</h3><ul>{upgrade_html}</ul>' if upgrade_html else ''}
    </section>
    """


def render_quickpick_v1_single(data: dict) -> str:
    """渲染 priority_quickpick v1 报告"""
    name = data.get("name") or "(未命名场景)"
    inputs = [
        ("业务紧迫度", data.get("urgency", "")),
        ("投入预算", data.get("budget", "")),
        ("技术就绪度", data.get("readiness", "")),
    ]
    inputs_html = "".join(
        f'<tr><th>{html_escape(label)}</th><td>{html_escape(val)}</td></tr>'
        for label, val in inputs
    )

    quad_label = data.get("recommended_quadrant_label", "?")
    arch_label = data.get("recommended_arch_label", "?")
    lane = data.get("lane", "?")
    confidence = data.get("confidence", "?")
    one_liner = data.get("one_liner", "")
    next_step = data.get("next_step", "")

    return f"""
    <section class="scenario">
        <h2>⚡ {html_escape(name)}</h2>
        <div class="kpi-row">
            <div class="kpi primary"><div class="kpi-label">推荐象限</div><div class="kpi-value">{html_escape(quad_label)}</div></div>
            <div class="kpi"><div class="kpi-label">推荐链路</div><div class="kpi-value">{html_escape(arch_label)}</div></div>
            <div class="kpi"><div class="kpi-label">落地波次</div><div class="kpi-value">第 {lane} 波</div></div>
            <div class="kpi"><div class="kpi-label">置信度</div><div class="kpi-value">{html_escape(confidence)}</div></div>
        </div>
        <h3>业务输入</h3>
        <table class="info-table">{inputs_html}</table>
        <h3>一句话总结</h3>
        <p class="highlight">{html_escape(one_liner)}</p>
        <h3>下一步行动</h3>
        <div class="action-box">{html_escape(next_step)}</div>
    </section>
    """


def render_quickpick_v2_single(data: dict) -> str:
    """渲染 priority_quickpick_v2 报告(5 维,带硬约束)"""
    name = data.get("name") or "(未命名场景)"
    inputs = [
        ("业务紧迫度", data.get("urgency", "")),
        ("投入预算", data.get("budget", "")),
        ("技术就绪度", data.get("readiness", "")),
        ("数据敏感度", data.get("data_sensitivity", "")),
        ("合规要求", data.get("compliance", "")),
    ]
    inputs_html = "".join(
        f'<tr><th>{html_escape(label)}</th><td>{html_escape(val)}</td></tr>'
        for label, val in inputs
    )

    constraints = data.get("constraints_applied", [])
    constraints_html = ""
    if constraints:
        constraints_html = '<h3>⚠️ 触发的硬约束</h3><ul class="constraint-list">' + \
            "".join(f'<li>{html_escape(c)}</li>' for c in constraints) + '</ul>'

    final_quad = data.get("recommended_quadrant_label", "?")
    final_arch = data.get("recommended_arch_label", "?")
    base_recommendation = data.get("base_recommendation", "")
    final_recommendation = data.get("final_recommendation", "")
    next_step = data.get("next_step", "")
    downgrade_reason = data.get("downgrade_reason", "")

    return f"""
    <section class="scenario">
        <h2>⚡ {html_escape(name)}</h2>
        <div class="kpi-row">
            <div class="kpi primary"><div class="kpi-label">最终象限</div><div class="kpi-value">{html_escape(final_quad)}</div></div>
            <div class="kpi"><div class="kpi-label">最终链路</div><div class="kpi-value">{html_escape(final_arch)}</div></div>
        </div>
        <h3>5 维业务输入</h3>
        <table class="info-table">{inputs_html}</table>
        {constraints_html}
        <h3>推荐路径对比</h3>
        <p><strong>3 维基础:</strong>{html_escape(base_recommendation)}</p>
        <p class="arrow">↓ 硬约束 + 调节</p>
        <p><strong>5 维最终:</strong>{html_escape(final_recommendation)}</p>
        {f'<h3>降级原因</h3><p>{html_escape(downgrade_reason)}</p>' if downgrade_reason else ''}
        <h3>下一步行动</h3>
        <div class="action-box">{html_escape(next_step)}</div>
    </section>
    """


def render_quickpick_v3_single(data: dict) -> str:
    """渲染 priority_quickpick_v3 报告(6 维,带硬约束+团队能力)"""
    name = data.get("name") or "(未命名场景)"
    inputs = [
        ("业务紧迫度", data.get("urgency", "")),
        ("投入预算", data.get("budget", "")),
        ("技术就绪度", data.get("readiness", "")),
        ("数据敏感度", data.get("data_sensitivity", "")),
        ("合规要求", data.get("compliance", "")),
        ("团队 AI 能力", data.get("team_ai", "")),
    ]
    inputs_html = "".join(
        f'<tr><th>{html_escape(label)}</th><td>{html_escape(val)}</td></tr>'
        for label, val in inputs
    )

    constraints = data.get("constraints_applied", [])
    constraints_html = ""
    if constraints:
        constraints_html = '<h3>⚠️ 触发的约束/调节</h3><ul class="constraint-list">' + \
            "".join(f'<li>{html_escape(c)}</li>' for c in constraints) + '</ul>'

    final_quad = data.get("recommended_quadrant_label", "?")
    final_arch = data.get("recommended_arch_label", "?")
    base_recommendation = data.get("base_recommendation", "")
    final_recommendation = data.get("final_recommendation", "")
    arch_adjustment = data.get("arch_adjustment", "")
    next_step = data.get("next_step", "")

    return f"""
    <section class="scenario">
        <h2>⚡ {html_escape(name)}</h2>
        <div class="kpi-row">
            <div class="kpi primary"><div class="kpi-label">最终象限</div><div class="kpi-value">{html_escape(final_quad)}</div></div>
            <div class="kpi"><div class="kpi-label">最终链路</div><div class="kpi-value">{html_escape(final_arch)}</div></div>
        </div>
        <h3>6 维业务输入</h3>
        <table class="info-table">{inputs_html}</table>
        {constraints_html}
        <h3>推荐路径对比</h3>
        <p><strong>3 维基础:</strong>{html_escape(base_recommendation)}</p>
        <p class="arrow">↓ v2 硬约束 + v3 团队能力调节</p>
        <p><strong>6 维最终:</strong>{html_escape(final_recommendation)}</p>
        {f'<h3>架构调整说明</h3><p>{html_escape(arch_adjustment)}</p>' if arch_adjustment else ''}
        <h3>下一步行动</h3>
        <div class="action-box">{html_escape(next_step)}</div>
    </section>
    """


def detect_and_render(data: Any) -> tuple:
    """根据 JSON 结构自动检测类型并渲染,返回 (title, body)"""
    if isinstance(data, list):
        # 批量模式(score_quadrant --batch 输出数组)
        if all("quadrant" in d for d in data):
            body = "".join(render_score_quadrant_single(d) for d in data)
            return ("批量场景评估报告", body)
        return ("批量数据", "<pre>" + html_escape(json.dumps(data, ensure_ascii=False, indent=2)) + "</pre>")

    if not isinstance(data, dict):
        return ("未知数据", "<pre>" + html_escape(str(data)) + "</pre>")

    # 检测 v3 (6 维,含 team_ai)
    if "team_ai" in data and "arch_adjustment" in data:
        return ("6 维快速推荐报告", render_quickpick_v3_single(data))
    # 检测 v2 (5 维,含 constraints_applied + data_sensitivity)
    if "data_sensitivity" in data and "compliance" in data and "constraints_applied" in data:
        return ("5 维推荐报告(带硬约束)", render_quickpick_v2_single(data))
    # 检测 v1 (3 维,含 one_liner)
    if "one_liner" in data and "urgency" in data:
        return ("3 维快速推荐报告", render_quickpick_v1_single(data))
    # 检测 architecture_picker
    if "recommended_name" in data and "stack" in data and "decision_path" in data:
        return ("架构推荐报告", render_arch_single(data))
    # 检测 score_quadrant (单场景)
    if "quadrant" in data and "scores" in data and isinstance(data.get("scores"), dict):
        return ("7 指标评估报告", render_score_quadrant_single(data))

    return ("未知类型报告", "<pre>" + html_escape(json.dumps(data, ensure_ascii=False, indent=2)) + "</pre>")


HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>AI 项目评估报告</title>
<style>
  * {{ margin: 0; padding: 0; box-sizing: border-box; }}
  body {{
    font-family: -apple-system, "PingFang SC", "Microsoft YaHei", sans-serif;
    background: #f5f5f7;
    color: #1d1d1f;
    line-height: 1.6;
    padding: 24px 16px;
  }}
  .container {{
    max-width: 900px;
    margin: 0 auto;
    background: white;
    padding: 32px;
    border-radius: 12px;
    box-shadow: 0 2px 8px rgba(0,0,0,0.04);
  }}
  h1 {{
    color: #1d1d1f;
    font-size: 28px;
    margin-bottom: 8px;
    border-bottom: 3px solid #0071e3;
    padding-bottom: 12px;
  }}
  .meta {{
    color: #86868b;
    font-size: 13px;
    margin-bottom: 24px;
  }}
  .print-btn {{
    background: #0071e3;
    color: white;
    border: none;
    padding: 8px 16px;
    border-radius: 6px;
    cursor: pointer;
    font-size: 14px;
    margin-bottom: 24px;
  }}
  .print-btn:hover {{ background: #0077ed; }}
  .scenario {{
    background: #fafafa;
    border: 1px solid #e5e5e7;
    border-radius: 8px;
    padding: 24px;
    margin-bottom: 24px;
  }}
  .scenario h2 {{
    color: #1d1d1f;
    font-size: 20px;
    margin-bottom: 16px;
  }}
  .scenario h3 {{
    color: #1d1d1f;
    font-size: 16px;
    margin: 16px 0 8px;
    font-weight: 600;
  }}
  .kpi-row {{
    display: flex;
    gap: 12px;
    margin: 16px 0;
    flex-wrap: wrap;
  }}
  .kpi {{
    background: white;
    border: 1px solid #e5e5e7;
    border-radius: 6px;
    padding: 12px 16px;
    flex: 1;
    min-width: 120px;
  }}
  .kpi.primary {{
    background: linear-gradient(135deg, #0071e3, #00c6ff);
    color: white;
    border: none;
  }}
  .kpi-label {{
    font-size: 12px;
    color: #86868b;
    margin-bottom: 4px;
  }}
  .kpi.primary .kpi-label {{ color: rgba(255,255,255,0.9); }}
  .kpi-value {{
    font-size: 20px;
    font-weight: 600;
  }}
  .action-box {{
    background: #fff8e1;
    border-left: 4px solid #ff9500;
    padding: 12px 16px;
    border-radius: 4px;
    margin: 12px 0;
  }}
  table {{
    width: 100%;
    border-collapse: collapse;
    margin: 12px 0;
    background: white;
  }}
  th, td {{
    text-align: left;
    padding: 8px 12px;
    border-bottom: 1px solid #e5e5e7;
  }}
  th {{
    background: #f5f5f7;
    font-weight: 600;
    color: #1d1d1f;
  }}
  .stars {{ color: #ff9500; font-size: 18px; }}
  .highlight {{
    background: #e3f2fd;
    padding: 12px;
    border-radius: 6px;
    border-left: 4px solid #0071e3;
  }}
  .arrow {{
    text-align: center;
    color: #0071e3;
    font-weight: bold;
    margin: 8px 0;
  }}
  ul, ol {{ margin-left: 24px; }}
  li {{ margin: 4px 0; }}
  .feature-list, .constraint-list {{ list-style: none; margin-left: 0; }}
  .constraint-list li {{
    background: #ffebee;
    border-left: 3px solid #ff3b30;
    padding: 8px 12px;
    margin: 4px 0;
    border-radius: 4px;
  }}
  .footer {{
    margin-top: 32px;
    padding-top: 16px;
    border-top: 1px solid #e5e5e7;
    color: #86868b;
    font-size: 12px;
    text-align: center;
  }}
  @media print {{
    body {{ background: white; padding: 0; }}
    .container {{ box-shadow: none; padding: 16px; }}
    .print-btn {{ display: none; }}
    .scenario {{ page-break-inside: avoid; }}
  }}
  @media (max-width: 600px) {{
    .container {{ padding: 16px; }}
    .kpi-row {{ flex-direction: column; }}
    .kpi {{ min-width: auto; }}
  }}
</style>
</head>
<body>
  <div class="container">
    <h1>📋 {title}</h1>
    <div class="meta">
      生成时间:{generated_at} | ai-project-delivery skill v1.5.0
    </div>
    <button class="print-btn" onclick="window.print()">🖨️ 打印 / 另存为 PDF</button>
    {body}
    <div class="footer">
      由 ai-project-delivery skill 生成 · 所有数据来源 CLI 工具的 JSON 输出
    </div>
  </div>
</body>
</html>
"""


def main() -> int:
    p = argparse.ArgumentParser(description="将 AI 评估结果导出为 HTML 报告")
    p.add_argument("--input", "-i", help="输入 JSON 文件路径(或 --stdin)")
    p.add_argument("--stdin", action="store_true", help="从标准输入读取 JSON")
    p.add_argument("--output", "-o", help="输出 HTML 文件路径(默认:report-{时间戳}.html)")
    args = p.parse_args()

    # 读取输入
    if args.stdin or (not args.input and not sys.stdin.isatty()):
        data = json.load(sys.stdin)
    elif args.input:
        with open(args.input, encoding="utf-8") as f:
            data = json.load(f)
    else:
        print("错误:请提供 --input 文件或使用 --stdin", file=sys.stderr)
        return 1

    # 自动检测类型并渲染
    title, body = detect_and_render(data)

    # 输出文件
    if args.output:
        out_path = Path(args.output)
    else:
        ts = datetime.now().strftime("%Y%m%d-%H%M%S")
        out_path = Path(f"report-{ts}.html")

    generated_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    html_content = HTML_TEMPLATE.format(
        title=html_escape(title),
        generated_at=generated_at,
        body=body,
    )

    with open(out_path, "w", encoding="utf-8") as f:
        f.write(html_content)

    print(f"✅ 报告已生成: {out_path}")
    print(f"   浏览器打开查看,或点击 [打印] 按钮另存为 PDF")
    return 0


if __name__ == "__main__":
    sys.exit(main())
