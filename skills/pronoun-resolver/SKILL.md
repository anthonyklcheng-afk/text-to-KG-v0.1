# SKILL: Pronoun Resolver

## What is this skill?

This skill resolves pronouns (it, they, this, that, which, etc.) appearing in extracted SVO triples to their semantic antecedents. By replacing pronouns with their referent nouns, this skill improves triple clarity and enables accurate knowledge graph construction.

**Version**: 1.0  
**Type**: LLM-based (pronoun resolution via semantic reasoning)  
**Purpose**: Resolve pronouns in extracted SVO triples to their antecedent nouns  
**Input**: SVO triples that may contain pronouns as subject or object  
**Output**: Same triples with pronouns replaced by resolved nouns

---

## Pronoun Resolution Process

**CRITICAL**: This skill operates on EXTRACTED TRIPLES from the SVO extraction phase, NOT on raw segments.

**Input**: SVO triples that may contain pronouns as subject/object  
**Output**: Same triples with pronouns replaced by resolved nouns  
**Window**: 3 sentences backward in ORIGINAL document for antecedent lookup

---

## Purpose

Resolve pronouns (it, they, this, that, which, who, whom, these, those) appearing as subject or object in extracted triples to their antecedent nouns.

**Your task**: For each triple with a pronoun as subject or object:
1. Look back up to 3 sentences in the ORIGINAL document
2. Find the noun that the pronoun refers to
3. Replace the pronoun with that noun in the triple
4. Document the resolution with confidence and reasoning
5. If unresolvable: Keep pronoun as-is, lower confidence, mark "unresolvable"

---

## Input Format

**Format**: JSON with triples array

```json
{
  "document_id": "sample_document",
  "total_sentences": 32,
  "total_triples": 48,
  "triples": [
    {
      "triple_id": "001_001",
      "sentence_id": "001",
      "subject": "it",
      "verb": "absorb",
      "object": "light",
      "confidence": 0.70
    },
    {
      "triple_id": "002_001",
      "sentence_id": "002",
      "subject": "photosynthesis",
      "verb": "divide",
      "object": "that",
      "confidence": 0.75
    }
  ]
}
```

---

## Output (TRIPLES with pronouns resolved)

**Format**: Same triples array with pronouns replaced and resolution documented

```json
{
  "document_id": "sample_document",
  "total_sentences": 32,
  "total_triples": 47,
  "triples": [
    {
      "triple_id": "001_001",
      "sentence_id": "001",
      "subject": "chlorophyll",
      "verb": "absorb",
      "object": "light",
      "confidence": 0.68,
      "pronoun_resolution": "it -> chlorophyll (resolved from sentence 001)"
    },
    {
      "triple_id": "002_001",
      "sentence_id": "002",
      "subject": "photosynthesis",
      "verb": "divide",
      "object": "stage",
      "confidence": 0.73,
      "pronoun_resolution": "that -> stage (resolved from sentence 001)"
    }
  ]
}
```

---

## Resolution Process

### Step 1: Identify Pronouns in Triples

Scan all triples for pronouns as subject or object:
- **Pronouns to resolve**: it, they, this, that, which, those, these, who, whom
- **Pronouns to keep as-is**: I, you, me, we, us (typically impersonal or generic)

### Step 2: For Each Pronoun, Find Antecedent

**Search window**: 3 sentences backward in ORIGINAL document from pronoun location

**Selection criteria**:
- **Semantic plausibility**: Does the proposed antecedent make sense?
- **Number agreement**: Singular pronoun (it) → singular noun; plural pronoun (they) → plural noun
- **Recency**: Recently mentioned nouns are more likely antecedents
- **Salience**: Subject nouns are often more salient than objects

### Step 3: Assign Confidence

- **0.90-1.0**: Very clear, no ambiguity
- **0.75-0.89**: Clear, minor ambiguity
- **0.60-0.74**: Reasonably confident, competing candidates
- **0.40-0.59**: Ambiguous, best guess
- **0.20-0.39**: Very ambiguous, low confidence
- **<0.20**: Unresolvable, keep pronoun as-is

### Step 4: Document Resolution

For each pronoun resolved, add field:
```
"pronoun_resolution": "PRONOUN -> ANTECEDENT (resolved from sentence XXX)"
```

If unresolvable:
```
"pronoun_resolution": "PRONOUN unresolvable; kept as-is"
```

### Step 5: Adjust Confidence

- If resolution is high confidence: confidence -= 0.02 (minor penalty for additional processing)
- If resolution is low confidence or unresolvable: confidence -= 0.10 (more significant penalty)

---

## Examples

### Example 1: Clear Pronoun Resolution

**Input triple**:
```
subject="it", verb="absorb", object="light", confidence=0.75
```

**Original sentences**:
```
Sentence 001: "Chlorophyll is a pigment."
Sentence 002: "It absorbs light."
```

**Resolution**:
- Pronoun "it" (sentence 2) refers to "chlorophyll" (sentence 1)
- Confidence: 0.92 (very clear)

**Output triple**:
```
subject="chlorophyll", verb="absorb", object="light", 
confidence=0.90, 
pronoun_resolution="it -> chlorophyll (resolved from sentence 001)"
```

### Example 2: Ambiguous Pronoun

**Input triple**:
```
subject="they", verb="be", object="process", confidence=0.80
```

**Original sentences**:
```
Sentence 001: "Reactions happen in chloroplasts."
Sentence 002: "Processes are complex."
Sentence 003: "They are interconnected."
```

**Resolution**:
- "they" could refer to "reactions" (001) or "processes" (002)
- Both are plural and plausible
- "Processes" is more recent but "reactions" is main topic
- Best guess: "reactions"
- Confidence: 0.55 (ambiguous)

**Output triple**:
```
subject="reaction", verb="be", object="process",
confidence=0.45,
pronoun_resolution="they -> reaction (resolved from sentence 001, ambiguous)"
```

### Example 3: Unresolvable Pronoun

**Input triple**:
```
subject="it", verb="be", object="fact", confidence=0.70
```

**Original sentence**:
```
Sentence 001: "It is a fact that photosynthesis requires light."
```

**Resolution**:
- "it" is impersonal/expletive ("it is a fact that...")
- No specific antecedent
- Keep as-is, lower confidence

**Output triple**:
```
subject="it", verb="be", object="fact",
confidence=0.60,
pronoun_resolution="it unresolvable (impersonal use); kept as-is"
```

### Example 4: Pronoun as Object

**Input triple**:
```
subject="photosynthesis", verb="involve", object="that", confidence=0.65
```

**Original sentences**:
```
Sentence 001: "Light reactions capture energy."
Sentence 002: "Photosynthesis involves that."
```

**Resolution**:
- "that" refers to "energy" (001)
- Confidence: 0.88

**Output triple**:
```
subject="photosynthesis", verb="involve", object="energy",
confidence=0.86,
pronoun_resolution="that -> energy (resolved from sentence 001)"
```

---

## Unresolvable Cases

Keep pronoun as-is and lower confidence if:
- Impersonal "it" ("It is raining" - no entity antecedent)
- Generic "you" ("You should always check...")
- No plausible antecedent in 3-sentence window
- Ambiguous with multiple equally plausible candidates

**Action**: Lower confidence by 0.10, document in `pronoun_resolution` field

---

## Quality Gates

✓ Every pronoun in triple identified  
✓ Confidence score assigned (0.20-1.0 range)  
✓ Antecedent resolution documented  
✓ 3-sentence backward window respected  
✓ Unresolvable cases marked appropriately  
✓ Output is valid JSON with all original fields preserved

---

## Integration with Pipeline

This skill is part of the **Stage 2: SVO Extraction + Pronoun Resolution** phase in the 4-stage pipeline.

**Receives from**: SVO extractor (raw triples with possible pronouns)  
**Produces**: Resolved triples with pronouns replaced by referent nouns  
**Used alongside**: SVO extraction skill (combined in single LLM pass for efficiency)

**Input JSON fields**: triple_id, sentence_id, subject, verb, object, confidence  
**Output JSON fields**: Same as input, with pronouns resolved in subject/object fields

---

## Notes

- This skill operates on extracted triples, resolving pronouns for semantic clarity
- Pronouns are identified in the extraction phase and resolved here in the same pass
- Goal is to replace pronouns with explicit nouns for accurate knowledge graph construction
- Confidence scores may be adjusted based on resolution certainty
- All triple relationships are preserved; only pronoun referents are replaced
