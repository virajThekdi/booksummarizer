from hrke.models.book import Book, BookChapter, WriterIntent


def assemble_book(
    title: str,
    intent: WriterIntent,
    chapters: list[dict],
    chapter_contents: list[str],
) -> Book:
    book = Book(title=title, writer_intent=intent)
    full_md = []

    pairs = list(zip(chapters, chapter_contents))
    for i, (plan, content) in enumerate(pairs, start=1):
        chapter = BookChapter(
            title=plan.get("title", "Untitled"),
            content=content,
            order=i,
            node_ids_used=plan.get("node_ids", []),
        )
        book.chapters.append(chapter)
        full_md.append(content)

    book.full_markdown = "\n\n".join(full_md)
    return book
