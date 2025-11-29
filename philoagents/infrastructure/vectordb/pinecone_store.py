"""
Pinecone vector store for personality RAG.
"""

from typing import Optional
from dataclasses import dataclass

from pinecone import Pinecone, ServerlessSpec
from sentence_transformers import SentenceTransformer

from philoagents.config import settings


@dataclass
class RAGResult:
    """A single RAG retrieval result."""
    text: str
    source: str
    personality_id: str
    score: float
    metadata: dict


class PineconeStore:
    """Pinecone vector store for personality knowledge."""
    
    def __init__(
        self,
        api_key: str = None,
        index_name: str = None,
        embedding_model: str = None,
    ):
        self.api_key = api_key or settings.pinecone_api_key
        self.index_name = index_name or settings.pinecone_index_name
        self.embedding_model_name = embedding_model or settings.embedding_model
        
        self._pc = None
        self._index = None
        self._embedder = None
    
    @property
    def pc(self) -> Pinecone:
        """Lazy-load Pinecone client."""
        if self._pc is None:
            self._pc = Pinecone(api_key=self.api_key)
        return self._pc
    
    @property
    def index(self):
        """Lazy-load Pinecone index."""
        if self._index is None:
            # Check if index exists, create if not
            if self.index_name not in self.pc.list_indexes().names():
                self.pc.create_index(
                    name=self.index_name,
                    dimension=settings.embedding_dimension,
                    metric="cosine",
                    spec=ServerlessSpec(
                        cloud="aws",
                        region=settings.pinecone_environment
                    )
                )
            self._index = self.pc.Index(self.index_name)
        return self._index
    
    @property
    def embedder(self) -> SentenceTransformer:
        """Lazy-load embedding model."""
        if self._embedder is None:
            self._embedder = SentenceTransformer(self.embedding_model_name)
        return self._embedder
    
    def embed(self, text: str) -> list[float]:
        """Embed a single text."""
        return self.embedder.encode(text).tolist()
    
    def embed_batch(self, texts: list[str]) -> list[list[float]]:
        """Embed multiple texts."""
        return self.embedder.encode(texts).tolist()
    
    def upsert_chunks(
        self,
        personality_id: str,
        chunks: list[dict],
        batch_size: int = 100,
    ) -> int:
        """Upsert chunks for a personality into Pinecone."""
        vectors = []
        
        for i, chunk in enumerate(chunks):
            text = chunk.get("text", "")
            source = chunk.get("source", "unknown")
            
            embedding = self.embed(text)
            
            vectors.append({
                "id": f"{personality_id}_{source}_{i}",
                "values": embedding,
                "metadata": {
                    "personality_id": personality_id,
                    "source": source,
                    "text": text[:1000],  # Pinecone metadata limit
                    "chunk_id": i,
                    **{k: v for k, v in chunk.items() if k not in ("text", "source")}
                }
            })
        
        # Upsert in batches
        upserted = 0
        for i in range(0, len(vectors), batch_size):
            batch = vectors[i:i + batch_size]
            self.index.upsert(vectors=batch)
            upserted += len(batch)
        
        return upserted
    
    def query(
        self,
        personality_id: str,
        query_text: str,
        top_k: int = 5,
        filter_source: Optional[str] = None,
    ) -> list[RAGResult]:
        """Query for relevant chunks."""
        query_embedding = self.embed(query_text)
        
        # Build filter
        filter_dict = {"personality_id": {"$eq": personality_id}}
        if filter_source:
            filter_dict["source"] = {"$eq": filter_source}
        
        results = self.index.query(
            vector=query_embedding,
            top_k=top_k,
            filter=filter_dict,
            include_metadata=True,
        )
        
        rag_results = []
        for match in results.matches:
            metadata = match.metadata or {}
            rag_results.append(RAGResult(
                text=metadata.get("text", ""),
                source=metadata.get("source", "unknown"),
                personality_id=metadata.get("personality_id", personality_id),
                score=match.score,
                metadata=metadata,
            ))
        
        return rag_results
    
    def delete_personality(self, personality_id: str) -> bool:
        """Delete all vectors for a personality."""
        try:
            self.index.delete(
                filter={"personality_id": {"$eq": personality_id}}
            )
            return True
        except Exception:
            return False
    
    def get_stats(self) -> dict:
        """Get index statistics."""
        return self.index.describe_index_stats()

