#!/usr/bin/env python3
"""
Script to remove HTML tags from text files in test_data/output/ directory
"""

import os
import re
from pathlib import Path

def clean_html_tags(text):
    """Remove HTML tags and clean up text"""
    # Remove HTML tags
    text = re.sub(r'<[^>]+>', '', text)

    # Decode common HTML entities
    text = text.replace('&nbsp;', ' ')
    text = text.replace('&lt;', '<')
    text = text.replace('&gt;', '>')
    text = text.replace('&amp;', '&')
    text = text.replace('&quot;', '"')
    text = text.replace('&apos;', "'")

    # Remove multiple consecutive blank lines (keep max 2 newlines)
    text = re.sub(r'\n{3,}', '\n\n', text)

    # Remove leading/trailing whitespace from each line
    lines = [line.rstrip() for line in text.split('\n')]
    text = '\n'.join(lines)

    return text

def process_files(directory):
    """Process all .TXT files in the directory"""
    directory_path = Path(directory)
    txt_files = list(directory_path.glob('*.TXT'))

    print(f"Found {len(txt_files)} .TXT files to process")

    processed_count = 0
    error_count = 0

    for file_path in txt_files:
        try:
            # Read the file
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()

            # Check if file contains HTML tags
            if '<' in content and '>' in content:
                # Clean HTML tags
                cleaned_content = clean_html_tags(content)

                # Write back to the same file
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(cleaned_content)

                processed_count += 1
                print(f"✓ Cleaned: {file_path.name}")
            else:
                print(f"- Skipped (no HTML): {file_path.name}")

        except Exception as e:
            error_count += 1
            print(f"✗ Error processing {file_path.name}: {str(e)}")

    print(f"\n{'='*60}")
    print(f"Summary:")
    print(f"  Total files found: {len(txt_files)}")
    print(f"  Files processed: {processed_count}")
    print(f"  Errors: {error_count}")
    print(f"{'='*60}")

if __name__ == '__main__':
    output_dir = 'test_data/output'

    if not os.path.exists(output_dir):
        print(f"Error: Directory '{output_dir}' not found")
        exit(1)

    print(f"Cleaning HTML tags from .TXT files in {output_dir}/")
    print(f"{'='*60}\n")

    process_files(output_dir)
