from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
import networkx as nx

from models.schema import GraphNode, GraphEdge

class BaseGraphStore(ABC):
    @abstractmethod
    def add_node(self, node: GraphNode):
        pass

    @abstractmethod
    def add_edge(self, edge: GraphEdge):
        pass

    @abstractmethod
    def get_node(self, node_id: str) -> Optional[GraphNode]:
        pass

    @abstractmethod
    def get_graph(self) -> Any:
        pass


class NetworkXGraphStore(BaseGraphStore):
    def __init__(self):
        # Directed graph to maintain the evolution history DAG
        self.g = nx.DiGraph()
        
    def add_node(self, node: GraphNode):
        self.g.add_node(
            node.node_id, 
            source_id=node.source_id,
            source_type=node.source_type.value,
            snapshot_time=node.snapshot_time,
            schema_json=node.schema_json,
            schema_hash=node.schema_hash,
            column_count=node.column_count,
            version_number=node.version_number
        )

    def add_edge(self, edge: GraphEdge):
        self.g.add_edge(
            edge.source_node_id,
            edge.target_node_id,
            edge_id=edge.edge_id,
            drift_score=edge.drift_score,
            drift_class=edge.drift_class.value,
            added_columns=edge.added_columns,
            removed_columns=edge.removed_columns,
            type_changes=edge.type_changes,
            renamed_columns=edge.renamed_columns,
            timestamp=edge.timestamp
        )
        
    def add_custom_edge(self, source_id: str, target_id: str, edge_type: str, **kwargs):
        """Used for SHARED_SCHEMA or ENVIRONMENT edges that are not standard diff edges."""
        self.g.add_edge(source_id, target_id, edge_type=edge_type, **kwargs)

    def get_node(self, node_id: str) -> Optional[GraphNode]:
        if not self.g.has_node(node_id):
            return None
        # the properties are stored as dict, but mapping them back to GraphNode is needed if requested
        # For simplicity in NetworkX, we just use the graph attributes
        return self.g.nodes[node_id]

    def get_graph(self) -> nx.DiGraph:
        return self.g
