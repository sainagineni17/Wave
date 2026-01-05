from openai import OpenAI
from typing import List, Tuple, Dict, Any
import logging
from .settings import settings

logger = logging.getLogger(__name__)


class LLMClient:
    """OpenAI LLM client for answer generation"""
    
    def __init__(self):
        self.client = None
        
    def _get_client(self):
        """Get or create OpenAI client"""
        if not self.client:
            if not settings.OPENAI_API_KEY:
                raise ValueError("OPENAI_API_KEY is not set")
            
            self.client = OpenAI(
                api_key=settings.OPENAI_API_KEY,
                base_url=settings.OPENAI_API_BASE
            )
        return self.client
    
    def generate_answer(
        self,
        query: str,
        contexts: List[Tuple[int, str, Dict[str, Any], float]]
    ) -> str:
        """
        Generate answer with citations using LLM
        
        Args:
            query: User query
            contexts: Retrieved contexts as (id, content, metadata, score) tuples
        
        Returns:
            Generated answer with citations
        """
        client = self._get_client()
        
        # Build context string with citation markers
        context_str = ""
        for idx, (doc_id, content, metadata, score) in enumerate(contexts, start=1):
            context_str += f"\n[{idx}] {content}\n"
        
        # Create prompt with citation enforcement
        system_prompt = """You are a helpful assistant that answers questions based on the provided context.

IMPORTANT RULES:
1. You MUST cite your sources using [1], [2], etc. corresponding to the context numbers
2. Every factual statement should have at least one citation
3. If the context doesn't contain enough information to answer the question, say so
4. Do not make up information that is not in the context
5. Be concise but complete in your answer

Example: "The capital of France is Paris [1]. It is known for the Eiffel Tower [2]."
"""
        
        user_prompt = f"""Context information:
{context_str}

Question: {query}

Please provide a well-cited answer based on the context above. Remember to use citations [1], [2], etc."""
        
        try:
            response = client.chat.completions.create(
                model=settings.LLM_MODEL,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=settings.LLM_TEMPERATURE,
                max_tokens=settings.LLM_MAX_TOKENS
            )
            
            answer = response.choices[0].message.content
            logger.info(f"Generated answer for query: {query[:50]}...")
            return answer
            
        except Exception as e:
            logger.error(f"LLM generation failed: {e}")
            raise


# Global LLM client instance
llm_client = LLMClient()
