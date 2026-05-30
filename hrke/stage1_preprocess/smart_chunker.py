from hrke.config import PDF_CHUNK_MIN_CHARS


def chunk_by_sections(text: str, structure: list[dict]) -> list[dict]:
    if not structure:
        if text.strip():
            return [{"heading": "Root", "page": 1, "text": text.strip(), "level": 0}]
        return []

    chunks = []
    current_chunk = {"heading": "Preamble", "page": 1, "text": "", "level": 0}
    heading_stack = []

    for item in structure:
        if item["level"] <= 3:
            if current_chunk["text"].strip():
                chunks.append(current_chunk)
            heading_stack = [h for h in heading_stack if h["level"] < item["level"]]
            heading_stack.append(item)
            heading_path = " > ".join(h["text"] for h in heading_stack)
            current_chunk = {
                "heading": heading_path,
                "page": item["page"],
                "text": f"\n\n## {item['text']}\n\n",
                "level": item["level"],
            }
        else:
            current_chunk["text"] += item["text"] + " "

    if current_chunk["text"].strip():
        chunks.append(current_chunk)

    if not chunks:
        return []

    merged = []
    buffer = ""
    current_heading = chunks[0]["heading"]
    current_page = chunks[0]["page"]

    for chunk in chunks:
        if len(buffer) + len(chunk["text"]) < PDF_CHUNK_MIN_CHARS:
            buffer += chunk["text"]
        else:
            merged.append({"heading": current_heading, "page": current_page, "text": buffer.strip()})
            buffer = chunk["text"]
            current_heading = chunk["heading"]
            current_page = chunk["page"]

    if buffer.strip():
        merged.append({"heading": current_heading, "page": current_page, "text": buffer.strip()})

    return merged
