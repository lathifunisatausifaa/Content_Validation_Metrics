#!/usr/bin/env python3
"""
Simple Terminal Search for Tesseract JSON Files
Quick and easy search without complex dependencies
"""

import json
import sys
import re
from typing import List, Dict, Any
import difflib

class SimpleSearch:
    def __init__(self):
        self.chunks = []
    
    def load_json(self, file_path: str) -> bool:
        """Load Tesseract JSON file"""
        try:
            print(f"Loading: {file_path}")
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            self._extract_text(data)
            print(f"✓ Loaded {len(self.chunks)} text chunks")
            return True
            
        except Exception as e:
            print(f"✗ Error: {e}")
            return False
    
    def _extract_text(self, obj, path=""):
        """Extract all text from JSON recursively"""
        if isinstance(obj, dict):
            for key, value in obj.items():
                new_path = f"{path}.{key}" if path else key
                self._extract_text(value, new_path)
        elif isinstance(obj, list):
            for i, item in enumerate(obj):
                self._extract_text(item, f"{path}[{i}]")
        elif isinstance(obj, str) and obj.strip():
            self.chunks.append({
                'text': obj.strip(),
                'path': path,
                'words': len(obj.strip().split())
            })
    
    def search(self, query: str, max_results: int = 15) -> List[Dict]:
        """Simple search with scoring"""
        if not self.chunks:
            return []
        
        query_lower = query.lower()
        query_words = query_lower.split()
        results = []
        
        for i, chunk in enumerate(self.chunks):
            text_lower = chunk['text'].lower()
            score = 0
            matches = []
            
            # Direct word matches
            for word in query_words:
                if word in text_lower:
                    count = text_lower.count(word)
                    score += count * 2
                    matches.append(f"{word}:{count}")
            
            # Fuzzy matches for longer words
            for word in query_words:
                if len(word) > 3:
                    for text_word in text_lower.split():
                        similarity = difflib.SequenceMatcher(None, word, text_word).ratio()
                        if 0.7 < similarity < 1.0:
                            score += similarity
                            matches.append(f"{word}~{text_word}")
            
            if score > 0:
                results.append({
                    'id': i,
                    'text': chunk['text'],
                    'path': chunk['path'],
                    'words': chunk['words'],
                    'score': score,
                    'matches': matches
                })
        
        # Sort by score
        results.sort(key=lambda x: x['score'], reverse=True)
        return results[:max_results]
    
    def display_results(self, results: List[Dict], query: str):
        """Display search results"""
        print(f"\n🔍 Search: '{query}'")
        print(f"📊 Found {len(results)} results\n")
        
        if not results:
            print("No matches found.")
            return
        
        for i, result in enumerate(results, 1):
            print(f"#{i} [Score: {result['score']:.1f}] [Words: {result['words']}]")
            print(f"Path: {result['path']}")
            print(f"Matches: {', '.join(result['matches'])}")
            
            # Show text (truncated if long)
            text = result['text']
            if len(text) > 150:
                text = text[:150] + "..."
            print(f"Text: {text}")
            print("-" * 50)

def main():
    if len(sys.argv) < 3:
        print("Usage: python simple_search.py <json_file> <search_query> [max_results]")
        print("Example: python simple_search.py data.json 'invoice number' 10")
        sys.exit(1)
    
    json_file = sys.argv[1]
    query = sys.argv[2]
    max_results = int(sys.argv[3]) if len(sys.argv) > 3 else 15
    
    search_engine = SimpleSearch()
    
    if not search_engine.load_json(json_file):
        sys.exit(1)
    
    results = search_engine.search(query, max_results)
    search_engine.display_results(results, query)

if __name__ == "__main__":
    main()
