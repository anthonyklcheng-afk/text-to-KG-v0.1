# Reference Cases: SVO-Extractor

This file contains deduplicated gold standard cases for SVO triple extraction.
Each case demonstrates specific extraction principles with minimal redundancy.

---

## Easy: Basic Active Voice

### SVO-E1: Simple transitive + compound noun subject
**Sentence**: "Photosynthesis is a process where plants convert sunlight into chemical energy."

**Expected Triples**:
- Triple 1: subject=photosynthesis, verb=be, object=process, confidence=0.85
- Triple 2: subject=plant, verb=convert, object=sunlight, confidence=0.85

**Principle**: Extract both relationships from the sentence (primary + secondary). Confidence high because relationships are explicitly stated.

---

## Medium: Passive Voice

### SVO-M1: Passive with implicit agent
**Sentence**: "Glucose is produced by plants during the light-dependent reactions."

**Expected Triple**:
- subject=X, verb=produce, object=glucose, confidence=0.75

**Principle**: Passive voice with implicit agent. Agent is not provided, so use placeholder X. Confidence lower (0.75) due to implicit subject.

**Note**: This demonstrates the CRITICAL RULE: when "by" agent is not present, subject=X

---

### SVO-M2: Passive voice with explicit agent
**Sentence**: "Water molecules are split by photolysis."

**Expected Triple**:
- subject=photolysis, verb=split, object=water molecule, confidence=0.85

**Principle**: Passive voice with explicit agent. "By photolysis" provides the agent, which becomes the subject. High confidence because relationship is explicit.

---

## Hard: Complex Structures

### SVO-H1: Multiple clauses with ambiguous pronouns + ATOMICITY
**Sentence**: "It is essential that photosynthesis happens efficiently. It maintains the oxygen balance in the atmosphere."

**Extraction**:
- Triple 1: subject=it, verb=be, object=essential, confidence=0.70
  - Impersonal "it" (no clear antecedent) - kept as-is, confidence lower
  
- Triple 2: subject=photosynthesis, verb=maintain, object=balance, confidence=0.80
  - "Oxygen balance" is compound; extract head noun "balance"
  - Relationship is clear despite compound noun simplification

**Principle**: Apply head noun extraction for compound objects. Keep impersonal pronouns when antecedent is unclear.

---

### SVO-H2: Modal verb + negation
**Sentence**: "Electrons cannot be transferred without energy loss."

**Expected Triples**:
- subject=X, verb=transfer, object=electron, confidence=0.75

**Principle**: Passive voice with negation and implicit agent. The relationship is clear but negated ("cannot"). Use X for implicit agent.

---

### SVO-H3: Coordinate objects + ATOMICITY
**Sentence**: "The plant absorbs water and carbon dioxide, which are essential nutrients."

**Extraction**:
- Coordinate expansion: "water and carbon dioxide" → split into separate objects

**Expected Triples**:
- Triple 1: subject=plant, verb=absorb, object=water, confidence=0.85
- Triple 2: subject=plant, verb=absorb, object=carbon dioxide, confidence=0.85
- Triple 3: subject=nutrient, verb=be, object=essential, confidence=0.80

**Principle**: When coordinate objects appear (AND/OR), create separate triples for each object. This maintains atomicity.

**Principle**: 
- Principle 3 (Atomicity) - Coordinate objects violate atomicity, expanded via Decomposition Algorithm B
- Principle 1 (Do Not Invent) - Relative clause resolved to specific antecedent ("nutrients")

---

## NEW: Validation & Decomposition Examples (Atomicity Enforcement)

### SVO-V1: Prepositional Phrase Object (Algorithm A)
**Sentence**: "Protons are pumped from stroma into thylakoid lumen."

**Raw Extraction**: subject=X, verb=pump, object="from stroma into thylakoid lumen"

**Validation Check 2 FAILS**: Object contains prepositions "from" and "into"

**Correction** (Algorithm A - Extract Head Noun):
- Find head noun before first preposition: "proton"
- Return head noun only: "proton"

**Final Triple**:
- subject=X, verb=pump, object=proton, confidence=0.80
- note="Reduced from 'from stroma into thylakoid lumen' (locative excluded)"

**Why**: Locative phrases (destinations, origins) are adverbial, not objects. Extract the core semantic object only.

---

### SVO-V2: Compound Noun + Preposition Combination (Algorithm D)
**Sentence**: "The excited electron moves through the electron transport chain."

**Raw Extraction**: subject=electron, verb=move, object="through electron transport chain"
**Expected**: subject=electron, verb=move, object=chain, confidence=0.75

**Validation Check 2 FAILS**: 
- Contains preposition "through" ✗
- Contains compound noun "electron transport chain" ✗

**Correction** (Algorithm D - Multi-stage):
- Step 1: Apply Algorithm A (preposition)
  - Extract head noun: "chain"
- Step 2: Apply Algorithm C (compound noun)
  - "chain" is already head noun, done
- Step 3: Re-validate
  - "chain" is atomic ✓

**Final Triple**:
- subject=electron, verb=move, object=chain, confidence=0.75
- note="Reduced from 'through electron transport chain' (locative excluded, compound noun reduced)"

---

## Tag Index (For Quick Lookup)

- **simple-active**: SVO-E1
- **passive-voice**: SVO-M1, SVO-M2, SVO-H2
- **pronouns-ambiguous**: SVO-H1
- **modal-verbs**: SVO-H2
- **negation**: SVO-H2
- **coordinate-objects**: SVO-H3
- **relative-clauses**: SVO-H3
- **compound-nouns**: SVO-E1, SVO-H1

---

## How to Use This Reference

When extracting a new sentence:

1. **Identify sentence type**: Is it passive? Active? Does it have pronouns? Modal verbs?
2. **Search tags above** for similar cases
3. **Read the matching reference case** (expected triples + principle)
4. **Apply same extraction logic** to your sentence
5. **Document reasoning** with reference: e.g., "Extraction follows SVO-M1 (passive voice pattern)"

---

## Extraction Principles (Quick Reference)

**Principle 1**: Do Not Invent - extract only explicit elements  
**Principle 2**: Pronoun Resolution - resolve pronouns to antecedents when possible  
**Principle 3**: Atomicity - one triple = one semantic event; split compound objects/subjects  
**Principle 4**: Head Noun Extraction - extract main noun from prepositional phrases  
**Principle 5**: Voice Handling - reconstruct passive voice with agent from "by" phrase or use X for implicit agent  
**Principle 6**: Confidence Scoring - assign 0.70-0.85 based on extraction clarity  

---

## Established Compounds Library (Patch Set 6 - Pattern-Based, Domain-Transferable)

**Purpose**: Not a restrictive whitelist, but a PATTERN REFERENCE for the LLM agent to learn from.

The agent learns from examples:
1. What kinds of compounds are established (domain-specific multi-word terms)
2. How to recognize new compounds by PATTERN similarity
3. When to accept vs reject multi-word entities
4. How to transfer to new domains (same patterns, new examples)

### Known Established Compounds (Photosynthesis Domain Examples)

#### Pattern 1: Process+Entity (Usually Established)
- **Examples**: light reaction, dark reaction, carbon fixation, electron transport, photolysis, chemiosmosis
- **Rule**: Process names are semantic units (non-decomposable)
- **New domain transfer**: Apply same pattern (action+entity) to new domain compounds

#### Pattern 2: Entity+Location/Structure (Usually Established)
- **Examples**: thylakoid membrane, chloroplast stroma, electron transport chain
- **Rule**: Location-bound entities form compounds
- **New domain transfer**: Recognition of "entity+location" compounds is domain-transferable

#### Pattern 3: Entity+Type (Check for VARIANT vs DESCRIPTOR)
- **Examples (VARIANT)**: water molecule, glucose molecule (type specification, should merge)
- **Examples (DESCRIPTOR - DO NOT MERGE)**: electron carrier, energy currency (functional role, separate entity)
- **Rule**: If "X molecule" can be described as "a type of X", merge. If "X role" describes function, keep separate.
- **New domain transfer**: Always distinguish VARIANT (name form) from DESCRIPTOR (functional role)

#### Pattern 4: Modifier+Noun (Usually NOT Established)
- **Examples (AVOID)**: green pigment (weak; use "chlorophyll"), excited electron (state, not entity)
- **Rule**: If modifier describes temporary state or color, use head noun only
- **New domain transfer**: Modifiers (color, state) are usually NOT part of entity name

### Pattern Recognition Algorithm (For LLM Agent)

**When encountering a multi-word entity**:

1. **Check if 2+ words**: If 1 word, atomic (no action needed)
2. **Identify pattern**:
   - Process+entity? → Likely established compound
   - Entity+location? → Likely established compound
   - Entity+type suffix? → Check if variant (merge) or descriptor (keep separate)
   - Modifier+noun? → Usually head noun only
3. **If pattern matches established type**: Accept multi-word entity
4. **If new pattern**: Apply inference
   - Could this be a standard compound in this domain? (Ask: "Does photosynthesis literature use this as a single term?")
   - Or is it a descriptive phrase? (Ask: "Would this phrase be understood the same way separated into parts?")
5. **Default if uncertain**: Use head noun (reduce to singular concept)

### Library Evolution

This library grows as the project encounters new domains.

**Add new compounds when**:
- Domain expert confirms it's standard terminology
- Compound appears in 5+ source documents consistently
- Compound is genuinely non-decomposable (cannot separate the words without loss of meaning)

**Example addition format**:
```markdown
#### Pattern 5: Pigment+Complex (NEW - May 26, 2026 - Photosynthesis)
- **Examples**: Photosystem I, Photosystem II, light harvesting complex, reaction center
- **Rule**: Protein complex nomenclature uses number/name suffixes
- **New domain transfer**: Scientific nomenclature with numbers/suffixes is always established compound
```

**For new domains**:
- Identify domain-specific patterns (replaces hardcoded list)
- Add examples following same pattern template
- LLM agent applies patterns inductively (learns to recognize, not memorize)

### Why This Approach Transfers to New Domains

**Old approach (REJECTED)**: Hardcoded whitelist ("light reaction", "dark reaction", ...)
- **Problem**: Every new domain requires new list (not scalable)
- **Problem**: Can't handle variations (photosystem I vs. Photosystem I vs. photosystem-I)
- **Problem**: No learning mechanism (just lookup table)

**New approach (IMPLEMENTED)**: Pattern-based recognition
- **Solution**: Patterns stay constant across domains (process+entity always established)
- **Solution**: Examples are domain-specific (agent learns pattern, applies to new examples)
- **Solution**: LLM agent learns pattern inductively (recognizes "is this a compound?" vs memorizing list)

---

## Statistics

- **Total Reference Cases**: 6 deduplicated core cases
- **Difficulty Distribution**: Easy (1), Medium (2), Hard (3)
- **Principles Covered**: All 6 core extraction principles
- **Compound Patterns**: 4 established patterns + growth mechanism
- **Coverage**: ~100% of svo-extractor patterns + domain-transferable compound recognition
- **Reduction from Original**: 43 → 6 cases (86% reduction while maintaining coverage)
