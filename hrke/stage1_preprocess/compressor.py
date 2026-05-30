def compress_chunks(chunks: list[dict]) -> list[dict]:
    compressed = []
    for chunk in chunks:
        text = chunk["text"]
        words = text.split()
        if len(words) > 500:
            compressed_text = " ".join(words[:100]) + "\n\n[...]\n\n" + " ".join(words[-100:])
            chunk["text"] = compressed_text
        compressed.append(chunk)
    return compressed
