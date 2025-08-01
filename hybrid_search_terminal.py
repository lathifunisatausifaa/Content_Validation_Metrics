#!/usr/bin/env python3
"""
Terminal-based Hybrid Search for Tesseract JSON Files
Enhanced version with detailed metrics and multiple relevant chunks
"""

import json
import re
import sys
import argparse
from typing import List, Dict, Any, Set, Tuple
import difflib
from collections import defaultdict, Counter
import os

# Try to import NLTK with fallback
try:
    import nltk
    from nltk.corpus import wordnet, stopwords
    from nltk.tokeni  ze import word_tokenize
    from nltk.stem import WordNetLemmatizer
    NLTK_AVAILABLE = True
    
    # Download required NLTK data if not available
    required_data = ['punkt', 'wordnet', 'stopwords', 'omw-1.4']
    for data in required_data:
        try:
            nltk.data.find(f'tokenizers/{data}' if data == 'punkt' else f'corpora/{data}')
        except LookupError:
            print(f"Downloading NLTK data: {data}")
            nltk.download(data, quiet=True)
            
except ImportError:
    NLTK_AVAILABLE = False
    print("Warning: NLTK not available. Using basic search only.")
    print("Install NLTK for enhanced semantic search: pip install nltk")

class TerminalHybridSearch:
    def __init__(self):
        self.nltk_ready = False
        self.tesseract_data = None
        self.processed_chunks = []
        
        # Initialize NLTK components if available
        if NLTK_AVAILABLE:
            try:
                self.wordnet = wordnet
                self.stopwords = stopwords
                self.word_tokenize = word_tokenize
                self.lemmatizer = WordNetLemmatizer()
                self.stop_words = set(stopwords.words('english'))
                self.nltk_ready = True
                print("✓ NLTK components initialized - Enhanced search enabled")
            except Exception as e:
                print(f"✗ NLTK initialization failed: {e}")
                self.nltk_ready = False
        else:
            print("✓ Basic search mode initialized")
    
    def load_tesseract_json(self, file_path: str) -> bool:
        """Load and process Tesseract JSON file"""
        try:
            print(f"Loading Tesseract JSON file: {file_path}")
            with open(file_path, 'r', encoding='utf-8') as f:
                self.tesseract_data = json.load(f)
            
            self._process_chunks()
            print(f"✓ Loaded {len(self.processed_chunks)} text chunks")
            return True
            
        except FileNotFoundError:
            print(f"✗ Error: File not found: {file_path}")
            return False
        except json.JSONDecodeError as e:
            print(f"✗ Error: Invalid JSON format: {e}")
            return False
        except Exception as e:
            print(f"✗ Error loading file: {e}")
            return False
    
    def _process_chunks(self):
        """Process Tesseract data into searchable chunks with metadata"""
        self.processed_chunks = []
        
        def extract_recursive(obj, path="", page_num=None, block_num=None):
            if isinstance(obj, dict):
                # Extract page and block information if available
                current_page = obj.get('page_num', page_num)
                current_block = obj.get('block_num', block_num)
                
                for key, value in obj.items():
                    new_path = f"{path}.{key}" if path else key
                    extract_recursive(value, new_path, current_page, current_block)
                    
            elif isinstance(obj, list):
                for i, item in enumerate(obj):
                    new_path = f"{path}[{i}]"
                    extract_recursive(item, new_path, page_num, block_num)
                    
            elif isinstance(obj, str) and obj.strip():
                # Create chunk with enhanced metadata
                chunk = {
                    'text': obj.strip(),
                    'path': path,
                    'page_num': page_num,
                    'block_num': block_num,
                    'word_count': len(obj.strip().split()),
                    'char_count': len(obj.strip())
                }
                self.processed_chunks.append(chunk)
        
        if isinstance(self.tesseract_data, dict):
            extract_recursive(self.tesseract_data)
        elif isinstance(self.tesseract_data, list):
            extract_recursive(self.tesseract_data)
    
    def get_synonyms(self, word: str) -> Set[str]:
        """Get synonyms for a word using WordNet"""
        if not self.nltk_ready:
            return set()
        
        synonyms = set()
        try:
            for syn in self.wordnet.synsets(word):
                for lemma in syn.lemmas():
                    synonym = lemma.name().replace('_', ' ').lower()
                    if synonym != word.lower():
                        synonyms.add(synonym)
        except:
            pass
        return synonyms
    
    def preprocess_text(self, text: str) -> List[str]:
        """Preprocess text for search"""
        # Convert to lowercase and remove special characters
        text = re.sub(r'[^\w\s]', ' ', text.lower())
        
        if self.nltk_ready:
            try:
                tokens = self.word_tokenize(text)
                # Remove stopwords and lemmatize
                tokens = [self.lemmatizer.lemmatize(token) 
                         for token in tokens 
                         if token not in self.stop_words and len(token) > 2]
                return tokens
            except:
                pass
        
        # Fallback to simple tokenization
        return [word for word in text.split() if len(word) > 2]
    
    def calculate_detailed_score(self, chunk_text: str, query_terms: List[str], 
                               synonyms_dict: Dict[str, Set[str]]) -> Dict[str, Any]:
        """Calculate detailed relevance score with metrics"""
        text_lower = chunk_text.lower()
        text_tokens = self.preprocess_text(chunk_text)
        
        metrics = {
            'total_score': 0.0,
            'direct_matches': 0,
            'synonym_matches': 0,
            'fuzzy_matches': 0,
            'lemma_matches': 0,
            'matched_terms': [],
            'match_positions': [],
            'coverage_ratio': 0.0,
            'density_score': 0.0
        }
        
        matched_query_terms = 0
        
        for term in query_terms:
            term_lower = term.lower()
            term_score = 0
            term_matches = []
            
            # 1. Direct word matching (highest weight)
            if term_lower in text_lower:
                direct_count = text_lower.count(term_lower)
                term_score += direct_count * 3.0
                metrics['direct_matches'] += direct_count
                term_matches.append(f"direct:{direct_count}")
                matched_query_terms += 1
                
                # Find positions
                start = 0
                while True:
                    pos = text_lower.find(term_lower, start)
                    if pos == -1:
                        break
                    metrics['match_positions'].append((pos, pos + len(term_lower), 'direct'))
                    start = pos + 1
            
            # 2. Lemmatized matching
            if self.nltk_ready:
                lemmatized_term = self.lemmatizer.lemmatize(term_lower)
                for token in text_tokens:
                    if token == lemmatized_term and token != term_lower:
                        term_score += 2.0
                        metrics['lemma_matches'] += 1
                        term_matches.append("lemma:1")
                        matched_query_terms += 1
                        break
            
            # 3. Synonym matching (medium weight)
            if term_lower in synonyms_dict:
                for synonym in synonyms_dict[term_lower]:
                    if synonym in text_lower:
                        synonym_count = text_lower.count(synonym)
                        term_score += synonym_count * 2.0
                        metrics['synonym_matches'] += synonym_count
                        term_matches.append(f"synonym:{synonym_count}")
                        matched_query_terms += 1
            
            # 4. Fuzzy matching (lowest weight)
            for word in text_lower.split():
                if len(word) > 3:  # Only for longer words
                    similarity = difflib.SequenceMatcher(None, term_lower, word).ratio()
                    if similarity > 0.8 and similarity < 1.0:  # Fuzzy but not exact
                        term_score += similarity * 1.0
                        metrics['fuzzy_matches'] += 1
                        term_matches.append(f"fuzzy:{similarity:.2f}")
                        matched_query_terms += 1
            
            if term_matches:
                metrics['matched_terms'].append(f"{term}: {', '.join(term_matches)}")
            
            metrics['total_score'] += term_score
        
        # Calculate additional metrics
        metrics['coverage_ratio'] = matched_query_terms / len(query_terms) if query_terms else 0
        metrics['density_score'] = metrics['total_score'] / len(chunk_text.split()) if chunk_text.split() else 0
        
        return metrics
    
    def search(self, query: str, max_results: int = 20, min_score: float = 0.1) -> List[Dict]:
        """Perform enhanced hybrid search"""
        if not self.processed_chunks:
            print("✗ No data loaded. Please load a Tesseract JSON file first.")
            return []
        
        print(f"\n🔍 Searching for: '{query}'")
        print(f"Search mode: {'Enhanced (NLTK)' if self.nltk_ready else 'Basic'}")
        
        # Preprocess query
        query_terms = self.preprocess_text(query)
        if not query_terms:
            print("✗ No valid search terms found")
            return []
        
        print(f"Processed query terms: {query_terms}")
        
        # Get synonyms for each query term
        synonyms_dict = {}
        if self.nltk_ready:
            for term in query_terms:
                synonyms_dict[term] = self.get_synonyms(term)
                if synonyms_dict[term]:
                    print(f"Synonyms for '{term}': {list(synonyms_dict[term])[:5]}...")  # Show first 5
        
        # Score all chunks
        results = []
        for i, chunk in enumerate(self.processed_chunks):
            metrics = self.calculate_detailed_score(chunk['text'], query_terms, synonyms_dict)
            
            if metrics['total_score'] >= min_score:
                result = {
                    'chunk_id': i,
                    'text': chunk['text'],
                    'path': chunk['path'],
                    'page_num': chunk.get('page_num'),
                    'block_num': chunk.get('block_num'),
                    'word_count': chunk['word_count'],
                    'char_count': chunk['char_count'],
                    **metrics
                }
                results.append(result)
        
        # Sort by total score (descending)
        results.sort(key=lambda x: x['total_score'], reverse=True)
        
        # Limit results
        results = results[:max_results]
        
        print(f"\n📊 Found {len(results)} relevant chunks (showing top {min(max_results, len(results))})")
        return results
    
    def display_results(self, results: List[Dict], show_full_text: bool = False):
        """Display search results with detailed metrics"""
        if not results:
            print("No results found.")
            return
        
        print("\n" + "="*100)
        print("SEARCH RESULTS")
        print("="*100)
        
        for i, result in enumerate(results, 1):
            print(f"\n📄 RESULT #{i}")
            print("-" * 60)
            print(f"Score: {result['total_score']:.2f}")
            print(f"Coverage: {result['coverage_ratio']:.1%} | Density: {result['density_score']:.3f}")
            
            # Match breakdown
            print(f"Matches - Direct: {result['direct_matches']}, "
                  f"Synonym: {result['synonym_matches']}, "
                  f"Fuzzy: {result['fuzzy_matches']}, "
                  f"Lemma: {result['lemma_matches']}")
            
            # Metadata
            metadata_parts = []
            if result['page_num'] is not None:
                metadata_parts.append(f"Page: {result['page_num']}")
            if result['block_num'] is not None:
                metadata_parts.append(f"Block: {result['block_num']}")
            metadata_parts.append(f"Words: {result['word_count']}")
            metadata_parts.append(f"Path: {result['path']}")
            
            print(f"Metadata: {' | '.join(metadata_parts)}")
            
            # Matched terms details
            if result['matched_terms']:
                print(f"Matched Terms: {'; '.join(result['matched_terms'])}")
            
            # Text preview
            text = result['text']
            if show_full_text or len(text) <= 200:
                print(f"Text: {text}")
            else:
                print(f"Text: {text[:200]}...")
            
            print("-" * 60)

def main():
    parser = argparse.ArgumentParser(description='Terminal-based Hybrid Search for Tesseract JSON')
    parser.add_argument('json_file', help='Path to Tesseract JSON file')
    parser.add_argument('query', help='Search query')
    parser.add_argument('-n', '--max-results', type=int, default=10, 
                       help='Maximum number of results (default: 10)')
    parser.add_argument('-s', '--min-score', type=float, default=0.1,
                       help='Minimum relevance score (default: 0.1)')
    parser.add_argument('-f', '--full-text', action='store_true',
                       help='Show full text of results (default: preview only)')
    parser.add_argument('--interactive', action='store_true',
                       help='Interactive mode for multiple searches')
    
    args = parser.parse_args()
    
    # Initialize search engine
    search_engine = TerminalHybridSearch()
    
    # Load JSON file
    if not search_engine.load_tesseract_json(args.json_file):
        sys.exit(1)
    
    if args.interactive:
        # Interactive mode
        print("\n🔄 Interactive Search Mode")
        print("Enter queries (or 'quit' to exit):")
        
        while True:
            try:
                query = input("\n> Search: ").strip()
                if query.lower() in ['quit', 'exit', 'q']:
                    break
                if not query:
                    continue
                
                results = search_engine.search(query, args.max_results, args.min_score)
                search_engine.display_results(results, args.full_text)
                
            except KeyboardInterrupt:
                print("\n\nGoodbye!")
                break
    else:
        # Single search mode
        results = search_engine.search(args.query, args.max_results, args.min_score)
        search_engine.display_results(results, args.full_text)

if __name__ == "__main__":
    main()
