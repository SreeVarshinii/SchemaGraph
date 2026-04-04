from typing import List
import uuid

from models.schema import SchemaSnapshot, GraphNode, GraphEdge
from graph.store import BaseGraphStore
from diff.engine import SchemaDiffEngine

class GraphBuilder:
    def __init__(self, store: BaseGraphStore):
        self.store = store

    def build_from_snapshots(self, snapshots: List[SchemaSnapshot]):
        """
        Takes a time-ordered list of snapshots and builds the schema graph.
        Snapshots should be sorted by snapshot_time ASC.
        """
        # Group snapshots by source_id
        source_chains = {}
        for snap in snapshots:
            if snap.source_id not in source_chains:
                source_chains[snap.source_id] = []
            source_chains[snap.source_id].append(snap)
            
        hash_to_node = {}

        for source_id, chain in source_chains.items():
            prev_node = None
            for i, snap in enumerate(chain):
                # Construct GraphNode
                node = GraphNode(
                    node_id="", # will auto-generate
                    source_id=snap.source_id,
                    source_type=snap.source_type,
                    snapshot_time=snap.snapshot_time,
                    schema_json=snap.schema_json,
                    schema_hash=snap.schema_hash,
                    column_count=len(snap.columns),
                    version_number=i + 1
                )
                self.store.add_node(node)

                # Check if this exact schema exists in another source (SHARED_SCHEMA)
                if node.schema_hash in hash_to_node:
                    other_node_id = hash_to_node[node.schema_hash]
                    if other_node_id != node.node_id:
                        # Add a shared schema edge (bi-directional conceptually, but we add 2 directed edges)
                        self.store.add_custom_edge(
                            node.node_id, other_node_id, edge_type="SHARED_SCHEMA"
                        )
                        self.store.add_custom_edge(
                            other_node_id, node.node_id, edge_type="SHARED_SCHEMA"
                        )
                else:
                    hash_to_node[node.schema_hash] = node.node_id

                # Create DIFF edge if there's a previous node in the same source
                if prev_node is not None:
                    # To calculate diff, we need the raw SchemaSnapshot objects
                    prev_snap = chain[i - 1]
                    diff = SchemaDiffEngine.compute_diff(prev_snap, snap)
                    
                    edge = GraphEdge(
                        edge_id=str(uuid.uuid4()),
                        source_node_id=prev_node.node_id,
                        target_node_id=node.node_id,
                        drift_score=diff.drift_score,
                        drift_class=diff.drift_class,
                        added_columns=diff.added_columns,
                        removed_columns=diff.removed_columns,
                        type_changes=[tc.model_dump() for tc in diff.type_changes],
                        renamed_columns=[rc.model_dump() for rc in diff.renamed_columns],
                        timestamp=snap.snapshot_time
                    )
                    self.store.add_edge(edge)
                    
                prev_node = node
