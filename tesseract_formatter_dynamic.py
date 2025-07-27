#!/usr/bin/env python3
"""
Dynamic Tesseract to Unstructured.io JSON Formatter

Fully dynamic approach with no hardcoded headers or tags.
Uses adaptive pattern recognition to identify headers and content structure.

Usage:
    python tesseract_formatter_dynamic.py <input_file> [output_file] [--source-pdf <pdf_name>]
"""

import json
import re
import argparse
import os
from typing import List, Dict, Tuple, Optional
from pathlib import Path
from collections import Counter


class DynamicTesseractFormatter:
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
        
        # Multiple patterns to catch different TOC formats
        toc_patterns = [
            r'(\d+(?:\.\d+)*)\s+([A-Z\s&\(\)]+?)\s+\.{3,}\s*(\d+)',  # Standard dotted TOC
            r'^(\d+(?:\.\d+)*)\s+([A-Z][A-Z\s&\(\)]+)\s+(\d+)$',     # Simple numbered sections
            r'(\d+(?:\.\d+)*)\s+([A-Z][A-Z\s&\(\)]+?)\s*\.+\s*(\d+)', # Flexible dots
        ]
        
        for pattern in toc_patterns:
            matches = re.findall(pattern, content, re.MULTILINE)
            if matches:
                for match in matches:
                    section_num, title, page = match
                    title = re.sub(r'\s+', ' ', title.strip())
                    if len(title) > 2:  # Valid title
                        toc_items.append({
                            "title": f"{section_num} {title}",
                            "start_page": int(page)
                        })
                break  # Use first successful pattern
        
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
    
    def analyze_text_patterns(self, all_pages: Dict[int, str]) -> Dict[str, any]:
        """Analyze text patterns across all pages to identify common structures"""
        all_lines = []
        for page_content in all_pages.values():
            all_lines.extend([line.strip() for line in page_content.split('\n') if line.strip()])
        
        # Analyze line patterns
        line_patterns = {
            'all_caps': [],
            'title_case': [],
            'numbered': [],
            'short_lines': [],
            'repeated_phrases': [],
        }
        
        for line in all_lines:
            if len(line) < 3:
                continue
                
            # All caps lines (potential headers)
            if line.isupper() and len(line) > 5:
                line_patterns['all_caps'].append(line)
            
            # Title case lines
            elif line.istitle() and len(line.split()) <= 8:
                line_patterns['title_case'].append(line)
            
            # Numbered sections
            elif re.match(r'^\d+(?:\.\d+)*\s+[A-Z]', line):
                line_patterns['numbered'].append(line)
            
            # Short lines (potential headers)
            elif len(line) <= 80 and len(line.split()) <= 10 and not line.endswith('.'):
                line_patterns['short_lines'].append(line)
        
        # Find repeated phrases (common headers/footers)
        phrase_counts = Counter(all_lines)
        repeated_phrases = [phrase for phrase, count in phrase_counts.items() if count > 2 and len(phrase) > 10]
        line_patterns['repeated_phrases'] = repeated_phrases
        
        return line_patterns
    
    def detect_dynamic_headers(self, text: str, page_num: int, patterns: Dict) -> List[Dict]:
        """Dynamically detect headers based on learned patterns"""
        content_items = []
        lines = text.split('\n')
        
        current_tag = None
        current_content = []
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # Skip repeated phrases (footers/headers)
            if line in patterns.get('repeated_phrases', []):
                continue
            
            # Dynamic header detection
            is_header = self._is_dynamic_header(line, patterns)
            
            if is_header:
                # Save previous tag's content
                if current_tag and current_content:
                    content_items.append({
                        "tag": current_tag,
                        "content": self._format_dynamic_content(current_content, page_num)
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
                "content": self._format_dynamic_content(current_content, page_num)
            })
        
        # If no headers found, create content from first meaningful line
        if not content_items and lines:
            first_meaningful_line = next((line.strip() for line in lines if len(line.strip()) > 10), "Content")
            all_content = ' '.join([line.strip() for line in lines if line.strip()])
            if all_content:
                content_items.append({
                    "tag": self._extract_meaningful_tag(first_meaningful_line),
                    "content": [{
                        "text": all_content,
                        "page_number": page_num
                    }]
                })
        
        return content_items
    
    def _is_dynamic_header(self, line: str, patterns: Dict) -> bool:
        """Dynamic header detection based on learned patterns"""
        line = line.strip()
        
        # Skip very short or very long lines
        if len(line) < 3 or len(line) > 120:
            return False
        
        # Check against known header patterns
        header_indicators = [
            # Line appears in numbered patterns
            any(line.startswith(num_line.split()[0]) for num_line in patterns.get('numbered', [])),
            
            # Line is in all caps patterns
            line in patterns.get('all_caps', []),
            
            # Line is in title case patterns
            line in patterns.get('title_case', []),
            
            # Line matches header characteristics
            (len(line) <= 80 and 
             not line.endswith('.') and 
             not line.startswith('•') and 
             len(line.split()) <= 10 and
             any(word[0].isupper() for word in line.split() if word)),
            
            # Numbered section pattern
            bool(re.match(r'^\d+(?:\.\d+)*\s+[A-Z]', line)),
            
            # All caps with reasonable length
            (line.isupper() and 5 <= len(line) <= 80),
        ]
        
        return any(header_indicators)
    
    def _extract_meaningful_tag(self, text: str) -> str:
        """Extract a meaningful tag from text"""
        # Clean the text
        text = re.sub(r'[^\w\s]', ' ', text)
        words = text.split()
        
        # Take first 6 words or until we hit 50 characters
        tag_words = []
        char_count = 0
        for word in words[:8]:
            if char_count + len(word) > 50:
                break
            tag_words.append(word)
            char_count += len(word) + 1
        
        return ' '.join(tag_words) if tag_words else "Content"
    
    def _format_dynamic_content(self, content_lines: List[str], page_num: int) -> List[Dict]:
        """Format content dynamically preserving structure"""
        if not content_lines:
            return []
        
        formatted_content = []
        current_paragraph = ""
        
        for line in content_lines:
            line = line.strip()
            if not line:
                # Empty line - paragraph break
                if current_paragraph:
                    formatted_content.append({
                        "text": current_paragraph.strip(),
                        "page_number": page_num
                    })
                    current_paragraph = ""
                continue
            
            # Build paragraph
            if current_paragraph:
                # Check if this line should start a new paragraph
                if (line.startswith('•') or 
                    line.startswith('-') or 
                    re.match(r'^\d+\.', line) or
                    len(current_paragraph) > 600):
                    # Start new paragraph
                    formatted_content.append({
                        "text": current_paragraph.strip(),
                        "page_number": page_num
                    })
                    current_paragraph = line
                else:
                    current_paragraph += " " + line
            else:
                current_paragraph = line
        
        # Add final paragraph
        if current_paragraph:
            formatted_content.append({
                "text": current_paragraph.strip(),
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
        """Main formatting function with dynamic approach"""
        content = tesseract_data.get("content", "")
        
        # Extract TOC
        toc_items = self.extract_toc(content)
        if not toc_items:
            print("Warning: No TOC found. Creating single chunk.")
            toc_items = [{"title": "Document Content", "start_page": 1}]
        
        # Split content by pages
        pages = self.split_content_by_pages(content)
        max_page = max(pages.keys()) if pages else 1
        
        # Analyze patterns across all pages
        patterns = self.analyze_text_patterns(pages)
        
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
                    tags_and_content = self.detect_dynamic_headers(page_content, page_num, patterns)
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
            print(f"✅ Dynamic formatted JSON saved to: {output_path}")
        except Exception as e:
            raise Exception(f"Error saving formatted JSON: {e}")


def main():
    parser = argparse.ArgumentParser(
        description="Convert Tesseract JSON to Unstructured.io format (Dynamic Approach)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python tesseract_formatter_dynamic.py tesseract-CME.json
  python tesseract_formatter_dynamic.py tesseract-CME.json dynamic-CME.json
  python tesseract_formatter_dynamic.py tesseract-CME.json --source-pdf "CME RFI response WIP11.pdf"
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
        args.output_file = str(input_path.parent / f"dynamic-{input_path.name}")
    
    # Determine source PDF name
    source_pdf = args.source_pdf
    if not source_pdf:
        input_name = Path(args.input_file).stem
        if 'tesseract' in input_name.lower():
            pdf_name = input_name.replace('tesseract-', '').replace('tesseract_', '')
            source_pdf = f"source_files\\{pdf_name}.pdf"
        else:
            source_pdf = "source_files\\document.pdf"
    
    try:
        print(f"🔄 Processing with dynamic algorithm: {args.input_file}")
        
        # Initialize formatter
        formatter = DynamicTesseractFormatter(source_pdf)
        
        # Load and process
        tesseract_data = formatter.load_tesseract_json(args.input_file)
        formatted_data = formatter.format_to_unstructured(tesseract_data)
        
        # Save result
        formatter.save_formatted_json(formatted_data, args.output_file)
        
        if args.verbose:
            print(f"📊 Statistics:")
            print(f"   - Chunks created: {len(formatted_data['chunks'])}")
            print(f"   - Source PDF: {source_pdf}")
            print(f"   - Dynamic pattern analysis enabled")
        
        return 0
        
    except Exception as e:
        print(f"❌ Error: {e}")
        return 1


if __name__ == "__main__":
    exit(main())
