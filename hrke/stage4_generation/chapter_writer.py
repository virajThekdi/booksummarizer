from hrke.llm_client import call_llm
from hrke.models.book import WriterIntent
from hrke.models.knowledge_tree import KnowledgeNode
from hrke.config import SMART_MODEL, LLM_MAX_TOKENS_COMPLEX


SYSTEM_PROMPT = """Write one chapter of a smart book using provided knowledge nodes.
Ground every statement in the node content. Output markdown.
Do NOT invent facts. If a node is empty, skip it."""


def write_chapter(
    chapter_plan: dict,
    relevant_nodes: list[KnowledgeNode],
    intent: WriterIntent,
) -> str:
    chapter_title = chapter_plan.get("title", "Untitled Chapter")
    chapter_description = chapter_plan.get("description", "")

    node_texts = []
    for n in relevant_nodes:
        rel_note = f"\n*Modern note:* {n.modern_note}" if n.modern_note else ""
        node_texts.append(f"{n.content}{rel_note}")

    nodes_block = "\n\n".join(node_texts)

    user_prompt = f"""Chapter: {chapter_title}
Description: {chapter_description}
Style: {intent.pedagogical_style}
Tone: {intent.tone}

Content:
{nodes_block[:5000]}

Output markdown. Start with "# {chapter_title}"."""

    try:
        return call_llm(SYSTEM_PROMPT, user_prompt, model=SMART_MODEL, max_tokens=LLM_MAX_TOKENS_COMPLEX)
    except Exception:
        return f"# {chapter_title}\n\n*Chapter could not be generated due to an LLM error.*"
