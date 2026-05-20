#!/usr/bin/env python3
"""
Statistics Generator for Knowledge Graph Analysis

Computes comprehensive graph statistics from canonicalised triples.
Outputs 4 JSON files per source: node_stats, edge_stats, community_stats, network_stats.

Follows PHASE_6_STATISTICS_SCHEMA.md exactly.

Dependencies: NetworkX (for centrality, community detection)
"""

import json
import sys
import csv
from pathlib import Path
from typing import Dict, List, Any, Set, Tuple
from collections import defaultdict
from datetime import datetime

try:
    import networkx as nx
    from networkx.algorithms import community
except ImportError:
    print("ERROR: NetworkX not installed. Install: pip install networkx", file=sys.stderr)
    sys.exit(1)


class StatisticsGenerator:
    """Generate comprehensive statistics from graph JSON."""
    
    # Hardcoded verb-to-meta-verb category mapping
    VERB_CATEGORIES = {
        # Creation
        'create': 'creation', 'produce': 'creation', 'generate': 'creation',
        'synthesize': 'creation', 'form': 'creation', 'assemble': 'creation',
        'build': 'creation', 'make': 'creation', 'synthesized': 'creation',
        
        # Transformation
        'convert': 'transformation', 'transform': 'transformation', 'change': 'transformation',
        'modify': 'transformation', 'split': 'transformation', 'break': 'transformation',
        'rearrange': 'transformation', 'undergo': 'transformation', 'converted': 'transformation',
        
        # Transport
        'transport': 'transport', 'move': 'transport', 'transfer': 'transport',
        'pass': 'transport', 'flow': 'transport', 'pump': 'transport',
        'carry': 'transport', 'deliver': 'transport', 'travel': 'transport',
        'transports': 'transport', 'moves': 'transport', 'flows': 'transport',
        
        # Absorption
        'absorb': 'absorption', 'take': 'absorption', 'capture': 'absorption',
        'bind': 'absorption', 'accept': 'absorption', 'receive': 'absorption',
        'incorporate': 'absorption', 'absorbs': 'absorption',
        
        # Release
        'release': 'release', 'emit': 'release', 'output': 'release',
        'discharge': 'release', 'expel': 'release', 'export': 'release',
        'exert': 'release', 'releases': 'release',
        
        # Combination
        'combine': 'combination', 'mix': 'combination', 'attach': 'combination',
        'join': 'combination', 'link': 'combination', 'couple': 'combination',
        'associate': 'combination', 'combines': 'combination',
        
        # Separation
        'separate': 'separation', 'divide': 'separation', 'dissociate': 'separation',
        'cleave': 'separation', 'fragment': 'separation', 'separates': 'separation',
        
        # Regulation
        'regulate': 'regulation', 'control': 'regulation', 'inhibit': 'regulation',
        'promote': 'regulation', 'activate': 'regulation', 'suppress': 'regulation',
        'enhance': 'regulation', 'modulate': 'regulation', 'regulates': 'regulation',
        'inhibits': 'regulation', 'promotes': 'regulation',
    }
    
    def __init__(self, debug: bool = False):
        self.debug = debug
        self.graph = None
        self.nx_graph = None
        self.communities = None
        self.node_to_community = {}
        self.node_lookup = {}  # Cache for O(1) node lookups
        
    def generate(self, graph_json_path: str, output_dir: str = None) -> bool:
        """
        Generate all statistics from graph JSON.
        
        Args:
            graph_json_path: Path to graph JSON file
            output_dir: Output directory (defaults to results/stats/)
            
        Returns:
            True if successful, False otherwise
        """
        try:
            # Load graph
            if self.debug:
                print(f"[STATS] Loading graph from {graph_json_path}", file=sys.stderr)
            
            with open(graph_json_path, 'r', encoding='utf-8') as f:
                self.graph = json.load(f)
            
            source_id = self.graph['metadata']['source_id'] if 'source_id' in self.graph['metadata'] else \
                       Path(graph_json_path).stem.replace('_graph', '')
            
            if not output_dir:
                output_dir = Path(graph_json_path).parent.parent / 'stats'
            output_dir = Path(output_dir)
            output_dir.mkdir(parents=True, exist_ok=True)
            
            # Build NetworkX graph
            if self.debug:
                print(f"[STATS] Building NetworkX graph", file=sys.stderr)
            self._build_networkx_graph()
            
            # Detect communities
            if self.debug:
                print(f"[STATS] Detecting communities (Louvain algorithm)", file=sys.stderr)
            self._detect_communities()
            
            # Compute statistics
            if self.debug:
                print(f"[STATS] Computing node-level metrics", file=sys.stderr)
            node_stats = self._compute_node_stats(source_id)
            
            if self.debug:
                print(f"[STATS] Computing edge-level metrics", file=sys.stderr)
            edge_stats = self._compute_edge_stats(source_id)
            
            if self.debug:
                print(f"[STATS] Computing community-level metrics", file=sys.stderr)
            community_stats = self._compute_community_stats(source_id)
            
            if self.debug:
                print(f"[STATS] Computing network-level metrics", file=sys.stderr)
            network_stats = self._compute_network_stats(source_id)
            
            # Save outputs
            if self.debug:
                print(f"[STATS] Saving statistics files to {output_dir}", file=sys.stderr)
            
            # Save comprehensive analysis output as analysis.json
            analysis_output = {
                "metadata": {
                    "source_id": source_id,
                    "computation_date": node_stats['metadata']['computation_date'],
                    "algorithm_version": node_stats['metadata']['algorithm_version'],
                    "stage": 4,
                    "output_type": "comprehensive_analysis"
                },
                "node_stats": node_stats,
                "edge_stats": edge_stats,
                "community_stats": community_stats,
                "network_stats": network_stats
            }
            self._save_json(analysis_output, output_dir / "09_analysis.json")
            
            # Also save individual files for detailed access
            self._save_json(node_stats, output_dir / f"{source_id}_node_stats.json")
            self._save_json(edge_stats, output_dir / f"{source_id}_edge_stats.json")
            self._save_json(community_stats, output_dir / f"{source_id}_community_stats.json")
            self._save_json(network_stats, output_dir / f"{source_id}_network_stats.json")
            
            # Update manifest with statistics
            if self.debug:
                print(f"[STATS] Updating manifest with statistics entry", file=sys.stderr)
            self._update_manifest(source_id, node_stats, edge_stats, community_stats, network_stats, output_dir)
            
            if self.debug:
                print(f"[STATS] ✓ Statistics generation complete for {source_id}", file=sys.stderr)
            
            return True
            
        except Exception as e:
            print(f"ERROR: Statistics generation failed: {e}", file=sys.stderr)
            import traceback
            traceback.print_exc()
            return False
    
    def _build_networkx_graph(self):
        """Build NetworkX graph from JSON."""
        self.nx_graph = nx.DiGraph()
        
        # Build node lookup cache for O(1) access (fixes efficiency issue from line 214)
        for node in self.graph['graph']['nodes']:
            self.node_lookup[node['id']] = node
        
        # Add nodes
        for node in self.graph['graph']['nodes']:
            self.nx_graph.add_node(
                node['id'],
                frequency=node.get('frequency', 1),
                confidence=node.get('aggregated_confidence', 0.0)
            )
        
        # Add edges with weight (confidence)
        for edge in self.graph['graph']['edges']:
            # Skip self-loops (nodes pointing to themselves)
            if edge['source'] == edge['target']:
                if self.debug:
                    print(f"  Skipping self-loop: {edge['source']} → {edge['source']}", file=sys.stderr)
                continue
            
            weight = edge.get('aggregated_confidence', edge.get('weight', 1.0))
            self.nx_graph.add_edge(
                edge['source'],
                edge['target'],
                verb=edge['verb'],
                confidence=weight,
                weight=weight,
                count=edge.get('count', 1)
            )
    
    def _detect_communities(self):
        """Detect communities using Louvain algorithm."""
        try:
            # Convert to undirected for community detection
            undirected = self.nx_graph.to_undirected()
            self.communities = list(community.greedy_modularity_communities(undirected, weight='weight'))
            
            # Map nodes to communities
            for comm_id, comm_nodes in enumerate(self.communities):
                for node in comm_nodes:
                    self.node_to_community[node] = comm_id
                    
        except Exception as e:
            print(f"ERROR: Community detection failed: {e}", file=sys.stderr)
            raise
    
    def _compute_node_stats(self, source_id: str) -> Dict[str, Any]:
        """Compute node-level statistics."""
        try:
            # Compute centrality measures
            degree_centrality = nx.degree_centrality(self.nx_graph)
            
            # Eigenvector centrality with fallback for non-convergence (e.g., disconnected graphs)
            try:
                eigenvector_centrality = nx.eigenvector_centrality(self.nx_graph, max_iter=1000, weight='weight')
            except nx.PowerIterationFailedConvergence:
                # Fallback: Use degree centrality as proxy if eigenvector fails
                eigenvector_centrality = degree_centrality
                if self.debug:
                    print(f"[STATS] Eigenvector centrality failed to converge; using degree centrality as fallback", file=sys.stderr)
            
            betweenness_centrality = nx.betweenness_centrality(self.nx_graph, weight='weight')
            k_core = nx.core_number(self.nx_graph.to_undirected())
            clustering = nx.clustering(self.nx_graph.to_undirected(), weight='weight')
            
            nodes_list = []
            for node_id in self.nx_graph.nodes():
                # Use cached node_lookup for O(1) access (was O(n) before)
                node_data = self.node_lookup.get(node_id, {})
                
                nodes_list.append({
                    "id": node_id,
                    "label": node_id,
                    "degree_centrality": round(degree_centrality.get(node_id, 0.0), 3),
                    "in_degree": self.nx_graph.in_degree(node_id),
                    "out_degree": self.nx_graph.out_degree(node_id),
                    "eigenvector_centrality": round(eigenvector_centrality.get(node_id, 0.0), 3),
                    "betweenness_centrality": round(betweenness_centrality.get(node_id, 0.0), 3),
                    "k_core_number": k_core.get(node_id, 0),
                    "clustering_coefficient": round(clustering.get(node_id, 0.0), 3),
                    "community_id": self.node_to_community.get(node_id, 0)
                })
            
            return {
                "metadata": {
                    "source_id": source_id,
                    "computation_date": datetime.now().strftime("%Y-%m-%d"),
                    "algorithm_version": "v6_phase6",
                    "total_nodes": len(nodes_list)
                },
                "nodes": nodes_list
            }
            
        except Exception as e:
            print(f"ERROR: Node stats computation failed: {e}", file=sys.stderr)
            raise
    
    def _compute_edge_stats(self, source_id: str) -> Dict[str, Any]:
        """Compute edge-level statistics."""
        edges_list = []
        
        for edge in self.graph['graph']['edges']:
            verb = edge['verb']
            verb_category = self.VERB_CATEGORIES.get(verb.lower(), 'other')
            
            edges_list.append({
                "source_id": edge['source'],
                "source_label": edge['source'],
                "target_id": edge['target'],
                "target_label": edge['target'],
                "relation": verb,
                "confidence": round(edge.get('aggregated_confidence', 0.0), 2),
                "verb_type_category": verb_category,
                "frequency": edge.get('count', 1)
            })
        
        return {
            "metadata": {
                "source_id": source_id,
                "computation_date": datetime.now().strftime("%Y-%m-%d"),
                "algorithm_version": "v6_phase6",
                "total_edges": len(edges_list)
            },
            "edges": edges_list
        }
    
    def _compute_community_stats(self, source_id: str) -> Dict[str, Any]:
        """Compute community-level statistics."""
        communities_list = []
        
        for comm_id, comm_nodes in enumerate(self.communities):
            comm_nodes_list = list(comm_nodes)
            
            # Compute internal edges
            internal_edges = 0
            external_edges = 0
            
            for source, target in self.nx_graph.edges():
                if source in comm_nodes and target in comm_nodes:
                    internal_edges += 1
                elif (source in comm_nodes) != (target in comm_nodes):
                    external_edges += 1
            
            # Compute internal density
            max_internal = len(comm_nodes) * (len(comm_nodes) - 1)
            internal_density = internal_edges / max_internal if max_internal > 0 else 0
            
            # Classify roles
            hubs = 0
            bridges = 0
            peripheral = 0
            
            degree_centrality = nx.degree_centrality(self.nx_graph)
            mean_degree = sum(degree_centrality.values()) / len(degree_centrality) if degree_centrality else 0
            std_degree = (sum((d - mean_degree) ** 2 for d in degree_centrality.values()) / len(degree_centrality)) ** 0.5 if degree_centrality else 0
            
            betweenness_centrality = nx.betweenness_centrality(self.nx_graph, weight='weight')
            median_betweenness = sorted(betweenness_centrality.values())[len(betweenness_centrality) // 2] if betweenness_centrality else 0
            
            for node in comm_nodes_list:
                degree = degree_centrality.get(node, 0.0)
                betweenness = betweenness_centrality.get(node, 0.0)
                
                if degree > (mean_degree + std_degree):
                    hubs += 1
                elif betweenness > median_betweenness:
                    bridges += 1
                elif self.nx_graph.degree(node) == 1:
                    peripheral += 1
            
            communities_list.append({
                "community_id": comm_id + 1,
                "member_nodes": comm_nodes_list,
                "member_labels": comm_nodes_list,
                "size": len(comm_nodes_list),
                "internal_edges": internal_edges,
                "internal_density": round(internal_density, 3),
                "external_edges": external_edges,
                "modularity_contribution": 0.0,  # Computed at network level
                "role_distribution": {
                    "hubs": hubs,
                    "bridges": bridges,
                    "peripheral": peripheral
                }
            })
        
        # Compute modularity
        undirected = self.nx_graph.to_undirected()
        modularity = community.modularity(undirected, self.communities, weight='weight')
        
        return {
            "metadata": {
                "source_id": source_id,
                "computation_date": datetime.now().strftime("%Y-%m-%d"),
                "algorithm_version": "v6_phase6",
                "total_communities": len(self.communities),
                "modularity": round(modularity, 3)
            },
            "communities": communities_list
        }
    
    def _compute_network_stats(self, source_id: str) -> Dict[str, Any]:
        """Compute network-level statistics."""
        try:
            node_count = self.nx_graph.number_of_nodes()
            edge_count = self.nx_graph.number_of_edges()
            
            # Density
            max_edges = node_count * (node_count - 1)
            density = edge_count / max_edges if max_edges > 0 else 0
            
            # Connected components
            undirected = self.nx_graph.to_undirected()
            components = list(nx.connected_components(undirected))
            num_components = len(components)
            
            # Diameter (handle disconnected graphs)
            if num_components == 1 and node_count > 1:
                diameter = nx.diameter(undirected)
            else:
                # For disconnected: use largest component
                largest_cc = max(components, key=len)
                subgraph = undirected.subgraph(largest_cc)
                diameter = nx.diameter(subgraph) if len(subgraph) > 1 else 0
            
            # Average clustering
            avg_clustering = nx.average_clustering(undirected, weight='weight')
            
            # Modularity
            modularity = community.modularity(undirected, self.communities, weight='weight')
            
            # Average path length (for connected graph)
            if num_components == 1 and node_count > 1:
                avg_path_length = nx.average_shortest_path_length(undirected, weight='weight')
            else:
                avg_path_length = 0.0
            
            # Assortativity
            assortativity = nx.degree_assortativity_coefficient(undirected, weight='weight')
            
            # Centralization measures
            degree_centrality = nx.degree_centrality(undirected)
            max_centrality = max(degree_centrality.values()) if degree_centrality else 0
            centralization_degree = (2 * (max_centrality * (node_count - 1) - sum(degree_centrality.values()))) / (node_count * (node_count - 2)) if node_count > 2 else 0
            
            betweenness_centrality = nx.betweenness_centrality(undirected, weight='weight')
            max_betweenness = max(betweenness_centrality.values()) if betweenness_centrality else 0
            centralization_betweenness = (2 * sum(max_betweenness - b for b in betweenness_centrality.values())) / (node_count * (node_count - 2) * (node_count - 1)) if node_count > 2 else 0
            
            # Largest community
            largest_community_size = max(len(c) for c in self.communities) if self.communities else 0
            
            return {
                "metadata": {
                    "source_id": source_id,
                    "computation_date": datetime.now().strftime("%Y-%m-%d"),
                    "algorithm_version": "v6_phase6"
                },
                "network": {
                    "node_count": node_count,
                    "edge_count": edge_count,
                    "density": round(density, 3),
                    "num_components": num_components,
                    "diameter": diameter,
                    "avg_clustering_coefficient": round(avg_clustering, 3),
                    "modularity": round(modularity, 3),
                    "num_communities": len(self.communities),
                    "largest_community_size": largest_community_size,
                    "avg_path_length": round(avg_path_length, 3) if avg_path_length else 0.0,
                    "assortivity": round(assortativity, 3),
                    "centralization_eigenvector": round(centralization_degree, 3),
                    "centralization_betweenness": round(centralization_betweenness, 3)
                }
            }
            
        except Exception as e:
            print(f"ERROR: Network stats computation failed: {e}", file=sys.stderr)
            raise
    
    def _save_json(self, data: Dict[str, Any], output_path: Path):
        """Save JSON to file."""
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        if self.debug:
            print(f"  Saved: {output_path}", file=sys.stderr)
    
    def _update_manifest(self, source_id: str, node_stats: Dict, edge_stats: Dict, 
                         community_stats: Dict, network_stats: Dict, output_dir: Path):
        """Update manifest CSV with statistics results (NEW: Manifest Integration)."""
        try:
            # Look for manifest in parent directory
            manifest_dir = output_dir.parent
            manifest_path = manifest_dir / 'MANIFEST.csv'
            
            if not manifest_path.exists():
                if self.debug:
                    print(f"  [MANIFEST] Creating new manifest at {manifest_path}", file=sys.stderr)
                # Create new manifest with headers
                with open(manifest_path, 'w', newline='', encoding='utf-8') as f:
                    writer = csv.writer(f)
                    writer.writerow([
                        'source_id', 'provider', 'analysis_status', 'extraction_date', 
                        'analysis_version', 'triple_count', 'avg_confidence', 'graph_nodes', 
                        'graph_edges', 'density', 'community_count', 'top_5_hubs', 'notes'
                    ])
            
            # Extract key metrics from statistics
            graph_nodes = network_stats['network']['node_count']
            graph_edges = network_stats['network']['edge_count']
            density = network_stats['network']['density']
            community_count = community_stats['metadata']['total_communities']
            
            # Find top 5 hub nodes by degree centrality
            top_hubs = sorted(
                node_stats['nodes'],
                key=lambda n: n['degree_centrality'],
                reverse=True
            )[:5]
            top_5_hubs = ','.join(n['label'] for n in top_hubs)
            
            # Calculate average confidence from edges
            edges = edge_stats['edges']
            avg_confidence = sum(e['confidence'] for e in edges) / len(edges) if edges else 0.0
            triple_count = len(edges)
            
            # Read existing manifest
            rows = []
            existing_source_ids = set()
            if manifest_path.exists():
                with open(manifest_path, 'r', encoding='utf-8') as f:
                    reader = csv.DictReader(f)
                    for row in reader:
                        if row['source_id'] != source_id:  # Skip if this source already exists
                            rows.append(row)
                        existing_source_ids.add(row['source_id'])
            
            # Add new entry
            new_entry = {
                'source_id': source_id,
                'provider': self.graph['metadata'].get('provider', 'unknown'),
                'analysis_status': 'completed',
                'extraction_date': node_stats['metadata']['computation_date'],
                'analysis_version': node_stats['metadata']['algorithm_version'],
                'triple_count': triple_count,
                'avg_confidence': round(avg_confidence, 3),
                'graph_nodes': graph_nodes,
                'graph_edges': graph_edges,
                'density': density,
                'community_count': community_count,
                'top_5_hubs': top_5_hubs,
                'notes': 'Statistics generated by statistics_generator.py'
            }
            rows.append(new_entry)
            
            # Write updated manifest
            with open(manifest_path, 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=[
                    'source_id', 'provider', 'analysis_status', 'extraction_date', 
                    'analysis_version', 'triple_count', 'avg_confidence', 'graph_nodes', 
                    'graph_edges', 'density', 'community_count', 'top_5_hubs', 'notes'
                ])
                writer.writeheader()
                writer.writerows(rows)
            
            if self.debug:
                print(f"  [MANIFEST] Updated: {manifest_path} (source_id={source_id})", file=sys.stderr)
        
        except Exception as e:
            print(f"WARNING: Manifest update failed: {e}", file=sys.stderr)
            # Don't fail the whole process if manifest update fails


def main():
    """Main entry point."""
    if len(sys.argv) < 2:
        print("Usage: python statistics_generator.py <graph.json> [output_dir]")
        print("Example: python statistics_generator.py results/graphs/sample_graph.json results/stats/")
        sys.exit(1)
    
    graph_path = sys.argv[1]
    output_dir = sys.argv[2] if len(sys.argv) > 2 else None
    debug = "--debug" in sys.argv
    
    generator = StatisticsGenerator(debug=debug)
    success = generator.generate(graph_path, output_dir)
    
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
