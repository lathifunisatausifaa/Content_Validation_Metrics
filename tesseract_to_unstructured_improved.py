#!/usr/bin/env python3
"""
Improved Tesseract to Unstructured.io Format Converter
Fixes issues with small chunks and missing content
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
logger = logging.getLogger(__name__)

class ImprovedTesseractToUnstructuredConverter:
    def __init__(self):
        self.min_chunk_size = 50  # Minimum characters for a meaningful chunk
        
    def parse_toc_improved(self, text: str) -> List[Dict]:
        """Improved TOC parsing that captures all content and creates meaningful chunks."""
        toc = []
        lines = text.split('\n')
        toc_started = False
        toc_lines = []
        
        # Look for TOC in first 500 lines (more comprehensive)
        for i, line in enumerate(lines[:500]):
            line = line.strip()
            if not line:
                continue
                
            # Detect TOC start
            if re.search(r'(table of contents|contents|index)', line, re.IGNORECASE):
                toc_started = True
                continue
                
            if toc_started:
                # End TOC if we hit a major section or too many non-TOC lines
                if len(line) > 150 or (len(toc_lines) > 5 and not re.search(r'\d+$', line)):
                    break
                    
                # Look for TOC entries with page numbers
                if re.search(r'\d+$', line) and len(line) < 120:
                    toc_lines.append(line)
        
        # Parse TOC entries more flexibly
        for line in toc_lines:
            # Multiple patterns for TOC entries
            patterns = [
                r'(.+?)\s+\.*?(\d+)$',  # Heading ................ 4
                r'(.+?)\s+(\d+)$',      # Heading 4
                r'(\d+\.?\s*.+?)\s+(\d+)$',  # 1. Heading 4
                r'(.+?)\s+page\s+(\d+)',     # Heading page 4
            ]
            
            for pattern in patterns:
                m = re.match(pattern, line.strip())
                if m:
                    heading = m.group(1).strip()
                    page = int(m.group(2))
                    
                    # Clean up heading
                    heading = re.sub(r'^\d+\.?\s*', '', heading)  # Remove leading numbers
                    heading = heading.replace('  ', ' ').strip()
                    
                    if len(heading) > 3:  # Only meaningful headings
                        toc.append({'title': heading, 'start_page': page})
                    break
        
        return toc

    def extract_chunks_with_toc_improved(self, text: str, toc: List[Dict]) -> List[Dict]:
        """Improved TOC-based chunking that creates meaningful content chunks."""
        # First, capture ALL content including pre-TOC content
        all_content = text
        
        # Split by pages more robustly
        page_splits = re.split(r'Page\s+(\d+):', text)
        page_map = {}
        
        # Handle content before first page marker
        if len(page_splits) > 1:
            page_map[0] = page_splits[0]  # Pre-page content
            
            # Process page splits: [preamble, page1, content1, page2, content2, ...]
            for i in range(1, len(page_splits), 2):
                if i + 1 < len(page_splits):
                    page_num = int(page_splits[i])
                    page_content = page_splits[i + 1]
                    page_map[page_num] = page_content
        
        chunks = []
        
        # Add pre-TOC content as first chunk if significant
        if 0 in page_map and len(page_map[0].strip()) > self.min_chunk_size:
            chunks.append({
                'title': 'Introduction',
                'start_page': 1,
                'end_page': toc[0]['start_page'] - 1 if toc else 1,
                'content': page_map[0].split('\n')
            })
        
        # Process TOC-based chunks
        for idx, entry in enumerate(toc):
            start_page = entry['start_page']
            end_page = toc[idx + 1]['start_page'] - 1 if idx + 1 < len(toc) else max(page_map.keys())
            
            # Collect all content for this section
            content_lines = []
            for p in range(start_page, end_page + 1):
                if p in page_map:
                    page_lines = page_map[p].split('\n')
                    content_lines.extend([line.strip() for line in page_lines if line.strip()])
            
            # Only create chunk if we have meaningful content
            if len(' '.join(content_lines)) > self.min_chunk_size:
                chunks.append({
                    'title': entry['title'],
                    'start_page': start_page,
                    'end_page': end_page,
                    'content': content_lines
                })
        
        return chunks

    def extract_chunks_by_headings_improved(self, text: str) -> List[Dict]:
        """Improved heading-based chunking that captures all content."""
        lines = text.split('\n')
        chunks = []
        current_title = None
        current_content = []
        current_start_page = 1
        page_num = 1
        
        # More flexible heading detection patterns
        heading_patterns = [
            r'^[A-Z][A-Z\s]{5,}$',  # ALL CAPS headings
            r'^\d+\.?\s+.+',        # Numbered headings
            r'^[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\s+\d+',  # Title Case with number
            r'^[A-Z][A-Za-z\s]{3,}$',  # Title case headings
        ]
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
                
            # Check for page markers
            page_match = re.match(r'Page\s+(\d+):', line)
            if page_match:
                page_num = int(page_match.group(1))
                continue
            
            # Check if line is a heading
            is_heading = False
            for pattern in heading_patterns:
                if re.match(pattern, line):
                    is_heading = True
                    break
            
            if is_heading and len(line) > 5:
                # Save previous chunk if it has meaningful content
                if current_title and current_content:
                    content_text = ' '.join(current_content)
                    if len(content_text) > self.min_chunk_size:
                        chunks.append({
                            'title': current_title,
                            'start_page': current_start_page,
                            'end_page': page_num,
                            'content': current_content
                        })
                
                # Start new chunk
                current_title = line
                current_content = []
                current_start_page = page_num
            else:
                # Add to current content
                if current_title:
                    current_content.append(line)
                else:
                    # Content before first heading - create intro chunk
                    if not current_content:
                        current_title = 'Introduction'
                        current_start_page = 1
                    current_content.append(line)
        
        # Add final chunk
        if current_title and current_content:
            content_text = ' '.join(current_content)
            if len(content_text) > self.min_chunk_size:
                chunks.append({
                    'title': current_title,
                    'start_page': current_start_page,
                    'end_page': page_num,
                    'content': current_content
                })
        
        return chunks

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
            toc = self.parse_toc_improved(text)
            if toc and len(toc) > 2:  # Need at least 3 TOC entries to be meaningful
                logger.info(f"Detected TOC with {len(toc)} entries, extracting by TOC headings...")
                chunks = self.extract_chunks_with_toc_improved(text, toc)
            else:
                logger.info("No meaningful TOC detected, extracting by heading heuristics...")
                chunks = self.extract_chunks_by_headings_improved(text)
            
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
            logger.info(f"Generated {len(unstructured_data['chunks'])} meaningful chunks")
            return True
            
        except Exception as e:
            logger.error(f"Conversion failed: {e}")
            return False

def main():
    parser = argparse.ArgumentParser(description='Convert Tesseract output to Unstructured.io format (Improved)')
    parser.add_argument('input_file', help='Input Tesseract JSON or text file')
    parser.add_argument('output_file', help='Output JSON file in Unstructured.io format')
    parser.add_argument('--source-pdf', help='Source PDF file for additional context')
    parser.add_argument('--verbose', '-v', action='store_true', help='Verbose logging')
    parser.add_argument('--min-chunk-size', type=int, default=50, help='Minimum characters for a meaningful chunk')
    
    args = parser.parse_args()
    
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    # Check if input file exists
    if not os.path.exists(args.input_file):
        logger.error(f"Input file not found: {args.input_file}")
        sys.exit(1)
    
    # Create converter and process
    converter = ImprovedTesseractToUnstructuredConverter()
    converter.min_chunk_size = args.min_chunk_size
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