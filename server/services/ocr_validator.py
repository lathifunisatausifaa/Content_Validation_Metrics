#!/usr/bin/env python3
import sys
import json
import os
import fitz
import pytesseract
from PIL import Image
import difflib
import logging
from pathlib import Path
from typing import Dict, List, Tuple, Any
import re

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class OCRContentValidator:
    def __init__(self):
        pass
    
    def _clean_text_for_comparison(self, text: str) -> str:
        """Clean text by removing headers, footers, page numbers, and aggressive normalization."""
        lines = text.splitlines()
        cleaned = []
        for line in lines:
            l = line.strip()
            if l.isdigit():
                continue
            if any(word in l.lower() for word in ["hexaware", "confidential", "page", "copyright", "all rights reserved"]):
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
    
    def _extract_ocr_from_pdf(self, file_path: str) -> Tuple[str, Dict]:
        logger.info(f"Extracting OCR text from PDF: {file_path}")
        try:
            with fitz.open(file_path) as doc:
                ocr_text = []
                quality_metrics = {
                    "total_pages": len(doc),
                    "pages_with_text": 0,
                    "average_words_per_page": 0,
                    "ocr_confidence": 0.0
                }
                total_words = 0
                pages_with_text = 0
                
                for page_num in range(len(doc)):
                    try:
                        page = doc[page_num]
                        pix = page.get_pixmap(matrix=fitz.Matrix(4.0, 4.0))
                        img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
                        img = img.convert("L")
                        img = img.point(lambda x: 0 if x < 180 else 255, '1')
                        
                        ocr_config = '--oem 3 --psm 3 -l eng'
                        page_text = pytesseract.image_to_string(img, config=ocr_config).strip()
                        
                        if not page_text:
                            page_text = pytesseract.image_to_string(img).strip()
                        
                        if page_text:
                            ocr_text.append(f"Page {page_num + 1}:\n{page_text}")
                            total_words += self._get_word_count(page_text)
                            pages_with_text += 1
                            logger.info(f"OCR extracted {self._get_word_count(page_text)} words from page {page_num + 1}")
                        else:
                            logger.warning(f"No text extracted from page {page_num + 1}")
                    except Exception as e:
                        logger.error(f"OCR failed for page {page_num + 1} in {file_path}: {e}")
                        continue
                
                quality_metrics["pages_with_text"] = pages_with_text
                quality_metrics["average_words_per_page"] = total_words / len(doc) if len(doc) > 0 else 0
                quality_metrics["ocr_confidence"] = pages_with_text / len(doc) if len(doc) > 0 else 0
                
                full_ocr_text = "\n\n".join(ocr_text)
                logger.info(f"OCR extraction complete: {total_words} total words from {pages_with_text} pages")
                return full_ocr_text, quality_metrics
                
        except Exception as e:
            logger.error(f"Could not open PDF {file_path}: {e}")
            return "", {"total_pages": 0, "pages_with_text": 0, "average_words_per_page": 0, "ocr_confidence": 0.0}
    
    def _extract_ocr_from_docx(self, file_path: str) -> Tuple[str, Dict]:
        """Extract text from DOCX using python-docx"""
        logger.info(f"Extracting text from DOCX: {file_path}")
        try:
            from docx import Document
            doc = Document(file_path)
            
            text_content = []
            for paragraph in doc.paragraphs:
                if paragraph.text.strip():
                    text_content.append(paragraph.text.strip())
            
            full_text = "\n\n".join(text_content)
            word_count = self._get_word_count(full_text)
            
            quality_metrics = {
                "total_pages": 1,
                "pages_with_text": 1,
                "average_words_per_page": word_count,
                "ocr_confidence": 1.0
            }
            
            return full_text, quality_metrics
            
        except Exception as e:
            logger.error(f"Could not process DOCX {file_path}: {e}")
            return "", {"total_pages": 0, "pages_with_text": 0, "average_words_per_page": 0, "ocr_confidence": 0.0}
    
    def _extract_ocr_content(self, file_path: str) -> Tuple[str, Dict]:
        """Extract original content using OCR from various file types"""
        file_path = Path(file_path)
        
        if not file_path.exists():
            raise FileNotFoundError(f"Source file not found: {file_path}")
        
        ext = file_path.suffix.lower()
        
        if ext == '.pdf':
            return self._extract_ocr_from_pdf(str(file_path))
        elif ext == '.docx':
            return self._extract_ocr_from_docx(str(file_path))
        else:
            raise ValueError(f"Unsupported file type: {ext}")
    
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
    
    def validate_content(self, source_file_path: str, extract_file_path: str) -> Dict[str, Any]:
        """Main validation function"""
        try:
            # Extract OCR content
            ocr_text, ocr_quality = self._extract_ocr_content(source_file_path)
            ocr_words = self._get_word_count(ocr_text)
            
            # Load extracted content
            extracted_text = self._load_extracted_content(extract_file_path)
            extracted_words = self._get_word_count(extracted_text)
            
            # Calculate metrics
            coverage = (extracted_words / ocr_words * 100) if ocr_words > 0 else 0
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
    if len(sys.argv) != 4:
        print("Usage: python ocr_validator.py <source_file> <extract_file> <validation_id>")
        sys.exit(1)
    
    source_file = sys.argv[1]
    extract_file = sys.argv[2]
    validation_id = sys.argv[3]
    
    validator = OCRContentValidator()
    result = validator.validate_content(source_file, extract_file)
    
    # Output the result as JSON
    print(json.dumps(result, indent=2))

if __name__ == "__main__":
    main()
