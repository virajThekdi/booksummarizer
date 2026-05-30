import fitz


def parse_pdf(file_path: str) -> tuple[str, list[dict]]:
    doc = fitz.open(file_path)
    full_text = []
    structure = []

    for page_num, page in enumerate(doc, start=1):
        text = page.get_text()
        full_text.append(text)

        blocks = page.get_text("dict")["blocks"]
        for block in blocks:
            if block["type"] == 0:
                for line in block["lines"]:
                    for span in line["spans"]:
                        font_size = span["size"]
                        text_content = span["text"].strip()
                        if not text_content:
                            continue
                        if font_size > 16:
                            level = 1
                        elif font_size > 14:
                            level = 2
                        elif font_size > 12:
                            level = 3
                        else:
                            level = 4
                        structure.append({
                            "page": page_num,
                            "level": level,
                            "text": text_content,
                            "font": span["font"],
                        })

    doc.close()
    return "\n".join(full_text), structure
