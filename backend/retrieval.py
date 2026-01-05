from sentence_transformers import SentenceTransformer
from typing import List, Dict, Any, Optional, Tuple
import logging
from .database import db
from .settings import settings

logger = logging.getLogger(__name__)


class EmbeddingModel:
    """Wrapper for embedding model"""
    
    def __init__(self):
        self.model = None
        
    def load(self):
        """Load the embedding model"""
        if not self.model:
            logger.info(f"Loading embedding model: {settings.EMBEDDING_MODEL}")
            self.model = SentenceTransformer(settings.EMBEDDING_MODEL)
            logger.info("Embedding model loaded successfully")
    
    def encode(self, text: str) -> List[float]:
        """Generate embedding for text"""
        if not self.model:
            self.load()
        embedding = self.model.encode(text, normalize_embeddings=True)
        return embedding.tolist()


class Reranker:
    """Optional reranker for improving retrieval results"""
    
    def __init__(self):
        self.model = None
        
    def load(self):
        """Load the reranker model"""
        if settings.USE_RERANKER and not self.model:
            try:
                from FlagEmbedding import FlagReranker
                logger.info(f"Loading reranker model: {settings.RERANKER_MODEL}")
                self.model = FlagReranker(settings.RERANKER_MODEL, use_fp16=True)
                logger.info("Reranker model loaded successfully")
            except Exception as e:
                logger.warning(f"Failed to load reranker: {e}")
                self.model = None
    
    def rerank(
        self, 
        query: str, 
        documents: List[Tuple[int, str, Dict[str, Any], float]]
    ) -> List[Tuple[int, str, Dict[str, Any], float]]:
        """Rerank documents based on query relevance"""
        if not self.model:
            return documents
        
        try:
            # Prepare pairs for reranking
            pairs = [[query, doc[1]] for doc in documents]
            scores = self.model.compute_score(pairs)
            
            # Convert single score to list if needed
            if not isinstance(scores, list):
                scores = [scores]
            
            # Combine original documents with new scores
            reranked = [
                (doc[0], doc[1], doc[2], float(score))
                for doc, score in zip(documents, scores)
            ]
            
            # Sort by new scores
            reranked.sort(key=lambda x: x[3], reverse=True)
            return reranked
        except Exception as e:
            logger.error(f"Reranking failed: {e}")
            return documents


class HybridRetriever:
    """Hybrid retrieval combining vector and text search"""
    
    def __init__(self):
        self.embedding_model = EmbeddingModel()
        self.reranker = Reranker()
        
    def retrieve(
        self,
        query: str,
        top_k: int = None,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[Tuple[int, str, Dict[str, Any], float]]:
        """
        Perform hybrid retrieval combining vector and text search
        
        Returns: List of (id, content, metadata, score) tuples
        """
        top_k = top_k or settings.DEFAULT_TOP_K
        
        # Generate query embedding
        query_embedding = self.embedding_model.encode(query)
        
        # Perform vector search
        vector_results = db.vector_search(query_embedding, top_k * 2, filters)
        
        # Perform text search
        try:
            text_results = db.text_search(query, top_k * 2, filters)
        except Exception as e:
            logger.warning(f"Text search failed, using vector search only: {e}")
            text_results = []
        
        # Combine results using reciprocal rank fusion
        combined = self._reciprocal_rank_fusion(vector_results, text_results)
        
        # Take top_k results
        combined = combined[:top_k * 2]
        
        # Apply reranker if enabled
        if settings.USE_RERANKER:
            self.reranker.load()
            combined = self.reranker.rerank(query, combined)
        
        # Return final top_k results
        return combined[:top_k]
    
    def _reciprocal_rank_fusion(
        self,
        vector_results: List[Tuple[int, str, Dict[str, Any], float]],
        text_results: List[Tuple[int, str, Dict[str, Any], float]],
        k: int = 60
    ) -> List[Tuple[int, str, Dict[str, Any], float]]:
        """
        Combine results from multiple retrievers using reciprocal rank fusion
        
        Args:
            vector_results: Results from vector search
            text_results: Results from text search
            k: Constant for RRF (default 60)
        
        Returns: Fused and sorted results
        """
        # Create a dictionary to store scores
        doc_scores: Dict[int, Tuple[str, Dict[str, Any], float]] = {}
        
        # Add vector search scores
        for rank, (doc_id, content, metadata, score) in enumerate(vector_results):
            rrf_score = 1.0 / (k + rank + 1)
            if doc_id not in doc_scores:
                doc_scores[doc_id] = (content, metadata, 0.0)
            doc_scores[doc_id] = (
                content, 
                metadata, 
                doc_scores[doc_id][2] + rrf_score * settings.HYBRID_SEARCH_WEIGHT
            )
        
        # Add text search scores
        for rank, (doc_id, content, metadata, score) in enumerate(text_results):
            rrf_score = 1.0 / (k + rank + 1)
            if doc_id not in doc_scores:
                doc_scores[doc_id] = (content, metadata, 0.0)
            doc_scores[doc_id] = (
                content,
                metadata,
                doc_scores[doc_id][2] + rrf_score * (1 - settings.HYBRID_SEARCH_WEIGHT)
            )
        
        # Convert back to list and sort by score
        combined = [
            (doc_id, content, metadata, score)
            for doc_id, (content, metadata, score) in doc_scores.items()
        ]
        combined.sort(key=lambda x: x[3], reverse=True)
        
        return combined


# Global retriever instance
retriever = HybridRetriever()
