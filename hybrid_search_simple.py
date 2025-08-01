#!/usr/bin/env python3
"""
Hybrid Search Application for Tesseract JSON Files (Optimized Version)
Supports direct word matching and synonym-based semantic search
"""

import json
import re
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
from typing import List, Dict, Any, Set
import difflib
from collections import defaultdict
import threading
import sys

# Try to import NLTK with fallback
try:
    import nltk
    NLTK_AVAILABLE = True
    print("NLTK found, initializing...")
except ImportError:
    NLTK_AVAILABLE = False
    print("NLTK not available, using basic search only")

def setup_nltk():
    """Setup NLTK with timeout and fallback"""
    if not NLTK_AVAILABLE:
        return False
    
    try:
        # Try to import required modules first
        from nltk.corpus import wordnet, stopwords
        from nltk.tokenize import word_tokenize
        from nltk.stem import WordNetLemmatizer
        
        # Check if data is already available
        try:
            word_tokenize("test")
            stopwords.words('english')
            wordnet.synsets("test")
            print("NLTK data already available")
            return True
        except:
            pass
        
        # Download required data with timeout
        print("Downloading NLTK data (this may take a moment)...")
        
        required_data = ['punkt', 'wordnet', 'stopwords', 'omw-1.4']
        for data_name in required_data:
            try:
                nltk.download(data_name, quiet=True)
                print(f"Downloaded {data_name}")
            except Exception as e:
                print(f"Warning: Could not download {data_name}: {e}")
        
        return True
        
    except Exception as e:
        print(f"NLTK setup failed: {e}")
        return False

class HybridSearchEngine:
    def __init__(self):
        self.nltk_ready = False
        self.tesseract_data = None
        self.processed_chunks = []
        
        # Initialize NLTK components if available
        if NLTK_AVAILABLE:
            try:
                from nltk.corpus import wordnet, stopwords
                from nltk.tokenize import word_tokenize
                from nltk.stem import WordNetLemmatizer
                
                self.wordnet = wordnet
                self.stopwords = stopwords
                self.word_tokenize = word_tokenize
                self.lemmatizer = WordNetLemmatizer()
                self.stop_words = set(stopwords.words('english'))
                self.nltk_ready = True
                print("NLTK components initialized successfully")
            except Exception as e:
                print(f"NLTK initialization failed: {e}")
                self.nltk_ready = False
        
        print(f"Search engine ready. NLTK features: {'Enabled' if self.nltk_ready else 'Disabled'}")
        
    def load_tesseract_json(self, file_path: str) -> bool:
        """Load and process Tesseract JSON file"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                self.tesseract_data = json.load(f)
            
            # Process chunks for search
            self.processed_chunks = self._process_chunks()
            return True
        except Exception as e:
            print(f"Error loading JSON file: {e}")
            return False
    
    def _process_chunks(self) -> List[Dict]:
        """Process Tesseract data into searchable chunks"""
        chunks = []
        
        if isinstance(self.tesseract_data, list):
            # Handle array of items
            for i, item in enumerate(self.tesseract_data):
                chunk = self._extract_text_from_item(item, f"Item_{i}")
                if chunk['text'].strip():
                    chunks.append(chunk)
        elif isinstance(self.tesseract_data, dict):
            # Handle single object or nested structure
            chunk = self._extract_text_from_item(self.tesseract_data, "Root")
            if chunk['text'].strip():
                chunks.append(chunk)
        
        return chunks
    
    def _extract_text_from_item(self, item: Any, item_id: str) -> Dict:
        """Extract text content from a JSON item"""
        text_parts = []
        metadata = {}
        
        def extract_recursive(obj, path=""):
            if isinstance(obj, dict):
                for key, value in obj.items():
                    current_path = f"{path}.{key}" if path else key
                    if isinstance(value, str) and value.strip():
                        text_parts.append(value.strip())
                        metadata[current_path] = value.strip()
                    elif isinstance(value, (dict, list)):
                        extract_recursive(value, current_path)
            elif isinstance(obj, list):
                for i, item in enumerate(obj):
                    current_path = f"{path}[{i}]"
                    extract_recursive(item, current_path)
            elif isinstance(obj, str) and obj.strip():
                text_parts.append(obj.strip())
                metadata[path] = obj.strip()
        
        extract_recursive(item)
        
        return {
            'id': item_id,
            'text': ' '.join(text_parts),
            'metadata': metadata,
            'original_item': item
        }
    
    def get_synonyms(self, word: str) -> Set[str]:
        """Get synonyms for a word using WordNet (if available)"""
        synonyms = {word.lower()}
        
        if not self.nltk_ready:
            return synonyms
        
        try:
            # Get synsets for the word
            for syn in self.wordnet.synsets(word):
                for lemma in syn.lemmas():
                    synonym = lemma.name().replace('_', ' ').lower()
                    synonyms.add(synonym)
        except Exception as e:
            print(f"Error getting synonyms for '{word}': {e}")
        
        return synonyms
    
    def preprocess_text(self, text: str) -> List[str]:
        """Preprocess text for search"""
        if self.nltk_ready:
            try:
                # Use NLTK tokenization
                tokens = self.word_tokenize(text.lower())
                processed_tokens = []
                for token in tokens:
                    if token.isalpha() and token not in self.stop_words:
                        lemmatized = self.lemmatizer.lemmatize(token)
                        processed_tokens.append(lemmatized)
                return processed_tokens
            except Exception as e:
                print(f"NLTK preprocessing failed: {e}")
        
        # Fallback to basic preprocessing
        words = re.findall(r'\b[a-zA-Z]+\b', text.lower())
        # Basic stopwords list
        basic_stopwords = {'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by', 'is', 'are', 'was', 'were', 'be', 'been', 'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would', 'could', 'should'}
        return [word for word in words if word not in basic_stopwords and len(word) > 2]
    
    def calculate_relevance_score(self, chunk_text: str, query_terms: List[str], 
                                synonyms_dict: Dict[str, Set[str]]) -> float:
        """Calculate relevance score for a chunk"""
        chunk_tokens = self.preprocess_text(chunk_text)
        chunk_text_lower = chunk_text.lower()
        
        score = 0.0
        total_terms = len(query_terms)
        
        for term in query_terms:
            term_score = 0.0
            
            # Direct match (highest weight)
            if term.lower() in chunk_text_lower:
                term_score += 3.0
            
            # Token match
            if self.nltk_ready:
                lemmatized_term = self.lemmatizer.lemmatize(term.lower())
            else:
                lemmatized_term = term.lower()
                
            if lemmatized_term in chunk_tokens:
                term_score += 2.0
            
            # Synonym match (if NLTK available)
            if self.nltk_ready:
                for synonym in synonyms_dict.get(term, set()):
                    if synonym in chunk_text_lower:
                        term_score += 1.5
                    elif synonym in chunk_tokens:
                        term_score += 1.0
            
            # Fuzzy match
            for chunk_token in chunk_tokens:
                similarity = difflib.SequenceMatcher(None, lemmatized_term, chunk_token).ratio()
                if similarity > 0.8:
                    term_score += similarity * 0.5
            
            score += term_score
        
        # Normalize by number of terms
        return score / total_terms if total_terms > 0 else 0.0
    
    def search(self, query: str, max_results: int = 10) -> List[Dict]:
        """Perform hybrid search on loaded Tesseract data"""
        if not self.processed_chunks:
            return []
        
        # Preprocess query
        query_terms = self.preprocess_text(query)
        if not query_terms:
            return []
        
        # Get synonyms for each query term (if NLTK available)
        synonyms_dict = {}
        if self.nltk_ready:
            for term in query_terms:
                synonyms_dict[term] = self.get_synonyms(term)
        
        # Calculate relevance scores for all chunks
        results = []
        for chunk in self.processed_chunks:
            score = self.calculate_relevance_score(chunk['text'], query_terms, synonyms_dict)
            if score > 0:
                results.append({
                    'chunk': chunk,
                    'score': score,
                    'matched_terms': self._get_matched_terms(chunk['text'], query_terms, synonyms_dict)
                })
        
        # Sort by relevance score (descending)
        results.sort(key=lambda x: x['score'], reverse=True)
        
        return results[:max_results]
    
    def _get_matched_terms(self, text: str, query_terms: List[str], 
                          synonyms_dict: Dict[str, Set[str]]) -> List[str]:
        """Get the terms that matched in the text"""
        matched = []
        text_lower = text.lower()
        
        for term in query_terms:
            if term.lower() in text_lower:
                matched.append(term)
            elif self.nltk_ready:
                for synonym in synonyms_dict.get(term, set()):
                    if synonym in text_lower:
                        matched.append(f"{term} (as {synonym})")
                        break
        
        return matched

class HybridSearchGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Hybrid Search for Tesseract JSON")
        self.root.geometry("1000x700")
        
        self.search_engine = HybridSearchEngine()
        self.current_file = None
        
        self.setup_ui()
        
        # Show initialization status
        if self.search_engine.nltk_ready:
            self.status_var.set("Ready - NLTK features enabled")
        else:
            self.status_var.set("Ready - Basic search mode (install NLTK for advanced features)")
    
    def setup_ui(self):
        """Setup the user interface"""
        # Main frame
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Configure grid weights
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        main_frame.rowconfigure(3, weight=1)
        
        # File selection
        ttk.Label(main_frame, text="Tesseract JSON File:").grid(row=0, column=0, sticky=tk.W, pady=(0, 5))
        
        file_frame = ttk.Frame(main_frame)
        file_frame.grid(row=0, column=1, sticky=(tk.W, tk.E), pady=(0, 5))
        file_frame.columnconfigure(0, weight=1)
        
        self.file_var = tk.StringVar()
        self.file_entry = ttk.Entry(file_frame, textvariable=self.file_var, state='readonly')
        self.file_entry.grid(row=0, column=0, sticky=(tk.W, tk.E), padx=(0, 5))
        
        self.browse_btn = ttk.Button(file_frame, text="Browse", command=self.browse_file)
        self.browse_btn.grid(row=0, column=1)
        
        # Search query
        ttk.Label(main_frame, text="Search Query:").grid(row=1, column=0, sticky=tk.W, pady=(10, 5))
        
        search_frame = ttk.Frame(main_frame)
        search_frame.grid(row=1, column=1, sticky=(tk.W, tk.E), pady=(10, 5))
        search_frame.columnconfigure(0, weight=1)
        
        self.query_var = tk.StringVar()
        self.query_entry = ttk.Entry(search_frame, textvariable=self.query_var)
        self.query_entry.grid(row=0, column=0, sticky=(tk.W, tk.E), padx=(0, 5))
        self.query_entry.bind('<Return>', lambda e: self.perform_search())
        
        self.search_btn = ttk.Button(search_frame, text="Search", command=self.perform_search)
        self.search_btn.grid(row=0, column=1)
        
        # Progress bar
        self.progress = ttk.Progressbar(main_frame, mode='indeterminate')
        self.progress.grid(row=2, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(10, 5))
        
        # Results area
        ttk.Label(main_frame, text="Search Results:").grid(row=3, column=0, sticky=(tk.W, tk.N), pady=(10, 5))
        
        # Results frame with scrollbar
        results_frame = ttk.Frame(main_frame)
        results_frame.grid(row=3, column=1, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(10, 0))
        results_frame.columnconfigure(0, weight=1)
        results_frame.rowconfigure(0, weight=1)
        
        self.results_text = scrolledtext.ScrolledText(results_frame, wrap=tk.WORD, height=20)
        self.results_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Status bar
        self.status_var = tk.StringVar()
        self.status_var.set("Initializing...")
        status_bar = ttk.Label(main_frame, textvariable=self.status_var, relief=tk.SUNKEN)
        status_bar.grid(row=4, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(10, 0))
    
    def browse_file(self):
        """Browse for Tesseract JSON file"""
        file_path = filedialog.askopenfilename(
            title="Select Tesseract JSON File",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        
        if file_path:
            self.file_var.set(file_path)
            self.current_file = file_path
            self.load_file()
    
    def load_file(self):
        """Load the selected Tesseract JSON file"""
        if not self.current_file:
            return
        
        def load_in_thread():
            self.progress.start()
            self.status_var.set("Loading file...")
            
            try:
                success = self.search_engine.load_tesseract_json(self.current_file)
                if success:
                    num_chunks = len(self.search_engine.processed_chunks)
                    self.status_var.set(f"File loaded successfully - {num_chunks} chunks processed")
                    self.results_text.delete(1.0, tk.END)
                    self.results_text.insert(tk.END, f"File loaded: {self.current_file}\n")
                    self.results_text.insert(tk.END, f"Processed {num_chunks} text chunks\n")
                    
                    if self.search_engine.nltk_ready:
                        self.results_text.insert(tk.END, "Advanced search with synonyms enabled\n")
                    else:
                        self.results_text.insert(tk.END, "Basic search mode (NLTK not available)\n")
                    
                    self.results_text.insert(tk.END, "Ready for search!\n\n")
                else:
                    self.status_var.set("Error loading file")
                    messagebox.showerror("Error", "Failed to load the JSON file")
            except Exception as e:
                self.status_var.set("Error loading file")
                messagebox.showerror("Error", f"Failed to load file: {str(e)}")
            finally:
                self.progress.stop()
        
        threading.Thread(target=load_in_thread, daemon=True).start()
    
    def perform_search(self):
        """Perform search on the loaded data"""
        if not self.search_engine.processed_chunks:
            messagebox.showwarning("Warning", "Please load a Tesseract JSON file first")
            return
        
        query = self.query_var.get().strip()
        if not query:
            messagebox.showwarning("Warning", "Please enter a search query")
            return
        
        def search_in_thread():
            self.progress.start()
            self.status_var.set("Searching...")
            
            try:
                results = self.search_engine.search(query, max_results=10)
                self.display_results(query, results)
                self.status_var.set(f"Search completed - {len(results)} results found")
            except Exception as e:
                self.status_var.set("Search error")
                messagebox.showerror("Error", f"Search failed: {str(e)}")
            finally:
                self.progress.stop()
        
        threading.Thread(target=search_in_thread, daemon=True).start()
    
    def display_results(self, query: str, results: List[Dict]):
        """Display search results"""
        self.results_text.delete(1.0, tk.END)
        
        if not results:
            self.results_text.insert(tk.END, f"No results found for query: '{query}'\n\n")
            self.results_text.insert(tk.END, "Try:\n")
            self.results_text.insert(tk.END, "- Different keywords\n")
            self.results_text.insert(tk.END, "- Synonyms or related terms\n")
            self.results_text.insert(tk.END, "- Broader search terms\n")
            return
        
        self.results_text.insert(tk.END, f"Search Results for: '{query}'\n")
        self.results_text.insert(tk.END, f"Found {len(results)} relevant chunks\n")
        
        if self.search_engine.nltk_ready:
            self.results_text.insert(tk.END, "(Including synonym matching)\n")
        else:
            self.results_text.insert(tk.END, "(Basic search mode)\n")
            
        self.results_text.insert(tk.END, "=" * 60 + "\n\n")
        
        for i, result in enumerate(results, 1):
            chunk = result['chunk']
            score = result['score']
            matched_terms = result['matched_terms']
            
            self.results_text.insert(tk.END, f"Result {i} (Relevance: {score:.2f})\n")
            self.results_text.insert(tk.END, f"Chunk ID: {chunk['id']}\n")
            if matched_terms:
                self.results_text.insert(tk.END, f"Matched Terms: {', '.join(matched_terms)}\n")
            self.results_text.insert(tk.END, "-" * 40 + "\n")
            
            # Display text content (truncated if too long)
            text_content = chunk['text']
            if len(text_content) > 500:
                text_content = text_content[:500] + "..."
            
            self.results_text.insert(tk.END, f"Content:\n{text_content}\n")
            self.results_text.insert(tk.END, "\n" + "=" * 60 + "\n\n")

def main():
    """Main function to run the application"""
    print("Starting Hybrid Search Application...")
    
    # Setup NLTK in background if available
    if NLTK_AVAILABLE:
        setup_nltk()
    
    # Start GUI
    root = tk.Tk()
    app = HybridSearchGUI(root)
    
    print("GUI started. You can now use the application.")
    root.mainloop()

if __name__ == "__main__":
    main()
