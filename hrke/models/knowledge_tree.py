from pydantic import BaseModel, Field
from typing import Optional
from .node_types import NodeType, RelationType, RelevanceClass


class RelationEdge(BaseModel):
    source_id: str
    target_id: str
    relation: RelationType
    description: Optional[str] = None


class KnowledgeNode(BaseModel):
    node_id: str = Field(description="Unique identifier, e.g. 'ch2.s3.def1'")
    node_type: NodeType
    title: str
    content: str
    source_page: Optional[int] = None
    source_text: str = Field(description="Verbatim source excerpt for grounding")
    relevance: RelevanceClass = RelevanceClass.RELEVANT
    modern_note: Optional[str] = Field(default=None, description="Modern alternative if LEGACY")
    children: list["KnowledgeNode"] = Field(default_factory=list)
    relations: list[RelationEdge] = Field(default_factory=list)


class KnowledgeTree(BaseModel):
    root_topic: str
    nodes: list[KnowledgeNode] = Field(default_factory=list)
    relations: list[RelationEdge] = Field(default_factory=list)
    contradictions: list[dict] = Field(
        default_factory=list,
        description="List of {node_a, node_b, description} pairs",
    )

    def find_node(self, node_id: str) -> KnowledgeNode | None:
        def _search(nodes: list[KnowledgeNode]) -> KnowledgeNode | None:
            for node in nodes:
                if node.node_id == node_id:
                    return node
                child = _search(node.children)
                if child:
                    return child
            return None
        return _search(self.nodes)
