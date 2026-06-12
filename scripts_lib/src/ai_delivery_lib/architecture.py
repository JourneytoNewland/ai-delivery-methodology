"""
L1-L4 工程链路层级推荐核心逻辑(纯计算,无 CLI 依赖)

被 architecture_picker.py / priority_quickpick.py 复用。
"""
from dataclasses import dataclass


LAYERS = {
    "L1": {
        "name": "L1 交互式生成(LLM)",
        "ability": "纯Prompt工程的「生成」能力",
        "use_when": "内容生成、常识问答、文本改写等无需特定业务知识的任务",
        "stack": "LLM API + Prompt模板 + 缓存",
        "complexity": 1,
        "cost": 1,
    },
    "L2": {
        "name": "L2 知识检索增强(RAG)",
        "ability": "懂「行业」能「生成」,嵌入业务知识",
        "use_when": "需要引用业务知识/文档/法规/产品手册等专有信息的问答",
        "stack": "LLM + Embedding模型 + 向量库 + 文档解析",
        "complexity": 2,
        "cost": 2,
    },
    "L3": {
        "name": "L3 单智能体(Agent)",
        "ability": "会用「工具」,具备任务规划+推理+工具调用",
        "use_when": "需要调用外部API/查询数据库/操作系统的复杂任务",
        "stack": "LLM + Agent框架(LangChain/AutoGen) + 工具集 + RAG + 记忆",
        "complexity": 3,
        "cost": 3,
    },
    "L4": {
        "name": "L4 多智能体网络(Agentic AI)",
        "ability": "能够「协作」,多Agent协同+反馈优化",
        "use_when": "需要多角色协作、多步骤编排、专家会诊的复杂任务",
        "stack": "LLM + 多Agent编排框架 + 通信协议 + 反馈学习 + 监控",
        "complexity": 4,
        "cost": 4,
    },
}


@dataclass
class ArchDecision:
    """工程链路层级推荐结果"""
    name: str | None
    need_knowledge: bool
    need_tools: bool
    need_multi_agent: bool
    recommended: str
    recommended_name: str
    ability: str
    use_when: str
    stack: str
    complexity: int
    cost: int
    decision_path: list
    upgrade_path: list
    rationale: str


def pick_layer(need_knowledge: bool, need_tools: bool, need_multi_agent: bool) -> tuple:
    """决策逻辑:多智能体 > 工具 > 知识 > 全部不要"""
    path = []
    if need_multi_agent:
        path.append("检测到多智能体协作需求 → 提升至L4")
        return "L4", path
    if need_tools:
        path.append("检测到工具调用需求 → 提升至L3")
        if need_knowledge:
            path.append("同时需要知识检索 → L3 内嵌RAG")
        return "L3", path
    if need_knowledge:
        path.append("检测到业务知识需求 → 提升至L2")
        return "L2", path
    path.append("无知识/工具/协作需求 → 保持L1")
    return "L1", path


def recommend(name: str | None, need_knowledge: bool, need_tools: bool,
              need_multi_agent: bool) -> ArchDecision:
    """生成完整的架构推荐结果"""
    layer_key, decision_path = pick_layer(need_knowledge, need_tools, need_multi_agent)
    layer = LAYERS[layer_key]

    upgrade_path = []
    if layer_key == "L1":
        upgrade_path.append("L1→L2: 当用户开始问业务专有问题,且L1答案不够准")
        upgrade_path.append("L2→L3: 当用户需要查询数据/调用API完成动作")
        upgrade_path.append("L3→L4: 当任务需要多角色协作(规划+执行+审核)")
    elif layer_key == "L2":
        upgrade_path.append("L2→L3: 当需要调用外部系统(数据库/CRM/工单系统)")
        upgrade_path.append("L3→L4: 当多角色协作能显著提升效果")
    elif layer_key == "L3":
        upgrade_path.append("L3→L4: 当单Agent难以处理复杂多步任务,且多Agent能拆分提速")

    not_needed = []
    if not need_multi_agent:
        not_needed.append("多智能体协作")
    if not need_tools:
        not_needed.append("工具调用")
    if not need_knowledge:
        not_needed.append("业务知识检索")
    if not not_needed:
        not_needed.append("上述能力的更高层级")
    rationale = (
        f"基于「简单原则」:不需要{'、'.join(not_needed)},"
        f"推荐最低够用层级 L{layer['complexity']}。"
    )

    return ArchDecision(
        name=name,
        need_knowledge=need_knowledge,
        need_tools=need_tools,
        need_multi_agent=need_multi_agent,
        recommended=layer_key,
        recommended_name=layer["name"],
        ability=layer["ability"],
        use_when=layer["use_when"],
        stack=layer["stack"],
        complexity=layer["complexity"],
        cost=layer["cost"],
        decision_path=decision_path,
        upgrade_path=upgrade_path,
        rationale=rationale,
    )
