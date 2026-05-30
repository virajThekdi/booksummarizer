import json
from pydantic import ValidationError
from hrke.llm_client import call_llm, _safe_json
from hrke.models.book import WriterIntent
from hrke.config import CHEAP_MODEL, LLM_MAX_TOKENS_SIMPLE, MAX_INTENT_CHARS


SYSTEM_PROMPT = """Analyze book content and output a JSON object with two keys:
1. "intent": { thesis, target_audience, pedagogical_style, key_arguments (array), tone, structure_rationale }
2. "topic_map": array of { name, level, children } representing the book's chapter/section hierarchy

Be concise. Use ONLY the provided text.

Return ONLY valid JSON, no markdown fences, no extra text."""


def extract_intent_and_topics(compressed_text: str) -> tuple[WriterIntent, list[dict]]:
    user_prompt = f"""From the text below, extract the writer's intent and a high-level topic map.

Return JSON:
{{
  "intent": {{ "thesis": "...", "target_audience": "...", "pedagogical_style": "...", "key_arguments": [], "tone": "...", "structure_rationale": "..." }},
  "topic_map": [{{ "name": "...", "level": 1, "children": [] }}]
}}

Text:
{compressed_text[:MAX_INTENT_CHARS]}"""

    try:
        raw = call_llm(SYSTEM_PROMPT, user_prompt, model=CHEAP_MODEL, max_tokens=LLM_MAX_TOKENS_SIMPLE)
    except Exception as e:
        return WriterIntent(
            thesis=f"Could not determine (LLM error: {e})",
            target_audience="Could not determine",
            pedagogical_style="Could not determine",
            key_arguments=[],
            tone="Could not determine",
        ), []

    try:
        data = json.loads(_safe_json(raw))
        intent_data = data.get("intent", {})
        intent = WriterIntent(**intent_data)
        topic_map = data.get("topic_map", [])
        if not isinstance(topic_map, list):
            topic_map = []
        return intent, topic_map
    except (json.JSONDecodeError, ValidationError):
        return WriterIntent(
            thesis="Could not determine",
            target_audience="Could not determine",
            pedagogical_style="Could not determine",
            key_arguments=[],
            tone="Could not determine",
        ), []
