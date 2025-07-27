#!/usr/bin/env python3
"""
Tesseract to Unstructured.io JSON Formatter v2.0 - IMPROVED

Enhanced version with better bold text detection matching Unstructured.io patterns.
Focuses on proper header detection and content structuring.

Usage:
    python tesseract_to_unstructured_formatter_v2.py <input_file> [output_file] [--source-pdf <pdf_name>]
"""

import json
import re
import argparse
import os
from typing import List, Dict, Tuple, Optional
from pathlib import Path


class TesseractToUnstructuredFormatterV2:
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
    
    def detect_bold_text_tags_improved(self, text: str, page_num: int) -> List[Dict]:
        """Improved bold text detection matching Unstructured.io patterns"""
        content_items = []
        lines = text.split('\n')
        
        # Always start with the standard header if this looks like a document page
        if self._has_document_content(text):
            content_items.append({
                "tag": "Hexaware Response to CME Group RFI",
                "content": []
            })
        
        current_tag = None
        current_content = []
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # Skip common footers and headers
            if self._is_footer_or_header(line):
                continue
            
            # Check if this line is a proper header/tag
            is_header = self._is_proper_header(line)
            
            if is_header:
                # Save previous tag's content
                if current_tag and current_content:
                    content_items.append({
                        "tag": current_tag,
                        "content": self._format_content_paragraphs(current_content, page_num)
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
                "content": self._format_content_paragraphs(current_content, page_num)
            })
        
        # If no proper headers found, create a general content section
        if len(content_items) <= 1:  # Only the standard header
            all_text = ' '.join([line.strip() for line in lines if line.strip() and not self._is_footer_or_header(line.strip())])
            if all_text:
                # Try to extract a meaningful title from the content
                title = self._extract_title_from_content(all_text)
                content_items.append({
                    "tag": title,
                    "content": [{
                        "text": all_text,
                        "page_number": page_num
                    }]
                })
        
        return content_items
    
    def _has_document_content(self, text: str) -> bool:
        """Check if text contains substantial document content"""
        # Look for indicators of real content vs just headers/footers
        content_indicators = [
            r'[a-z].*[a-z]',  # Contains lowercase text (not just headers)
            r'\.',  # Contains periods (sentences)
            r'[a-zA-Z]{20,}',  # Contains long words/text
        ]
        
        for pattern in content_indicators:
            if re.search(pattern, text):
                return True
        return False
    
    def _is_footer_or_header(self, line: str) -> bool:
        """Identify common footers and headers to skip"""
        footer_patterns = [
            r'^\[Proprietary and Confidential\]$',
            r'^© Hexaware Technologies Limited\. All rights reserved\.',
            r'^www\.hexaware\.com$',
            r'^\d+\s*$',  # Just page numbers
            r'^Page \d+:?$',  # Page markers
        ]
        
        for pattern in footer_patterns:
            if re.match(pattern, line):
                return True
        return False
    
    def _is_proper_header(self, line: str) -> bool:
        """Enhanced header detection based on Unstructured.io patterns"""
        line = line.strip()
        
        # Skip very short lines or single words (unless they're section numbers)
        if len(line) < 3:
            return False
        
        # Definite headers
        definite_headers = [
            r'^\d+(?:\.\d+)*\s+[A-Z]',  # Numbered sections like "1.1 SOMETHING"
            r'^[A-Z][A-Z\s&\(\)]{5,}$',  # All caps titles (min 5 chars)
            r'Hexaware Response to.*RFI',  # Document headers
            r'^[A-Z][a-z]+(?:\s[A-Z][a-z]+)*:$',  # Title Case with colon
            r'^[A-Z][a-z]+(?:\s[a-z]+)*(?:\s[A-Z][a-z]+)*$',  # Mixed case titles
        ]
        
        for pattern in definite_headers:
            if re.match(pattern, line):
                return True
        
        # Additional heuristics for likely headers
        if (len(line) <= 80 and  # Not too long
            not line.endswith('.') and  # Doesn't end with period
            not line.startswith('•') and  # Not a bullet point
            not line.startswith('-') and  # Not a dash point
            len(line.split()) <= 10 and  # Not too many words
            any(word[0].isupper() for word in line.split() if word)):  # Has capitalized words
            
            # Check if it looks like a sentence vs a title
            sentence_indicators = [
                r'\b(the|and|or|of|in|on|at|to|for|with|by)\b',  # Common articles/prepositions
                r'[a-z]{3,}\s[a-z]{3,}',  # Multiple lowercase words
            ]
            
            is_sentence = any(re.search(pattern, line, re.IGNORECASE) for pattern in sentence_indicators)
            
            if not is_sentence:
                return True
        
        return False
    
    def _extract_title_from_content(self, text: str) -> str:
        """Extract a meaningful title from content"""
        # Try to find the first substantial phrase
        sentences = re.split(r'[.!?]', text)
        for sentence in sentences:
            sentence = sentence.strip()
            if len(sentence) > 10 and len(sentence) < 100:
                # Clean up and return first good sentence as title
                words = sentence.split()[:8]  # First 8 words max
                return ' '.join(words)
        
        # Fallback to first few words
        words = text.split()[:6]
        return ' '.join(words) if words else "Content"
    
    def _format_content_paragraphs(self, content_lines: List[str], page_num: int) -> List[Dict]:
        """Format content preserving paragraph structure"""
        if not content_lines:
            return []
        
        formatted_content = []
        current_paragraph = ""
        
        for line in content_lines:
            line = line.strip()
            if not line:
                # Empty line indicates paragraph break
                if current_paragraph:
                    formatted_content.append({
                        "text": current_paragraph.strip(),
                        "page_number": page_num
                    })
                    current_paragraph = ""
                continue
            
            # Add line to current paragraph
            if current_paragraph:
                current_paragraph += " " + line
            else:
                current_paragraph = line
            
            # Break long paragraphs
            if len(current_paragraph) > 800:
                formatted_content.append({
                    "text": current_paragraph.strip(),
                    "page_number": page_num
                })
                current_paragraph = ""
        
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
                    tags_and_content = self.detect_bold_text_tags_improved(page_content, page_num)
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
            print(f"✅ Improved formatted JSON saved to: {output_path}")
        except Exception as e:
            raise Exception(f"Error saving formatted JSON: {e}")


def main():
    parser = argparse.ArgumentParser(
        description="Convert Tesseract JSON to Unstructured.io format (v2.0 - Improved)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python tesseract_to_unstructured_formatter_v2.py tesseract-CME.json
  python tesseract_to_unstructured_formatter_v2.py tesseract-CME.json improved-CME.json
  python tesseract_to_unstructured_formatter_v2.py tesseract-CME.json --source-pdf "CME RFI response WIP11.pdf"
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
        args.output_file = str(input_path.parent / f"improved-{input_path.name}")
    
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
        print(f"🔄 Processing with improved algorithm: {args.input_file}")
        
        # Initialize formatter
        formatter = TesseractToUnstructuredFormatterV2(source_pdf)
        
        # Load and process
        tesseract_data = formatter.load_tesseract_json(args.input_file)
        formatted_data = formatter.format_to_unstructured(tesseract_data)
        
        # Save result
        formatter.save_formatted_json(formatted_data, args.output_file)
        
        if args.verbose:
            print(f"📊 Statistics:")
            print(f"   - Chunks created: {len(formatted_data['chunks'])}")
            print(f"   - Source PDF: {source_pdf}")
            print(f"   - Improved tag detection enabled")
        
        return 0
        
    except Exception as e:
        print(f"❌ Error: {e}")
        return 1


if __name__ == "__main__":
    exit(main())
