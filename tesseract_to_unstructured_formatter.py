#!/usr/bin/env python3
"""
Tesseract to Unstructured.io JSON Formatter

This script converts Tesseract OCR JSON output to match Unstructured.io format.
It extracts TOC, identifies page ranges, detects bold text as tags, and structures content accordingly.

Usage:
    python tesseract_to_unstructured_formatter.py <input_file> [output_file] [--source-pdf <pdf_name>]

Example:
    python tesseract_to_unstructured_formatter.py tesseract-CME.json formatted-CME.json --source-pdf "CME RFI response WIP11.pdf"
"""

import json
import re
import argparse
import os
from typing import List, Dict, Tuple, Optional
from pathlib import Path


class TesseractToUnstructuredFormatter:
    def __init__(self, source_pdf_name: Optional[str] = None):
        self.source_pdf_name = source_pdf_name or "source_files\\document.pdf"
        
    def load_tesseract_json(self, file_path: str) -> Dict:
        """Load Tesseract JSON file"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            raise Exception(f"Error loading Tesseract JSON: {e}")
    
    def extract_toc(self, content: str) -> List[Dict]:
        """Extract Table of Contents with titles and page numbers"""
        toc_items = []
        
        # Pattern to match TOC entries like "1 RANGE OF SERVICES ........ 4"
        toc_pattern = r'(\d+(?:\.\d+)*)\s+([A-Z\s&\(\)]+?)\s+\.{3,}\s*(\d+)'
        matches = re.findall(toc_pattern, content, re.MULTILINE)
        
        for match in matches:
            section_num, title, page = match
            # Clean up title
            title = re.sub(r'\s+', ' ', title.strip())
            toc_items.append({
                "title": f"{section_num} {title}",
                "start_page": int(page)
            })
        
        # Also look for section headers without dots (backup pattern)
        if not toc_items:
            header_pattern = r'^(\d+(?:\.\d+)*)\s+([A-Z][A-Z\s&\(\)]+)$'
            lines = content.split('\n')
            for i, line in enumerate(lines):
                match = re.match(header_pattern, line.strip())
                if match and i < len(lines) - 5:  # Look ahead for page numbers
                    section_num, title = match.groups()
                    # Try to find page number in nearby lines
                    for j in range(i, min(i + 5, len(lines))):
                        page_match = re.search(r'(\d+)', lines[j])
                        if page_match:
                            toc_items.append({
                                "title": f"{section_num} {title.strip()}",
                                "start_page": int(page_match.group(1))
                            })
                            break
        
        return sorted(toc_items, key=lambda x: x['start_page'])
    
    def split_content_by_pages(self, content: str) -> Dict[int, str]:
        """Split content by page markers"""
        pages = {}
        
        # Pattern to match "Page X:" markers
        page_pattern = r'Page (\d+):(.*?)(?=Page \d+:|$)'
        matches = re.findall(page_pattern, content, re.DOTALL)
        
        for page_num_str, page_content in matches:
            page_num = int(page_num_str)
            pages[page_num] = page_content.strip()
        
        return pages
    
    def detect_bold_text_tags(self, text: str, page_num: int) -> List[Dict]:
        """Detect bold text patterns and extract content"""
        content_items = []
        lines = text.split('\n')
        current_tag = None
        current_content = []
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # Patterns that indicate bold/header text
            is_bold = self._is_likely_bold_text(line)
            
            if is_bold:
                # Save previous tag's content
                if current_tag and current_content:
                    content_items.append({
                        "tag": current_tag,
                        "content": self._format_content_list(current_content, page_num)
                    })
                
                # Start new tag
                current_tag = line
                current_content = []
            else:
                # Add to current content
                if line:
                    current_content.append(line)
        
        # Add final tag's content
        if current_tag:
            content_items.append({
                "tag": current_tag,
                "content": self._format_content_list(current_content, page_num)
            })
        
        return content_items
    
    def _is_likely_bold_text(self, line: str) -> bool:
        """Determine if a line is likely bold text/header"""
        line = line.strip()
        
        # Common patterns for bold text
        bold_patterns = [
            r'^[A-Z][A-Z\s&\(\)]+$',  # All caps
            r'^\d+(?:\.\d+)*\s+[A-Z]',  # Numbered sections
            r'^[A-Z][a-z]+(?:\s[A-Z][a-z]+)*$',  # Title Case
            r'Hexaware Response to.*RFI',  # Document headers
            r'^[A-Z][a-z]+(?:\s[a-z]+)*:$',  # Headers ending with colon
        ]
        
        for pattern in bold_patterns:
            if re.match(pattern, line):
                return True
        
        # Additional heuristics
        if (len(line) < 100 and  # Not too long
            not line.endswith('.') and  # Doesn't end with period
            not line.startswith('•') and  # Not a bullet point
            len(line.split()) <= 8):  # Not too many words
            return True
        
        return False
    
    def _format_content_list(self, content_lines: List[str], page_num: int) -> List[Dict]:
        """Format content lines into the required structure"""
        if not content_lines:
            return []
        
        formatted_content = []
        current_text = ""
        
        for line in content_lines:
            line = line.strip()
            if line:
                if current_text:
                    current_text += " " + line
                else:
                    current_text = line
                
                # Break into chunks if text gets too long
                if len(current_text) > 500:
                    formatted_content.append({
                        "text": current_text,
                        "page_number": page_num
                    })
                    current_text = ""
        
        # Add remaining text
        if current_text:
            formatted_content.append({
                "text": current_text,
                "page_number": page_num
            })
        
        return formatted_content
    
    def calculate_end_pages(self, toc_items: List[Dict], max_page: int) -> List[Dict]:
        """Calculate end pages for each section"""
        for i, item in enumerate(toc_items):
            if i < len(toc_items) - 1:
                item["end_page"] = toc_items[i + 1]["start_page"] - 1
            else:
                item["end_page"] = max_page
        
        return toc_items
    
    def format_to_unstructured(self, tesseract_data: Dict) -> Dict:
        """Main formatting function"""
        content = tesseract_data.get("content", "")
        
        # Extract TOC
        toc_items = self.extract_toc(content)
        if not toc_items:
            print("Warning: No TOC found. Creating single chunk.")
            toc_items = [{"title": "Document Content", "start_page": 1}]
        
        # Split content by pages
        pages = self.split_content_by_pages(content)
        max_page = max(pages.keys()) if pages else 1
        
        # Calculate end pages
        toc_items = self.calculate_end_pages(toc_items, max_page)
        
        # Process each chunk
        chunks = []
        for toc_item in toc_items:
            chunk_content = []
            
            # Collect content from relevant pages
            for page_num in range(toc_item["start_page"], toc_item["end_page"] + 1):
                if page_num in pages:
                    page_content = pages[page_num]
                    tags_and_content = self.detect_bold_text_tags(page_content, page_num)
                    chunk_content.extend(tags_and_content)
            
            # Create chunk
            chunk = {
                "title": toc_item["title"],
                "start_page": toc_item["start_page"],
                "end_page": toc_item["end_page"],
                "content": chunk_content,
                "file_source": self.source_pdf_name
            }
            chunks.append(chunk)
        
        # Create final structure
        result = {
            "success": True,
            "content_source_id": 1,
            "chunks": chunks,
            "filename": Path(self.source_pdf_name).name,
            "type": "pdf"
        }
        
        return result
    
    def save_formatted_json(self, data: Dict, output_path: str):
        """Save formatted JSON to file"""
        try:
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            print(f"✅ Formatted JSON saved to: {output_path}")
        except Exception as e:
            raise Exception(f"Error saving formatted JSON: {e}")


def main():
    parser = argparse.ArgumentParser(
        description="Convert Tesseract JSON to Unstructured.io format",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python tesseract_to_unstructured_formatter.py tesseract-CME.json
  python tesseract_to_unstructured_formatter.py tesseract-CME.json formatted-CME.json
  python tesseract_to_unstructured_formatter.py tesseract-CME.json --source-pdf "CME RFI response WIP11.pdf"
        """
    )
    
    parser.add_argument('input_file', help='Input Tesseract JSON file')
    parser.add_argument('output_file', nargs='?', help='Output formatted JSON file (optional)')
    parser.add_argument('--source-pdf', help='Source PDF filename for metadata')
    parser.add_argument('--verbose', '-v', action='store_true', help='Verbose output')
    
    args = parser.parse_args()
    
    # Validate input file
    if not os.path.exists(args.input_file):
        print(f"❌ Error: Input file '{args.input_file}' not found.")
        return 1
    
    # Generate output filename if not provided
    if not args.output_file:
        input_path = Path(args.input_file)
        args.output_file = str(input_path.parent / f"formatted-{input_path.name}")
    
    # Determine source PDF name
    source_pdf = args.source_pdf
    if not source_pdf:
        # Try to infer from filename
        input_name = Path(args.input_file).stem
        if 'tesseract' in input_name.lower():
            pdf_name = input_name.replace('tesseract-', '').replace('tesseract_', '')
            source_pdf = f"source_files\\{pdf_name}.pdf"
        else:
            source_pdf = "source_files\\document.pdf"
    
    try:
        print(f"🔄 Processing: {args.input_file}")
        
        # Initialize formatter
        formatter = TesseractToUnstructuredFormatter(source_pdf)
        
        # Load and process
        tesseract_data = formatter.load_tesseract_json(args.input_file)
        formatted_data = formatter.format_to_unstructured(tesseract_data)
        
        # Save result
        formatter.save_formatted_json(formatted_data, args.output_file)
        
        if args.verbose:
            print(f"📊 Statistics:")
            print(f"   - Chunks created: {len(formatted_data['chunks'])}")
            print(f"   - Source PDF: {source_pdf}")
        
        return 0
        
    except Exception as e:
        print(f"❌ Error: {e}")
        return 1


if __name__ == "__main__":
    exit(main())
