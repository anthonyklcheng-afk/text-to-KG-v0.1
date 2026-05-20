"""
Graph Visualizer: Transform SVO triples into publication-ready Cytoscape.js visualization
with core-periphery layout and print-safe color scheme.

Usage:
  python graph_visualizer.py <input_triples.json> <output.html>
  python graph_visualizer.py ../results/pipeline_extracted_triples.json ../results/photosynthesis_kg_visualization.html
"""

import json
import sys
import math
from pathlib import Path
from collections import Counter, defaultdict


def load_triples(input_path):
    """Load SVO triples from JSON or JSONL format."""
    try:
        # Try to load as standard JSON first
        with open(input_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        
        if isinstance(data, dict) and "triples" in data:
            return data["triples"], data
        elif isinstance(data, list):
            return data, {"triples": data}
        else:
            raise ValueError("Expected JSON array or {triples: [...]}")
    
    except (json.JSONDecodeError, ValueError):
        # Fall back to JSONL format (line-by-line JSON objects)
        triples = []
        metadata = {"format": "jsonl"}
        
        with open(input_path, "r", encoding="utf-8") as f:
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
        
        return triples, metadata


def build_graph(triples):
    """Build graph structure from triples (deterministic)."""
    nodes_dict = {}
    edges_list = []
    edge_key_map = {}

    for t in triples:
        s, v, o = t["subject"], t["verb"], t["object"]
        confidence = t.get("confidence", 0.75)
        
        # Initialize nodes if missing
        for entity in [s, o]:
            if entity not in nodes_dict:
                nodes_dict[entity] = {
                    "id": entity,
                    "in_degree": 0,
                    "out_degree": 0,
                    "frequency": 0,
                    "conf_sum": 0.0,
                    "conf_count": 0,
                }
            
            # Update node stats
            nd = nodes_dict[entity]
            nd["frequency"] += 1
            nd["conf_sum"] += confidence
            nd["conf_count"] += 1
        
        # Update degrees
        nodes_dict[s]["out_degree"] += 1
        nodes_dict[o]["in_degree"] += 1
        
        # Aggregate edges by (source, target, relation)
        ek = (s, o, v)
        if ek not in edge_key_map:
            edge_key_map[ek] = len(edges_list)
            edges_list.append({
                "source": s,
                "target": o,
                "relation": v,
                "count": 0,
                "conf_sum": 0.0,
            })
        
        e = edges_list[edge_key_map[ek]]
        e["count"] += 1
        e["conf_sum"] += confidence

    return nodes_dict, edges_list


def compute_metrics(nodes_dict, edges_list, triples):
    """Compute graph metrics and assign node roles."""
    nodes = []
    for nid, nd in nodes_dict.items():
        conf = round(nd["conf_sum"] / nd["conf_count"], 2) if nd["conf_count"] > 0 else 0.0
        total_deg = nd["in_degree"] + nd["out_degree"]
        
        nodes.append({
            "id": nid,
            "in_degree": nd["in_degree"],
            "out_degree": nd["out_degree"],
            "degree": total_deg,
            "frequency": nd["frequency"],
            "confidence": conf,
            "centrality": round(total_deg / (2 * max(1, len(nodes_dict) - 1)), 4),
        })

    edges = []
    for e in edges_list:
        edges.append({
            "source": e["source"],
            "target": e["target"],
            "relation": e["relation"],
            "count": e["count"],
            "confidence": round(e["conf_sum"] / e["count"], 2),
        })

    # Graph-level metrics
    unique_nodes = len(nodes)
    unique_edges = len(edges)
    total_edge_count = sum(e["count"] for e in edges)
    avg_degree = round(sum(n["degree"] for n in nodes) / unique_nodes, 2) if unique_nodes > 0 else 0
    density = round(total_edge_count / (unique_nodes * (unique_nodes - 1)), 4) if unique_nodes > 1 else 0
    avg_conf = round(sum(e["confidence"] for e in edges) / len(edges), 2) if edges else 0

    # Hub detection: top 10% by degree centrality
    degrees = sorted([n["degree"] for n in nodes], reverse=True)
    hub_threshold = degrees[max(0, len(degrees) // 10 - 1)] if len(degrees) >= 10 else (degrees[0] if degrees else 0)
    hubs = [n for n in nodes if n["degree"] >= hub_threshold and n["degree"] > 0]

    return {
        "nodes": nodes,
        "edges": edges,
        "hubs": hubs,
        "metrics": {
            "unique_nodes": unique_nodes,
            "unique_edges": unique_edges,
            "total_edge_count": total_edge_count,
            "density": density,
            "avg_degree": avg_degree,
            "avg_confidence": avg_conf,
            "hub_threshold": hub_threshold,
        },
    }


def assign_roles_and_colors(graph_data):
    """Assign roles and colors to nodes based on degree patterns and k-core simulation."""
    # Print-safe color scheme: LIGHTER for better text contrast
    # Dark text (#2C3E50) will show well on these lighter backgrounds
    colors = {
        "hub": "#5B9FBD",           # Light Steel Blue (center, high contrast)
        "producer": "#7DB3D5",      # Soft Sky Blue (high out-degree)
        "consumer": "#82C896",      # Light Sage Green (high in-degree)
        "connector": "#95A5A6",     # Light Gray-Blue (balanced in/out)
        "placeholder": "#C9A876",   # Light Taupe (X placeholder)
        "regular": "#B0C4DE",       # Light Steel Gray (regular nodes)
    }

    hub_threshold = graph_data["metrics"]["hub_threshold"]
    
    for n in graph_data["nodes"]:
        in_deg = n["in_degree"]
        out_deg = n["out_degree"]
        total_deg = n["degree"]
        
        # Special case: X placeholder
        if n["id"] == "X":
            n["role"] = "placeholder"
            n["color"] = colors["placeholder"]
        # Hub detection
        elif total_deg >= hub_threshold and total_deg > 0:
            if in_deg > 0 and out_deg > 0 and in_deg > out_deg * 0.3:
                n["role"] = "connector"
                n["color"] = colors["connector"]
            elif out_deg > in_deg * 2:
                n["role"] = "producer"
                n["color"] = colors["producer"]
            elif in_deg > out_deg * 2:
                n["role"] = "consumer"
                n["color"] = colors["consumer"]
            else:
                n["role"] = "hub"
                n["color"] = colors["hub"]
        # Non-hub nodes
        elif out_deg > in_deg * 2:
            n["role"] = "producer"
            n["color"] = colors["producer"]
        elif in_deg > out_deg * 2:
            n["role"] = "consumer"
            n["color"] = colors["consumer"]
        else:
            n["role"] = "regular"
            n["color"] = colors["regular"]
    
    # Assign repulsion weights for force-directed layout (k-core simulation)
    # Higher degree → lower repulsion (stays central)
    for n in graph_data["nodes"]:
        n["repulsion_weight"] = 80.0 / (n["degree"] + 1)


def assign_node_sizes(graph_data):
    """Assign node sizes based on frequency (publication-ready scaling)."""
    freqs = [n["frequency"] for n in graph_data["nodes"]]
    min_f = min(freqs) if freqs else 1
    max_f = max(freqs) if freqs else 1
    
    for n in graph_data["nodes"]:
        # Scale from 20 to 60
        if max_f == min_f:
            size = 40
        else:
            size = 20 + (n["frequency"] - min_f) / (max_f - min_f) * 40
        n["size"] = round(size, 1)


def assign_edge_colors_and_widths(graph_data):
    """Assign colors and widths to edges based on confidence and count."""
    for e in graph_data["edges"]:
        # Color based on confidence (print-safe)
        if e["confidence"] >= 0.85:
            e["color"] = "#3A5F7D"  # Teal-Blue (high confidence)
        elif e["confidence"] >= 0.70:
            e["color"] = "#7A8A9A"  # Cool Gray (medium confidence)
        else:
            e["color"] = "#C9A876"  # Warm tan (low confidence, muted orange)
        
        # Width based on aggregated count
        e["width"] = 1.5 + min(e["count"], 4) * 0.8


def generate_cytoscape_json(graph_data):
    """Generate Cytoscape.js-compatible node and edge JSON."""
    nodes = []
    for n in graph_data["nodes"]:
        nodes.append({
            "data": {
                "id": n["id"],
                "label": n["id"],
                "frequency": n["frequency"],
                "in_degree": n["in_degree"],
                "out_degree": n["out_degree"],
                "confidence": n["confidence"],
                "role": n["role"],
                "repulsion": n["repulsion_weight"],
            },
            "style": {
                "background-color": n["color"],
                "width": n["size"],
                "height": n["size"],
                "label": n["id"],
                "border-color": "#2C3E50",
                "border-width": "1.5px",
            },
        })
    
    edges = []
    for e in graph_data["edges"]:
        edges.append({
            "data": {
                "id": f"{e['source']}-{e['relation']}-{e['target']}",
                "source": e["source"],
                "target": e["target"],
                "label": e["relation"],
                "count": e["count"],
                "confidence": e["confidence"],
            },
            "style": {
                "line-color": e["color"],
                "width": e["width"],
                "target-arrow-color": e["color"],
                "label": e["relation"] if e["confidence"] >= 0.85 else "",
            },
        })
    
    return nodes, edges


def generate_html(graph_data, nodes_cy, edges_cy, input_path, triples):
    """Generate publication-ready Cytoscape.js HTML with core-periphery layout."""
    metrics = graph_data["metrics"]
    hubs = graph_data["hubs"]
    
    # JSON serialize for embedding
    nodes_json = json.dumps(nodes_cy, indent=2)
    edges_json = json.dumps(edges_cy, indent=2)
    
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Knowledge Graph Visualization - Core-Periphery Layout</title>
    
    <!-- Cytoscape.js from CDN -->
    <script src="https://cdnjs.cloudflare.com/ajax/libs/cytoscape/3.28.1/cytoscape.min.js"></script>
    
    <style>
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}
        
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
            background: #FAFAF8;
            color: #2C3E50;
            overflow: hidden;
            height: 100vh;
        }}
        
        .container {{
            display: flex;
            height: 100vh;
        }}
        
        .sidebar {{
            width: 520px;
            background: #F9F9F9;
            padding: 32px;
            overflow-y: auto;
            border-right: 2px solid #D4CEBC;
            box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
        }}
        
        .main-canvas {{
            flex: 1;
            position: relative;
            background: #F5F3F0;
        }}
        
        #cy {{
            width: 100%;
            height: 100%;
            background: #FAFAF8;
        }}
        
        .sidebar h1 {{
            font-size: 30px;
            margin-bottom: 14px;
            color: #2C5282;
            font-weight: 700;
        }}
        
        .sidebar .subtitle {{
            font-size: 17px;
            color: #555;
            margin-bottom: 32px;
            line-height: 1.6;
        }}
        
        .badge {{
            display: inline-block;
            padding: 8px 18px;
            border-radius: 14px;
            font-size: 15px;
            background: #2C5282;
            color: #FFFFFF;
            margin-bottom: 18px;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.7px;
        }}
        
        .section {{
            margin-bottom: 36px;
        }}
        
        .section h2 {{
            font-size: 18px;
            margin: 22px 0 16px 0;
            color: #2C5282;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.7px;
        }}
        
        .section h2:first-child {{
            margin-top: 0;
        }}
        
        .stat {{
            display: flex;
            justify-content: space-between;
            padding: 12px 0;
            font-size: 17px;
            border-bottom: 1px solid #E8E8E8;
        }}
        
        .stat .label {{
            color: #666;
            font-weight: 500;
        }}
        
        .stat .value {{
            color: #2C3E50;
            font-weight: 700;
            font-family: 'Monaco', 'Courier New', monospace;
            font-size: 16px;
        }}
        
        .hub-item {{
            padding: 14px 0;
            font-size: 16px;
            border-bottom: 1px solid #E8E8E8;
            display: flex;
            justify-content: space-between;
        }}
        
        .hub-item .name {{
            color: #2C3E50;
            font-weight: 700;
            flex: 1;
        }}
        
        .hub-item .meta {{
            color: #888;
            font-size: 15px;
            text-align: right;
        }}
        
        .legend {{
            margin: 18px 0;
        }}
        
        .legend-item {{
            display: flex;
            align-items: center;
            gap: 14px;
            padding: 12px 0;
            font-size: 16px;
        }}
        
        .legend-dot {{
            width: 20px;
            height: 20px;
            border-radius: 50%;
            border: 2px solid rgba(0, 0, 0, 0.2);
            flex-shrink: 0;
        }}
        
        .legend-label {{
            color: #555;
            font-weight: 500;
        }}
        
        #node-info {{
            margin-top: 24px;
            padding: 24px;
            background: #EBF2F9;
            border-radius: 10px;
            border-left: 6px solid #2C5282;
            font-size: 16px;
            min-height: 140px;
            color: #2C3E50;
        }}
        
        #node-info .empty {{
            color: #888;
            font-style: italic;
        }}
        
        #node-info .node-name {{
            font-size: 22px;
            font-weight: 700;
            color: #2C5282;
            margin-bottom: 14px;
        }}
        
        .info-row {{
            display: flex;
            justify-content: space-between;
            padding: 10px 0;
        }}
        
        .info-label {{
            color: #666;
            font-size: 15px;
            font-weight: 500;
        }}
        
        .info-value {{
            color: #2C3E50;
            font-weight: 700;
            font-family: 'Monaco', 'Courier New', monospace;
            font-size: 15px;
        }}
        
        /* Print styles */
        @media print {{
            .sidebar {{
                background: white;
                border-right: 1px solid #ccc;
            }}
            
            #cy {{
                background: white;
            }}
            
            body {{
                background: white;
            }}
        }}
        
        /* Scrollbar styling */
        .sidebar::-webkit-scrollbar {{
            width: 6px;
        }}
        
        .sidebar::-webkit-scrollbar-track {{
            background: #F5F3F0;
        }}
        
        .sidebar::-webkit-scrollbar-thumb {{
            background: #D4CEBC;
            border-radius: 3px;
        }}
        
        .sidebar::-webkit-scrollbar-thumb:hover {{
            background: #C9A876;
        }}
    </style>
</head>
<body>
<div class="container">
    <div class="sidebar">
        <div class="badge">Core-Periphery Analysis</div>
        <h1>Knowledge Graph</h1>
        <p class="subtitle">Force-directed layout with degree-weighted repulsion</p>
        
        <div class="section">
            <h2>Network Metrics</h2>
            <div class="stat"><span class="label">Nodes</span><span class="value">{metrics["unique_nodes"]}</span></div>
            <div class="stat"><span class="label">Unique Edges</span><span class="value">{metrics["unique_edges"]}</span></div>
            <div class="stat"><span class="label">Edge Instances</span><span class="value">{metrics["total_edge_count"]}</span></div>
            <div class="stat"><span class="label">Density</span><span class="value">{metrics["density"]}</span></div>
            <div class="stat"><span class="label">Avg Degree</span><span class="value">{metrics["avg_degree"]}</span></div>
            <div class="stat"><span class="label">Avg Confidence</span><span class="value">{metrics["avg_confidence"]}</span></div>
        </div>
        
        <div class="section">
            <h2>Hub Nodes (Core)</h2>
            {''.join(f'''<div class="hub-item">
                <span class="name">{h["id"]}</span>
                <span class="meta">deg={h["degree"]} | conf={h["confidence"]}</span>
            </div>''' for h in hubs[:8])}
        </div>
        
        <div class="section">
            <h2>Legend</h2>
            <div class="legend">
                <div class="legend-item">
                    <div class="legend-dot" style="background: #2C5282;"></div>
                    <span class="legend-label"><strong>Hub</strong> — Core, highest degree</span>
                </div>
                <div class="legend-item">
                    <div class="legend-dot" style="background: #4A90A4;"></div>
                    <span class="legend-label"><strong>Producer</strong> — High out-degree</span>
                </div>
                <div class="legend-item">
                    <div class="legend-dot" style="background: #6B8E6F;"></div>
                    <span class="legend-label"><strong>Consumer</strong> — High in-degree</span>
                </div>
                <div class="legend-item">
                    <div class="legend-dot" style="background: #5A6C7D;"></div>
                    <span class="legend-label"><strong>Connector</strong> — Balanced flow</span>
                </div>
                <div class="legend-item">
                    <div class="legend-dot" style="background: #8B7355;"></div>
                    <span class="legend-label"><strong>Placeholder</strong> — X nodes</span>
                </div>
            </div>
        </div>
        
        <div class="section">
            <h2>Node Details</h2>
            <div id="node-info">
                <span class="empty">Click a node to see details</span>
            </div>
        </div>
    </div>
    
    <div class="main-canvas">
        <div id="cy"></div>
    </div>
</div>

<script>
const nodesData = {nodes_json};
const edgesData = {edges_json};

// Initialize Cytoscape
const cy = cytoscape({{
    container: document.getElementById('cy'),
    elements: [...nodesData, ...edgesData],
    style: [
        {{
            selector: 'node',
            style: {{
                'background-color': 'data(background-color)',
                'width': '32',
                'height': '32',
                'label': 'data(label)',
                'text-valign': 'center',
                'text-halign': 'center',
                'font-size': '10px',
                'font-weight': '600',
                'font-family': 'Segoe UI, -apple-system, sans-serif',
                'color': '#2C3E50',
                'text-outline-color': '#FAFAF8',
                'text-outline-width': '0.5px',
                'border-color': '#2C3E50',
                'border-width': '1.5px',
                'opacity': 0.95,
                'z-index': 10,
                'text-wrap': 'wrap',
                'text-max-width': '28px',
            }}
        }},
        {{
            selector: 'edge',
            style: {{
                'line-color': 'data(line-color)',
                'width': '1.5',
                'target-arrow-color': 'data(line-color)',
                'target-arrow-shape': 'triangle',
                'arrow-scale': '1',
                'curve-style': 'bezier',
                'label': 'data(label)',
                'font-size': '9px',
                'font-family': 'Segoe UI, -apple-system, sans-serif',
                'text-background-color': '#FAFAF8',
                'text-background-padding': '2px',
                'text-background-opacity': 0.85,
                'text-background-shape': 'roundrectangle',
                'color': '#5D6D7B',
                'opacity': 0.85,
            }}
        }},
        {{
            selector: 'node:selected',
            style: {{
                'border-width': '3px',
                'border-color': '#E67E22',
                'z-index': 999,
            }}
        }},
        {{
            selector: 'node:hover',
            style: {{
                'opacity': 1,
                'box-shadow': '0 0 8px rgba(44, 82, 130, 0.4)',
                'border-width': '2.5px',
            }}
        }},
    ],
    layout: {{
        name: 'cose',
        directed: true,
        animate: false,
        animationDuration: 500,
        animationEasing: 'ease-in-out-cubic',
        avoidOverlap: true,
        avoidOverlapPadding: 20,
        nodeSpacing: 20,
        nodeDimensionsIncludeLabels: false,
        fit: true,
        padding: 20,
        refresh: 30,
        randomize: true,
        componentSpacing: 100,
        nodeRepulsion: 300,
        edgeElasticity: 30,
        nestingFactor: 0.5,
        gravity: 0.05,
        numIter: 4000,
        initialTemp: 500,
        coolingFactor: 0.88,
        minTemp: 0.1,
    }},
    wheelSensitivity: 0.1,
}});

// Node click handler
cy.on('tap', 'node', function(evt) {{
    const node = evt.target;
    const data = node.data();
    
    const html = `
        <div class="node-name">${{data.label}}</div>
        <div class="info-row">
            <span class="info-label">In-Degree:</span>
            <span class="info-value">${{data.in_degree}}</span>
        </div>
        <div class="info-row">
            <span class="info-label">Out-Degree:</span>
            <span class="info-value">${{data.out_degree}}</span>
        </div>
        <div class="info-row">
            <span class="info-label">Frequency:</span>
            <span class="info-value">${{data.frequency}}</span>
        </div>
        <div class="info-row">
            <span class="info-label">Confidence:</span>
            <span class="info-value">${{data.confidence}}</span>
        </div>
        <div class="info-row">
            <span class="info-label">Role:</span>
            <span class="info-value">${{data.role}}</span>
        </div>
    `;
    
    document.getElementById('node-info').innerHTML = html;
    
    // Highlight connected nodes
    cy.elements().removeClass('highlighted');
    node.addClass('highlighted');
    node.neighborhood().addClass('highlighted');
}});

// Deselect on canvas click
cy.on('tap', function(evt) {{
    if (evt.target === cy) {{
        cy.elements().removeClass('highlighted');
        document.getElementById('node-info').innerHTML = '<span class="empty">Click a node to see details</span>';
    }}
}});

console.log('Knowledge graph loaded. Nodes:', {metrics["unique_nodes"]}, 'Edges:', {metrics["unique_edges"]});
</script>
</body>
</html>"""
    
    return html


def main():
    """Main execution flow."""
    if len(sys.argv) < 3:
        print("Usage: python graph_visualizer.py <input_triples.json> <output.html>")
        print("Example: python graph_visualizer.py ../results/pipeline_extracted_triples.json ../results/photosynthesis_kg_visualization.html")
        sys.exit(1)
    
    input_path = Path(sys.argv[1])
    output_path = Path(sys.argv[2])
    
    # Verify input exists
    if not input_path.exists():
        print(f"Error: Input file not found: {input_path}")
        sys.exit(1)
    
    print(f"[1/5] Loading triples from {input_path}...")
    triples, metadata = load_triples(input_path)
    print(f"      Loaded {len(triples)} triples")
    
    print(f"[2/5] Building graph structure...")
    nodes_dict, edges_list = build_graph(triples)
    print(f"      Built {len(nodes_dict)} nodes, {len(edges_list)} edges")
    
    print(f"[3/5] Computing metrics and assigning roles...")
    graph_data = compute_metrics(nodes_dict, edges_list, triples)
    print(f"      Graph density: {graph_data['metrics']['density']}")
    print(f"      Avg degree: {graph_data['metrics']['avg_degree']}")
    print(f"      Hub threshold: {graph_data['metrics']['hub_threshold']}")
    
    print(f"[4/5] Assigning colors, sizes, and layout weights...")
    assign_roles_and_colors(graph_data)
    assign_node_sizes(graph_data)
    assign_edge_colors_and_widths(graph_data)
    print(f"      Assigned roles and colors for {len(graph_data['nodes'])} nodes")
    
    print(f"[5/5] Generating Cytoscape.js visualization...")
    nodes_cy, edges_cy = generate_cytoscape_json(graph_data)
    html = generate_html(graph_data, nodes_cy, edges_cy, input_path, triples)
    
    # Write output
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html)
    
    print(f"\n[OK] Visualization written to: {output_path}")
    print(f"  Nodes: {graph_data['metrics']['unique_nodes']}")
    print(f"  Edges: {graph_data['metrics']['unique_edges']}")
    print(f"  Hubs: {len(graph_data['hubs'])}")
    print(f"\nOpen in browser to view interactive graph with core-periphery layout.")


if __name__ == "__main__":
    main()
