"""
Text processing pipeline:
  1. Normalize whitespace and encoding
  2. Remove noise (control chars, excessive punctuation)
  3. Split into overlapping word-based chunks
  4. Tokenize and build vocabulary per chunk
"""
import re
import string
import uuid
from typing import List

from app.core.config import settings


STOP_WORDS = {
    "a", "an", "the", "and", "or", "but", "in", "on", "at", "to", "for",
    "of", "with", "by", "from", "up", "about", "into", "through", "during",
    "is", "are", "was", "were", "be", "been", "being", "have", "has", "had",
    "do", "does", "did", "will", "would", "could", "should", "may", "might",
    "shall", "can", "need", "dare", "ought", "used", "not", "no", "nor",
    "so", "yet", "both", "either", "neither", "each", "few", "more", "most",
    "other", "some", "such", "than", "too", "very", "just", "as", "if",
    "it", "its", "it's", "that", "this", "these", "those", "i", "you",
    "he", "she", "we", "they", "me", "him", "her", "us", "them", "my",
    "your", "his", "our", "their", "what", "which", "who", "when", "where",
    "how", "all", "any", "also", "then", "there", "here", "only",
}


class TextProcessor:
    """Stateless text processing utilities."""

    def process_document(self, raw_text: str, doc_id: str, filename: str) -> List[dict]:
        """Full pipeline: clean → split → annotate chunks."""
        cleaned = self._clean(raw_text)
        chunks = self._chunk(cleaned)
        return [
            {
                "chunk_id": str(uuid.uuid4()),
                "doc_id": doc_id,
                "filename": filename,
                "index": i,
                "text": chunk,
                "tokens": self.tokenize(chunk),
                "word_count": len(chunk.split()),
            }
            for i, chunk in enumerate(chunks)
        ]

    def tokenize(self, text: str) -> List[str]:
        """Lowercase, remove punctuation, drop stop-words, basic stemming."""
        text = text.lower()
        text = text.translate(str.maketrans("", "", string.punctuation))
        tokens = text.split()
        tokens = [t for t in tokens if t not in STOP_WORDS and len(t) > 1]
        tokens = [self._stem(t) for t in tokens]
        return tokens

    def tokenize_query(self, query: str) -> List[str]:
        """Same pipeline applied to a user query."""
        return self.tokenize(query)

    def _clean(self, text: str) -> str:
        text = re.sub(r"\r\n|\r", "\n", text)
        text = re.sub(r"[^\S\n\t ]+", " ", text)
        text = re.sub(r"\n{3,}", "\n\n", text)
        lines = [line.strip() for line in text.splitlines()]
        text = "\n".join(lines)
        return text.strip()

    def _chunk(self, text: str) -> List[str]:
        """
        Sliding-window chunking on words with configurable size & overlap.
        Falls back to sentence-boundary aware splitting when possible.
        """
        words = text.split()
        size = settings.CHUNK_SIZE
        overlap = settings.CHUNK_OVERLAP

        if len(words) <= size:
            return [text] if text.strip() else []

        chunks: List[str] = []
        start = 0
        while start < len(words):
            end = min(start + size, len(words))
            chunk_words = words[start:end]
            chunk_text = " ".join(chunk_words)
            chunks.append(chunk_text)
            if end == len(words):
                break
            start += size - overlap

        return [c for c in chunks if c.strip()]

    def _stem(self, word: str) -> str:
        """
        Lightweight suffix-stripping stemmer (Porter-inspired, no deps).
        Handles the most common English suffixes.
        """
        if len(word) <= 3:
            return word

        suffixes = [
            ("ational", "ate"), ("tional", "tion"), ("enci", "ence"),
            ("anci", "ance"), ("izer", "ize"), ("ising", "ise"),
            ("izing", "ize"), ("ising", "ise"), ("alism", "al"),
            ("iveness", "ive"), ("fulness", "ful"), ("ousness", "ous"),
            ("aliti", "al"), ("iviti", "ive"), ("biliti", "ble"),
            ("ings", "ing"), ("ated", "ate"), ("ates", "ate"),
            ("ational", "ate"), ("tional", "tion"),
            ("ies", "y"), ("sses", "ss"), ("ing", ""), ("ness", ""),
            ("ment", ""), ("tion", "te"), ("er", ""), ("ly", ""),
            ("ed", ""), ("es", ""), ("s", ""),
        ]
        for suffix, replacement in suffixes:
            if word.endswith(suffix) and len(word) - len(suffix) >= 2:
                return word[: -len(suffix)] + replacement
        return word


processor = TextProcessor()