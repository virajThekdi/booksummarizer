from enum import Enum


class NodeType(str, Enum):
    DEFINITION = "definition"
    PRINCIPLE = "principle"
    CLAIM = "claim"
    EXAMPLE = "example"
    CODE = "code"
    STEP = "step"
    CONCEPT = "concept"
    FACT = "fact"
    NOTE = "note"
    WARNING = "warning"


class RelationType(str, Enum):
    EXPLAINS = "explains"
    DEPENDS_ON = "depends_on"
    LEADS_TO = "leads_to"
    CONTRADICTS = "contradicts"
    EXTENDS = "extends"
    IMPROVES = "improves"
    PART_OF = "part_of"
    EXAMPLE_OF = "example_of"


class RelevanceClass(str, Enum):
    RELEVANT = "relevant"
    PARTIAL = "partial"
    LEGACY = "legacy"
