#!/usr/bin/env python3
"""
Stage 1A Formatting Script: Convert segmented TXT files to JSON with segment IDs and sentence markers

Pipeline:
1. Read each .txt file from results/txt/
2. For each non-empty line:
   - Assign segment_id (sequential, resets per file)
   - Determine is_sentence (false if "XXXXX " prefix, true otherwise)
   - Extract text (remove "XXXXX " prefix if present)
3. Output as newline-delimited JSON
4. Save to results/jsontxt/ with same filename but .json extension

Input: results/txt/{filename}_stage1.txt (one segment per line)
Output: results/jsontxt/{filename}.json (newline-delimited JSON with segment info)

JSON Format (per line):
{"segment_id": 1, "is_sentence": false, "text": "Of course!"}
{"segment_id": 2, "is_sentence": true, "text": "It's great to hear..."}
"""

import json
import sys
from pathlib import Path


def process_file(input_path, output_path):
    """
    Process a single TXT file: convert to JSON with segment IDs and sentence markers.
    """
    print(f"Processing: {input_path}")
    
    # Read input
    try:
        with open(input_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()
    except Exception as e:
        print(f"ERROR reading {input_path}: {e}")
        return False
    
    # Process lines
    segment_id = 0
    json_objects = []
    
    for line in lines:
        line = line.rstrip('\n\r')  # Remove line endings
        line_stripped = line.strip()
        
        # Skip empty lines (not numbered, not included)
        if not line_stripped:
            continue
        
        segment_id += 1
        
        # Check for XXXXX prefix (non-sentence marker)
        if line_stripped.startswith("XXXXX "):
            is_sentence = False
            text = line_stripped[6:]  # Remove "XXXXX " (6 characters)
        else:
            is_sentence = True
            text = line_stripped
        
        # Create JSON object
        json_obj = {
            "segment_id": segment_id,
            "is_sentence": is_sentence,
            "text": text
        }
        
        json_objects.append(json_obj)
    
    # Write output as newline-delimited JSON
    try:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, 'w', encoding='utf-8') as f:
            for json_obj in json_objects:
                f.write(json.dumps(json_obj) + '\n')
    except Exception as e:
        print(f"ERROR writing {output_path}: {e}")
        return False
    
    print(f"OK Wrote {len(json_objects)} segments to {output_path}")
    return True


def main():
    """Main entry point."""
    import argparse
    
    parser = argparse.ArgumentParser(description='Stage 1A Formatting: TXT to JSON conversion')
    parser.add_argument('--input', type=str, help='Input file path (single file)')
    parser.add_argument('--batch', type=str, default='results/txt', help='Input directory (process all .txt files)')
    parser.add_argument('--output-dir', type=str, default='results/jsontxt', help='Output directory')
    
    args = parser.parse_args()
    
    if args.input:
        # Single file mode
        input_path = Path(args.input)
        if not input_path.exists():
            print(f"ERROR: Input file not found: {input_path}")
            sys.exit(1)
        
        # Generate output filename: remove "_stage1.txt" and add ".json"
        output_filename = input_path.stem.replace('_stage1', '') + '.json'
        output_path = Path(args.output_dir) / output_filename
        
        success = process_file(input_path, output_path)
        sys.exit(0 if success else 1)
    
    else:
        # Batch mode
        batch_dir = Path(args.batch)
        output_dir = Path(args.output_dir)
        
        if not batch_dir.exists():
            print(f"ERROR: Batch directory not found: {batch_dir}")
            sys.exit(1)
        
        input_files = sorted(batch_dir.glob('*_stage1.txt'))
        print(f"Found {len(input_files)} files to process")
        
        success_count = 0
        for input_file in input_files:
            # Generate output filename: remove "_stage1.txt" and add ".json"
            output_filename = input_file.stem.replace('_stage1', '') + '.json'
            output_file = output_dir / output_filename
            
            if process_file(input_file, output_file):
                success_count += 1
        
        print(f"\nOK Successfully processed {success_count}/{len(input_files)} files")
        sys.exit(0 if success_count == len(input_files) else 1)


if __name__ == '__main__':
    main()
