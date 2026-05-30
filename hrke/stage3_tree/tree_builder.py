from hrke.models.knowledge_tree import KnowledgeTree, KnowledgeNode, RelationEdge


def assemble_tree(
    root_topic: str,
    all_nodes: list[KnowledgeNode],
    relations: list[RelationEdge],
    contradictions: list[dict],
) -> KnowledgeTree:
    tree = KnowledgeTree(root_topic=root_topic)
    tree.nodes = _build_hierarchy(all_nodes)
    tree.relations = relations
    tree.contradictions = contradictions
    return tree


def _build_hierarchy(nodes: list[KnowledgeNode]) -> list[KnowledgeNode]:
    node_map = {}
    for node in nodes:
        node.children = []
        node_map[node.node_id] = node

    root_nodes = []
    for node in nodes:
        parent_id = _find_parent_id(node.node_id)
        if parent_id and parent_id in node_map:
            node_map[parent_id].children.append(node)
        else:
            root_nodes.append(node)

    return root_nodes if root_nodes else nodes


def _find_parent_id(node_id: str) -> str | None:
    parts = node_id.rsplit(".", 1)
    return parts[0] if len(parts) > 1 else None
