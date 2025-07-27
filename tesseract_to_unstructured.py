#!/usr/bin/env python3
"""
Tesseract to Unstructured.io Format Converter

Converts Tesseract OCR output to match Unstructured.io JSON structure exactly.
This ensures maximum compatibility with the content validation system.

Usage:
    python tesseract_to_unstructured.py <input_file> [output_file] [--source-pdf <pdf_name>]
"""

import json
import re
import argparse
import os
from typing import List, Dict, Tuple, Optional
from pathlib import Path
import sys

class TesseractToUnstructuredConverter:
    def __init__(self, source_pdf_name: Optional[str] = None):
        self.source_pdf_name = source_pdf_name or "source_files\\document.pdf"
        
    def extract_toc_from_content(self, content: str) -> List[Dict]:
        """Extract Table of Contents from Tesseract content"""
        toc_items = []
        
        # Look for TOC section patterns
        toc_patterns = [
            r'table of contents\s*(.*?)(?=\n\s*\n|\npage\s+\d+:|$)',
            r'contents\s*(.*?)(?=\n\s*\n|\npage\s+\d+:|$)',
            r'index\s*(.*?)(?=\n\s*\n|\npage\s+\d+:|$)'
        ]
        
        toc_content = ""
        for pattern in toc_patterns:
            match = re.search(pattern, content, re.IGNORECASE | re.DOTALL)
            if match:
                toc_content = match.group(1)
                break
        
        if toc_content:
            # Extract TOC entries with page numbers
            # Pattern: section title ... page number
            toc_lines = toc_content.split('\n')
            for line in toc_lines:
                line = line.strip()
                if not line or len(line) < 5:
                    continue
                
                # Look for patterns like "1 RANGE OF SERVICES ... 4" or "1.1 Something ... 10"
                page_match = re.search(r'\.{2,}\s*(\d+)\s*$', line)
                if page_match:
                    page_num = int(page_match.group(1))
                    title = re.sub(r'\.{2,}\s*\d+\s*$', '', line).strip()
                    if title:
                        toc_items.append({
                            "title": title.upper(),
                            "start_page": page_num
                        })
                else:
                    # Alternative pattern: number at start, page at end
                    number_match = re.match(r'^(\d+(?:\.\d+)*)\s+(.+?)\s+(\d+)\s*$', line)
                    if number_match:
                        section_num = number_match.group(1)
                        title = number_match.group(2).strip()
                        page_num = int(number_match.group(3))
                        full_title = f"{section_num} {title}".upper()
                        toc_items.append({
                            "title": full_title,
                            "start_page": page_num
                        })
        
        # If no TOC found, try to extract sections from content headers
        if not toc_items:
            toc_items = self.extract_sections_from_headers(content)
        
        # Sort by start page
        toc_items.sort(key=lambda x: x['start_page'])
        
        return toc_items
    
    def extract_sections_from_headers(self, content: str) -> List[Dict]:
        """Extract sections from content headers when TOC is not available"""
        sections = []
        pages = self.split_content_by_pages(content)
        
        # Look for numbered section headers
        header_patterns = [
            r'^(\d+(?:\.\d+)*)\s+([A-Z\s&]+)$',  # "1 RANGE OF SERVICES"
            r'^([A-Z\s&]{3,50})$',  # All caps headers
        ]
        
        for page_num, page_content in pages.items():
            lines = page_content.split('\n')
            for line in lines:
                line = line.strip()
                if not line or len(line) < 5:
                    continue
                
                for pattern in header_patterns:
                    match = re.match(pattern, line)
                    if match:
                        if len(match.groups()) == 2:
                            # Numbered section
                            section_num = match.group(1)
                            title = match.group(2).strip()
                            full_title = f"{section_num} {title}"
                        else:
                            # Unnumbered section
                            full_title = line
                        
                        # Avoid duplicates
                        if not any(s['title'] == full_title for s in sections):
                            sections.append({
                                "title": full_title,
                                "start_page": page_num
                            })
                        break
        
        return sections
    
    def split_content_by_pages(self, content: str) -> Dict[int, str]:
        """Split content by page markers"""
        pages = {}
        
        # Pattern to match "Page X:" markers
        page_pattern = r'Page\s+(\d+):\s*(.*?)(?=Page\s+\d+:|$)'
        matches = re.findall(page_pattern, content, re.DOTALL | re.IGNORECASE)
        
        for page_num_str, page_content in matches:
            page_num = int(page_num_str)
            pages[page_num] = page_content.strip()
        
        return pages
    
    def detect_tags_and_content(self, page_content: str, page_num: int) -> List[Dict]:
        """Detect tags (headers) and their associated content within a page"""
        content_items = []
        lines = page_content.split('\n')
        
        current_tag = None
        current_content = []
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # Check if line is likely a header/tag
            is_header = self.is_likely_header(line)
            
            if is_header:
                # Save previous tag and content
                if current_tag:
                    content_items.append({
                        "tag": current_tag,
                        "content": self.format_content_text(current_content, page_num)
                    })
                
                # Start new tag
                current_tag = line
                current_content = []
            else:
                # Add to current content
                current_content.append(line)
        
        # Add final tag and content
        if current_tag:
            content_items.append({
                "tag": current_tag,
                "content": self.format_content_text(current_content, page_num)
            })
        elif current_content:
            # If no headers found, create a generic tag
            content_items.append({
                "tag": f"Page {page_num} Content",
                "content": self.format_content_text(current_content, page_num)
            })
        
        return content_items
    
    def is_likely_header(self, line: str) -> bool:
        """Determine if a line is likely a header"""
        if len(line) < 3 or len(line) > 100:
            return False
        
        # Header characteristics
        score = 0
        
        # Length scoring (headers are usually medium length)
        if 5 <= len(line) <= 80:
            score += 2
        
        # Case scoring
        if line.isupper():
            score += 3
        elif line.istitle():
            score += 2
        
        # Structure scoring
        if re.match(r'^\d+(?:\.\d+)*\s+', line):  # Starts with number
            score += 4
        
        if not line.endswith('.'):  # Headers usually don't end with period
            score += 1
        
        # Word count scoring
        word_count = len(line.split())
        if 1 <= word_count <= 10:
            score += 2
        
        # Content scoring - avoid common sentence starters
        if not any(word in line.lower() for word in ['the', 'and', 'or', 'but', 'however', 'therefore', 'this', 'that']):
            score += 1
        
        return score >= 5
    
    def format_content_text(self, content_lines: List[str], page_num: int) -> List[Dict]:
        """Format content lines into text objects with page numbers"""
        if not content_lines:
            return []
        
        formatted_content = []
        
        # Join content and split into meaningful paragraphs
        full_text = ' '.join(content_lines)
        
        # Split by sentences or logical breaks
        sentences = re.split(r'(?<=[.!?])\s+', full_text)
        
        current_paragraph = ""
        for sentence in sentences:
            sentence = sentence.strip()
            if not sentence:
                continue
            
            # Add sentence to current paragraph
            if current_paragraph:
                current_paragraph += " " + sentence
            else:
                current_paragraph = sentence
            
            # Break paragraph if it gets too long or ends with certain punctuation
            if (len(current_paragraph) > 500 or 
                sentence.endswith(':') or 
                (len(current_paragraph) > 200 and sentence.endswith('.'))):
                
                formatted_content.append({
                    "text": current_paragraph,
                    "page_number": page_num
                })
                current_paragraph = ""
        
        # Add remaining content
        if current_paragraph:
            formatted_content.append({
                "text": current_paragraph,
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
    
    def convert_tesseract_to_unstructured(self, tesseract_data: Dict) -> Dict:
        """Main conversion function"""
        content = tesseract_data.get("content", "")
        
        # Extract TOC
        toc_items = self.extract_toc_from_content(content)
        if not toc_items:
            print("Warning: No TOC found. Creating single chunk.")
            toc_items = [{"title": "DOCUMENT CONTENT", "start_page": 1}]
        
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
                    tags_and_content = self.detect_tags_and_content(page_content, page_num)
                    chunk_content.extend(tags_and_content)
            
            # Create chunk in exact Unstructured.io format
            chunk = {
                "title": toc_item["title"],
                "start_page": toc_item["start_page"],
                "end_page": toc_item["end_page"],
                "content": chunk_content,
                "file_source": self.source_pdf_name
            }
            chunks.append(chunk)
        
        # Create final structure matching Unstructured.io exactly
        result = {
            "success": True,
            "content_source_id": 4,  # Match the reference format
            "chunks": chunks,
            "filename": Path(self.source_pdf_name).name,
            "type": "pdf"
        }
        
        return result
    
    def save_json(self, data: Dict, output_path: str):
        """Save JSON to file"""
        try:
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            print(f"✅ Converted JSON saved to: {output_path}")
        except Exception as e:
            print(f"❌ Error saving JSON: {e}")
            return False
        return True

def main():
    parser = argparse.ArgumentParser(description='Convert Tesseract OCR output to Unstructured.io format')
    parser.add_argument('input_file', help='Input Tesseract JSON file')
    parser.add_argument('output_file', nargs='?', help='Output JSON file (optional)')
    parser.add_argument('--source-pdf', help='Source PDF filename')
    
    args = parser.parse_args()
    
    # Validate input file
    if not os.path.exists(args.input_file):
        print(f"❌ Input file not found: {args.input_file}")
        return 1
    
    # Determine output file
    if args.output_file:
        output_file = args.output_file
    else:
        input_path = Path(args.input_file)
        output_file = input_path.parent / f"unstructured_{input_path.stem}.json"
    
    # Determine source PDF name
    source_pdf = args.source_pdf
    if not source_pdf:
        # Try to infer from input filename
        input_name = Path(args.input_file).stem
        if 'tesseract' in input_name.lower():
            source_pdf = input_name.replace('tesseract_', '').replace('_tesseract', '') + '.pdf'
        else:
            source_pdf = "source_files\\document.pdf"
    
    try:
        # Load Tesseract data
        with open(args.input_file, 'r', encoding='utf-8') as f:
            tesseract_data = json.load(f)
        
        print(f"📄 Processing: {args.input_file}")
        print(f"📁 Source PDF: {source_pdf}")
        
        # Convert
        converter = TesseractToUnstructuredConverter(source_pdf)
        unstructured_data = converter.convert_tesseract_to_unstructured(tesseract_data)
        
        # Save
        if converter.save_json(unstructured_data, str(output_file)):
            print(f"🎉 Conversion completed successfully!")
            print(f"📊 Generated {len(unstructured_data['chunks'])} chunks")
            return 0
        else:
            return 1
            
    except Exception as e:
        print(f"❌ Error during conversion: {e}")
        return 1

if __name__ == "__main__":
    exit(main())
