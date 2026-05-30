import json
from hrke.llm_client import call_llm, _safe_json
from hrke.models.book import WriterIntent
from hrke.models.knowledge_tree import KnowledgeTree
from hrke.config import SMART_MODEL, LLM_MAX_TOKENS_COMPLEX


SYSTEM_PROMPT = """Plan chapters from a knowledge tree.
Return a JSON array of { title, description, node_ids (array), order }.
Each chapter covers a coherent set of concepts. Use only the node titles and types provided.
Return ONLY valid JSON, no markdown fences."""


def plan_chapters(tree: KnowledgeTree, intent: WriterIntent) -> list[dict]:
    node_list = []
    for node in tree.nodes:
        node_list.append({
            "id": node.node_id,
            "title": node.title,
            "type": node.node_type.value,
            "child_count": len(node.children),
        })

    node_list_json = json.dumps(node_list, indent=2)
    if len(node_list_json) > 4000:
        node_list_json = node_list_json[:4000] + "\n...]"

    user_prompt = f"""Root topic: {tree.root_topic}
Writer style: {intent.pedagogical_style}
Audience: {intent.target_audience}

Nodes:
{node_list_json}

Return chapter plan array."""

    try:
        raw = call_llm(SYSTEM_PROMPT, user_prompt, model=SMART_MODEL, max_tokens=LLM_MAX_TOKENS_COMPLEX)
    except Exception:
        return []

    try:
        data = json.loads(_safe_json(raw))
        return data if isinstance(data, list) else []
    except json.JSONDecodeError:
        return []
