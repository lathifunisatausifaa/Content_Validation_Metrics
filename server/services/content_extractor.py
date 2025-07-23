#!/usr/bin/env python3
"""
Content Extractor Service

This service provides utilities for extracting content from various file types
including PDF, DOCX, and web URLs. It serves as a modular component that can
be used by the OCR validator and other services.
"""

import os
import json
import logging
from pathlib import Path
from typing import Dict, List, Tuple, Any, Optional
import requests
from urllib.parse import urlparse
import tempfile

# PDF processing
try:
    import fitz  # PyMuPDF
    PDF_AVAILABLE = True
except ImportError:
    PDF_AVAILABLE = False
    logging.warning("PyMuPDF not available. PDF processing will be limited.")

# DOCX processing
try:
    from docx import Document
    DOCX_AVAILABLE = True
except ImportError:
    DOCX_AVAILABLE = False
    logging.warning("python-docx not available. DOCX processing will be limited.")

# Web scraping
try:
    from bs4 import BeautifulSoup
    WEB_SCRAPING_AVAILABLE = True
except ImportError:
    WEB_SCRAPING_AVAILABLE = False
    logging.warning("BeautifulSoup not available. Web scraping will be limited.")

# OCR processing
try:
    import pytesseract
    from PIL import Image
    OCR_AVAILABLE = True
except ImportError:
    OCR_AVAILABLE = False
    logging.warning("Tesseract/PIL not available. OCR processing will be limited.")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ContentExtractor:
    """Service for extracting content from various file types"""
    
    def __init__(self):
        self.supported_formats = {
            'pdf': PDF_AVAILABLE,
            'docx': DOCX_AVAILABLE,
            'txt': True,
            'html': WEB_SCRAPING_AVAILABLE,
            'htm': WEB_SCRAPING_AVAILABLE,
            'url': WEB_SCRAPING_AVAILABLE,
        }
    
    def extract_text_from_pdf(self, file_path: str) -> Tuple[str, Dict[str, Any]]:
        """Extract text from PDF file"""
        if not PDF_AVAILABLE:
            raise ImportError("PyMuPDF is required for PDF processing")
        
        logger.info(f"Extracting text from PDF: {file_path}")
        
        try:
            with fitz.open(file_path) as doc:
                text_content = []
                metadata = {
                    "total_pages": len(doc),
                    "pages_processed": 0,
                    "extraction_method": "text_extraction"
                }
                
                for page_num in range(len(doc)):
                    page = doc[page_num]
                    page_text = page.get_text()
                    
                    if page_text.strip():
                        text_content.append(f"Page {page_num + 1}:\n{page_text}")
                        metadata["pages_processed"] += 1
                
                full_text = "\n\n".join(text_content)
                logger.info(f"Extracted {len(full_text)} characters from {metadata['pages_processed']} pages")
                
                return full_text, metadata
                
        except Exception as e:
            logger.error(f"Failed to extract text from PDF {file_path}: {e}")
            raise
    
    def extract_text_from_docx(self, file_path: str) -> Tuple[str, Dict[str, Any]]:
        """Extract text from DOCX file"""
        if not DOCX_AVAILABLE:
            raise ImportError("python-docx is required for DOCX processing")
        
        logger.info(f"Extracting text from DOCX: {file_path}")
        
        try:
            doc = Document(file_path)
            text_content = []
            metadata = {
                "total_paragraphs": len(doc.paragraphs),
                "paragraphs_processed": 0,
                "extraction_method": "docx_extraction"
            }
            
            for paragraph in doc.paragraphs:
                if paragraph.text.strip():
                    text_content.append(paragraph.text.strip())
                    metadata["paragraphs_processed"] += 1
            
            # Extract table content
            for table in doc.tables:
                for row in table.rows:
                    row_text = []
                    for cell in row.cells:
                        if cell.text.strip():
                            row_text.append(cell.text.strip())
                    if row_text:
                        text_content.append(" | ".join(row_text))
            
            full_text = "\n\n".join(text_content)
            logger.info(f"Extracted {len(full_text)} characters from {metadata['paragraphs_processed']} paragraphs")
            
            return full_text, metadata
            
        except Exception as e:
            logger.error(f"Failed to extract text from DOCX {file_path}: {e}")
            raise
    
    def extract_text_from_html(self, file_path: str) -> Tuple[str, Dict[str, Any]]:
        """Extract text from HTML file"""
        if not WEB_SCRAPING_AVAILABLE:
            raise ImportError("BeautifulSoup is required for HTML processing")
        
        logger.info(f"Extracting text from HTML: {file_path}")
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                html_content = f.read()
            
            soup = BeautifulSoup(html_content, 'html.parser')
            
            # Remove script and style elements
            for script in soup(["script", "style"]):
                script.decompose()
            
            # Extract text
            text_content = soup.get_text()
            
            # Clean up whitespace
            lines = (line.strip() for line in text_content.splitlines())
            chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
            text_content = ' '.join(chunk for chunk in chunks if chunk)
            
            metadata = {
                "extraction_method": "html_parsing",
                "content_length": len(text_content),
                "source_type": "local_file"
            }
            
            logger.info(f"Extracted {len(text_content)} characters from HTML file")
            
            return text_content, metadata
            
        except Exception as e:
            logger.error(f"Failed to extract text from HTML {file_path}: {e}")
            raise
    
    def extract_text_from_url(self, url: str) -> Tuple[str, Dict[str, Any]]:
        """Extract text from web URL"""
        if not WEB_SCRAPING_AVAILABLE:
            raise ImportError("BeautifulSoup is required for web scraping")
        
        logger.info(f"Extracting text from URL: {url}")
        
        try:
            # Validate URL
            parsed = urlparse(url)
            if not parsed.scheme or not parsed.netloc:
                raise ValueError(f"Invalid URL: {url}")
            
            # Set headers to mimic a real browser
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
            }
            
            response = requests.get(url, headers=headers, timeout=30)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Remove script and style elements
            for script in soup(["script", "style"]):
                script.decompose()
            
            # Extract text
            text_content = soup.get_text()
            
            # Clean up whitespace
            lines = (line.strip() for line in text_content.splitlines())
            chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
            text_content = ' '.join(chunk for chunk in chunks if chunk)
            
            metadata = {
                "extraction_method": "web_scraping",
                "content_length": len(text_content),
                "source_type": "web_url",
                "url": url,
                "status_code": response.status_code,
                "content_type": response.headers.get('content-type', 'unknown'),
                "ocr_confidence": 1.0
            }
            
            logger.info(f"Extracted {len(text_content)} characters from URL")
            
            return text_content, metadata
            
        except Exception as e:
            logger.error(f"Failed to extract text from URL {url}: {e}")
            raise
    
    def extract_text_from_txt(self, file_path: str) -> Tuple[str, Dict[str, Any]]:
        """Extract text from TXT file"""
        logger.info(f"Extracting text from TXT: {file_path}")
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                text_content = f.read()
            
            metadata = {
                "extraction_method": "text_file",
                "content_length": len(text_content),
                "source_type": "text_file"
            }
            
            logger.info(f"Extracted {len(text_content)} characters from TXT file")
            
            return text_content, metadata
            
        except Exception as e:
            logger.error(f"Failed to extract text from TXT {file_path}: {e}")
            raise
    
    def extract_content(self, source: str, source_type: Optional[str] = None) -> Tuple[str, Dict[str, Any]]:
        """
        Extract content from various sources
        
        Args:
            source: File path or URL
            source_type: Optional type hint ('pdf', 'docx', 'txt', 'html', 'url')
        
        Returns:
            Tuple of (extracted_text, metadata)
        """
        # Auto-detect source type if not provided
        if source_type is None:
            if source.startswith(('http://', 'https://')):
                source_type = 'url'
            else:
                source_path = Path(source)
                if source_path.exists():
                    source_type = source_path.suffix.lower().lstrip('.')
                else:
                    raise FileNotFoundError(f"Source file not found: {source}")
        
        # Check if format is supported
        if source_type not in self.supported_formats:
            raise ValueError(f"Unsupported source type: {source_type}")
        
        if not self.supported_formats[source_type]:
            raise ImportError(f"Required dependencies not available for {source_type} processing")
        
        # Extract based on type
        if source_type == 'pdf':
            return self.extract_text_from_pdf(source)
        elif source_type == 'docx':
            return self.extract_text_from_docx(source)
        elif source_type == 'txt':
            return self.extract_text_from_txt(source)
        elif source_type in ['html', 'htm']:
            return self.extract_text_from_html(source)
        elif source_type == 'url':
            return self.extract_text_from_url(source)
        else:
            raise ValueError(f"Unsupported source type: {source_type}")
    
    def download_url_to_temp_file(self, url: str) -> str:
        """Download URL content to temporary file for processing"""
        try:
            response = requests.get(url, timeout=30)
            response.raise_for_status()
            
            # Create temporary file
            with tempfile.NamedTemporaryFile(delete=False, suffix='.html') as tmp_file:
                tmp_file.write(response.content)
                return tmp_file.name
                
        except Exception as e:
            logger.error(f"Failed to download URL {url}: {e}")
            raise
    
    def get_supported_formats(self) -> Dict[str, bool]:
        """Get dictionary of supported formats and their availability"""
        return self.supported_formats.copy()
    
    def validate_source(self, source: str, source_type: Optional[str] = None) -> bool:
        """Validate if source can be processed"""
        try:
            if source_type == 'url' or source.startswith(('http://', 'https://')):
                parsed = urlparse(source)
                return bool(parsed.scheme and parsed.netloc)
            else:
                return Path(source).exists()
        except Exception:
            return False


def main():
    """Test the content extractor"""
    extractor = ContentExtractor()
    
    print("Supported formats:")
    for fmt, available in extractor.get_supported_formats().items():
        status = "✓" if available else "✗"
        print(f"  {status} {fmt}")
    
    # Example usage
    if len(os.sys.argv) > 1:
        source = os.sys.argv[1]
        try:
            text, metadata = extractor.extract_content(source)
            print(f"\nExtracted {len(text)} characters")
            print(f"Metadata: {metadata}")
            print(f"\nFirst 200 characters:")
            print(text[:200] + "..." if len(text) > 200 else text)
        except Exception as e:
            print(f"Error: {e}")


if __name__ == "__main__":
    main()
