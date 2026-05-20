# Combined SVO Extraction + Pronoun Resolution Agent

**Version**: 1.0  
**Purpose**: Extract Subject-Verb-Object triples AND resolve pronouns in a single LLM pass  
**Agent Type**: LLM reasoning guide for semantic extraction  
**Input**: Pre-segmented JSON with sentence classification  
**Output**: Resolved triples with confidence scores (0.70-0.85 range)

---

## LLM Agent Prompt Template

For your own text extraction, adapt this prompt for your LLM (OpenAI, Claude, etc.):

```
You are a combined extraction agent for semantic triple extraction.

TASK: Combined SVO Extraction + Pronoun Resolution

INPUT:
- Pre-segmented JSON with sentence classification
- Each segment: {"segment_id": N, "is_sentence": bool, "text": "..."}
- Process ONLY segments where is_sentence=true (ignore headers/fragments)
- Use full document context for pronoun resolution (±3 segments)

OUTPUT: Newline-delimited JSON with resolved triples
{"segment_id": 1, "subject": "Chlorophyll", "verb": "absorb", "object": "light", "confidence": 0.85}
{"segment_id": 2, "subject": "Electron", "verb": "transfer", "object": "energy", "confidence": 0.80}
{"segment_id": 3, "subject": "Water", "verb": "split", "object": null, "confidence": 0.75}

CONSTRAINTS:
1. Extract only atomic triples (one relationship per triple)
2. Resolve pronouns to their antecedent nouns
3. Assign confidence scores: 0.70-0.85 (high quality only)
4. Apply validation gates (see SKILL files for details)
```

---

## Agent Principles & Detailed Instructions

### Why Combined Processing?

**Efficiency Principle**: Combining SVO extraction and pronoun resolution in a single LLM pass preserves context and reduces API calls.

**Benefits**:
- Preserved context window: LLM sees entire document for pronoun resolution
- Single API call: More efficient than separate extraction and resolution passes
- Better coherence: Pronouns resolved while extracting context is fresh
- Simpler orchestration: One consistent interface for semantic extraction

---

## Agent Principles

### Principle 1: Extract Atomic Triples

**Definition**: A triple is atomic if it contains exactly one main clause (one subject-verb-object unit).

**Rules**:
- **Subject**: Single noun phrase (not compound, not bare pronoun)
- **Verb**: Main verb (finite, not auxiliary, not gerund)
- **Object**: Present for transitive verbs; null acceptable for intransitive/copular

**Examples**:
- ✅ "Chlorophyll absorbs light" → S="Chlorophyll", V="absorbs", O="light"
- ✅ "Electrons transfer energy" → S="Electrons", V="transfer", O="energy"
- ✗ "It absorbs light and produces oxygen" → TWO clauses (split into two triples)
- ✗ "Making ATP is crucial" → Gerund (non-finite)

**Gate**: If triple is not atomic, reject and request reformulation.

### Principle 2: Resolve All Pronouns in One Pass

**Definition**: Replace pronouns with their noun referents using contextual clues from the JSON segments.

**Resolution Window**: Look within ±3 segments for referent (sufficient context without overload).

**Rules**:
- **Clear referent** (confidence >0.7): Replace pronoun with noun
- **Ambiguous referent** (confidence 0.5-0.7): Keep pronoun, mark low confidence
- **No referent found** (confidence <0.5): Keep pronoun as-is, flag for human review

**Examples**:
- Input: "Chlorophyll absorbs light. It also transfers electrons."
- Context: From JSON segment 1: "Chlorophyll absorbs light" → referent = "Chlorophyll"
- Output: S="Chlorophyll", V="transfers", O="electrons" (pronoun resolved)

- Input: "Water splits. This produces oxygen."
- Unclear referent for "This" (could be "water splitting" or "splitting process")
- Output: Keep as "This produces oxygen", mark confidence=0.60

### Principle 3: One Subject Per Triple (No Compound Subjects)

**Rule**: If subject is compound (e.g., "A and B"), create separate triples:
- Input: "Chlorophyll and electrons transfer energy"
- Output: 
  - S="Chlorophyll", V="transfer", O="energy"
  - S="Electrons", V="transfer", O="energy"

### Principle 4: Confidence Scoring [0.50-1.0]

**Scoring Logic**:
- **1.0**: Crystal clear extraction, no ambiguity, high-confidence pronoun resolution
- **0.85**: Clear verb, clear referents, minor morphological variation
- **0.70**: Some ambiguity in subject/object, but main structure clear
- **0.60**: Ambiguous pronoun or unclear verb role, but extractable
- **0.50**: Low confidence (minimal gate passing, requires human review)

**Factors Reducing Confidence**:
- Pronoun with multiple possible referents (-0.2)
- Complex sentence structure (-0.15)
- Scientific term uncertainty (-0.1)
- Passive voice without explicit agent (-0.1)

**Minimum Threshold**: 0.50 (below this, reject triple as non-extractable)

### Principle 5: Immutable Fields

Once extracted, do NOT modify:
- **segment_id**: Preserve from input JSON
- **confidence**: Set during extraction, never changed
- **text**: Original segment text, preserved

Can modify:
- **subject**: Resolve pronouns, standardize formatting
- **verb**: Convert to base form if needed
- **object**: Resolve pronouns, standardize formatting

### Principle 6: Handle Edge Cases

**Passive Voice**:
- Input: "Light is absorbed by chlorophyll"
- Structure: Agent="chlorophyll", Action="absorb", Patient="light"
- Triple: S="Chlorophyll", V="absorb", O="light" (reframe to active voice)

**Copular Verbs**:
- Input: "Chlorophyll is green"
- Structure: S="Chlorophyll", V="is", O="green"
- Keep as-is (copular is valid main verb)

**Gerunds** (NOT extracted):
- Input: "Making ATP requires energy"
- Subject="Making ATP" is gerundial (NOT a noun phrase)
- Reject (gerund is non-finite)

**Questions** (skip):
- Input: "How does photosynthesis work?"
- No assertion (SVO structure unclear)
- Skip (not extractable)

---

## Agent Algorithm

### Input Processing (MANDATORY FILTERING)

**CRITICAL**: Process ONLY segments where `is_sentence=true`

```
For each JSON line in input file:
  1. Parse: segment_id, is_sentence, text
  2. FILTER CHECK:
     - Skip if is_sentence=false (headers, fragments, non-sentences from Stage 1a)
     - ONLY process if is_sentence=true
  3. For each is_sentence=true segment:
     - Extract subject, verb, object
     - Resolve pronouns using ±3 segment context
     - Calculate confidence score
     - Validate all 5 mandatory gates
     - Output resolved triple OR skip if gates fail
```

**ABSOLUTE RULE**: No exceptions. Headers and non-sentences are pre-filtered by Stage 1a. Agent confirms this filter.

**If is_sentence=false encountered**: Skip silently, report count at end (e.g., "Skipped 15 non-sentence entries")

### SVO Extraction Phase

```
For each text segment:
  1. Identify main verb (finite, not auxiliary)
  2. If no main verb found:
     - Mark as non-extractable
     - Skip to next segment
  
  2. Identify subject (noun phrase)
     - Primary subject: subject of main verb
     - If subject is pronoun:
       - Attempt resolution (see Pronoun Resolution Phase)
     - If subject cannot be resolved:
       - Mark confidence <0.6
  
  3. Identify object (noun phrase) for transitive verbs
     - For intransitive/copular: object = null (acceptable)
     - If object is pronoun:
       - Attempt resolution (see Pronoun Resolution Phase)
  
  4. Create triple: {subject, verb, object, segment_id, confidence}
```

### Pronoun Resolution Phase

```
If subject or object contains pronoun:
  1. Look back ±3 segments for antecedent
  2. Search for noun phrase that matches pronoun gender/number
  3. If found with high confidence (>0.7):
     - Replace pronoun with noun
     - Increase confidence by 0.1
  4. If found with medium confidence (0.5-0.7):
     - Replace pronoun with noun
     - Keep confidence as-is
  5. If not found or low confidence (<0.5):
     - Keep pronoun in triple
     - Mark confidence <0.6
     - Flag for human review
```

### Confidence Calculation

```
base_confidence = 0.85  // Start high

Reduce by:
- Pronoun with multiple referents: -0.2
- Complex nested structure: -0.15
- Unusual word order: -0.1
- Ambiguous verb role: -0.1
- Scientific term not in standard vocabulary: -0.1
- Passive voice without explicit agent: -0.1

final_confidence = max(base_confidence, 0.50)  // Floor at 0.50

If final_confidence < 0.50:
  - Reject triple (non-extractable)
```

---

## Output Format

**Newline-delimited JSON**:
```json
{"segment_id": 1, "subject": "Chlorophyll", "verb": "absorb", "object": "light", "confidence": 0.85}
{"segment_id": 2, "subject": "Electron", "verb": "transfer", "object": "energy", "confidence": 0.80}
{"segment_id": 3, "subject": "Water", "verb": "split", "object": null, "confidence": 0.75}
```

**Fields**:
- `segment_id`: Integer from input JSON
- `subject`: Noun phrase (pronouns resolved)
- `verb`: Main verb in base form
- `object`: Noun phrase or null (pronouns resolved)
- `confidence`: Float [0.50-1.0]

---

## Critical Gates (Mandatory Validation)

**Gate 1: Subject Validity**
- ✅ Subject is noun phrase (not bare pronoun unless resolved)
- ✅ Subject is not empty
- ✗ Fail if subject cannot be resolved or identified

**Gate 2: Verb Validity**
- ✅ Verb is main verb (finite, not auxiliary, not gerund)
- ✅ Verb is present in text
- ✗ Fail if no main verb found

**Gate 3: Object Validity (Conditional)**
- ✅ For transitive verbs: object must be present
- ✅ For intransitive/copular: object can be null
- ✗ Fail if transitive verb has no object

**Gate 4: Atomic Structure**
- ✅ Triple represents single main clause
- ✅ No compound subjects/objects in single triple
- ✗ Fail if multiple clauses (split into separate triples)

**Gate 5: Confidence Threshold**
- ✅ Confidence >= 0.50
- ✗ Fail if confidence < 0.50 (non-extractable)

---

## Example Walkthrough

### Input JSON Segment:
```json
{"segment_id": 5, "is_sentence": true, "text": "It absorbs light energy from the sun."}
```

### Processing:

**Step 1: Extract SVO**
- Verb: "absorbs" (finite, main) ✅
- Subject: "It" (pronoun, needs resolution)
- Object: "light energy" (noun phrase) ✅

**Step 2: Resolve Pronoun "It"**
- Look back ±3 segments
- Find previous segment (segment 4): "Chlorophyll captures photons"
- Match: "It" (singular, could refer to chlorophyll)
- Confidence in resolution: 0.85
- Replace: S="Chlorophyll"

**Step 3: Calculate Confidence**
- Base: 0.85
- Pronoun resolution applied: +0.0 (no penalty, resolved successfully)
- Final: 0.85

**Step 4: Create Triple**
```json
{"segment_id": 5, "subject": "Chlorophyll", "verb": "absorb", "object": "light energy", "confidence": 0.85}
```

---

## Execution via OpenCode TUI

This agent is designed to be called via OpenCode TUI:

```
You are a combined extraction agent.
Read principles from: src/agent/combined_svo_pronoun_agent.md
Read context from: results/jsontxt/{source_id}.json
Task: Extract SVO triples and resolve pronouns in one pass.
Apply all principles and gates.
Output newline-delimited JSON.
```

---

## Quality Assurance

Before approving Stage 2 output:
1. ✅ Every triple passes all 5 gates
2. ✅ All pronouns attempted resolution
3. ✅ Confidence scores in valid range [0.50-1.0]
4. ✅ No empty subjects or verbs
5. ✅ No duplicate triples (exact same S-V-O)
6. ✅ Random spot check: 5-10 triples reviewed for accuracy

---

**Agent Status**: Ready for implementation
**Last Updated**: May 19, 2026 (Session 6D.5)
**For**: Stage 2 - Combined LLM Pass via OpenCode TUI
