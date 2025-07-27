import json
import argparse
import re
from typing import List, Dict, Optional

import spacy
from transformers import T5ForConditionalGeneration, T5Tokenizer
from sentence_transformers import SentenceTransformer, util

# Load models
nlp = spacy.load("en_core_web_sm")
t5_tokenizer = T5Tokenizer.from_pretrained("t5-small")
t5_model = T5ForConditionalGeneration.from_pretrained("t5-small")
embedder = SentenceTransformer("all-MiniLM-L6-v2")


class NLPFormatter:
    def __init__(self, source_pdf: Optional[str] = None):
        self.source_pdf = source_pdf or "source.pdf"

    def load_tesseract_json(self, json_path: str) -> str:
        with open(json_path, "r", encoding="utf-8") as f:
            return json.load(f).get("content", "")

    def split_by_pages(self, full_text: str) -> Dict[int, str]:
        pattern = r'Page\s+(\d+):(.*?)(?=Page\s+\d+:|$)'
        found = re.findall(pattern, full_text, re.DOTALL)
        return {int(pnum): text.strip() for pnum, text in found} or {1: full_text}

    def is_heading(self, line: str) -> bool:
        """Rule-based heading detection using spaCy features."""
        if not line or len(line.split()) > 10:
            return False
        if line.isupper() and 3 <= len(line.split()) <= 7:
            return True
        doc = nlp(line)
        if doc[0].pos_ in {"PROPN","NOUN"} and (line.endswith(":") or line.endswith("-")):
            return True
        return False

    def segment_sentences(self, text: str) -> List[str]:
        return [sent.text.strip() for sent in nlp(text).sents if sent.text.strip()]

    def suggest_title(self, text: str) -> str:
        input_text = "summarize: " + (text[:512])
        input_ids = t5_tokenizer.encode(input_text, return_tensors="pt", max_length=512, truncation=True)
        summary_ids = t5_model.generate(input_ids, max_length=15, num_beams=4, early_stopping=True)
        return t5_tokenizer.decode(summary_ids[0], skip_special_tokens=True)

    def semantic_grouping(self, sentences: List[str], threshold: float = 0.7) -> List[List[str]]:
        embeddings = embedder.encode(sentences, convert_to_tensor=True)
        clusters = []
        used = set()
        for i, sent in enumerate(sentences):
            if i in used:
                continue
            cluster = [sent]
            used.add(i)
            for j in range(i + 1, len(sentences)):
                if j not in used and util.pytorch_cos_sim(embeddings[i], embeddings[j]) > threshold:
                    cluster.append(sentences[j])
                    used.add(j)
            clusters.append(cluster)
        return clusters

    def format_page(self, page_text: str, page_num: int) -> List[Dict]:
        lines = [ln for ln in page_text.split("\n") if ln.strip()]
        headings = [ln for ln in lines if self.is_heading(ln)]
        sentences = self.segment_sentences(page_text)
        groups = self.semantic_grouping(sentences)

        output = []
        for group in groups:
            chunk_text = " ".join(group)
            title = self.suggest_title(chunk_text)
            output.append({
                "tag": title,
                "content": [{"text": chunk_text, "page_number": page_num}]
            })
        return output

    def process(self, tesseract_json_path: str) -> Dict:
        full_text = self.load_tesseract_json(tesseract_json_path)
        pages = self.split_by_pages(full_text)
        chunks = []
        for pg_num, txt in pages.items():
            pg_chunks = self.format_page(txt, pg_num)
            chunks.extend(pg_chunks)
        return {
            "success": True,
            "chunks": chunks,
            "filename": self.source_pdf,
            "type": "pdf"
        }


def main():
    parser = argparse.ArgumentParser(description="NLP-powered Tesseract -> structured JSON formatter")
    parser.add_argument("json_input", help="Path to Tesseract JSON")
    parser.add_argument("--source-pdf", help="Original PDF filename", default=None)
    parser.add_argument("--output", "-o", help="Output JSON path", default="output_structured.json")
    args = parser.parse_args()

    formatter = NLPFormatter(source_pdf=args.source_pdf)
    structured = formatter.process(args.json_input)

    with open(args.output, "w", encoding="utf-8") as outf:
        json.dump(structured, outf, indent=2, ensure_ascii=False)
    print(f"✅ Structured JSON written to {args.output}")


if __name__ == "__main__":
    main()
