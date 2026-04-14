"""
Answer generation: construct a coherent answer from retrieved chunks
WITHOUT any external AI API.

Strategy:
  1. Split each retrieved chunk into sentences
  2. Score each sentence against the query using token overlap ratio
  3. Pick top-N sentences (deduplicating near-identical ones)
  4. Order selected sentences to preserve reading flow
  5. Prepend a minimal synthesized lead sentence
  6. Attach source references

This simulates extractive QA (think classic reading comprehension systems)
using only standard library + the same tokenizer used for retrieval.
"""
import re
from typing import List, Tuple

from app.core.config import settings
from app.models.schemas import QuestionResponse, SourceReference
from app.services.processing import processor


class AnswerGenerator:

    def generate(
        self,
        question: str,
        chunks: List[dict],
        retrieval_method: str,
        cached: bool = False,
    ) -> QuestionResponse:
        if not chunks:
            return QuestionResponse(
                question=question,
                answer=(
                    "I could not find relevant information to answer your question. "
                    "Please upload documents related to this topic first."
                ),
                sources=[],
                retrieval_method=retrieval_method,
                cached=cached,
            )

        query_tokens = set(processor.tokenize_query(question))
        candidates = self._extract_sentence_candidates(chunks, query_tokens)
        selected = self._select_sentences(candidates, query_tokens)
        answer = self._compose_answer(question, selected)
        sources = self._build_sources(chunks)

        return QuestionResponse(
            question=question,
            answer=answer,
            sources=sources,
            retrieval_method=retrieval_method,
            cached=cached,
        )



    def _extract_sentence_candidates(
        self,
        chunks: List[dict],
        query_tokens: set,
    ) -> List[dict]:
        """
        Split chunks into sentences and score each against the query.
        Returns a flat list of (sentence, score, chunk_meta) dicts.
        """
        candidates = []
        for chunk in chunks:
            sentences = self._split_sentences(chunk["text"])
            for sent in sentences:
                sent = sent.strip()
                if len(sent.split()) < 4:
                    continue
                score = self._sentence_score(sent, query_tokens, chunk["score"])
                candidates.append(
                    {
                        "text": sent,
                        "score": score,
                        "chunk_index": chunk["index"],
                        "doc_id": chunk["doc_id"],
                        "filename": chunk["filename"],
                    }
                )
        candidates.sort(key=lambda x: x["score"], reverse=True)
        return candidates

    def _split_sentences(self, text: str) -> List[str]:
        """
        Heuristic sentence splitter (no NLTK needed).
        Handles common abbreviations to avoid false splits.
        """
        abbreviations = [
            "mr", "mrs", "dr", "prof", "sr", "jr", "vs", "etc",
            "e.g", "i.e", "fig", "no", "vol", "pp",
        ]
        protected = text
        for abbr in abbreviations:
            protected = re.sub(
                rf"\b({abbr})\.",
                r"\1<DOT>",
                protected,
                flags=re.IGNORECASE,
            )


        sentences = re.split(r"(?<=[.!?])\s+(?=[A-Z\"])", protected)
        return [s.replace("<DOT>", ".") for s in sentences if s.strip()]

    def _sentence_score(
        self,
        sentence: str,
        query_tokens: set,
        chunk_score: float,
    ) -> float:
        """
        Combine:
          - Token overlap ratio (Jaccard-like)
          - BM25 chunk score inheritance (parent chunk relevance)
          - Sentence position bonus (first sentences often contain key info)
        """
        sent_tokens = set(processor.tokenize(sentence))
        if not sent_tokens:
            return 0.0

        overlap = len(query_tokens & sent_tokens)
        union = len(query_tokens | sent_tokens)
        jaccard = overlap / union if union > 0 else 0.0


        norm_chunk = min(chunk_score / 10.0, 1.0)
        return 0.6 * jaccard + 0.4 * norm_chunk



    def _select_sentences(
        self,
        candidates: List[dict],
        query_tokens: set,
    ) -> List[dict]:
        """
        Greedy selection with near-duplicate filtering.
        Two sentences are "near-duplicate" if their token overlap > 0.7.
        """
        selected = []
        seen_token_sets = []

        for cand in candidates:
            if len(selected) >= settings.TOP_K_SENTENCES:
                break
            tokens = set(processor.tokenize(cand["text"]))
            if self._is_duplicate(tokens, seen_token_sets):
                continue
            selected.append(cand)
            seen_token_sets.append(tokens)


        selected.sort(key=lambda x: (x["doc_id"], x["chunk_index"]))
        return selected

    def _is_duplicate(self, tokens: set, seen: List[set]) -> bool:
        for s in seen:
            union = s | tokens
            if not union:
                continue
            iou = len(s & tokens) / len(union)
            if iou > 0.7:
                return True
        return False


    def _compose_answer(self, question: str, sentences: List[dict]) -> str:
        if not sentences:
            return (
                "The retrieved documents do not contain a specific answer "
                "to your question."
            )

        parts = [s["text"] for s in sentences]

        normalized = []
        for part in parts:
            part = part.strip()
            if part and part[-1] not in ".!?":
                part += "."
            normalized.append(part)

        body = " ".join(normalized)
        return body



    def _build_sources(self, chunks: List[dict]) -> List[SourceReference]:
        seen = set()
        sources = []
        for chunk in chunks:
            key = (chunk["doc_id"], chunk["index"])
            if key in seen:
                continue
            seen.add(key)
            sources.append(
                SourceReference(
                    doc_id=chunk["doc_id"],
                    filename=chunk["filename"],
                    chunk_index=chunk["index"],
                    chunk_text=chunk["text"][:300] + (
                        "..." if len(chunk["text"]) > 300 else ""
                    ),
                    score=chunk["score"],
                )
            )
        return sources


answer_generator = AnswerGenerator()