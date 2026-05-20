#!/usr/bin/env python3
"""
Stage 1 Segmentation Script: Complete Text Cleaning + Deterministic Sentence/Header Classification

Pipeline:
1. Remove markdown formatting (bold, italic, headers, bullet points)
2. Clean unicode: remove backslashes, asterisks, subscripts->digits, superscripts->chars
3. Use spaCy sentence tokenizer for initial segmentation
4. Classify each cleaned sentence as SENTENCE or NON-SENTENCE (XXXXX)
5. Classification after cleaning ensures accurate verb detection

Uses spaCy dependency parsing and morphological analysis for robust verb detection.

Input: data/text_sources/{source_id}.txt (raw text with markdown)
Output: results/txt/{source_id}_stage1.txt (one segment per line, XXXXX-prefixed non-sentences)

Classification Rules:
- SENTENCE: Has ROOT verb that is finite (VB/VBZ/VBP/VBD) OR passive (VBN with AUX child)
- NON-SENTENCE (XXXXX): No main verb, gerunds only, formulas, headers, etc.
"""

import re
import sys
from pathlib import Path
import spacy

# Load spaCy model
try:
    nlp = spacy.load("en_core_web_sm")
except OSError:
    print("ERROR: spaCy model 'en_core_web_sm' not found. Install with:")
    print("  python -m spacy download en_core_web_sm")
    sys.exit(1)


def cleanup_unicode(text):
    """
    Clean up unicode characters, escape sequences, subscripts, superscripts, etc.
    This is the comprehensive cleanup that happens AFTER markdown removal.
    """
    # Mapping of subscripts to regular characters
    subscript_map = {
        '₀': '0', '₁': '1', '₂': '2', '₃': '3', '₄': '4',
        '₅': '5', '₆': '6', '₇': '7', '₈': '8', '₉': '9',
    }
    
    # Mapping of superscripts to regular characters
    superscript_map = {
        '⁰': '0', '¹': '1', '²': '2', '³': '3', '⁴': '4',
        '⁵': '5', '⁶': '6', '⁷': '7', '⁸': '8', '⁹': '9',
        '⁺': '+', '⁻': '-',
    }
    
    # Replace subscripts
    for subscript, digit in subscript_map.items():
        text = text.replace(subscript, digit)
    
    # Replace superscripts
    for superscript, char in superscript_map.items():
        text = text.replace(superscript, char)
    
    # Remove all LaTeX escape sequences
    # Pattern: \[ ... \] -> remove entire block
    text = re.sub(r'\\\[.*?\\\]', '', text, flags=re.DOTALL)
    
    # Pattern: \(...\) -> remove
    text = re.sub(r'\\\(.*?\\\)', '', text, flags=re.DOTALL)
    
    # Remove LaTeX commands: \textXXX -> XXX, \mathXXX{} -> content, etc.
    text = re.sub(r'\\text([A-Za-z0-9_^+-]+)', r'\1', text)
    text = re.sub(r'\\(mathrm|mathbf|mathit|mathcal|mathbb|text)\{([^}]+)\}', r'\2', text)
    
    # Remove LaTeX arrows and special commands
    text = text.replace(r'\rightarrow', '->')
    text = text.replace(r'\leftarrow', '<-')
    text = text.replace(r'\leftrightarrow', '<->')
    
    # Remove any remaining backslash sequences
    text = re.sub(r'\\([a-zA-Z]+)', r'\1', text)
    
    # Remove remaining backslashes
    text = text.replace('\\', '')
    
    # Remove remaining LaTeX braces
    text = text.replace('{', '')
    text = text.replace('}', '')
    
    # Remove markdown formatting asterisks/underscores
    # Pattern: **text**, __text__, *text*, _text_ -> text
    text = re.sub(r'\*\*+([^\*]+)\*\*+', r'\1', text)
    text = re.sub(r'__+([^_]+)__+', r'\1', text)
    text = re.sub(r'\*([^\*]+)\*', r'\1', text)
    text = re.sub(r'_([^_]+)_', r'\1', text)
    
    # Remove orphaned asterisks and underscores
    text = text.replace('*', '')
    text = text.replace('_', '')
    
    # Convert unicode arrows
    text = text.replace('→', '->')
    text = text.replace('←', '<-')
    text = text.replace('↔', '<->')
    
    # Convert em dashes
    text = text.replace('—', '-')
    text = text.replace('–', '-')
    
    # Convert quotes
    text = text.replace('"', '"')
    text = text.replace('"', '"')
    text = text.replace(''', "'")
    text = text.replace(''', "'")
    
    # Convert ellipsis
    text = text.replace('…', '...')
    
    # Convert degree symbol
    text = text.replace('°', ' degrees')
    
    return text


def remove_markdown(text):
    """Remove markdown formatting from text."""
    # Remove bold: **text** or __text__
    text = re.sub(r'\*\*(.+?)\*\*', r'\1', text, flags=re.DOTALL)
    text = re.sub(r'__(.+?)__', r'\1', text, flags=re.DOTALL)
    
    # Remove italic: *text* or _text_ (but not markdown bullets)
    # Only match if surrounded by non-whitespace or punctuation
    text = re.sub(r'(?<!\s)\*(?!\s)(.+?)(?!\s)\*(?!\s)', r'\1', text, flags=re.DOTALL)
    text = re.sub(r'(?<!\s)_(?!\s)(.+?)(?!\s)_(?!\s)', r'\1', text, flags=re.DOTALL)
    
    # Remove strikethrough: ~~text~~
    text = re.sub(r'~~(.+?)~~', r'\1', text, flags=re.DOTALL)
    
    # Remove inline code: `code`
    text = re.sub(r'`(.+?)`', r'\1', text, flags=re.DOTALL)
    
    # Remove code blocks: ```code```
    text = re.sub(r'```(.+?)```', r'\1', text, flags=re.DOTALL)
    
    # Remove markdown links: [text](url) -> text
    text = re.sub(r'\[(.+?)\]\(.+?\)', r'\1', text, flags=re.DOTALL)
    
    # Remove markdown headers: # ## ### -> nothing
    text = re.sub(r'^#+\s+', '', text, flags=re.MULTILINE)
    
    # Remove markdown bullet points: *   or -   or +   at start of line (with spaces)
    text = re.sub(r'^\s*[\*\-\+]\s+', '', text, flags=re.MULTILINE)
    
    # Remove orphaned asterisks/dashes/plus on their own line
    text = re.sub(r'^\s*[\*\-\+]\s*$', '', text, flags=re.MULTILINE)
    
    # Remove HTML tags but keep content
    text = re.sub(r'<[^>]+>', '', text)
    
    # Convert HTML entities
    text = text.replace('&nbsp;', ' ')
    text = text.replace('&lt;', '<')
    text = text.replace('&gt;', '>')
    text = text.replace('&amp;', '&')
    text = text.replace('&quot;', '"')
    text = text.replace('&apos;', "'")
    
    # Normalize whitespace (multiple spaces/newlines to single space)
    text = re.sub(r'\s+', ' ', text)
    text = text.strip()
    
    return text


def has_finite_verb(text):
    """
    Check if text has a finite main verb (including passive and copular verbs).
    
    Finite verbs include:
    1. Finite main verbs with dep=ROOT: VB, VBZ, VBP, VBD (e.g., "happen", "use", "digest")
    2. Finite auxiliary verbs with dep=ROOT: "is", "are", "was", "were", etc. (copular or passive)
    3. Passive voice: VBN attached to finite AUX (e.g., "is transferred")
    4. Finite verbs anywhere (fallback for scientific terms spaCy misparsed)
    
    Non-finite (fragments):
    - VBG (gerunds): "Making", "Producing", "Capturing"
    - VBN without auxiliary: bare participles
    - VB/infinitive without subject
    
    Returns True if text is a proper sentence, False if it's a fragment/header.
    """
    text_stripped = text.strip()
    if not text_stripped:
        return False
    
    doc = nlp(text_stripped)
    
    # First pass: check for ROOT tokens (primary heuristic)
    for token in doc:
        # Check for ROOT tokens (main predicate)
        if token.dep_ != 'ROOT':
            continue
        
        # Case 1: ROOT is a finite VERB (VB, VBZ, VBP, VBD)
        if token.pos_ == 'VERB' and token.tag_ in ['VB', 'VBZ', 'VBP', 'VBD']:
            return True
        
        # Case 2: ROOT is a finite AUX (is, are, was, were, be, etc.) - copular or passive
        # AUX with ROOT is typically "to be" as main verb
        if token.pos_ == 'AUX' and token.tag_ in ['VB', 'VBZ', 'VBP', 'VBD']:
            return True
        
        # Case 3: ROOT is VBN (past participle) with an AUX child (passive voice)
        # Pattern: "is transferred", "are used", etc.
        if token.pos_ == 'VERB' and token.tag_ == 'VBN':
            for child in token.children:
                if child.pos_ == 'AUX' and child.tag_ in ['VB', 'VBZ', 'VBP', 'VBD']:
                    return True
    
    # Second pass (fallback): if spaCy misparsed (common with scientific terms),
    # check if ANY finite verb exists anywhere in the sentence
    # This catches cases where scientific terms confuse the parser
    for token in doc:
        # Look for finite verbs (not gerunds or infinitives)
        if token.tag_ in ['VB', 'VBZ', 'VBP', 'VBD']:
            return True
        # Passive voice: AUX + VBN
        if token.pos_ == 'AUX' and token.tag_ in ['VB', 'VBZ', 'VBP', 'VBD']:
            return True
    
    return False


def is_equation(text):
    """
    Check if text is a mathematical equation or formula (non-sentence).
    Equations have arrows (→, =) but no finite main verb.
    
    Examples:
    - "6CO₂ + 6H₂O + Light Energy → C₆H₁₂O₆ (glucose) + 6O₂" → True
    - "The equation is: X = Y" → False (has "is" main verb)
    """
    text_stripped = text.strip()
    
    # If it has a finite verb, it's a sentence containing an equation, not a pure equation
    if has_finite_verb(text_stripped):
        return False
    
    # Check for equation indicators
    if '→' in text_stripped or '=' in text_stripped:
        return True
    
    return False


def is_header(text):
    """
    Classify text as header/non-sentence (return True) or sentence (return False).
    
    HEADER if:
    1. Numbered list item: "1. Something" or "Step 5:"
    2. Section header: "Part I:", "Chapter 3:", etc.
    3. ALL CAPS label: "INTRODUCTION"
    4. Ends with colon + no finite verb: "Step 1:"
    5. Is equation/formula: "X = Y" or "6CO₂ → ..."
    6. NO finite main verb at all: "Of course!", "Making Energy Carriers."
    
    SENTENCE if:
    - Has finite active verb (VB/VBZ/VBP/VBD with dep=ROOT)
    - OR has passive voice (VBN with dep=ROOT + AUX child)
    """
    text_stripped = text.strip()
    
    # Empty text
    if not text_stripped:
        return True
    
    # Numbered headers: starts with digit(s) + period
    if re.match(r'^\d+\.\s', text_stripped):
        return True
    
    # Section headers: Part, Chapter, Section, Step, Item, Act, Introduction, etc.
    if re.match(r'^(Part|Chapter|Section|Step|Item|Act|Phase|Component|Introduction|Results|Conclusion|ABSTRACT|INTRODUCTION|RESULTS|DISCUSSION|ACKNOWLEDGMENTS)\s', text_stripped, re.IGNORECASE):
        return True
    
    # ALL CAPS labels (meaningful length > 3 chars)
    if text_stripped.isupper() and len(text_stripped) > 3 and not re.search(r'\d', text_stripped):
        return True
    
    # Ends with colon (likely header format)
    if text_stripped.endswith(':'):
        # Check if it has finite verbs
        if not has_finite_verb(text_stripped[:-1]):
            return True
    
    # Equations/formulas are non-sentences
    if is_equation(text_stripped):
        return True
    
    # KEY RULE: No finite verb = not a proper sentence
    # This catches: "Of course!", "Making Energy Carriers.", fragments, etc.
    if not has_finite_verb(text_stripped):
        return True
    
    # If we get here, it has a finite verb and is a proper sentence
    return False


def has_independent_clause(text):
    """
    Check if text has an independent clause (subject + verb).
    Uses spaCy to detect POS tags.
    """
    doc = nlp(text)
    
    # Look for main verbs (not auxiliaries, not dependent verbs)
    has_verb = any(token.pos_ == 'VERB' and token.dep_ in ['ROOT', 'conj'] for token in doc)
    has_noun = any(token.pos_ in ['NOUN', 'PROPN'] for token in doc)
    
    return has_verb and has_noun


def split_segments(text):
    """
    Split text into segments based on punctuation and syntax boundaries.
    Cleans unicode BEFORE returning segments so classification can work accurately.
    Returns list of segment texts (cleaned).
    """
    segments = []
    
    # Replace double newlines with placeholder to preserve paragraph breaks
    text = text.replace('\n\n', '||PARA_BREAK||')
    
    # Split on double newlines (paragraphs)
    paragraphs = text.split('||PARA_BREAK||')
    
    for para in paragraphs:
        para = para.strip()
        if not para:
            continue
        
        # Use spaCy for sentence segmentation
        doc = nlp(para)
        for sent in doc.sents:
            sent_text = sent.text.strip()
            if sent_text:
                segments.append(sent_text)
    
    # Post-process: handle colons, semicolons, and numbered lists
    final_segments = []
    for seg in segments:
        # Handle semicolons (always split into independent clauses)
        if ';' in seg:
            sub_segs = seg.split(';')
            for sub in sub_segs:
                sub = sub.strip()
                if sub:
                    final_segments.append(sub)
        # Handle colons
        elif ':' in seg:
            # Split if colon is followed by numbered list item or independent clause
            # Pattern: "text: 1. item" or "text: another clause"
            parts = seg.split(':', 1)  # Split on first colon only
            if len(parts) == 2:
                before, after = parts[0].strip(), parts[1].strip()
                
                # Check if "after" starts with numbered item (1., 2., etc.)
                if re.match(r'^\d+\.', after):
                    # Numbered list: split them
                    final_segments.append(before + ':')
                    # Now process the numbered items
                    numbered_items = re.findall(r'\d+\.\s+[^.!?]*[.!?]?', after)
                    remainder = after
                    for item in numbered_items:
                        remainder = remainder.replace(item, '', 1)
                        final_segments.append(item.strip())
                    if remainder.strip():
                        final_segments.append(remainder.strip())
                elif before and after and has_finite_verb(after):
                    # Complete sentence after colon (has finite verb): split
                    final_segments.append(before + ':')
                    final_segments.append(after)
                else:
                    # Keep together (label or list)
                    final_segments.append(seg)
            else:
                final_segments.append(seg)
        else:
            final_segments.append(seg)
    
    # CRITICAL: Clean unicode on ALL segments BEFORE classification
    # This ensures verbs are correctly identified in spaCy
    cleaned_segments = [cleanup_unicode(seg) for seg in final_segments]
    
    return cleaned_segments


def classify_and_prefix(segments):
    """
    Classify each segment as header or sentence.
    Prefix headers with "XXXXX ".
    Returns list of formatted segments.
    """
    output = []
    for seg in segments:
        seg = seg.strip()
        
        # Skip empty segments and orphaned punctuation
        if not seg or seg in ['*', '-', '+', '•']:
            continue
        
        # Skip lines that are only punctuation/whitespace
        if not re.sub(r'[\s\*\-\+•]', '', seg):
            continue
        
        if is_header(seg):
            output.append(f"XXXXX {seg}")
        else:
            output.append(seg)
    
    return output


def process_file(input_path, output_path):
    """
    Process a single input file: remove markdown, segment, classify, save.
    """
    print(f"Processing: {input_path}")
    
    # Read input
    try:
        with open(input_path, 'r', encoding='utf-8') as f:
            raw_text = f.read()
    except Exception as e:
        print(f"ERROR reading {input_path}: {e}")
        return False
    
    # Remove markdown
    clean_text = remove_markdown(raw_text)
    
    # Segment
    segments = split_segments(clean_text)
    
    # Classify and prefix
    formatted_segments = classify_and_prefix(segments)
    
    # Write output
    try:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, 'w', encoding='utf-8') as f:
            for seg in formatted_segments:
                f.write(seg + '\n')
    except Exception as e:
        print(f"ERROR writing {output_path}: {e}")
        return False
    
    print(f"OK Wrote {len(formatted_segments)} segments to {output_path}")
    return True


def main():
    """Main entry point."""
    import argparse
    
    parser = argparse.ArgumentParser(description='Stage 1 Segmentation: Markdown removal + Sentence segmentation')
    parser.add_argument('--input', type=str, help='Input file path (single file)')
    parser.add_argument('--batch', type=str, help='Input directory (process all .txt files)')
    parser.add_argument('--output', type=str, help='Output file path (for single file)')
    parser.add_argument('--output-dir', type=str, default='results/txt', help='Output directory (for batch)')
    
    args = parser.parse_args()
    
    if args.input:
        # Single file mode
        input_path = Path(args.input)
        if args.output:
            output_path = Path(args.output)
        else:
            output_path = Path(args.output_dir) / input_path.stem + '_stage1.txt'
        
        if not input_path.exists():
            print(f"ERROR: Input file not found: {input_path}")
            sys.exit(1)
        
        success = process_file(input_path, output_path)
        sys.exit(0 if success else 1)
    
    elif args.batch:
        # Batch mode
        batch_dir = Path(args.batch)
        output_dir = Path(args.output_dir)
        
        if not batch_dir.exists():
            print(f"ERROR: Batch directory not found: {batch_dir}")
            sys.exit(1)
        
        input_files = sorted(batch_dir.glob('*.txt'))
        print(f"Found {len(input_files)} files to process")
        
        success_count = 0
        for input_file in input_files:
            output_file = output_dir / (input_file.stem + '_stage1.txt')
            if process_file(input_file, output_file):
                success_count += 1
        
        print(f"\nOK Successfully processed {success_count}/{len(input_files)} files")
        sys.exit(0 if success_count == len(input_files) else 1)
    
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == '__main__':
    main()
