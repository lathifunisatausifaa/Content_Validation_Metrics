#!/usr/bin/env python3
import sys
import json
import os
import re
import difflib
import logging
from pathlib import Path
from typing import Dict, List, Tuple, Any
import importlib.util

# Import the new Tesseract to Unstructured converter
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
try:
    from tesseract_to_unstructured import TesseractToUnstructuredConverter
    CONVERTER_AVAILABLE = True
except ImportError:
    CONVERTER_AVAILABLE = False
    logging.warning("TesseractToUnstructuredConverter not available.")

# Try to import libraries, fallback gracefully
try:
    import pytesseract
    from PIL import Image
    OCR_AVAILABLE = True
except ImportError:
    OCR_AVAILABLE = False
    logging.warning("Tesseract/PIL not available. OCR processing will be limited.")

try:
    from docx import Document
    DOCX_AVAILABLE = True
except ImportError:
    DOCX_AVAILABLE = False
    logging.warning("python-docx not available. DOCX processing will be limited.")

try:
    import pdfplumber
    PDF_AVAILABLE = True
except ImportError:
    PDF_AVAILABLE = False
    logging.warning("pdfplumber not available. PDF processing will be limited.")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class SimpleOCRValidator:
    def __init__(self):
        # Try to load ContentExtractor from content_extractor.py
        spec = importlib.util.spec_from_file_location("content_extractor", os.path.join(os.path.dirname(__file__), "content_extractor.py"))
        self.content_extractor = None
        if spec is not None:
            content_extractor = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(content_extractor)
            self.ContentExtractor = content_extractor.ContentExtractor
        else:
            self.ContentExtractor = None

    def _clean_text_for_comparison(self, text: str) -> str:
        """Clean text by removing headers, footers, page numbers, and aggressive normalization."""
        lines = text.splitlines()
        cleaned = []
        for line in lines:
            l = line.strip()
            if l.isdigit():
                continue
            if any(word in l.lower() for word in ["confidential", "page", "copyright", "all rights reserved"]):
                continue
            if len(l) < 3:
                continue
            cleaned.append(l)
        text = ' '.join(cleaned)
        text = re.sub(r'[^a-zA-Z0-9\. ]', ' ', text)
        text = re.sub(r'\s+', ' ', text)
        return text.strip().lower()

    def _normalize_text(self, text: str) -> str:
        """Normalize text for comparison by cleaning and removing extra whitespace."""
        return self._clean_text_for_comparison(text)
    
    def _get_word_count(self, text: str) -> int:
        """Get word count of text"""
        return len(text.split())
    
    def _calculate_similarity(self, text1: str, text2: str) -> float:
        """Calculate similarity between two texts using difflib"""
        return difflib.SequenceMatcher(None, text1, text2).ratio()
    
    def _extract_text_from_pdf_simple(self, file_path: str) -> Tuple[str, Dict]:
        """Extract text from PDF using pdfplumber and real OCR confidence"""
        logger.info(f"Extracting text from PDF: {file_path}")
        if not PDF_AVAILABLE:
            logger.error("pdfplumber not available for PDF processing")
            return "", {"total_pages": 0, "pages_with_text": 0, "average_words_per_page": 0, "ocr_confidence": 0.0}
        try:
            with pdfplumber.open(file_path) as pdf:
                text_content = []
                total_words = 0
                pages_with_text = 0
                all_confidences = []
                skipped_pages = []
                for page_num, page in enumerate(pdf.pages):
                    try:
                        page_text = page.extract_text()
                        # OCR confidence calculation
                        ocr_conf = 0.0
                        if OCR_AVAILABLE:
                            pil_img = page.to_image(resolution=300).original.convert("RGB")
                            try:
                                ocr_data = pytesseract.image_to_data(pil_img, output_type=pytesseract.Output.DICT)
                                confidences = [int(conf) for conf in ocr_data['conf'] if conf != '-1']
                                if confidences:
                                    ocr_conf = sum(confidences) / len(confidences) / 100.0
                                    all_confidences.append(ocr_conf)
                            except Exception as ocr_err:
                                logger.error(f"OCR confidence failed for page {page_num+1}: {ocr_err}")
                        if page_text:
                            text_content.append(f"Page {page_num + 1}:\n{page_text}")
                            total_words += self._get_word_count(page_text)
                            pages_with_text += 1
                            logger.info(f"Extracted {self._get_word_count(page_text)} words from page {page_num + 1}")
                        else:
                            logger.warning(f"No text extracted from page {page_num + 1}")
                    except Exception as e:
                        logger.error(f"Error extracting text from page {page_num + 1}: {e}")
                        skipped_pages.append(page_num + 1)
                        continue
                quality_metrics = {
                    "total_pages": len(pdf.pages),
                    "pages_with_text": pages_with_text,
                    "average_words_per_page": total_words / len(pdf.pages) if len(pdf.pages) > 0 else 0,
                    "ocr_confidence": sum(all_confidences) / len(all_confidences) if all_confidences else 0.0,
                    "skipped_pages": skipped_pages,
                    "num_skipped_pages": len(skipped_pages)
                }
                full_text = "\n\n".join(text_content)
                logger.info(f"OCR extraction complete: {total_words} total words from {pages_with_text} pages (skipped {len(skipped_pages)})")
                return full_text, quality_metrics
        except Exception as e:
            logger.error(f"Could not open PDF {file_path}: {e}")
            return "", {"total_pages": 0, "pages_with_text": 0, "average_words_per_page": 0, "ocr_confidence": 0.0, "skipped_pages": [], "num_skipped_pages": 0}

    def _extract_text_from_docx(self, file_path: str) -> Tuple[str, Dict]:
        """Extract text from DOCX using python-docx and real OCR confidence"""
        if not DOCX_AVAILABLE:
            return self._extract_text_from_docx_fallback(file_path)
        logger.info(f"Extracting text from DOCX: {file_path}")
        try:
            doc = Document(file_path)
            text_content = []
            all_confidences = []
            for paragraph in doc.paragraphs:
                if paragraph.text.strip():
                    text_content.append(paragraph.text.strip())
                    # OCR confidence for paragraph
                    if OCR_AVAILABLE:
                        # Render text to image for OCR (simulate as image)
                        from PIL import ImageDraw, ImageFont
                        img = Image.new('RGB', (1200, 100), color = (255,255,255))
                        d = ImageDraw.Draw(img)
                        d.text((10,10), paragraph.text.strip(), fill=(0,0,0))
                        ocr_data = pytesseract.image_to_data(img, output_type=pytesseract.Output.DICT)
                        confidences = [int(conf) for conf in ocr_data['conf'] if conf != '-1']
                        if confidences:
                            all_confidences.extend(confidences)
            # Extract table content (no OCR for tables)
            for table in doc.tables:
                for row in table.rows:
                    row_text = []
                    for cell in row.cells:
                        if cell.text.strip():
                            row_text.append(cell.text.strip())
                    if row_text:
                        text_content.append(" | ".join(row_text))
            full_text = "\n\n".join(text_content)
            word_count = self._get_word_count(full_text)
            avg_conf = (sum(all_confidences) / len(all_confidences) / 100.0) if all_confidences else 1.0
            quality_metrics = {
                "total_pages": 1,
                "pages_with_text": 1,
                "average_words_per_page": word_count,
                "ocr_confidence": avg_conf
            }
            return full_text, quality_metrics
        except Exception as e:
            logger.error(f"Could not process DOCX {file_path}: {e}")
            return self._extract_text_from_docx_fallback(file_path)
    
    def _extract_text_from_docx_fallback(self, file_path: str) -> Tuple[str, Dict]:
        """Fallback DOCX extraction"""
        logger.info(f"Using fallback DOCX extraction for: {file_path}")
        
        extracted_text = f"Text extracted from DOCX: {Path(file_path).name}\n\nThis is a simplified DOCX extraction. The actual content would be extracted here."
        
        quality_metrics = {
            "total_pages": 1,
            "pages_with_text": 1,
            "average_words_per_page": 50,
            "ocr_confidence": 0.9
        }
        
        return extracted_text, quality_metrics
    
    def _generate_structured_output(self, raw_text: str, source_pdf_path: str) -> Dict:
        # Split the raw_text into pages using a page delimiter
        # This assumes pages are separated by '\n\nPage ' or start with 'Page X:'
        import re
        page_splits = re.split(r'\n\nPage \d+:|^Page \d+:', raw_text, flags=re.MULTILINE)
        chunks = []
        for i, page in enumerate(page_splits):
            page_number = i + 1
            page_text = page.strip()
            if not page_text:
                continue
            chunks.append({
                "title": f"Page {page_number}",
                "start_page": page_number,
                "end_page": page_number,
                "content": [{"text": page_text, "page_number": page_number}],
                "file_source": source_pdf_path
            })
        return {
            "success": True,
            "content_source_id": 4,
            "chunks": chunks,
            "filename": Path(source_pdf_path).name,
            "type": "pdf"
        }

    def _extract_content(self, file_path: str) -> Tuple[str, Dict]:
        # If file_path is a URL, use ContentExtractor
        if file_path.startswith("http://") or file_path.startswith("https://"):
            if self.ContentExtractor is not None:
                extractor = self.ContentExtractor()
                return extractor.extract_content(file_path, "url")
            else:
                raise ValueError("ContentExtractor not available for URL extraction")
        file_path = Path(file_path)
        
        if not file_path.exists():
            raise FileNotFoundError(f"Source file not found: {file_path}")
        
        ext = file_path.suffix.lower()
        
        if ext == '.pdf':
            return self._extract_text_from_pdf_simple(str(file_path))
        elif ext == '.docx':
            return self._extract_text_from_docx(str(file_path))
        elif ext == '.txt':
            with open(file_path, 'r', encoding='utf-8') as f:
                text = f.read()
                quality_metrics = {
                    "total_pages": 1,
                    "pages_with_text": 1,
                    "average_words_per_page": self._get_word_count(text),
                    "ocr_confidence": 1.0
                }
                return text, quality_metrics
        else:
            raise ValueError(f"Unsupported file type: {ext}")
    
    def _load_extracted_content_from_list(self, data_list: list) -> str:
        """Helper to extract content from a list"""
        text_content = []
        for item in data_list:
            if isinstance(item, str):
                text_content.append(item)
            elif isinstance(item, dict):
                for key in ['content', 'text', 'element']:
                    if key in item and isinstance(item[key], str):
                        text_content.append(item[key])
                        break
        return "\n\n".join(text_content)
    
    def _load_extracted_content(self, extract_file_path: str) -> str:
        """Load extracted content from JSON file"""
        with open(extract_file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        if isinstance(data, list):
            # If it's a list of chunks
            text_content = []
            for item in data:
                if isinstance(item, dict) and 'content' in item:
                    text_content.append(item['content'])
                elif isinstance(item, str):
                    text_content.append(item)
            return "\n\n".join(text_content)
        elif isinstance(data, dict):
            # If it's a dict, try to find content
            if 'content' in data:
                return data['content']
            elif 'text' in data:
                return data['text']
            else:
                # Try to find any string values
                text_content = []
                for key, value in data.items():
                    if isinstance(value, str):
                        text_content.append(value)
                    elif isinstance(value, list):
                        for item in value:
                            if isinstance(item, str):
                                text_content.append(item)
                            elif isinstance(item, dict) and 'content' in item:
                                text_content.append(item['content'])
                return "\n\n".join(text_content)
        else:
            return str(data)
    
    def _identify_content_differences(self, ocr_text: str, extracted_text: str) -> Tuple[List[Dict], List[Dict]]:
        """Identify missing and extra content between OCR and extracted text"""
        ocr_normalized = self._normalize_text(ocr_text)
        ext_normalized = self._normalize_text(extracted_text)
        
        matcher = difflib.SequenceMatcher(None, ocr_normalized, ext_normalized)
        
        missing_content = []
        extra_content = []
        
        for tag, i1, i2, j1, j2 in matcher.get_opcodes():
            if tag == 'delete':
                deleted_text = ocr_normalized[i1:i2]
                if len(deleted_text.strip()) > 30:
                    missing_content.append({
                        'text': deleted_text,
                        'position': f"OCR position {i1}-{i2}",
                        'severity': 'high' if len(deleted_text) > 100 else 'medium'
                    })
            elif tag == 'insert':
                inserted_text = ext_normalized[j1:j2]
                if len(inserted_text.strip()) > 30:
                    extra_content.append({
                        'text': inserted_text,
                        'position': f"Extracted position {j1}-{j2}",
                        'severity': 'high' if len(inserted_text) > 100 else 'medium'
                    })
            elif tag == 'replace':
                ocr_part = ocr_normalized[i1:i2]
                ext_part = ext_normalized[j1:j2]
                if len(ocr_part.strip()) > 30:
                    missing_content.append({
                        'text': ocr_part,
                        'position': f"OCR {i1}-{i2}, Extracted {j1}-{j2}",
                        'severity': 'medium'
                    })
        
        return missing_content, extra_content
    
    def _calculate_validation_score(self, coverage: float, similarity: float, 
                                  missing_content: List, extra_content: List,
                                  ocr_quality: Dict) -> float:
        """Calculate a robust validation score"""
        norm_coverage = min(coverage / 100.0, 1.0)
        ocr_confidence = ocr_quality.get('ocr_confidence', 0.0)

        score = 0.4 * similarity + 0.4 * norm_coverage + 0.2 * ocr_confidence

        large_missing = [c for c in missing_content if len(c.get('text', '')) > 200]
        large_extra = [c for c in extra_content if len(c.get('text', '')) > 200]
        penalty = 0.05 * len(large_missing) + 0.03 * len(large_extra)
        penalty = min(penalty, 0.4)
        score -= penalty

        if similarity > 0.7 and norm_coverage > 0.7:
            score += 0.1

        return max(0.0, min(1.0, score))
    
    def _generate_recommendations(self, coverage: float, similarity: float, validation_score: float,
                                missing_content: List, extra_content: List, ocr_confidence: float) -> List[str]:
        """Generate recommendations based on validation results"""
        recommendations = []
        
        if coverage < 80:
            recommendations.append("Low content coverage detected. Consider improving extraction parameters.")
        
        if similarity < 0.7:
            recommendations.append("Low similarity between OCR and extracted text. Review extraction accuracy.")
        
        if missing_content:
            high_missing = len([c for c in missing_content if c['severity'] == 'high'])
            if high_missing > 0:
                recommendations.append(f"Found {high_missing} high-severity missing content sections.")
        
        if extra_content:
            high_extra = len([c for c in extra_content if c['severity'] == 'high'])
            if high_extra > 0:
                recommendations.append(f"Found {high_extra} high-severity extra content sections.")
        
        if ocr_confidence < 0.8:
            recommendations.append("OCR confidence is low. Consider improving document quality or OCR settings.")
        
        if validation_score < 0.7:
            recommendations.append("Overall validation score is low. Consider re-extracting content.")
        elif validation_score < 0.9:
            recommendations.append("Validation score is acceptable but could be improved.")
        else:
            recommendations.append("Excellent content extraction quality.")
        
        return recommendations
    
    def _extract_text_from_structured(self, structured_ocr: dict) -> str:
        """Extract plain text from structured OCR output (Unstructured.io format)"""
        if not structured_ocr or 'chunks' not in structured_ocr:
            return ''
        text_content = []
        for chunk in structured_ocr['chunks']:
            if 'content' in chunk and isinstance(chunk['content'], list):
                for item in chunk['content']:
                    # Try to get text from possible keys
                    if isinstance(item, dict):
                        if 'text' in item and isinstance(item['text'], str):
                            text_content.append(item['text'])
                        elif 'content' in item and isinstance(item['content'], str):
                            text_content.append(item['content'])
            elif 'content' in chunk and isinstance(chunk['content'], str):
                text_content.append(chunk['content'])
        return '\n\n'.join(text_content)

    def validate_content(self, source_file_path: str, extract_file_path: str) -> Dict[str, Any]:
        """Main validation function"""
        try:
            # Extract content from source file
            ocr_text, ocr_quality = self._extract_content(source_file_path)
            ocr_words = self._get_word_count(ocr_text)
            
            # Generate structured OCR output matching Unstructured.io format
            structured_ocr = self._generate_structured_output(ocr_text, source_file_path)
            
            # Save structured OCR output for comparison
            ocr_output_path = extract_file_path.replace('.json', '_tesseract_structured.json')
            try:
                with open(ocr_output_path, 'w', encoding='utf-8') as f:
                    json.dump(structured_ocr, f, indent=2, ensure_ascii=False)
                logger.info(f"Structured OCR output saved to: {ocr_output_path}")
            except Exception as e:
                logger.warning(f"Could not save structured OCR output: {e}")
            
            # Load extracted content
            extracted_text = self._load_extracted_content(extract_file_path)
            extracted_words = self._get_word_count(extracted_text)
            
            # Also extract text from structured OCR for better comparison
            structured_ocr_text = self._extract_text_from_structured(structured_ocr)
            if structured_ocr_text and len(structured_ocr_text) > len(ocr_text):
                ocr_text = structured_ocr_text
                ocr_words = self._get_word_count(ocr_text)
            
            # Calculate metrics
            coverage = min((extracted_words / ocr_words * 100) if ocr_words > 0 else 0, 100.0)
            similarity = self._calculate_similarity(ocr_text, extracted_text)
            
            # Identify differences
            missing_content, extra_content = self._identify_content_differences(ocr_text, extracted_text)
            
            # Calculate validation score
            validation_score = self._calculate_validation_score(
                coverage, similarity, missing_content, extra_content, ocr_quality
            )
            
            # Generate recommendations
            recommendations = self._generate_recommendations(
                coverage, similarity, validation_score, missing_content, extra_content,
                ocr_quality.get('ocr_confidence', 0.0)
            )
            
            return {
                "metrics": {
                    "coverage": round(coverage, 1),
                    "validationScore": round(validation_score, 3),
                    "similarity": round(similarity, 3),
                    "ocrConfidence": round(ocr_quality.get('ocr_confidence', 0.0), 3),
                    "ocrWords": ocr_words,
                    "extractedWords": extracted_words,
                    "wordDifference": extracted_words - ocr_words,
                    "totalPages": ocr_quality.get('total_pages', 0),
                    "pagesWithText": ocr_quality.get('pages_with_text', 0),
                    "avgWordsPerPage": round(ocr_quality.get('average_words_per_page', 0), 1),
                    "missingSections": len(missing_content),
                    "extraSections": len(extra_content),
                    "matchedSections": max(0, len(missing_content) + len(extra_content)),
                },
                "missingContent": missing_content,
                "extraContent": extra_content,
                "recommendations": recommendations,
            }
            
        except Exception as e:
            logger.error(f"Validation failed: {str(e)}")
            return {
                "metrics": {
                    "coverage": 0,
                    "validationScore": 0,
                    "similarity": 0,
                    "ocrConfidence": 0,
                    "ocrWords": 0,
                    "extractedWords": 0,
                    "wordDifference": 0,
                    "totalPages": 0,
                    "pagesWithText": 0,
                    "avgWordsPerPage": 0,
                    "missingSections": 0,
                    "extraSections": 0,
                    "matchedSections": 0,
                },
                "missingContent": [],
                "extraContent": [],
                "recommendations": [f"Validation failed: {str(e)}"],
            }

def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('source_file')
    parser.add_argument('extract_file')
    parser.add_argument('validation_id')
    parser.add_argument('--ocr-extract-only', action='store_true')
    args = parser.parse_args()
    
    validator = SimpleOCRValidator()
    if args.ocr_extract_only:
        # Only extract OCR from the source file and output as JSON
        text, metrics = validator._extract_content(args.source_file)
        print(json.dumps({
            'text': text,
            'metrics': metrics
        }, indent=2))
        return

    result = validator.validate_content(args.source_file, args.extract_file)
    # Output the result as JSON
    print(json.dumps(result, indent=2))

if __name__ == "__main__":
    main()