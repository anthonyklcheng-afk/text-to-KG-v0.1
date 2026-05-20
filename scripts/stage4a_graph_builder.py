#!/usr/bin/env python3
"""
Graph Builder (Deterministic)

Constructs knowledge graph from SVO triples.
- Nodes: unique entities (subjects, objects, X placeholders)
- Edges: relations (verbs) with aggregation and metadata
- Metadata: graph statistics (density, degree, components)

Input: JSON array of annotated triples
Output: Graph JSON with nodes, edges, and metadata
"""

import json
import sys
from pathlib import Path
from typing import List, Dict, Any, Set, Tuple
from collections import defaultdict


class GraphBuilder:
    """Build knowledge graph from SVO triples."""
    
    def __init__(self, debug: bool = False):
        self.debug = debug
        self.nodes = {}
        self.edges = {}
        self.triples_count = 0
    
    def build(self, triples: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Build graph from triples.
        
        Args:
            triples: List of SVO triples with annotations
            
        Returns:
            Graph dict with nodes, edges, metadata
        """
        self.triples_count = len(triples)
        
        if self.debug:
            print(f"[BUILDER] Pass 1: Collecting {len(triples)} triples...", file=sys.stderr)
        
        # Pass 1: Create nodes
        for triple in triples:
            self._ensure_node(triple["subject"])
            self._ensure_node(triple["object"])
        
        if self.debug:
            print(f"[BUILDER] Pass 2: Building edges with aggregation...", file=sys.stderr)
        
        # Pass 2: Build edges with aggregation
        for triple in triples:
            self._add_edge(triple)
        
        if self.debug:
            print(f"[BUILDER] Pass 3: Computing metadata...", file=sys.stderr)
        
        # Pass 3: Compute metadata
        metadata = self._compute_metadata()
        
        # Format output
        nodes_list = [
            {
                "id": node_id,
                "in_degree": data["in_degree"],
                "out_degree": data["out_degree"],
                "frequency": data["frequency"],
                "aggregated_confidence": round(data["aggregated_confidence"], 2),
            }
            for node_id, data in self.nodes.items()
        ]
        
        edges_list = []
        for (source, target, verb), edge_data in self.edges.items():
            edges_list.append({
                "source": source,
                "target": target,
                "verb": verb,
                "count": edge_data["count"],
                "weight": round(edge_data["weight"], 2),
                "aggregated_confidence": round(edge_data["aggregated_confidence"], 2),
                "instances": edge_data["instances"],
            })
        
        return {
            "graph": {
                "nodes": nodes_list,
                "edges": edges_list,
            },
            "metadata": metadata
        }
    
    def _ensure_node(self, entity: str):
        """Ensure node exists for entity."""
        if entity not in self.nodes:
            self.nodes[entity] = {
                "in_degree": 0,
                "out_degree": 0,
                "frequency": 0,
                "aggregated_confidence": 0.0,
                "confidence_sum": 0.0,
                "confidence_count": 0,
            }
    
    def _add_edge(self, triple: Dict[str, Any]):
        """Add or aggregate edge from triple."""
        subject = triple["subject"]
        verb = triple["verb"]
        obj = triple["object"]
        confidence = triple.get("confidence", 0.75)
        
        # Update node degrees and frequency
        self.nodes[subject]["out_degree"] += 1
        self.nodes[subject]["frequency"] += 1
        self.nodes[subject]["confidence_sum"] += confidence
        self.nodes[subject]["confidence_count"] += 1
        
        self.nodes[obj]["in_degree"] += 1
        self.nodes[obj]["frequency"] += 1
        self.nodes[obj]["confidence_sum"] += confidence
        self.nodes[obj]["confidence_count"] += 1
        
        # Add or aggregate edge
        edge_key = (subject, obj, verb)
        if edge_key not in self.edges:
            self.edges[edge_key] = {
                "count": 1,
                "confidence_sum": confidence,
                "confidence_count": 1,
                "aggregated_confidence": confidence,
                "instances": [triple],
                "weight": 0.0,  # Computed in pass 3
            }
        else:
            # Aggregate
            self.edges[edge_key]["count"] += 1
            self.edges[edge_key]["confidence_sum"] += confidence
            self.edges[edge_key]["confidence_count"] += 1
            self.edges[edge_key]["aggregated_confidence"] = (
                self.edges[edge_key]["confidence_sum"] / self.edges[edge_key]["confidence_count"]
            )
            self.edges[edge_key]["instances"].append(triple)
    
    def _compute_metadata(self) -> Dict[str, Any]:
        """Compute graph metadata and statistics."""
        # Calculate aggregated confidence for nodes
        for node_data in self.nodes.values():
            if node_data["confidence_count"] > 0:
                node_data["aggregated_confidence"] = (
                    node_data["confidence_sum"] / node_data["confidence_count"]
                )
        
        # Calculate edge weights
        total_edges = sum(edge["count"] for edge in self.edges.values())
        for edge in self.edges.values():
            edge["weight"] = edge["count"] / total_edges if total_edges > 0 else 0.0
        
        # Compute graph metrics
        unique_nodes = len(self.nodes)
        unique_edges = len(self.edges)
        
        total_in_degree = sum(node["in_degree"] for node in self.nodes.values())
        avg_node_degree = total_in_degree / unique_nodes if unique_nodes > 0 else 0.0
        
        max_edges_possible = unique_nodes * (unique_nodes - 1)
        density = total_edges / max_edges_possible if max_edges_possible > 0 else 0.0
        
        # Connected components (weakly connected)
        components = self._count_weakly_connected_components()
        
        return {
            "total_triples_input": self.triples_count,
            "unique_nodes": unique_nodes,
            "unique_edges": unique_edges,
            "total_edges": total_edges,
            "avg_node_degree": round(avg_node_degree, 2),
            "graph_density": round(density, 4),
            "connected_components": components,
        }
    
    def _count_weakly_connected_components(self) -> int:
        """Count weakly connected components using BFS."""
        visited = set()
        components = 0
        
        # Build adjacency for undirected graph
        adj = defaultdict(set)
        for (source, target, _) in self.edges:
            adj[source].add(target)
            adj[target].add(source)
        
        for node in self.nodes:
            if node not in visited:
                components += 1
                # BFS from this node
                queue = [node]
                visited.add(node)
                while queue:
                    current = queue.pop(0)
                    for neighbor in adj[current]:
                        if neighbor not in visited:
                            visited.add(neighbor)
                            queue.append(neighbor)
        
        return components


def load_triples(input_path: str) -> List[Dict[str, Any]]:
    """Load triples from JSON file or JSONL format."""
    triples = []
    
    try:
        # Try to load as standard JSON first
        with open(input_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        if isinstance(data, dict) and "triples" in data:
            return data["triples"]
        elif isinstance(data, list):
            return data
        else:
            raise ValueError("Expected JSON array or {triples: [...]}")
    
    except (json.JSONDecodeError, ValueError):
        # Fall back to JSONL format (line-by-line JSON objects)
        triples = []
        with open(input_path, 'r', encoding='utf-8') as f:
            for line_num, line in enumerate(f, 1):
                line = line.strip()
                if not line:
                    continue
                try:
                    obj = json.loads(line)
                    # Extract subject, verb, object, and confidence
                    if "subject" in obj and "verb" in obj and "object" in obj:
                        triple = {
                            "subject": obj["subject"],
                            "verb": obj["verb"],
                            "object": obj["object"],
                            "confidence": obj.get("confidence", 0.75)
                        }
                        triples.append(triple)
                except json.JSONDecodeError:
                    # Skip malformed lines
                    continue
        
        if not triples:
            raise ValueError("Could not parse file as JSON or JSONL format")
        
        return triples


def save_graph(graph_data: Dict[str, Any], output_path: str):
    """Save graph to JSON file."""
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(graph_data, f, indent=2, ensure_ascii=False)


def main():
    if len(sys.argv) < 2:
        print("Usage: python graph_builder.py <triples.json> [output.json]")
        print("Example: python graph_builder.py triples_annotated.json graph.json")
        sys.exit(1)
    
    input_path = sys.argv[1]
    output_path = sys.argv[2] if len(sys.argv) > 2 else input_path.replace(".json", "_graph.json")
    debug = "--debug" in sys.argv
    
    print(f"[1/3] Loading triples from {input_path}...", file=sys.stderr)
    triples = load_triples(input_path)
    print(f"      Loaded {len(triples)} triples", file=sys.stderr)
    
    print(f"[2/3] Building graph structure...", file=sys.stderr)
    builder = GraphBuilder(debug=debug)
    graph_data = builder.build(triples)
    
    print(f"      Built {graph_data['metadata']['unique_nodes']} nodes, {graph_data['metadata']['unique_edges']} edges", file=sys.stderr)
    
    print(f"[3/3] Saving graph to {output_path}...", file=sys.stderr)
    save_graph(graph_data, output_path)
    print(f"[OK] Graph construction complete: {output_path}", file=sys.stderr)


if __name__ == "__main__":
    main()
