# Example Walkthrough: From Text to Knowledge Graph

This example demonstrates the complete 4-stage pipeline with actual input and output files.

---

## Overview: The Data Flow

```
sample_document.txt                   (Raw text, ~500 words)
        ↓
Stage 1 Segmentation
        ↓
sample_document_stage1.json           (15 segments, classified)
        ↓
Stage 2 SVO Extraction                (Requires LLM)
        ↓
sample_svo.jsonl                      (30 SVO triples)
        ↓
Stage 3 Canonicalization              (Standardize entity names)
        ↓
sample_canonical.jsonl                (30 canonical triples)
        ↓
Stage 4a Graph Building
        ↓
sample_graph.json                     (Network structure)
        ↓
Stage 4b Metrics Computation
        ↓
sample_metrics.json                   (16+ network metrics)
        ↓
Stage 4c Visualization                (HTML interactive graph)
```

---

## Stage 1 Input: Raw Document

**File**: `input/sample_document.txt`

Raw text explaining photosynthesis (light reactions and dark reactions). Sample excerpt:

```
Of course!
It's great to hear you're diving into photosynthesis with such a detailed textbook.
Let's break down the light and dark reactions step-by-step.
Think of photosynthesis as a two-act play in the chloroplast...
```

**What Stage 1 does**:
- Removes markdown formatting
- Cleans Unicode (subscripts, superscripts, LaTeX)
- Splits into sentences using spaCy
- Classifies each segment as SENTENCE or NON-SENTENCE (marked with XXXXX)

---

## Stage 1 Output: Segmented & Classified

**File**: `output/sample_document_stage1.json`

Each line is a JSON object with 3 fields:

```json
{"segment_id": 1, "is_sentence": false, "text": "Of course!"}
{"segment_id": 2, "is_sentence": true, "text": "It's great to hear you're diving into photosynthesis with such a detailed textbook."}
{"segment_id": 3, "is_sentence": true, "text": "Let's break down the light and dark reactions step-by-step."}
{"segment_id": 4, "is_sentence": true, "text": "Think of photosynthesis as a two-act play in the chloroplast:"}
{"segment_id": 5, "is_sentence": true, "text": "the first act captures energy, and the second uses it to build food."}
...
```

**Key observations**:
- `is_sentence=false`: Fragment or header ("Of course!" - exclamation)
- `is_sentence=true`: Complete grammatical sentence with main verb
- Each segment preserved exactly, just cleaned of formatting

**Why this matters**: Stage 2 will ONLY process `is_sentence=true` segments to extract triples. Headers and fragments are skipped.

---

## Stage 2 Output: SVO Triples (With Confidence)

**File**: `output/sample_svo.jsonl`

Each line is an extracted subject-verb-object triple with confidence score:

```json
{"segment_id": 1, "subject": "Chlorophyll", "verb": "absorb", "object": "light", "confidence": 0.85}
{"segment_id": 2, "subject": "Photosynthesis", "verb": "capture", "object": "energy", "confidence": 0.80}
{"segment_id": 3, "subject": "act", "verb": "capture", "object": "energy", "confidence": 0.75}
{"segment_id": 4, "subject": "act", "verb": "build", "object": "food", "confidence": 0.75}
{"segment_id": 5, "subject": "Thylakoid membranes", "verb": "capture", "object": "light energy", "confidence": 0.85}
{"segment_id": 6, "subject": "Thylakoid membranes", "verb": "convert", "object": "chemical energy", "confidence": 0.80}
{"segment_id": 7, "subject": "Photosystem II", "verb": "catalyze", "object": "water splitting", "confidence": 0.85}
{"segment_id": 8, "subject": "Water splitting", "verb": "release", "object": "oxygen", "confidence": 0.85}
...
```

**Understanding Confidence**:

| Confidence | Meaning | Example |
|-----------|---------|---------|
| **0.85** | Explicit, unambiguous | "Chlorophyll absorbs light" (directly stated) |
| **0.75-0.84** | Clear but inferred | "Thylakoid membranes capture light energy" (implied from context) |
| **0.70-0.74** | Implicit, some ambiguity | "act build food" (grammatically weak but semantically valid) |

**How confidence was assigned**:
1. Extracted from parsed sentence structure
2. Applied 5-gate validation (see `skills/svo-extractor/SKILL.md`)
3. Scored based on explicitness and domain coherence

**Total triples**: 30 semantic relationships extracted from this document

---

## Stage 3 Output: Canonicalized Triples

**File**: `output/sample_canonical.jsonl`

Same triples as Stage 2, but with standardized entity names:

```json
{"segment_id": 1, "subject": "chlorophyll", "verb": "absorb", "object": "light", "confidence": 0.85, "canonical": true}
{"segment_id": 2, "subject": "photosynthesis", "verb": "capture", "object": "energy", "confidence": 0.80, "canonical": true}
{"segment_id": 5, "subject": "thylakoid membrane", "verb": "capture", "object": "light energy", "confidence": 0.85, "canonical": true}
{"segment_id": 8, "subject": "water splitting", "verb": "release", "object": "oxygen", "confidence": 0.85, "canonical": true}
...
```

**Changes from Stage 2 to 3**:
- Entity names lowercased (for consistency)
- Plurals standardized (chloroplasts → chloroplast)
- Compound terms normalized (Thylakoid membranes → thylakoid membrane)
- Added `"canonical": true` flag

**Why canonicalization matters**: Merges related triples (e.g., two statements about "photosynthesis" vs. "Photosynthesis" are now unified).

---

## Stage 4a Output: Knowledge Graph Structure

**File**: `output/sample_graph.json`

Nodes and edges representing the semantic network:

```json
{
  "graph": {
    "nodes": [
      {"id": "chlorophyll", "label": "Chlorophyll", "frequency": 1},
      {"id": "light", "label": "light", "frequency": 3},
      {"id": "photosynthesis", "label": "Photosynthesis", "frequency": 4},
      {"id": "energy", "label": "energy", "frequency": 5},
      {"id": "water", "label": "water", "frequency": 2},
      {"id": "oxygen", "label": "oxygen", "frequency": 2},
      {"id": "atp", "label": "ATP", "frequency": 3},
      {"id": "nadph", "label": "NADPH", "frequency": 2}
    ],
    "edges": [
      {"source": "chlorophyll", "target": "light", "verb": "absorb", "weight": 1},
      {"source": "photosynthesis", "target": "energy", "verb": "capture", "weight": 2},
      {"source": "water", "target": "oxygen", "verb": "split", "weight": 1},
      {"source": "light reactions", "target": "atp", "verb": "produce", "weight": 2},
      {"source": "light reactions", "target": "nadph", "verb": "produce", "weight": 1}
    ]
  }
}
```

**Node attributes**:
- `id`: Unique identifier
- `label`: Human-readable name
- `frequency`: How many times this concept appears in the document

**Edge attributes**:
- `source`, `target`: Start and end nodes
- `verb`: The relationship type (absorb, produce, split, etc.)
- `weight`: How often this relationship appears

---

## Stage 4b Output: Network Metrics

**File**: `output/sample_metrics.json`

Quantitative analysis of the knowledge graph structure:

```json
{
  "network_metrics": {
    "num_nodes": 28,
    "num_edges": 30,
    "density": 0.0824,
    "modularity": 0.451,
    "diameter": 5,
    "average_clustering_coefficient": 0.156,
    "average_degree": 2.14
  },
  "node_metrics": {
    "centrality": {
      "betweenness": {
        "photosynthesis": 0.892,
        "energy": 0.754,
        "light reactions": 0.631
      },
      "closeness": {
        "photosynthesis": 0.751,
        "electron": 0.628
      }
    }
  }
}
```

**Interpreting the metrics**:

| Metric | Value | Meaning |
|--------|-------|---------|
| **Density** | 0.0824 | ~8% connected (sparse network - expected for semantic graphs) |
| **Modularity** | 0.451 | Moderate community structure (some clusters of related concepts) |
| **Diameter** | 5 | Maximum 5 hops between any two concepts (tight-knit domain) |
| **Clustering Coefficient** | 0.156 | Low clustering (concepts don't form tight triangles) |

**Centrality scores** tell you which concepts are most important:
- **Betweenness**: Concepts that bridge different parts of the network (photosynthesis = 0.892, very central)
- **Closeness**: Concepts closest to all others (photosynthesis again the highest)

**Result**: "Photosynthesis", "energy", and "light reactions" are the most central concepts in this domain.

---

## Stage 4c Output: Interactive Visualization

**File**: `output/sample_visualization.html`

An interactive graph visualization showing:
- **Node size**: Proportional to centrality (bigger = more important)
- **Node color**: Community detection coloring (related concepts grouped)
- **Edge thickness**: Relationship frequency (thicker = more common)
- **Hover**: View concept names and relationships
- **Drag**: Reorganize nodes interactively

Open in your browser to explore the knowledge graph.

---

## Key Insights from This Example

1. **Core Concepts**: Photosynthesis, energy, light, water, oxygen are central
2. **Main Processes**: Light reactions capture energy; dark reactions use it
3. **Relationships**: Light → energy → ATP/NADPH → glucose
4. **Network Structure**: Sparse but tightly connected (expected for technical domain)

---

## How to Interpret Outputs for Your Domain

When you run the pipeline on your own text:

1. **Check Stage 1 output** for segmentation accuracy (is_sentence classification)
2. **Review Stage 2 triples** for semantic extraction quality (confidence scores should be 0.70-0.85)
3. **Examine Stage 3 canonicalization** (are entity names standardized correctly?)
4. **Analyze Stage 4b metrics** (which concepts are central to your domain?)
5. **Explore Stage 4c visualization** (do the clusters match your domain understanding?)

If triples have low confidence (< 0.70), or if Stage 1 misparsed too many segments, you can:
- Adjust the validation gates in `skills/svo-extractor/SKILL.md`
- Pre-clean your text (remove special formatting)
- Run Stage 1 with different settings (see `scripts/stage1_segmenter.py`)

---

## Running on Your Own Data

```bash
# Replace example input
cp your_document.txt examples/input/your_document.txt

# Stage 1
python scripts/stage1_segmenter.py examples/input/your_document.txt

# Stage 2 (requires LLM - see src/agent/combined_svo_pronoun_agent.md)
# (Save output as examples/output/your_document_svo.jsonl)

# Stage 3 (standardize entities)
# (Save output as examples/output/your_document_canonical.jsonl)

# Stage 4
python scripts/stage4a_graph_builder.py examples/output/your_document_canonical.jsonl
python scripts/stage4b_statistics_generator.py examples/output/your_document_graph.json
python scripts/stage4c_graph_visualiser.py examples/output/your_document_graph.json
```

---

## Questions?

- **Why are some confidence scores 0.75 instead of 0.85?** → See `skills/svo-extractor/SKILL.md` for the validation gate logic
- **How do I adapt the extraction gates for my domain?** → See README.md section "Adapting to Your Domain"
- **What does betweenness centrality mean?** → It measures how often a concept lies on the shortest path between other concepts

Happy exploring! 🔍
