# Text-to-Knowledge-Graph: Extract Semantic Relationships from Domain-Specific Text

**Version**: 0.1  
**License**: CC-BY-4.0  
**Author**: Ka Lok CHENG, Faculty of Education, The University of Hong Kong

---

## What This Does

This pipeline extracts semantic knowledge from domain-specific text by identifying subject-verb-object (SVO) relationships and building knowledge graphs. It's designed for researchers and text analysts who need to understand conceptual structure within technical documents.

**Input**: Raw text documents (e.g., biology textbooks, technical papers, curriculum materials)  
**Output**: Structured semantic triples with confidence scores, knowledge graphs, and network metrics

**Example**: From "Chlorophyll absorbs light energy" → Extract triple: (Chlorophyll, absorbs, light energy, confidence=0.85)

---

## The Pipeline: 4 Core Stages

```
STAGE 1: Segmentation & Classification
├─ Input: Raw text
├─ Process: Split into sentences, classify (sentence vs. header/fragment)
└─ Output: Cleaned, normalized segments (JSON)

STAGE 2: SVO Extraction + Pronoun Resolution
├─ Input: Segmented sentences
├─ Process: Extract atomic triples, resolve pronouns (it→referent noun)
├─ Validation: 5-gate system ensures quality (confidence 0.70-0.85)
└─ Output: SVO triples (JSONL format)

STAGE 3: Canonicalization
├─ Input: Raw SVO triples
├─ Process: Standardize entity names (e.g., "chloroplast" & "chloroplasts" → "chloroplast")
└─ Output: Canonical triples (standardized terminology)

STAGE 4: Knowledge Graph Construction & Analysis
├─ Input: Canonical triples
├─ Process: Build network graph, compute metrics (centrality, modularity, density)
├─ Metrics: 16+ network analysis measures
└─ Output: Graph structure (JSON), metrics, interactive visualization
```

---

## Why Quality Matters: The 5-Gate Validation System

Most text extraction produces "garbage in, garbage out." This pipeline uses **5 mandatory validation gates** to ensure only meaningful semantic relationships are extracted:

| Gate | Rule | Purpose |
|------|------|---------|
| **Gate 1** | Reject function words (the, it, to, etc.) as subject/object | No semantic meaning |
| **Gate 2** | Extract head noun from prepositional phrases | Avoid complex compound terms |
| **Gate 3** | Expand coordinate structures (AND/OR) into multiple triples | One relationship per triple |
| **Gate 4** | Limit to 1-2 content words per subject/object | Atomic, precise relationships |
| **Gate 5** | Verify semantic coherence in domain context | Biologically meaningful, not random |

**Result**: Confidence scores consistently in 0.70-0.85 range (high-quality, trusted extractions)

See `skills/svo-extractor/SKILL.md` for full validation details.

---

## Quick Start

### Installation (2 minutes)

```bash
# Clone repo and install dependencies
git clone https://github.com/hku-faculty-education/text-to-KG-v0.1.git
cd text-to-KG-v0.1
pip install -r requirements.txt
python -m spacy download en_core_web_sm
```

### Run the Example (5 minutes)

```bash
# Stage 1: Segment the example document
python scripts/stage1_segmenter.py examples/input/sample_document.txt
# Output: examples/output/sample_document_stage1.json

# Stage 2: Extract SVO triples (requires LLM - see QUICKSTART.md)
# (This step uses an LLM for semantic reasoning)

# Stage 3-4: Build and visualize knowledge graph
python scripts/stage4a_graph_builder.py examples/output/sample_canonical.jsonl
python scripts/stage4b_statistics_generator.py examples/output/sample_graph.json
python scripts/stage4c_graph_visualiser.py examples/output/sample_graph.json
```

**Full walkthrough**: See `QUICKSTART.md` (3-minute detailed guide)

---

## Use Cases

- **Curriculum Analysis**: Extract learning objectives and concept relationships from educational materials
- **Domain Knowledge Extraction**: Map technical concepts in textbooks, papers, or manuals
- **Knowledge Base Construction**: Build structured semantic networks from unstructured text
- **Educational Research**: Analyze conceptual structure in student explanations or textbooks
- **Literature Synthesis**: Identify key relationships across multiple documents

---

## Adapting to Your Domain

This pipeline was developed using photosynthesis explanations, but **the methodology applies to any technical domain** (medicine, law, computer science, engineering, etc.).

### Step 1: Customize the SVO Extraction Gates

Edit `skills/svo-extractor/SKILL.md` to add domain-specific validation rules:

```
Gate 5+ (Domain-Specific): 
- Medical domain: Reject anatomical errors (e.g., "heart pumps neurons" ✗)
- Legal domain: Require proper clause relationships (e.g., "plaintiff claims defendant" ✓)
- Add your rules...
```

### Step 2: Run on Your Text

```bash
# Replace example input with your own document
cp your_document.txt examples/input/your_document.txt
python scripts/stage1_segmenter.py examples/input/your_document.txt
# Continue through stages 2-4...
```

See `examples/README.md` for a complete end-to-end walkthrough.

---

## Understanding the Outputs

### SVO Triples (JSONL Format)

```json
{"segment_id": 1, "subject": "Chlorophyll", "verb": "absorb", "object": "light", "confidence": 0.85}
{"segment_id": 2, "subject": "Electron", "verb": "transfer", "object": "energy", "confidence": 0.80}
```

**Confidence Interpretation**:
- **0.85**: Explicitly stated, unambiguous relationship
- **0.75-0.84**: Clear but requires minor inference
- **0.70-0.74**: Implicit relationship, some ambiguity

### Knowledge Graph (JSON Format)

```json
{
  "graph": {
    "nodes": [
      {"id": "chlorophyll", "label": "Chlorophyll", "frequency": 12},
      {"id": "light", "label": "light", "frequency": 8}
    ],
    "edges": [
      {"source": "chlorophyll", "target": "light", "verb": "absorb", "weight": 3}
    ]
  }
}
```

### Network Metrics (JSON Format)

Key metrics computed for each graph:
- **Density**: How interconnected the network is (0-1, higher = tighter connections)
- **Modularity**: How clearly separated into communities (0-1, higher = more distinct groups)
- **Centrality**: Which concepts are most central to the domain
- **Diameter**: Longest path in network (smaller = more cohesive)

---

## Limitations & Scope

**Design Scope**:
- Optimized for technical/scientific text; performance may vary on narrative or conversational text
- English text only; sentence-level extraction (does not capture multi-sentence relationships)
- No polarity/modality annotation; negation/modality preserved in verb but not separately tagged

**Known Limitations**:
- Pronoun resolution works best within ±3 sentences; distant/ambiguous pronouns may fail
- Manual canonicalization (Stage 3); cross-document entity linking not included
- Each document produces independent knowledge graphs (no mega-graph synthesis included in this version)
- Non-finite verb forms (gerunds, participles, infinitives, relative clauses) are not extracted as triples
- Prepositional phrases are simplified to head nouns; relationships within them are lost
  (e.g., "enzyme in the membrane" → extracts only "enzyme")
- Appositive definitions are reduced to head nouns; the definitional relationship is lost
  (e.g., "a protein called ATP synthase" → extracts only "synthase")

**Customization**: For domains with different linguistic patterns, adjust the 5-gate validation 
system in `skills/svo-extractor/SKILL.md`.

---

## Development & Acknowledgment

This work was developed by Ka Lok CHENG (Faculty of Education, The University of Hong Kong) with assistance from OpenCode, an AI coding agent. OpenCode supported the technical development across multiple stages: code implementation, testing, documentation creation, and repository preparation. The methodology, validation systems, and all core design decisions remain the product of human research and reasoning; OpenCode functioned as a collaborative development tool enabling rapid prototyping and code generation while maintaining research integrity. This human-agent collaboration approach accelerated the engineering work without compromising the quality or originality of the semantic extraction methodology.

---

## Files & Resources

| File | Purpose |
|------|---------|
| `skills/svo-extractor/SKILL.md` | Detailed explanation of 5-gate validation system |
| `skills/pronoun-resolver/SKILL.md` | How pronouns are resolved to their referents |
| `src/agent/combined_svo_pronoun_agent.md` | LLM reasoning guide for semantic extraction |
| `examples/` | Complete worked example with input/output at each stage |
| `scripts/` | Executable Python scripts for each stage |

---

## License & Attribution

This work is licensed under **CC-BY-4.0** (Creative Commons Attribution 4.0 International).

**Please cite when using this work**:
- MLA: Cheng, Ka Lok. "text-to-KG-v0.1: Text-to-Knowledge-Graph Pipeline." Faculty of Education, University of Hong Kong, 2026.
- APA: Cheng, K. L. (2026). text-to-KG-v0.1: Text-to-knowledge-graph pipeline. Faculty of Education, University of Hong Kong.
- BibTeX: See `CITATION.cff`

---

## More Information

- **QUICKSTART.md**: 3-minute setup and run guide
- **examples/README.md**: Detailed walkthrough of example pipeline
- **ARCHITECTURE.md**: System design and stage descriptions

---

## Questions?

For issues, suggestions, or domain adaptation help, open an issue on GitHub.

Happy extracting! 🎯
