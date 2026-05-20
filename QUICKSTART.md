# Quick Start: 3-Minute Setup & Example Run

Get up and running with the text-to-KG pipeline in under 5 minutes.

---

## Step 1: Install (2 minutes)

```bash
# Clone the repository
git clone https://github.com/hku-faculty-education/text-to-KG-v0.1.git
cd text-to-KG-v0.1

# Install Python dependencies
pip install -r requirements.txt

# Download spaCy language model (required for segmentation)
python -m spacy download en_core_web_sm
```

---

## Step 2: Run the Example (3 minutes)

We've included a complete worked example showing all 4 stages:

### **Stage 1: Segmentation & Classification**

Segment raw text into sentences and classify them:

```bash
python scripts/stage1_segmenter.py examples/input/sample_document.txt
```

**Output**: `examples/output/sample_document_stage1.json`

Check it:
```bash
head examples/output/sample_document_stage1.json
```

You'll see:
```json
{"segment_id": 1, "is_sentence": false, "text": "Of course!"}
{"segment_id": 2, "is_sentence": true, "text": "It's great to hear you're diving into photosynthesis..."}
```

### **Stage 2: SVO Extraction + Pronoun Resolution**

This stage requires an LLM (like OpenAI's GPT or Claude) to perform semantic extraction. 

**We've provided pre-computed example outputs** so you can see the result:

```bash
cat examples/output/sample_svo.jsonl | head -5
```

You'll see extracted triples:
```json
{"segment_id": 1, "subject": "Chlorophyll", "verb": "absorb", "object": "light", "confidence": 0.85}
{"segment_id": 2, "subject": "Photosynthesis", "verb": "capture", "object": "energy", "confidence": 0.80}
```

**To run this on your own text**, use your LLM and follow the prompt in `src/agent/combined_svo_pronoun_agent.md`.

### **Stage 3: Canonicalization**

Entity standardization (e.g., "chloroplasts" → "chloroplast"). Pre-computed example provided:

```bash
cat examples/output/sample_canonical.jsonl | head -5
```

### **Stage 4: Knowledge Graph Construction**

Build the graph from canonical triples:

```bash
python scripts/stage4a_graph_builder.py examples/output/sample_canonical.jsonl
```

**Output**: `examples/output/sample_graph.json`

Compute network metrics:

```bash
python scripts/stage4b_statistics_generator.py examples/output/sample_graph.json
```

**Output**: `examples/output/sample_metrics.json`

Generate visualization:

```bash
python scripts/stage4c_graph_visualiser.py examples/output/sample_graph.json
```

**Output**: Interactive HTML visualization (open in your browser)

---

## Step 3: Explore the Outputs

### View the Segmented Text

```bash
cat examples/output/sample_document_stage1.json | jq '.text' | head -10
```

### View SVO Triples

```bash
cat examples/output/sample_svo.jsonl | jq '.'
```

### View Network Metrics

```bash
cat examples/output/sample_metrics.json | jq '.network_metrics'
```

Result shows:
- **Density**: Network interconnectedness
- **Modularity**: Community structure
- **Centrality scores**: Most important concepts

---

## Step 4: Run on Your Own Data

Ready to extract from your own document?

```bash
# 1. Replace the example input
cp your_document.txt examples/input/your_document.txt

# 2. Stage 1: Segment your text
python scripts/stage1_segmenter.py examples/input/your_document.txt

# 3. Stage 2: Extract SVO triples (requires LLM)
# See src/agent/combined_svo_pronoun_agent.md for the prompt
# Save output as examples/output/your_document_svo.jsonl

# 4. Stage 3: Canonicalize entities (manual or automated)
# Standardize entity names and save as examples/output/your_document_canonical.jsonl

# 5. Stage 4a: Build graph
python scripts/stage4a_graph_builder.py examples/output/your_document_canonical.jsonl

# 6. Stage 4b: Compute metrics
python scripts/stage4b_statistics_generator.py examples/output/your_document_graph.json

# 7. Stage 4c: Visualize
python scripts/stage4c_graph_visualiser.py examples/output/your_document_graph.json
```

---

## What Each Script Does

| Script | Input | Output | Purpose |
|--------|-------|--------|---------|
| `stage1_segmenter.py` | Raw text file (.txt) | JSON segments | Sentence splitting & classification |
| `stage4a_graph_builder.py` | Canonical triples (.jsonl) | Graph JSON | Build network structure |
| `stage4b_statistics_generator.py` | Graph JSON | Metrics JSON | Compute 16+ network metrics |
| `stage4c_graph_visualiser.py` | Graph JSON | HTML/PNG | Interactive visualization |

---

## Example Output Walkthrough

See `examples/README.md` for a detailed explanation of what each output file contains and how to interpret it.

---

## Next Steps

- **Understand the methodology**: Read `skills/svo-extractor/SKILL.md` (explains the 5-gate validation)
- **Adapt to your domain**: Follow the domain customization guide in README.md
- **See full example**: Check `examples/README.md` for detailed output interpretation

---

## Troubleshooting

**Q: "ModuleNotFoundError: No module named 'spacy'"**  
A: Run `pip install -r requirements.txt`

**Q: "en_core_web_sm not found"**  
A: Run `python -m spacy download en_core_web_sm`

**Q: How do I extract from my own text in Stage 2?**  
A: You need an LLM (OpenAI, Claude, etc.). See `src/agent/combined_svo_pronoun_agent.md` for the extraction prompt.

**Q: Can I skip Stage 2 and use existing triples?**  
A: Yes! Just format as JSONL with `segment_id`, `subject`, `verb`, `object`, `confidence` and run Stage 4.

---

Happy extracting! 🎯
