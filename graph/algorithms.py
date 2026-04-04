import networkx as nx
from typing import List, Dict, Tuple, Any

class GraphAlgorithms:
    def __init__(self, nx_graph: nx.DiGraph):
        self.g = nx_graph

    def shortest_migration_path(self, source_node_id: str, target_node_id: str) -> List[Dict[str, Any]]:
        """
        Runs Dijkstra to find the lowest-disruption migration path.
        Returns ordered list of intermediate versions and their diffs (edges).
        """
        try:
            path = nx.shortest_path(self.g, source=source_node_id, target=target_node_id, weight='drift_score')
            # Collect the edges along the path
            migration_steps = []
            for i in range(len(path) - 1):
                u = path[i]
                v = path[i+1]
                edge_data = self.g.get_edge_data(u, v)
                migration_steps.append({
                    "from_node": u,
                    "to_node": v,
                    "edge": edge_data
                })
            return migration_steps
        except nx.NetworkXNoPath:
            return []
        except nx.NodeNotFound:
            return []

    def detect_breaking_changes(self, start_node_id: str) -> List[List[str]]:
        """
        Flag any path where cumulative drift_score in sliding window of 3 versions > 1.5.
        """
        flagged_paths = []
        if start_node_id not in self.g:
            return flagged_paths
            
        # Helper to do a DFS up to depth 3
        # Since it's a sliding window, we could just evaluate all paths of length 3
        # If it exceeds 1.5, we flag it.
        # It's an evolving graph, usually out-degree is 1 (linear chain), or 2 if forked.
        
        edges = nx.bfs_edges(self.g, start_node_id, depth_limit=3)
        # Reconstruct paths up to length 3
        # To do a sliding window comprehensively on the whole graph for a source:
        # Instead, we just check descendants from this node up to depth 3.
        
        # A simpler way to get all simple paths of length up to 3:
        # Actually NetworkX has all_simple_paths but we don't have a specific target.
        # We can implement a recursive DFS to track paths up to length 3.
        
        def dfs(current: str, path: List[str], current_score: float):
            if len(path) == 4: # Window of 3 edges = 4 nodes
                return
                
            for neighbor in self.g.successors(current):
                edge_data = self.g.get_edge_data(current, neighbor)
                # Ignore custom edges like SHARED_SCHEMA that don't have drift_score
                score = edge_data.get('drift_score', 0.0)
                new_score = current_score + score
                new_path = path + [neighbor]
                
                if new_score > 1.5:
                    flagged_paths.append(new_path)
                
                dfs(neighbor, new_path, new_score)

        dfs(start_node_id, [start_node_id], 0.0)
        return flagged_paths

    def find_lca(self, node_id_1: str, node_id_2: str) -> str:
        """
        Find Lowest Common Ancestor. We reverse the graph to search ancestors.
        nx.lowest_common_ancestor works on directed graphs (DAGs)
        where edges point from earlier versions to later versions.
        """
        try:
            lca = nx.lowest_common_ancestor(self.g, node_id_1, node_id_2)
            return lca
        except Exception:
            return None

    def detect_divergence(self, source_id: str) -> List[Dict[str, Any]]:
        """
        Find nodes sharing common ancestor but diverged. 
        List pairs where divergence_score > 2.0.
        """
        divergent_pairs = []
        # Find all nodes for this source_id
        source_nodes = [n for n, d in self.g.nodes(data=True) if d.get('source_id') == source_id]
        
        # In a real scenario, we might only find the "leaves" (sink nodes) 
        # or heads of branches to check divergence.
        # A node is a leaf if out_degree == 0
        leaves = [n for n in source_nodes if self.g.out_degree(n) == 0]
        
        if len(leaves) < 2:
            return divergent_pairs # No branches
            
        # Check pairwise divergence for leaves
        for i in range(len(leaves)):
            for j in range(i+1, len(leaves)):
                n1 = leaves[i]
                n2 = leaves[j]
                lca = self.find_lca(n1, n2)
                if lca:
                    # distance from lca to n1
                    path1 = nx.shortest_path(self.g, source=lca, target=n1, weight='drift_score')
                    dist1 = nx.shortest_path_length(self.g, source=lca, target=n1, weight='drift_score')
                    dist2 = nx.shortest_path_length(self.g, source=lca, target=n2, weight='drift_score')
                    
                    divergence_score = dist1 + dist2
                    if divergence_score > 2.0:
                        divergent_pairs.append({
                            "node_1": n1,
                            "node_2": n2,
                            "lca": lca,
                            "divergence_score": divergence_score
                        })
                        
        return divergent_pairs
