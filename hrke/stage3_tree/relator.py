import json
from hrke.llm_client import call_llm, _safe_json
from hrke.models.knowledge_tree import KnowledgeNode, RelationEdge
from hrke.models.node_types import RelationType
from hrke.config import CHEAP_MODEL, LLM_MAX_TOKENS_SIMPLE


SYSTEM_PROMPT = """Given knowledge nodes, extract:
1. Relationships between nodes (explains|depends_on|leads_to|contradicts|extends|improves|part_of|example_of)
2. Contradictions (two nodes making opposing claims)

Return JSON with two keys:
- "relations": [{ source_id, target_id, relation, description }]
- "contradictions": [{ node_a_id, node_b_id, topic, description }]

Return ONLY valid JSON, no markdown fences."""


def extract_relations_and_contradictions(
    nodes: list[KnowledgeNode],
) -> tuple[list[RelationEdge], list[dict]]:
    summaries = []
    for n in nodes:
        summaries.append({
            "node_id": n.node_id,
            "title": n.title,
            "type": n.node_type.value,
            "content": n.content[:150],
        })

    summaries_json = json.dumps(summaries, indent=2)
    if len(summaries_json) > 4000:
        summaries_json = summaries_json[:4000] + "\n...]"

    user_prompt = f"""Extract relations and contradictions from these nodes.

Nodes:
{summaries_json}

Return {{ "relations": [], "contradictions": [] }}"""

    try:
        raw = call_llm(SYSTEM_PROMPT, user_prompt, model=CHEAP_MODEL, max_tokens=LLM_MAX_TOKENS_SIMPLE)
    except Exception:
        return [], []

    try:
        data = json.loads(_safe_json(raw))
    except json.JSONDecodeError:
        return [], []

    relations_data = data.get("relations", [])
    edges = []
    for item in relations_data:
        if not isinstance(item, dict):
            continue
        try:
            rel = RelationType(item.get("relation", "extends"))
        except ValueError:
            rel = RelationType.EXTENDS
        edges.append(RelationEdge(
            source_id=item.get("source_id", ""),
            target_id=item.get("target_id", ""),
            relation=rel,
            description=item.get("description", ""),
        ))

    contradictions = data.get("contradictions", [])
    if not isinstance(contradictions, list):
        contradictions = []

    return edges, contradictions
