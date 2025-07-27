#!/usr/bin/env python3
"""
NLP-based Tesseract to Unstructured.io JSON Formatter

Uses Natural Language Processing for intelligent header detection and content structuring.
Employs spaCy for text analysis, sentence segmentation, and semantic understanding.

Usage:
    python tesseract_formatter_nlp.py <input_file> [output_file] [--source-pdf <pdf_name>]

Requirements:
    pip install spacy
    python -m spacy download en_core_web_sm
"""

import json
import re
import argparse
import os
from typing import List, Dict, Tuple, Optional
from pathlib import Path
from collections import Counter
import sys

# Check for spaCy availability
try:
    import spacy
    from spacy.lang.en import English
    SPACY_AVAILABLE = True
except ImportError:
    SPACY_AVAILABLE = False
    print("⚠️  Warning: spaCy not installed. Install with: pip install spacy && python -m spacy download en_core_web_sm")


class NLPTesseractFormatter:
    def __init__(self, source_pdf_name: Optional[str] = None):
        self.source_pdf_name = source_pdf_name or "source_files\\document.pdf"
        self.nlp = None
        self._initialize_nlp()
        
    def _initialize_nlp(self):
        """Initialize spaCy NLP pipeline"""
        if not SPACY_AVAILABLE:
            print("❌ spaCy not available. Using fallback regex approach.")
            return
            
        try:
            # Try to load the English model
            self.nlp = spacy.load("en_core_web_sm")
            print("✅ spaCy NLP pipeline loaded successfully")
        except OSError:
            try:
                # Fallback to basic English tokenizer
                self.nlp = English()
                self.nlp.add_pipe('sentencizer')
                print("✅ Basic spaCy tokenizer loaded")
            except Exception as e:
                print(f"❌ Failed to load spaCy: {e}")
                self.nlp = None
        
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
                    if len(title) > 2:
                        toc_items.append({
                            "title": f"{section_num} {title}",
                            "start_page": int(page)
                        })
                break
        
        return sorted(toc_items, key=lambda x: x['start_page'])
    
    def split_content_by_pages(self, content: str) -> Dict[int, str]:
        """Split content by page markers"""
        pages = {}
        
        page_pattern = r'Page (\d+):(.*?)(?=Page \d+:|$)'
        matches = re.findall(page_pattern, content, re.DOTALL)
        
        for page_num_str, page_content in matches:
            page_num = int(page_num_str)
            pages[page_num] = page_content.strip()
        
        return pages
    
    def analyze_text_with_nlp(self, all_pages: Dict[int, str]) -> Dict[str, any]:
        """Analyze text using NLP to identify patterns and structures"""
        if not self.nlp:
            # Fallback to regex-based analysis
            return self._fallback_text_analysis(all_pages)
        
        all_text = '\n'.join(all_pages.values())
        doc = self.nlp(all_text)
        
        analysis = {
            'sentences': [],
            'potential_headers': [],
            'entities': [],
            'noun_phrases': [],
            'repeated_patterns': [],
            'text_features': {}
        }
        
        # Analyze sentences
        for sent in doc.sents:
            sent_text = sent.text.strip()
            if len(sent_text) > 3:
                analysis['sentences'].append({
                    'text': sent_text,
                    'length': len(sent_text),
                    'tokens': len(sent),
                    'is_title_case': sent_text.istitle(),
                    'is_upper': sent_text.isupper(),
                    'starts_with_number': bool(re.match(r'^\d+', sent_text)),
                    'ends_with_period': sent_text.endswith('.'),
                    'has_entities': len(sent.ents) > 0
                })
        
        # Extract potential headers based on NLP features
        for sent_info in analysis['sentences']:
            if self._is_likely_header_nlp(sent_info):
                analysis['potential_headers'].append(sent_info['text'])
        
        # Extract named entities
        for ent in doc.ents:
            analysis['entities'].append({
                'text': ent.text,
                'label': ent.label_,
                'description': spacy.explain(ent.label_) if hasattr(spacy, 'explain') else ent.label_
            })
        
        # Extract noun phrases
        for chunk in doc.noun_chunks:
            if len(chunk.text) > 3:
                analysis['noun_phrases'].append(chunk.text)
        
        return analysis
    
    def _is_likely_header_nlp(self, sent_info: Dict) -> bool:
        """Determine if a sentence is likely a header using NLP features"""
        text = sent_info['text']
        
        # Header characteristics
        header_score = 0
        
        # Length-based scoring
        if 5 <= sent_info['length'] <= 80:
            header_score += 2
        
        # Token count scoring
        if 1 <= sent_info['tokens'] <= 10:
            header_score += 2
        
        # Case-based scoring
        if sent_info['is_title_case']:
            header_score += 3
        elif sent_info['is_upper'] and sent_info['length'] > 5:
            header_score += 4
        
        # Structure-based scoring
        if sent_info['starts_with_number']:
            header_score += 3
        
        if not sent_info['ends_with_period']:
            header_score += 2
        
        # Content-based scoring
        if not any(word in text.lower() for word in ['the', 'and', 'or', 'but', 'however', 'therefore']):
            header_score += 1
        
        # Entity presence
        if sent_info['has_entities']:
            header_score += 1
        
        return header_score >= 5
    
    def _fallback_text_analysis(self, all_pages: Dict[int, str]) -> Dict[str, any]:
        """Fallback analysis when spaCy is not available"""
        all_lines = []
        for page_content in all_pages.values():
            all_lines.extend([line.strip() for line in page_content.split('\n') if line.strip()])
        
        return {
            'potential_headers': [
                line for line in all_lines 
                if (len(line) <= 80 and 
                    not line.endswith('.') and 
                    (line.isupper() or line.istitle()) and
                    len(line.split()) <= 10)
            ],
            'repeated_patterns': [
                line for line, count in Counter(all_lines).items() 
                if count > 2 and len(line) > 10
            ]
        }
    
    def detect_headers_with_nlp(self, text: str, page_num: int, analysis: Dict) -> List[Dict]:
        """Detect headers using NLP analysis"""
        content_items = []
        
        if not self.nlp:
            return self._fallback_header_detection(text, page_num, analysis)
        
        # Process text with spaCy
        doc = self.nlp(text)
        
        current_tag = None
        current_content = []
        
        for sent in doc.sents:
            sent_text = sent.text.strip()
            if not sent_text:
                continue
            
            # Skip repeated patterns (footers/headers)
            if sent_text in analysis.get('repeated_patterns', []):
                continue
            
            # Check if this sentence is a header
            sent_info = {
                'text': sent_text,
                'length': len(sent_text),
                'tokens': len(sent),
                'is_title_case': sent_text.istitle(),
                'is_upper': sent_text.isupper(),
                'starts_with_number': bool(re.match(r'^\d+', sent_text)),
                'ends_with_period': sent_text.endswith('.'),
                'has_entities': len(sent.ents) > 0
            }
            
            is_header = self._is_likely_header_nlp(sent_info)
            
            if is_header:
                # Save previous tag's content
                if current_tag and current_content:
                    content_items.append({
                        "tag": current_tag,
                        "content": self._format_nlp_content(current_content, page_num)
                    })
                
                # Start new tag
                current_tag = sent_text
                current_content = []
            else:
                # Add to current content
                current_content.append(sent_text)
        
        # Add final tag's content
        if current_tag:
            content_items.append({
                "tag": current_tag,
                "content": self._format_nlp_content(current_content, page_num)
            })
        
        # If no headers found, create content from meaningful sentences
        if not content_items:
            sentences = [sent.text.strip() for sent in doc.sents if len(sent.text.strip()) > 10]
            if sentences:
                # Use first sentence as tag
                tag = self._extract_meaningful_tag_nlp(sentences[0])
                all_content = ' '.join(sentences)
                content_items.append({
                    "tag": tag,
                    "content": [{
                        "text": all_content,
                        "page_number": page_num
                    }]
                })
        
        return content_items
    
    def _fallback_header_detection(self, text: str, page_num: int, analysis: Dict) -> List[Dict]:
        """Fallback header detection when spaCy is not available"""
        content_items = []
        lines = text.split('\n')
        
        current_tag = None
        current_content = []
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # Check if line is a potential header
            is_header = (
                line in analysis.get('potential_headers', []) or
                (len(line) <= 80 and 
                 not line.endswith('.') and 
                 (line.isupper() or line.istitle()) and
                 len(line.split()) <= 10)
            )
            
            if is_header:
                if current_tag and current_content:
                    content_items.append({
                        "tag": current_tag,
                        "content": self._format_nlp_content(current_content, page_num)
                    })
                
                current_tag = line
                current_content = []
            else:
                current_content.append(line)
        
        if current_tag:
            content_items.append({
                "tag": current_tag,
                "content": self._format_nlp_content(current_content, page_num)
            })
        
        return content_items
    
    def _extract_meaningful_tag_nlp(self, text: str) -> str:
        """Extract meaningful tag using NLP"""
        if self.nlp:
            doc = self.nlp(text)
            # Extract noun phrases or key entities
            noun_phrases = [chunk.text for chunk in doc.noun_chunks if len(chunk.text) > 3]
            if noun_phrases:
                return noun_phrases[0][:50]  # First noun phrase, max 50 chars
        
        # Fallback to first few words
        words = text.split()[:6]
        return ' '.join(words) if words else "Content"
    
    def _format_nlp_content(self, content_lines: List[str], page_num: int) -> List[Dict]:
        """Format content using NLP-aware paragraph detection"""
        if not content_lines:
            return []
        
        formatted_content = []
        
        # Join all content
        all_content = ' '.join(content_lines)
        
        if self.nlp:
            # Use spaCy for sentence segmentation
            doc = self.nlp(all_content)
            current_paragraph = ""
            
            for sent in doc.sents:
                sent_text = sent.text.strip()
                if not sent_text:
                    continue
                
                # Add sentence to paragraph
                if current_paragraph:
                    current_paragraph += " " + sent_text
                else:
                    current_paragraph = sent_text
                
                # Break paragraph on certain conditions
                if (len(current_paragraph) > 600 or 
                    sent_text.endswith(':') or
                    (len(current_paragraph) > 200 and sent_text.endswith('.'))):
                    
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
        else:
            # Fallback: simple paragraph splitting
            formatted_content.append({
                "text": all_content,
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
        """Main formatting function using NLP"""
        content = tesseract_data.get("content", "")
        
        # Extract TOC
        toc_items = self.extract_toc(content)
        if not toc_items:
            print("Warning: No TOC found. Creating single chunk.")
            toc_items = [{"title": "Document Content", "start_page": 1}]
        
        # Split content by pages
        pages = self.split_content_by_pages(content)
        max_page = max(pages.keys()) if pages else 1
        
        # Analyze text with NLP
        analysis = self.analyze_text_with_nlp(pages)
        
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
                    tags_and_content = self.detect_headers_with_nlp(page_content, page_num, analysis)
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
            print(f"✅ NLP-formatted JSON saved to: {output_path}")
        except Exception as e:
            raise Exception(f"Error saving formatted JSON: {e}")


def main():
    parser = argparse.ArgumentParser(
        description="Convert Tesseract JSON to Unstructured.io format (NLP Approach)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python tesseract_formatter_nlp.py tesseract-CME.json
  python tesseract_formatter_nlp.py tesseract-CME.json nlp-CME.json
  python tesseract_formatter_nlp.py tesseract-CME.json --source-pdf "CME RFI response WIP11.pdf"

Requirements:
  pip install spacy
  python -m spacy download en_core_web_sm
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
        args.output_file = str(input_path.parent / f"nlp-{input_path.name}")
    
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
        print(f"🔄 Processing with NLP algorithm: {args.input_file}")
        
        # Initialize formatter
        formatter = NLPTesseractFormatter(source_pdf)
        
        # Load and process
        tesseract_data = formatter.load_tesseract_json(args.input_file)
        formatted_data = formatter.format_to_unstructured(tesseract_data)
        
        # Save result
        formatter.save_formatted_json(formatted_data, args.output_file)
        
        if args.verbose:
            print(f"📊 Statistics:")
            print(f"   - Chunks created: {len(formatted_data['chunks'])}")
            print(f"   - Source PDF: {source_pdf}")
            print(f"   - NLP analysis enabled: {formatter.nlp is not None}")
        
        return 0
        
    except Exception as e:
        print(f"❌ Error: {e}")
        return 1


if __name__ == "__main__":
    exit(main())
