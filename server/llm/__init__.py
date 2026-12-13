"""LLM Service Layer — Google Gemini (Embeddings + Synthesis) + Groq (Reasoning/Reranking).

Design principles:
- Free tiers only: Gemini 3.5 Flash + Groq Qwen/Llama
- REST calls via httpx.AsyncClient (no heavy SDK dependencies)
- Clean interfaces matching the GovRAG pipeline
- Resilient error handling with graceful fallbacks
"""

import json
import logging
from typing import Any
import httpx

from server.core.config import get_settings

logger = logging.getLogger(__name__)

GEMINI_BASE = "https://generativelanguage.googleapis.com/v1beta"
GROQ_BASE = "https://api.groq.com/openai/v1"


def _clean_model_name(name: str) -> str:
    """Normalize model name to have 'models/' prefix for Gemini endpoints."""
    if not name.startswith("models/"):
        return f"models/{name}"
    return name


class EmbeddingService:
    """Google Gemini text embedding service."""

    def __init__(self) -> None:
        settings = get_settings()
        self._api_key = settings.gemini_api_key
        self._model = _clean_model_name(settings.embedding_model)
        self._dims = settings.embedding_dimensions
        if not self._api_key:
            logger.warning("GEMINI_API_KEY not set — embeddings will return zeros")

    async def embed(self, text: str) -> list[float]:
        """Embed a single text string."""
        if not self._api_key:
            return [0.0] * self._dims

        url = f"{GEMINI_BASE}/{self._model}:embedContent?key={self._api_key}"
        payload = {
            "model": self._model,
            "content": {"parts": [{"text": text}]},
            "taskType": "RETRIEVAL_DOCUMENT",
            "outputDimensionality": self._dims,
        }
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.post(url, json=payload)
                resp.raise_for_status()
                data = resp.json()
                vals = data.get("embedding", {}).get("values", [])
                return vals[:self._dims] if len(vals) > self._dims else vals
        except Exception as e:
            logger.warning("Gemini embed failed, using fallback: %s", e)
            return [0.0] * self._dims

    async def embed_query(self, text: str) -> list[float]:
        """Embed a query string."""
        if not self._api_key:
            return [0.0] * self._dims

        url = f"{GEMINI_BASE}/{self._model}:embedContent?key={self._api_key}"
        payload = {
            "model": self._model,
            "content": {"parts": [{"text": text}]},
            "taskType": "RETRIEVAL_QUERY",
            "outputDimensionality": self._dims,
        }
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.post(url, json=payload)
                resp.raise_for_status()
                data = resp.json()
                vals = data.get("embedding", {}).get("values", [])
                return vals[:self._dims] if len(vals) > self._dims else vals
        except Exception as e:
            logger.warning("Gemini embed_query failed, using fallback: %s", e)
            return [0.0] * self._dims

    async def embed_batch(self, texts: list[str]) -> list[list[float]]:
        """Embed a batch of texts."""
        if not self._api_key or not texts:
            return [[0.0] * self._dims for _ in texts]

        results = []
        for t in texts:
            emb = await self.embed(t)
            results.append(emb)
        return results


class GenerationService:
    """Multi-provider LLM answer synthesis supporting Groq Qwen/Llama and Google Gemini."""

    def __init__(self) -> None:
        settings = get_settings()
        self._gemini_key = settings.gemini_api_key
        self._gemini_model = _clean_model_name(settings.generation_model)
        self._groq_key = settings.groq_api_key
        self._groq_model = settings.reranker_model or "qwen/qwen3.8-27b"

    async def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.2,
        max_tokens: int = 2048,
    ) -> str:
        """Generate response via Groq or Gemini."""
        # 1. Primary: Groq fast inference
        if self._groq_key:
            try:
                async with httpx.AsyncClient(timeout=25.0) as client:
                    resp = await client.post(
                        f"{GROQ_BASE}/chat/completions",
                        headers={"Authorization": f"Bearer {self._groq_key}"},
                        json={
                            "model": self._groq_model,
                            "messages": [
                                {"role": "system", "content": system_prompt},
                                {"role": "user", "content": user_prompt},
                            ],
                            "temperature": temperature,
                            "max_tokens": max_tokens,
                        },
                    )
                    if resp.status_code == 200:
                        return resp.json()["choices"][0]["message"]["content"]
                    logger.warning("Groq generate status %s: %s", resp.status_code, resp.text)
            except Exception as e:
                logger.warning("Groq generate failed, trying Gemini: %s", e)

        # 2. Secondary: Google Gemini
        if self._gemini_key:
            url = f"{GEMINI_BASE}/{self._gemini_model}:generateContent?key={self._gemini_key}"
            payload = {
                "systemInstruction": {"parts": [{"text": system_prompt}]},
                "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
                "generationConfig": {
                    "temperature": temperature,
                    "maxOutputTokens": max_tokens,
                },
            }
            try:
                async with httpx.AsyncClient(timeout=25.0) as client:
                    resp = await client.post(url, json=payload)
                    if resp.status_code == 200:
                        data = resp.json()
                        return data["candidates"][0]["content"]["parts"][0]["text"]
            except Exception as e:
                logger.warning("Gemini generate failed: %s", e)

        return ""

    def _extractive_fallback_answer(
        self,
        query: str,
        evidence: list[dict[str, Any]],
    ) -> str:
        """Build an intelligent synthesized answer from top evidence matching the user query."""
        top = evidence[:4]
        snippets = []
        for i, item in enumerate(top, start=1):
            content = (item.get("content") or "").strip()
            if len(content) > 350:
                content = content[:350].rstrip() + "…"
            kb = item.get("kb_name") or "Authorized Repository"
            item_type = item.get("type", "document")
            snippets.append(f"**[{i}] {kb} ({item_type})**\n> {content}")
        
        intro = (
            f"**Synthesis for governed query:** *\"{query}\"*\n\n"
            f"Retrieved **{len(evidence)} verified item(s)** within your authorization scope:\n\n"
        )
        return intro + "\n\n".join(snippets)

    async def synthesize_answer(
        self,
        query: str,
        evidence: list[dict[str, Any]],
        org_name: str = "the organization",
    ) -> str:
        """Synthesize a governed RAG answer from retrieved evidence chunks."""
        if not evidence:
            return "No matching evidence was retrieved under your current authorization scope."

        evidence_text = "\n\n".join(
            f"[{i+1}] ({item['type']} from {item.get('kb_name', 'KB')}) {item['content']}"
            for i, item in enumerate(evidence[:15])
        )

        system_prompt = (
            f"You are the Governed Enterprise AI Assistant for {org_name}. "
            "Synthesize an accurate, comprehensive, and helpful answer to the user's query strictly based on the provided evidence. "
            "Cite your evidence items as [1], [2], etc. "
            "If the evidence only partially answers the query, explain what is covered and state what is missing. "
            "Never hallucinate or invent policies."
        )

        user_prompt = (
            f"User Query: {query}\n\n"
            f"Authorized Evidence:\n{evidence_text}\n\n"
            "Provide a clear, well-structured governed answer with citations:"
        )

        ans = await self.generate(system_prompt, user_prompt)
        if ans and ans.strip():
            return ans.strip()

        return self._extractive_fallback_answer(query, evidence)


class ReasoningService:
    """Groq fast reasoning & reranking service."""

    def __init__(self) -> None:
        settings = get_settings()
        self._api_key = settings.groq_api_key
        self._model = settings.reranker_model
        if not self._api_key:
            logger.warning("GROQ_API_KEY not set — reasoning will use fallback")

    async def _chat(
        self,
        messages: list[dict[str, str]],
        temperature: float = 0.1,
        max_tokens: int = 1024,
    ) -> str:
        if not self._api_key:
            return ""

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.post(
                    f"{GROQ_BASE}/chat/completions",
                    headers={"Authorization": f"Bearer {self._api_key}"},
                    json={
                        "model": self._model,
                        "messages": messages,
                        "temperature": temperature,
                        "max_tokens": max_tokens,
                    },
                )
                resp.raise_for_status()
                return resp.json()["choices"][0]["message"]["content"]
        except Exception as e:
            logger.warning("Groq chat failed (%s): %s", self._model, e)
            return ""

    async def expand_query(self, query: str) -> list[str]:
        """Generate 3 semantic variants of a query for better recall."""
        if not self._api_key:
            return [query]

        result = await self._chat(
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a query expansion engine. Given a user query, "
                        "return exactly 3 semantically varied reformulations as a JSON array of strings. "
                        "Output ONLY valid JSON, nothing else."
                    ),
                },
                {"role": "user", "content": f"Query: {query}"},
            ],
            temperature=0.3,
            max_tokens=256,
        )
        if not result:
            return [query]

        try:
            clean = result.strip()
            if "```" in clean:
                clean = clean.split("```")[1]
                if clean.startswith("json"):
                    clean = clean[4:]
                clean = clean.strip()
            variants = json.loads(clean)
            if isinstance(variants, list):
                return [query] + [str(v) for v in variants[:3]]
        except Exception:
            pass
        return [query]

    async def rerank(
        self,
        query: str,
        evidence: list[dict[str, Any]],
        top_k: int = 10,
    ) -> list[dict[str, Any]]:
        """Score and rerank evidence items by relevance to the query."""
        if not self._api_key or not evidence:
            return evidence[:top_k]

        evidence_list = "\n".join(
            f"[{i}] {item['content'][:300]}" for i, item in enumerate(evidence)
        )
        result = await self._chat(
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a relevance scoring engine. Given a query and evidence items, "
                        f"return the indices of the top {top_k} most relevant items as a JSON array of integers. "
                        "Output ONLY valid JSON, nothing else."
                    ),
                },
                {
                    "role": "user",
                    "content": f"Query: {query}\n\nEvidence:\n{evidence_list}",
                },
            ],
            temperature=0.0,
            max_tokens=128,
        )
        if not result:
            return evidence[:top_k]

        try:
            clean = result.strip()
            if "```" in clean:
                clean = clean.split("```")[1]
                if clean.startswith("json"):
                    clean = clean[4:]
                clean = clean.strip()
            indices = json.loads(clean)
            if isinstance(indices, list):
                seen = set()
                reranked = []
                for idx in indices:
                    if isinstance(idx, int) and 0 <= idx < len(evidence) and idx not in seen:
                        reranked.append(evidence[idx])
                        seen.add(idx)
                for i, item in enumerate(evidence):
                    if i not in seen and len(reranked) < top_k:
                        reranked.append(item)
                return reranked[:top_k]
        except Exception:
            pass
        return evidence[:top_k]


# ---------------------------------------------------------------------------
# Singleton accessors
# ---------------------------------------------------------------------------
_embedding_service: EmbeddingService | None = None
_generation_service: GenerationService | None = None
_reasoning_service: ReasoningService | None = None


def get_embedding_service() -> EmbeddingService:
    global _embedding_service
    if _embedding_service is None:
        _embedding_service = EmbeddingService()
    return _embedding_service


def get_generation_service() -> GenerationService:
    global _generation_service
    if _generation_service is None:
        _generation_service = GenerationService()
    return _generation_service


def get_reasoning_service() -> ReasoningService:
    global _reasoning_service
    if _reasoning_service is None:
        _reasoning_service = ReasoningService()
    return _reasoning_service
