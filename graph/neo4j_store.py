import json
import logging
from typing import Optional, Any
from neo4j import GraphDatabase

from models.schema import GraphNode, GraphEdge
from graph.store import BaseGraphStore

class Neo4jGraphStore(BaseGraphStore):
    def __init__(self, uri, user, password):
        self.driver = GraphDatabase.driver(uri, auth=(user, password))
        
    def close(self):
        self.driver.close()

    def add_node(self, node: GraphNode):
        query = (
            "MERGE (s:SchemaSnapshot {node_id: $node_id}) "
            "SET s.source_id = $source_id, "
            "    s.source_type = $source_type, "
            "    s.snapshot_time = $snapshot_time, "
            "    s.schema_hash = $schema_hash, "
            "    s.column_count = $column_count, "
            "    s.version_number = $version_number, "
            "    s.schema_json = $schema_json"
        )
        with self.driver.session() as session:
            session.run(query, 
                        node_id=node.node_id,
                        source_id=node.source_id,
                        source_type=node.source_type.value,
                        snapshot_time=node.snapshot_time.isoformat(),
                        schema_hash=node.schema_hash,
                        column_count=node.column_count,
                        version_number=node.version_number,
                        schema_json=node.schema_json)

    def add_edge(self, edge: GraphEdge):
        query = (
            "MATCH (a:SchemaSnapshot {node_id: $source_id}), (b:SchemaSnapshot {node_id: $target_id}) "
            "MERGE (a)-[r:EVOLVED_TO {edge_id: $edge_id}]->(b) "
            "SET r.drift_score = $drift_score, "
            "    r.drift_class = $drift_class, "
            "    r.added_columns = $added_columns, "
            "    r.removed_columns = $removed_columns, "
            "    r.type_changes = $type_changes, "
            "    r.renamed_columns = $renamed_columns, "
            "    r.timestamp = $timestamp"
        )
        with self.driver.session() as session:
            session.run(query,
                        source_id=edge.source_node_id,
                        target_id=edge.target_node_id,
                        edge_id=edge.edge_id,
                        drift_score=edge.drift_score,
                        drift_class=edge.drift_class.value,
                        added_columns=json.dumps(edge.added_columns),
                        removed_columns=json.dumps(edge.removed_columns),
                        type_changes=json.dumps(edge.type_changes),
                        renamed_columns=json.dumps(edge.renamed_columns),
                        timestamp=edge.timestamp.isoformat())

    def get_node(self, node_id: str) -> Optional[GraphNode]:
        query = "MATCH (s:SchemaSnapshot {node_id: $node_id}) RETURN s"
        with self.driver.session() as session:
            result = session.run(query, node_id=node_id)
            record = result.single()
            if record:
                s = record["s"]
                return GraphNode(
                    node_id=s["node_id"],
                    source_id=s["source_id"],
                    source_type=s["source_type"],
                    snapshot_time=s["snapshot_time"],
                    schema_hash=s["schema_hash"],
                    schema_json=s["schema_json"],
                    column_count=s["column_count"],
                    version_number=s["version_number"]
                )
        return None

    def get_graph(self) -> Any:
        # Returns the driver for Neo4j specific queries outside base store definitions
        return self.driver
