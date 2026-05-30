import json
from hrke.llm_client import call_llm, _safe_json
from hrke.models.knowledge_tree import KnowledgeNode
from hrke.models.node_types import NodeType
from hrke.config import CHEAP_MODEL, LLM_MAX_TOKENS_SIMPLE, MAX_ATOMIZER_CHARS


SYSTEM_PROMPT = """Extract atomic knowledge units from text.
Return a JSON array of { node_type, title, content, source_text, children }.
node_type: definition|principle|claim|example|code|step|concept|fact|note
Keep content brief. Each unit must be grounded in source text.
Return ONLY valid JSON, no markdown fences."""


def atomize_chunk(chunk_text: str, chunk_heading: str, page: int) -> list[KnowledgeNode]:
    user_prompt = f"""Heading: {chunk_heading}
Page: {page}

Text:
{chunk_text[:MAX_ATOMIZER_CHARS]}"""

    try:
        raw = call_llm(SYSTEM_PROMPT, user_prompt, model=CHEAP_MODEL, max_tokens=LLM_MAX_TOKENS_SIMPLE)
    except Exception:
        return []

    try:
        data = json.loads(_safe_json(raw))
        return _parse_nodes(data, chunk_heading, page)
    except json.JSONDecodeError:
        return []


def _parse_nodes(data: list[dict], parent_path: str, page: int) -> list[KnowledgeNode]:
    seen_ids = set()
    nodes = []
    for i, item in enumerate(data):
        base = item.get("node_type", "node")
        node_id = f"{parent_path}.{base}{i}".replace(" ", "_").lower()

        if node_id in seen_ids:
            node_id = f"{node_id}_{i}"
        seen_ids.add(node_id)

        try:
            node_type = NodeType(item.get("node_type", "concept"))
        except ValueError:
            node_type = NodeType.CONCEPT

        node = KnowledgeNode(
            node_id=node_id,
            node_type=node_type,
            title=item.get("title", "Untitled"),
            content=item.get("content", ""),
            source_page=page,
            source_text=item.get("source_text", "")[:300],
        )
        children_data = item.get("children", [])
        if children_data and isinstance(children_data, list):
            node.children = _parse_nodes(children_data, node_id, page)
        nodes.append(node)
    return nodes
