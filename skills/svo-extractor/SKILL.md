# SKILL: SVO-Extractor

## What is this skill?

This skill extracts subject-verb-object (SVO) semantic triples from segmented sentences. It uses a mandatory 5-gate validation system to ensure high-quality, semantically meaningful extractions. Example domain: photosynthesis text analysis, but applicable to any technical domain.

**Version**: 1.0  
**Type**: LLM-assisted (Semantic role labeling with HARD validation gates)  
**Purpose**: Extract atomic semantic relationships from domain-specific text  
**Key Feature**: 5 mandatory validation gates ensure confidence scores of 0.70-0.85

---

## PURPOSE & INPUT

Extract subject-verb-object (SVO) semantic triples from segmented sentences with confidence scoring.

### Input to This Skill

**Input**: Segmented sentences from Stage 1 (classified as is_sentence=true)

All input sentences are:
- Segmented and classified by Stage 1
- Validated as containing main verbs
- Pre-processed to remove formatting
- Plain text with no additional annotations

**Example**:
```
"Chlorophyll absorbs light energy in the thylakoid membrane."
```

**YOUR JOB**: Extract atomic S-V-O triples with confidence scores (0.70-0.85 range).

---

## MANDATORY EXTRACTION GATES (HARD STOPS - NOT ADVISORY)

### GATE 1: Function Word Rejection (ABSOLUTE BLOCKER)

**Function words that are NEVER valid as subject or object (26-item list)**:

- Articles: the, a, an
- Prepositions: to, by, from, in, at, with, of, into, through, as
- Pronouns: it, this, that, which, these, those, who, whom
- Copula verbs: be, is, are, was, were

**MANDATORY RULE**: If subject OR object is ANY of these 26 words → **REJECT TRIPLE IMMEDIATELY. Do not extract.**

**Why this is non-negotiable**:
- Function words have NO semantic content
- Cannot be subjects or objects of semantic triples
- Extracting them produces garbage data downstream

**Example rejections**:
- "the absorb light" → REJECT (subject="the", article)
- "photosynthesis produce to" → REJECT (object="to", preposition)
- "be use ATP" → REJECT (subject="be", copula)
- "energy use in" → REJECT (object="in", preposition)

### GATE 2: Preposition Detection in Phrases

**If subject or object contains ANY preposition** (from, in, to, at, by, with, through, into, of, as):
- Apply Algorithm A (Extract-Head-Noun)
- Do NOT extract the full phrase

**Example**:
- "electrons from stroma" → Extract head noun "electron" only

### GATE 3: Coordinate Structure Detection

**If subject or object contains AND/OR**:
- Apply Algorithm B (Coordinate-Expansion)
- Create MULTIPLE triples (one per element)

**Example**:
- "water and CO2" → Create TWO triples (one for water, one for CO2)

### GATE 4: Content Word Count

**Count content words (nouns) in subject/object**:
- 1 content word → VALID, continue
- 2 content words (established compound) → May be VALID, verify
- 3+ content words → INVALID, apply Algorithm C (Compound-Noun-Reduction)

**Example**:
- "photosynthesis" (1 noun) → VALID
- "light reaction" (2 nouns, established compound) → VALID
- "light reaction process" (3 nouns, ambiguous) → Apply Algorithm C, reduce to "process"

### GATE 5: Grammar Check

**Subject and object MUST be nouns** (or proper nouns/scientific terms):
- "photosynthesis" → noun, VALID
- "absorbing" → verb/gerund, INVALID
- "quickly" → adverb, INVALID
- "ATP" → proper noun, VALID

**MANDATORY RULE**: If subject or object is verb/adjective/adverb → **REJECT TRIPLE**.

### GATE 6: Implicit Subject Detection (MANDATORY)

**Check EVERY sentence for implicit/zero subjects. These create critical graph connectivity.**

**Case 1 - Passive Voice (MANDATORY OUTPUT)**:
- Pattern: "[Object] is [verb-ed]" (agent not mentioned)
- Example: "Oxygen is released during light reaction"
- Action: Extract (X, release, oxygen) with voice=passive
- Confidence: -0.10 penalty (mark uncertainty of missing agent)

**Case 2 - Infinitive Clauses**:
- Pattern: "To [verb] [object] requires/allows [outcome]"
- Example: "To absorb light requires energy"
- Subject implicit (the process) → Output: (X, absorb, light) with modality=obligation
- Confidence: -0.10 penalty

**Case 3 - Descriptive/Imperative Constructions**:
- Pattern: "[Verb-s] [object]" (no explicit subject, implies "it" or "process")
- Example: "Produces ATP in the thylakoid" (subject is implicit from context)
- Action: Output (X, produce, ATP) with confidence penalty
- Confidence: -0.10 penalty

**MANDATORY OUTPUT RULE**: 
- If no explicit subject found after checking context and checking preceding sentence for antecedent
- → Output (X, verb, object)
- → Mark voice="passive" if passive construction
- → Apply -0.10 confidence penalty
- → **Do NOT skip or reject these triples** (they create essential graph connectivity)

**Why this is critical**:
- Passive voice + implicit subjects represent ~5-15% of typical scientific text
- Without (X, verb, object) triples, these entities become isolated nodes in final knowledge graph
- Isolated nodes indicate extraction incompleteness, not document sparsity

**Confidence Calculation Example**:
- Explicit subject sentence: confidence = 0.90 (full calculation)
- Implicit subject sentence: confidence = 0.80 (0.90 - 0.10 penalty)

---

## DECOMPOSITION ALGORITHMS (MANDATORY WHEN GATES FAIL)

### Algorithm A: Extract-Head-Noun (For Prepositions)

```
INPUT: "protons from stroma into thylakoid lumen"

STEP 1: Find first noun
  -> "proton"

STEP 2: Check for prepositions
  -> "from", "into" found

STEP 3: Return head noun only
  -> "proton"
  -> Note: "Locative excluded: from stroma into thylakoid"
  -> Confidence penalty: -0.05

OUTPUT: "proton"
```

**When**: Subject/object contains prepositions (from, in, to, at, with, by, etc.)

### Algorithm B: Coordinate-Expansion (For and/or)

```
INPUT: "water and carbon dioxide"

STEP 1: Split on coordinator
  -> ["water", "carbon dioxide"]

STEP 2: Create separate triple for each
  -> Triple 1: subject=S, verb=V, object="water"
  -> Triple 2: subject=S, verb=V, object="carbon dioxide"

STEP 3: Return both triples

OUTPUT: 2 triples (no confidence penalty)
```

**When**: Subject/object contains "and" or "or"

### Algorithm C: Compound-Noun-Reduction (For 3+ nouns)

```
INPUT: "light reactions"

STEP 1: Find head noun (right-most)
  -> "reaction"

STEP 2: Return head noun
  -> "reaction"
  -> Note: "Reduced to head noun"
  -> Confidence penalty: -0.05

OUTPUT: "reaction"
```

**When**: Subject/object is compound (3+ content nouns) without clear head.

---

## EXTRACTION PROCESS WITH VALIDATION GATES

### Pre-Extraction Flow Diagram

```
Read sentence
  |
  v
GATE 1: Function word? (26-item list)
  NO -> continue
  YES -> REJECT triple, skip

  v
GATE 2: Contains prepositions?
  NO -> continue
  YES -> Apply Algorithm A (extract head noun)

  v
GATE 3: Contains AND/OR?
  NO -> continue
  YES -> Apply Algorithm B (coordinate expansion)

  v
GATE 4: Content word count 1-2?
  YES -> continue
  NO -> Apply Algorithm C (reduce to head noun)

  v
GATE 5: Is noun/proper noun?
  YES -> VALID subject/object
  NO -> REJECT triple

[Repeat GATES 1-5 for verb (simpler: just "is it single base-form verb?")]
[Repeat GATES 1-5 for object]

  v
All gates passed?
  YES -> Output triple
  NO -> Reject or decompose using algorithms
```

### Extraction Steps (WITH VALIDATION GATES)

**STEP 1**: Read the sentence carefully
- Identify main clause

**STEP 2**: Identify candidate SVO
- Subject: Who/what performs action?
- Verb: What action?
- Object: On what/whom?

**STEP 3**: RUN VALIDATION GATES (Gates 1-6)
- Validate subject using all 6 gates (including GATE 6: Implicit Subject Detection)
- Validate verb (must be single base-form verb)
- Validate object using all 6 gates
- **If subject is implicit (GATE 6) -> Use "X" and apply -0.10 confidence penalty**
- **If ANY gate FAILS (except GATE 6 which provides X) -> Go to STEP 5 (Rejection/Decomposition)**
- **If ALL gates PASS -> Go to STEP 4 (Output)**

**STEP 4**: Output valid triple(s)
- If validation PASSED: Return single triple
- Mark confidence appropriately
- Include all metadata from the input segment

**STEP 5**: Handle invalid extractions
- If gate FAILED for subject -> Reject triple or extract head noun
- If gate FAILED for verb -> Reject triple
- If gate FAILED for object -> Reject triple or extract head noun
- If coordinate structure -> Use Algorithm B (create multiple triples)
- Document all rejections in error log

---

## VOICE HANDLING

### Active Voice
- Normal SVO structure
- Confidence: high (0.90+)

### Passive Voice
- Mark as voice="passive"
- Reconstruct to active form in output
- Use "X" for missing/implicit agent
- Example: "Oxygen is produced" -> subject=X, verb=produce, object=oxygen, voice=passive

---

## JSON OUTPUT FORMAT

**Newline-delimited JSON (JSONL)** format, one triple per line:

```json
{"segment_id": 1, "subject": "Chlorophyll", "verb": "absorb", "object": "light", "confidence": 0.85}
{"segment_id": 2, "subject": "Light reactions", "verb": "produce", "object": "ATP", "confidence": 0.85}
{"segment_id": 3, "subject": "Water", "verb": "split", "object": "oxygen", "confidence": 0.80}
```

### Format Requirements

1. **Newline-delimited JSON** (JSONL): One triple per line
2. **Required fields**: segment_id, subject, verb, object, confidence
3. **segment_id**: Reference to the input segment (from Stage 1 output)
4. **confidence**: Range 0.70-0.85 (high-quality extractions only)
5. **subject, verb, object**: Plain text, no additional markup
6. **Optional fields**: You may include reasoning, voice, or other metadata if helpful

---

## EXAMPLES (20+ Reference Cases)

### Example 1: Simple Valid Extraction

**Input**: "The light reaction produce atp in the thylakoid."

**Validation**:
- Subject: "light reaction" (2 nouns, established compound) -> VALID
- Verb: "produce" (base form) -> VALID
- Object: "atp" (1 noun) -> VALID
- All gates pass

**Output**: SINGLE TRIPLE
```json
{
  "subject": "light reaction",
  "verb": "produce",
  "object": "atp",
  "confidence": 0.95,
  "reasoning": "All gates passed. Compound noun 'light reaction' is established term in domain."
}
```

### Example 2: Function Word Rejection (GATE 1)

**Input**: "Photosynthesis happen in the chloroplast."

**Candidate extraction**: subject="photosynthesis", verb="happen", object="the"

**Validation**:
- Subject: "photosynthesis" (noun) -> VALID
- Verb: "happen" (base form) -> VALID
- Object: "the" (article, in 26-item function word list) -> GATE 1 FAILS

**Action**: REJECT this extraction

**Re-extract correctly**:
- Identify prepositional phrase: "in the chloroplast"
- Apply Algorithm A: extract head noun "chloroplast"
- **Correct triple**: subject="photosynthesis", verb="happen", object="chloroplast", confidence=0.95

### Example 3: Preposition Extraction (GATE 2)

**Input**: "Electron move from stroma into thylakoid."

**Candidate**: subject="electron", verb="move", object="from stroma into thylakoid"

**Validation**:
- Subject: "electron" (noun) -> VALID
- Verb: "move" (base form) -> VALID
- Object: "from stroma into thylakoid" (contains prepositions "from", "into") -> GATE 2 FAILS

**Action**: Apply Algorithm A

**Corrected triple**: subject="electron", verb="move", object="thylakoid", confidence=0.90, reasoning="Locative excluded; prepositions removed"

### Example 4: Coordinate Expansion (GATE 3)

**Input**: "Light reaction produce atp and nadph."

**Candidate**: subject="light reaction", verb="produce", object="atp and nadph"

**Validation**:
- Object contains "and" -> GATE 3 FAILS

**Action**: Apply Algorithm B

**Output**: TWO TRIPLES
```
Triple 1: subject="light reaction", verb="produce", object="atp"
Triple 2: subject="light reaction", verb="produce", object="nadph"
Reasoning: "Coordinate expansion applied"
```

### Example 5: Compound Noun Reduction (GATE 4)

**Input**: "Light reactions happen in thylakoid membrane location."

**Candidate**: subject="light reactions", verb="happen", object="thylakoid membrane location"

**Validation**:
- Subject: 2 nouns -> VALID
- Object: 3 nouns -> GATE 4 FAILS (>2 content words)

**Action**: Apply Algorithm C (reduce to head noun "location")

**Corrected triple**: subject="light reaction", verb="happen", object="location", confidence=0.85, reasoning="Compound reduced to head noun"

### Example 6: Passive Voice with X Placeholder

**Input**: "Oxygen be produce during light reaction."

**Extraction**:
- Original structure: "Oxygen is produced during..."
- Passive voice: agent not mentioned
- Use "X" placeholder for missing agent

**Output**: SINGLE TRIPLE
```json
{
  "subject": "X",
  "verb": "produce",
  "object": "oxygen",
  "voice": "passive",
  "confidence": 0.88,
  "reasoning": "Passive voice; agent missing, use X placeholder"
}
```

### Example 7: Copula as Subject (GATE 1)

**Input**: "Be use energy ATP."

**Candidate**: subject="be", verb="use", object="energy"

**Validation**:
- Subject: "be" (in 26-item function word list, copula) -> GATE 1 FAILS

**Action**: REJECT

**Reason**: "be" is in function word rejection list (copula verbs: be, is, are, was, were)

### Example 8: Multiple Gates Failing

**Input**: "Water and CO2 be use by photosynthesis."

**Candidate**: subject="water and CO2", verb="be", object="use"

**Validation**:
- Subject: contains "and" -> GATE 3 FAILS, apply Algorithm B
- Verb: "be" (copula) -> Not a valid extraction verb
- Decompose: Create triples for "water" and "CO2" separately
- Find proper verb: "absorb" or "consume"

**Output**: TWO TRIPLES (after correction)
```
Triple 1: subject="photosynthesis", verb="consume", object="water"
Triple 2: subject="photosynthesis", verb="consume", object="carbon dioxide"
Reasoning: "Coordinate expansion + function word rejection; rephrased passive to active"
```

### Example 9: Pronoun as Subject (Will be resolved in pronoun resolution pass)

**Input**: "It absorb light energy."

**Extraction** (SVO Extraction):
- subject="it" (pronoun, kept as-is for later resolution)
- verb="absorb"
- object="light energy"

**Output**: TRIPLE (marked for pronoun resolution pass)
```json
{
  "subject": "it",
  "verb": "absorb",
  "object": "energy",
  "confidence": 0.70,
  "reasoning": "Pronoun subject kept for later resolution"
}
```

**Later in pronoun resolution pass**: "it" resolved to "photosynthesis" -> Final triple: subject="photosynthesis", verb="absorb", object="energy"

### Example 10: Negation Preserved

**Input**: "Photosynthesis cannot happen without light."

**Validation**:
- Subject: "photosynthesis" -> VALID
- Verb: "happen" -> VALID
- Object: "without light" (contains preposition "without") -> Apply Algorithm A -> "light"

**Output**: SINGLE TRIPLE
```json
{
  "subject": "photosynthesis",
  "verb": "happen",
  "object": "light",
  "polarity": "negative",
  "modality": "ability",
  "confidence": 0.92,
  "reasoning": "Preposition extracted; polarity/modality from Stage 4"
}
```

### Examples 11-20: Extended Reference Cases

(20 additional examples in reference_cases.md covering: scientific acronyms, domain-specific terms, edge cases for each algorithm, common mistakes, disambiguations)

---

## COMMON MISTAKES TO AVOID (BLOCKING ERRORS)

Each item shows which GATE blocks it:

- ❌ Extracting "the" as subject/object (GATE 1 - article)
- ❌ Extracting "to" as subject/object (GATE 1 - preposition)
- ❌ Extracting "be", "is", "was" as subject (GATE 1 - copula)
- ❌ Extracting "it", "this", "that", "which" as subject without resolution (GATE 1 - pronoun)
- ❌ Extracting "from", "in", "at", "by" as object (GATE 1 - preposition)
- ❌ Extracting phrase "protons from stroma into lumen" without Algorithm A (GATE 2)
- ❌ Extracting "water and oxygen" without Algorithm B (GATE 3)
- ❌ Extracting "light reaction process location" without Algorithm C (GATE 4)
- ❌ Extracting "absorbing" (gerund) as verb instead of "absorb" (GATE 5)
- ❌ Not applying decomposition algorithms when gates fail
- ❌ Accepting subject/object without verifying against function word list
- ❌ Skipping validation and extracting invalid triples

---

## Integration with Pipeline

This skill is part of **Stage 2: SVO Extraction + Pronoun Resolution** in the 4-stage pipeline.

**Input**: Segmented and classified sentences from Stage 1 (is_sentence=true only)  
**Output**: SVO triples with confidence scores (0.70-0.85 range)  
**Combined with**: Pronoun resolver skill in the same LLM pass for efficiency

Input JSON fields: segment_id, is_sentence, text  
Output JSON fields: segment_id, subject, verb, object, confidence

**Execution**: This skill uses 5 mandatory validation gates to ensure high-quality extractions. Pronouns are kept as-is and passed to the pronoun resolver in the same pass.

---

## Notes on Execution

- **Input** comes from Stage 1 segmentation/classification
- **Confidence**: Assign per triple (how certain is this extraction?)
- **Atomicity is CRITICAL**: All subjects/objects MUST pass all 5 gates
- **Decomposition is MANDATORY**: If ANY gate fails, decompose or reject (do not skip)
- **Rejection is ALLOWED**: If triple cannot be validly extracted, reject it
- **Function words are NEVER valid**: All 26 items in Gate 1 are absolute blockers
- **Pronouns are resolved later**: Keep pronouns in output; they are resolved in the combined pass

---

## Next Step

Output is passed to **pronoun resolution** which resolves pronouns in extracted triples to their antecedents, all within Stage 2.

