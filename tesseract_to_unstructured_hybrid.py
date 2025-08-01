#!/usr/bin/env python3
"""
Tesseract to Unstructured.io Format Converter
Hybrid approach for converting Tesseract raw output to structured format
Supports both TOC-based and non-TOC documents
"""

import sys
import json
import os
import re
import argparse
import logging
from pathlib import Path
from typing import Dict, List, Tuple, Any, Optional
import importlib.util

# Try to import required libraries
try:
    import pytesseract
    from PIL import Image
    OCR_AVAILABLE = True
except ImportError:
    OCR_AVAILABLE = False
    logging.warning("Tesseract/PIL not available. OCR processing will be limited.")

try:
    import pdfplumber
    PDF_AVAILABLE = True
except ImportError:
    PDF_AVAILABLE = False
    logging.warning("pdfplumber not available. PDF processing will be limited.")

try:
    import fitz  # PyMuPDF
    MUPDF_AVAILABLE = True
except ImportError:
    MUPDF_AVAILABLE = False
    logging.warning("PyMuPDF not available. PDF processing will be limited.")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__) #Sets up logging to display progress and errors.

class TesseractToUnstructuredConverter:
    def __init__(self):
        self.toc_patterns = [
            r'^\d+\.\s+[A-Z][A-Z\s]+',  # 1. SECTION NAME
            r'^[A-Z][A-Z\s]+\s+\d+',   # SECTION NAME 1
            r'^\d+\.\d+\s+[A-Z][A-Z\s]+',  # 1.1 SUBSECTION
            r'^[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\s+\d+',  # Title Case Section 1
        ]
        
    def detect_toc_structure(self, text: str) -> bool:
        """Detect if document has table of contents structure"""
        lines = text.split('\n')
        toc_lines = 0
        total_lines = len(lines)
        
        for line in lines[:min(100, total_lines)]:  # Check first 100 lines
            line = line.strip()
            if any(re.match(pattern, line) for pattern in self.toc_patterns):
                toc_lines += 1
        
        return (toc_lines / min(100, total_lines)) > 0.1  # 10% threshold
    
    def extract_toc_sections(self, text: str) -> List[Dict]:
        """Extract sections based on TOC patterns"""
        sections = []
        lines = text.split('\n')
        current_section = None
        current_content = []
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
                
            # Check if line matches TOC pattern
            is_section = False
            section_title = None
            
            for pattern in self.toc_patterns:
                match = re.match(pattern, line)
                if match:
                    is_section = True
                    section_title = line
                    break
            
            if is_section:
                # Save previous section
                if current_section and current_content:
                    sections.append({
                        'title': current_section,
                        'content': current_content,
                        'start_page': self.extract_page_number(current_content),
                        'end_page': self.extract_page_number(current_content, end=True)
                    })
                
                # Start new section
                current_section = section_title
                current_content = []
            else:
                if current_section:
                    current_content.append(line)
        
        # Add last section
        if current_section and current_content:
            sections.append({
                'title': current_section,
                'content': current_content,
                'start_page': self.extract_page_number(current_content),
                'end_page': self.extract_page_number(current_content, end=True)
            })
        
        return sections
    
    def extract_page_number(self, content: List[str], end: bool = False) -> int:
        """Extract page number from content"""
        if not content:
            return 1
        
        # Look for page numbers in content
        for line in content:
            page_match = re.search(r'Page\s+(\d+)', line, re.IGNORECASE)
            if page_match:
                return int(page_match.group(1))
        
        # Default page numbers
        return 1 if not end else len(content) // 20 + 1  # Rough estimate
    
    def split_by_pages(self, text: str) -> List[Dict]:
        """Split text by page boundaries"""
        pages = []
        page_splits = re.split(r'Page\s+\d+:', text, flags=re.IGNORECASE)
        
        for i, page_content in enumerate(page_splits):
            if not page_content.strip():
                continue
            
            page_content = page_content.strip()
            pages.append({
                'title': f'Page {i + 1}',
                'content': page_content,
                'start_page': i + 1,
                'end_page': i + 1
            })
        
        return pages
    
    def extract_text_from_pdf(self, pdf_path: str) -> str:
        """Extract text from PDF using multiple methods"""
        if not os.path.exists(pdf_path):
            logger.error(f"PDF file not found: {pdf_path}")
            return ""
        
        # Try pdfplumber first
        if PDF_AVAILABLE:
            try:
                with pdfplumber.open(pdf_path) as pdf:
                    text = ""
                    for page in pdf.pages:
                        page_text = page.extract_text()
                        if page_text:
                            text += f"Page {page.page_number + 1}:\n{page_text}\n\n"
                    if text.strip():
                        return text
            except Exception as e:
                logger.warning(f"pdfplumber failed: {e}")
        
        # Try PyMuPDF
        if MUPDF_AVAILABLE:
            try:
                doc = fitz.open(pdf_path)
                text = ""
                for page_num in range(len(doc)):
                    page = doc.load_page(page_num)
                    page_text = page.get_text()
                    if page_text:
                        text += f"Page {page_num + 1}:\n{page_text}\n\n"
                doc.close()
                if text.strip():
                    return text
            except Exception as e:
                logger.warning(f"PyMuPDF failed: {e}")
        
        # Fallback to Tesseract OCR
        if OCR_AVAILABLE:
            try:
                return self._extract_text_with_tesseract(pdf_path)
            except Exception as e:
                logger.warning(f"Tesseract failed: {e}")
        
        return ""
    
    def _extract_text_with_tesseract(self, pdf_path: str) -> str:
        """Extract text using Tesseract OCR"""
        if not OCR_AVAILABLE:
            return ""
        
        try:
            # Convert PDF to images and extract text
            import fitz
            doc = fitz.open(pdf_path)
            text = ""
            
            for page_num in range(len(doc)):
                page = doc.load_page(page_num)
                pix = page.get_pixmap()
                img_data = pix.tobytes("png")
                
                # Convert to PIL Image
                from PIL import Image
                import io
                img = Image.open(io.BytesIO(img_data))
                
                # Extract text with Tesseract
                page_text = pytesseract.image_to_string(img)
                if page_text:
                    text += f"Page {page_num + 1}:\n{page_text}\n\n"
            
            doc.close()
            return text
        except Exception as e:
            logger.error(f"Tesseract extraction failed: {e}")
            return ""
    
    def parse_toc(self, text: str) -> List[Dict]:
        """Parse TOC block to extract headings and their start pages."""
        toc = []
        lines = text.split('\n')
        toc_started = False
        toc_lines = []
        # Heuristic: TOC block is usually at the start, look for lines with both a heading and a page number
        for i, line in enumerate(lines[:300]):
            if re.search(r'(table of contents|contents)', line, re.IGNORECASE):
                toc_started = True
                continue
            if toc_started:
                if not line.strip():
                    continue
                # End TOC block if a line is too long or doesn't look like a TOC entry
                if len(line) > 120 or not re.search(r'\d+$', line.strip()):
                    if len(toc_lines) > 2:
                        break
                    else:
                        continue
                toc_lines.append(line)
        # Parse TOC lines
        for line in toc_lines:
            # Example: 1 RANGE OF SERVICES ............................................. 4
            m = re.match(r'(.+?)\s+\.*?(\d+)$', line.strip())
            if not m:
                m = re.match(r'(.+?)\s+(\d+)$', line.strip())
            if m:
                heading = m.group(1).strip().replace('.', '').replace('  ', ' ')
                page = int(m.group(2))
                toc.append({'title': heading, 'start_page': page})
        return toc

    def extract_chunks_with_toc(self, text: str, toc: List[Dict]) -> List[Dict]:
        """Extract content chunks based on TOC headings and page numbers."""
        # Split text by pages
        page_map = {}
        page_splits = re.split(r'Page\s+(\d+):', text)
        # page_splits[0] is preamble, then pairs of (page_num, page_text)
        for i in range(1, len(page_splits), 2):
            page_num = int(page_splits[i])
            page_text = page_splits[i+1] if i+1 < len(page_splits) else ''
            page_map[page_num] = page_text
        # For each TOC entry, collect content from start_page to end_page
        chunks = []
        for idx, entry in enumerate(toc):
            start_page = entry['start_page']
            end_page = toc[idx+1]['start_page']-1 if idx+1 < len(toc) else max(page_map.keys())
            content_lines = []
            for p in range(start_page, end_page+1):
                if p in page_map:
                    content_lines.extend(page_map[p].split('\n'))
            # Remove heading from content if present
            content_lines = [l for l in content_lines if l.strip() and entry['title'].lower() not in l.lower()]
            chunks.append({
                'title': entry['title'],
                'start_page': start_page,
                'end_page': end_page,
                'content': content_lines
            })
        return chunks

    def extract_chunks_by_headings(self, text: str) -> List[Dict]:
        """Extract chunks using heading heuristics if no TOC is present."""
        lines = text.split('\n')
        chunks = []
        current_title = None
        current_content = []
        current_start_page = 1
        page_num = 1
        for line in lines:
            page_match = re.match(r'Page\s+(\d+):', line)
            if page_match:
                page_num = int(page_match.group(1))
                continue
            # Heading heuristics: ALL CAPS, or numbered heading
            if (line.isupper() and len(line.strip()) > 5) or re.match(r'^(\d+\.?)+\s+.+', line):
                # Save previous chunk
                if current_title and current_content:
                    chunks.append({
                        'title': current_title,
                        'start_page': current_start_page,
                        'end_page': page_num,
                        'content': current_content
                    })
                current_title = line.strip()
                current_content = []
                current_start_page = page_num
            else:
                if current_title:
                    current_content.append(line)
        # Add last chunk
        if current_title and current_content:
            chunks.append({
                'title': current_title,
                'start_page': current_start_page,
                'end_page': page_num,
                'content': current_content
            })
        return chunks

    def convert_to_unstructured_format(self, input_file: str, output_file: str, source_pdf: Optional[str] = None) -> bool:
        """Convert Tesseract output to Unstructured.io format"""
        try:
            # Load input file
            if input_file.endswith('.json'):
                with open(input_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                
                # Handle different input formats
                if isinstance(data, dict):
                    if 'content' in data:
                        text = data['content']
                    elif 'text' in data:
                        text = data['text']
                    else:
                        text = str(data)
                elif isinstance(data, list):
                    text = '\n'.join([str(item) for item in data])
                else:
                    text = str(data)
            else:
                # Assume it's a text file
                with open(input_file, 'r', encoding='utf-8') as f:
                    text = f.read()
            
            # Extract text from source PDF if provided
            if source_pdf and os.path.exists(source_pdf):
                pdf_text = self.extract_text_from_pdf(source_pdf)
                if pdf_text:
                    text = pdf_text
            # Try to parse TOC
            toc = self.parse_toc(text)
            if toc:
                logger.info("Detected TOC, extracting by TOC headings...")
                chunks = self.extract_chunks_with_toc(text, toc)
            else:
                logger.info("No TOC, extracting by heading heuristics...")
                chunks = self.extract_chunks_by_headings(text)
            
            # Convert to Unstructured.io format
            unstructured_data = {
                "success": True,
                "content_source_id": 1,
                "chunks": []
            }
            
            for chunk in chunks:
                # Convert content to Unstructured.io format
                content_items = []
                for line in chunk['content']:
                    if line.strip():
                        content_items.append({
                            "text": line.strip(),
                            "page_number": chunk['start_page']
                        })
                
                unstructured_chunk = {
                    "title": chunk['title'],
                    "start_page": chunk['start_page'],
                    "end_page": chunk['end_page'],
                    "content": content_items,
                    "file_source": source_pdf if source_pdf else input_file
                }
                
                unstructured_data["chunks"].append(unstructured_chunk)
            
            # Save output
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(unstructured_data, f, indent=2, ensure_ascii=False)
            
            logger.info(f"Successfully converted to Unstructured.io format: {output_file}")
            logger.info(f"Generated {len(unstructured_data['chunks'])} chunks")
            return True
            
        except Exception as e:
            logger.error(f"Conversion failed: {e}")
            return False

def main():
    parser = argparse.ArgumentParser(description='Convert Tesseract output to Unstructured.io format')
    parser.add_argument('input_file', help='Input Tesseract JSON or text file')
    parser.add_argument('output_file', help='Output JSON file in Unstructured.io format')
    parser.add_argument('--source-pdf', help='Source PDF file for additional context')
    parser.add_argument('--verbose', '-v', action='store_true', help='Verbose logging')
    
    args = parser.parse_args()
    
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    # Check if input file exists
    if not os.path.exists(args.input_file):
        logger.error(f"Input file not found: {args.input_file}")
        sys.exit(1)
    
    # Create converter and process
    converter = TesseractToUnstructuredConverter()
    success = converter.convert_to_unstructured_format(
        args.input_file, 
        args.output_file, 
        args.source_pdf
    )
    
    if success:
        logger.info("Conversion completed successfully!")
        sys.exit(0)
    else:
        logger.error("Conversion failed!")
        sys.exit(1)

if __name__ == "__main__":
    main() 