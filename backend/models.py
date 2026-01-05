from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any


class QueryRequest(BaseModel):
    """Request model for /query endpoint"""
    query: str = Field(..., description="User query text")
    filters: Optional[Dict[str, Any]] = Field(default=None, description="Optional metadata filters")
    top_k: Optional[int] = Field(default=None, description="Number of documents to retrieve")


class Citation(BaseModel):
    """Citation information for a retrieved document"""
    document_id: int
    content: str
    metadata: Dict[str, Any]
    score: float


class QueryResponse(BaseModel):
    """Response model for /query endpoint"""
    answer: str = Field(..., description="Generated answer with citations")
    citations: List[Citation] = Field(..., description="Source documents used")
    contexts: List[str] = Field(..., description="Retrieved context texts")
