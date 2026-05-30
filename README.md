# BookSummirzer — HRKE Smart Book Generator

**Hierarchical Reasoning Knowledge Engine (HRKE):** A vectorless RAG system that transforms PDF books into structured, intelligent summaries using knowledge trees and reasoning-based traversal — no vector embeddings required for retrieval.

---

## How It Works

Instead of embedding documents into a vector database and running similarity search, HRKE builds a **hierarchical knowledge tree** from the source text and navigates it via logical relationships (explains, depends_on, leads_to, contradicts). This makes every answer traceable, explainable, and grounded in the original source.

### Pipeline

```
PDF Upload
    │
    ▼
┌── STAGE 1: DIMENSIONALITY REDUCTION ──────────────────┐
│  • PDF parsed via PyMuPDF (fitz)                      │
│  • Text chunked by detected sections/headings         │
│  • Chunks embedded with sentence-transformers         │
│  • KMeans clustering removes redundancy               │
│  • Capped at 50 clusters max                          │
└───────────────────────────────────────────────────────┘
    │
    ▼
┌── STAGE 2: INTENT + STRUCTURE EXTRACTION ─────────────┐
│  • Single LLM call (Gemma 2B — free tier)             │
│  • Extracts: thesis, audience, pedagogy, tone         │
│  • Builds high-level topic map (chapter hierarchy)    │
│  • Input capped at 3000 chars                         │
└───────────────────────────────────────────────────────┘
    │
    ▼
┌── STAGE 3: KNOWLEDGE TREE CONSTRUCTION ───────────────┐
│  • Per-chunk atomization (Gemma 2B — 1500 chars each) │
│  • Atomic units: definitions, claims, examples, code  │
│  • Relations + contradictions extracted in one call   │
│  • Tree assembled with parent-child + relation edges  │
└───────────────────────────────────────────────────────┘
    │
    ▼
┌── STAGE 4: INCREMENTAL BOOK GENERATION ───────────────┐
│  • Chapters planned from tree (Gemma 2B)              │
│  • Each chapter written individually (Qwen 7B)        │
│  • 2048 max tokens per chapter                        │
│  • Assembled into markdown → rendered to PDF (ReportLab)
└───────────────────────────────────────────────────────┘
    │
    ▼
Download PDF
```

---

## Architecture

```
booksummirzer/
├── app.py                          # Streamlit UI (single-page upload)
├── pyproject.toml                  # uv project config
├── hrke/
│   ├── config.py                   # Model tiering, token budgets, limits
│   ├── llm_client.py               # Rate-limited OpenRouter client
│   ├── pipeline.py                 # Full orchestrator
│   ├── models/
│   │   ├── node_types.py           # Enums: NodeType, RelationType, RelevanceClass
│   │   ├── knowledge_tree.py       # KnowledgeNode, KnowledgeTree, RelationEdge
│   │   └── book.py                 # Book, BookChapter, WriterIntent
│   ├── stage1_preprocess/
│   │   ├── pdf_parser.py           # PyMuPDF → text + heading structure
│   │   ├── smart_chunker.py        # Section-aware chunking
│   │   ├── clusterer.py            # sentence-transformers + KMeans
│   │   └── compressor.py           # Truncates oversized chunks
│   ├── stage2_intent/
│   │   └── intent_extractor.py     # Merged: WriterIntent + topic map
│   ├── stage3_tree/
│   │   ├── atomizer.py             # Text → atomic knowledge units
│   │   ├── relator.py              # Merged: relations + contradictions
│   │   └── tree_builder.py         # Assemble hierarchical tree
│   └── stage4_generation/
│       ├── chapter_planner.py      # Chapter outline from tree
│       ├── chapter_writer.py       # One chapter per LLM call
│       ├── book_assembler.py       # Stitch → full markdown
│       └── pdf_renderer.py         # ReportLab markdown → PDF
├── cache/
└── output/
```

---

## Token Optimization Details

Token usage was optimized aggressively to make the system viable on free-tier LLM APIs (OpenRouter free models).

### Optimization Summary

| Optimization | Before | After | Savings |
|---|---|---|---|
| LLM calls per book | 7 | **5** | −29% |
| Atomizer input per chunk | 6000 chars | **1500 chars** | −75% |
| Intent extraction input | 8000 chars | **3000 chars** | −63% |
| Chapter planner input | Full content (150 chars/node) | **Title + type only** | −80% |
| Chapter writer input | 7000 chars w/ metadata | **5000 chars, content only** | −29% |
| Max tokens (extraction) | 4096 | **512** | −88% |
| Max tokens (generation) | 4096 | **2048** | −50% |
| Max cluster chunks | Unlimited | **50** | Hard cap |
| Model tiering | Single model (Qwen 7B) | **Gemma 2B** (extraction) + **Qwen 7B** (writing) | Cost shift to free |

### Token Budget for a 300-Page Book

```
Stage                     Model       Input   Output   Calls   Total Tokens
─────────────────────────────────────────────────────────────────────────
Intent + topic map        Gemma 2B    750      300      1        1,050
Atomization (×50 chunks)  Gemma 2B    400      200     50       30,000
Relations + contradictions Gemma 2B  1,200     400      1        1,600
Chapter planning          Gemma 2B  1,500     500      1        2,000
Chapter writing (×10)     Qwen 7B   1,500     800     10       23,000
─────────────────────────────────────────────────────────────────────────
Total                                                 63       57,650
```

At OpenRouter pricing (~$0.07/1M tokens for Qwen 7B, free for Gemma 2B), this is approximately **$0.0016 per book** — essentially free.

### Key Strategies Used

1. **Model tiering** — Cheap/free models (Gemma 2B) handle extraction, classification, and planning. The smarter model (Qwen 7B) is reserved only for chapter generation.
2. **Call merging** — Intent extraction and topic mapping are one call instead of two. Relation extraction and contradiction detection are one call instead of two.
3. **Input minimization** — Only the most relevant text is sent to each LLM call. Metadata, formatting, and redundant content are stripped.
4. **Output constraints** — `max_tokens` is set per-task: 512 for extraction, 2048 for generation.
5. **Chunk capping** — After clustering, a hard cap of 50 chunks prevents unbounded token usage on large books.
6. **Rate limiting** — Built-in delay (12s between calls) respects OpenRouter free tier limits.

---

## Limitations

### Current

| Limitation | Description |
|---|---|
| **Free LLM quality** | Gemma 2B (used for extraction) can miss nuanced intent or produce noisy atomizations. Swap to a better model for higher accuracy. |
| **Synchronous processing** | The pipeline blocks the Streamlit UI until complete. A 500-page book takes ~10–20 minutes. |
| **No OCR** | Scanned/image-only PDFs (no text layer) will fail. Requires Tesseract integration. |
| **Tree depth** | Knowledge trees are limited to 3–4 levels by prompt design. Deeply nested concepts may be flattened. |
| **No caching** | Re-processing the same book re-runs all LLM calls. A disk cache for trees and intents would save time/cost. |
| **English only** | The system prompts are English-optimized. Multi-language support requires prompt localization. |
| **Code-heavy books** | Books with large code blocks may exceed token budgets per chunk. Code-dominant books benefit from larger `MAX_ATOMIZER_CHARS`. |

### Architectural

| Limitation | Description |
|---|---|
| **No streaming** | The PDF is fully generated server-side before download begins. No progressive rendering. |
| **Session persistence** | If the user closes the browser mid-processing, progress is lost (v1 design choice). |
| **Single-user** | Streamlit's architecture is single-threaded per session. Concurrent users share the rate limiter. |
| **OpenRouter dependency** | The system requires an internet connection and OpenRouter API key. No offline fallback. |

### Roadmap Ideas

- Background task queue (Celery / Redis) for asynchronous processing
- Disk-based cache for knowledge trees (skip repeated LLM calls)
- OCR fallback via Tesseract for scanned PDFs
- Configurable model selection per task in the UI
- Streaming PDF preview (chapter-by-chapter as they're generated)
- Multi-language support via localized prompts

---

## Usage

### Prerequisites

- Python 3.11+
- [uv](https://docs.astral.sh/uv/) package manager
- OpenRouter API key (free at https://openrouter.ai/keys)

### Quick Start

```bash
# Set your API key
$env:OPENROUTER_API_KEY = "sk-or-v1-..."

# Install dependencies (single command)
uv sync

# Run the app
uv run streamlit run app.py
```

Open your browser to `http://localhost:8501`, upload a PDF, and click **Generate Smart Book**.

### Configuration

All tunable parameters are in `hrke/config.py`:

| Parameter | Default | Description |
|---|---|---|
| `CHEAP_MODEL` | `google/gemma-2-2b-it` | Model for extraction/classification |
| `SMART_MODEL` | `qwen/qwen-2.5-7b-instruct` | Model for chapter generation |
| `LLM_MAX_TOKENS_SIMPLE` | `512` | Max output tokens for extraction |
| `LLM_MAX_TOKENS_COMPLEX` | `2048` | Max output tokens for generation |
| `MAX_CLUSTER_SUMMARIES` | `50` | Hard cap on chunks after clustering |
| `MAX_ATOMIZER_CHARS` | `1500` | Chars per chunk sent to atomizer |
| `MAX_INTENT_CHARS` | `3000` | Chars sent for intent extraction |
| `SECONDS_BETWEEN_REQUESTS` | `12` | Rate limit delay (respects free tier) |

---

## Technical Stack

| Component | Technology |
|---|---|
| UI framework | Streamlit |
| PDF parsing | PyMuPDF (fitz) |
| Text clustering | sentence-transformers (`all-MiniLM-L6-v2`) + scikit-learn KMeans |
| LLM provider | OpenRouter (OpenAI-compatible API) |
| Output PDF | ReportLab |
| Data models | Pydantic v2 |
| Package manager | uv |

---

## License

MIT
