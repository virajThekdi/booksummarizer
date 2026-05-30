import os
import uuid
from pathlib import Path

from hrke.llm_client import set_api_key
from hrke.models.book import Book
from hrke.models.knowledge_tree import KnowledgeTree

from hrke.stage1_preprocess.pdf_parser import parse_pdf
from hrke.stage1_preprocess.smart_chunker import chunk_by_sections
from hrke.stage1_preprocess.clusterer import cluster_chunks
from hrke.stage1_preprocess.compressor import compress_chunks

from hrke.stage2_intent.intent_extractor import extract_intent_and_topics

from hrke.stage3_tree.atomizer import atomize_chunk
from hrke.stage3_tree.relator import extract_relations_and_contradictions
from hrke.stage3_tree.tree_builder import assemble_tree

from hrke.stage4_generation.chapter_planner import plan_chapters
from hrke.stage4_generation.chapter_writer import write_chapter
from hrke.stage4_generation.book_assembler import assemble_book
from hrke.stage4_generation.pdf_renderer import render_book_to_pdf

from hrke.config import MAX_CLUSTER_SUMMARIES


class HRKEPipeline:
    def __init__(self, api_key: str = "", progress_callback=None):
        self.progress_callback = progress_callback or (lambda msg, pct: None)
        if api_key:
            set_api_key(api_key)

    def _progress(self, msg: str, pct: float):
        if self.progress_callback:
            self.progress_callback(msg, pct)

    def run(self, pdf_path: str, output_dir: str = "output") -> str:
        self._progress("Parsing PDF...", 5)
        raw_text, structure = parse_pdf(pdf_path)
        if not raw_text.strip():
            raise ValueError("No extractable text found in this PDF. It may be a scanned document (no OCR).")

        self._progress("Chunking by sections...", 10)
        chunks = chunk_by_sections(raw_text, structure)
        if not chunks:
            raise ValueError("No content could be extracted from this PDF.")

        self._progress("Clustering similar content...", 20)
        clustered = cluster_chunks(chunks)

        self._progress("Compressing and capping...", 25)
        compressed = compress_chunks(clustered)[:MAX_CLUSTER_SUMMARIES]

        compressed_text = "\n\n".join(c["text"] for c in compressed)

        self._progress("Extracting writer's intent + topic map...", 35)
        intent, topic_map = extract_intent_and_topics(compressed_text)
        self._progress(f"Intent: {intent.thesis[:60]}...", 40)

        self._progress("Atomizing knowledge...", 55)
        all_nodes = []
        for chunk in compressed:
            nodes = atomize_chunk(chunk["text"], chunk["heading"], chunk["page"])
            all_nodes.extend(nodes)

        self._progress("Extracting relations + contradictions...", 65)
        relations, contradictions = extract_relations_and_contradictions(all_nodes)

        self._progress("Building knowledge tree...", 75)
        if topic_map and isinstance(topic_map[0], dict):
            root_topic = topic_map[0].get("name", intent.thesis[:60])
        else:
            root_topic = intent.thesis[:60]
        tree = assemble_tree(root_topic, all_nodes, relations, contradictions)

        self._progress("Planning chapters...", 80)
        chapter_plans = plan_chapters(tree, intent)

        if not chapter_plans:
            chapter_plans = [
                {"title": f"Chapter {i+1}", "description": "", "node_ids": []}
                for i in range(min(3, max(1, len(all_nodes) // 5)))
            ]

        self._progress("Writing chapters...", 85)
        chapter_contents = []
        total = len(chapter_plans)
        for i, plan in enumerate(chapter_plans):
            node_ids = plan.get("node_ids", [])
            relevant = [n for n in all_nodes if n.node_id in node_ids]
            if not relevant:
                relevant = all_nodes[i::max(len(chapter_plans), 1)]

            content = write_chapter(plan, relevant, intent)
            chapter_contents.append(content)
            pct = 85 + int((i + 1) / total * 10)
            self._progress(f"Writing chapter {i+1}/{total}: {plan.get('title', 'Untitled')}", pct)

        self._progress("Assembling book...", 96)
        pdf_name = Path(pdf_path).stem
        book = assemble_book(pdf_name, intent, chapter_plans, chapter_contents)

        self._progress("Rendering PDF...", 98)
        os.makedirs(output_dir, exist_ok=True)
        unique_id = uuid.uuid4().hex[:8]
        output_path = os.path.join(output_dir, f"{pdf_name}_{unique_id}.pdf")

        render_book_to_pdf(pdf_name, book.full_markdown, output_path)

        self._progress("Complete!", 100)
        return output_path
