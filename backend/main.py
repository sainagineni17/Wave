from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import logging
from contextlib import asynccontextmanager

from .models import QueryRequest, QueryResponse, Citation
from .database import db
from .retrieval import retriever
from .llm import llm_client
from .settings import settings

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context manager for startup and shutdown"""
    # Startup
    logger.info("Starting RAG API service...")
    try:
        db.connect()
        retriever.embedding_model.load()
        if settings.USE_RERANKER:
            retriever.reranker.load()
        logger.info("RAG API service started successfully")
    except Exception as e:
        logger.error(f"Failed to start service: {e}")
        raise
    
    yield
    
    # Shutdown
    logger.info("Shutting down RAG API service...")
    db.disconnect()
    logger.info("RAG API service shut down")


# Create FastAPI app
app = FastAPI(
    title="Wave RAG API",
    description="Retrieval-Augmented Generation API for Wave application",
    version="1.0.0",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS.split(",") if settings.CORS_ORIGINS != "*" else ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def root():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "Wave RAG API",
        "version": "1.0.0"
    }


@app.get("/health")
async def health():
    """Detailed health check endpoint"""
    try:
        # Check database connection
        conn = db.get_connection()
        with conn.cursor() as cur:
            cur.execute("SELECT 1")
        
        return {
            "status": "healthy",
            "database": "connected",
            "embedding_model": settings.EMBEDDING_MODEL,
            "llm_model": settings.LLM_MODEL,
            "reranker_enabled": settings.USE_RERANKER
        }
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        raise HTTPException(status_code=503, detail=f"Service unhealthy: {str(e)}")


@app.post("/query", response_model=QueryResponse)
async def query(request: QueryRequest):
    """
    Main RAG endpoint for querying with retrieval and generation
    
    Args:
        request: QueryRequest with query text, optional filters, and top_k
    
    Returns:
        QueryResponse with answer, citations, and contexts
    """
    try:
        logger.info(f"Received query: {request.query}")
        
        # Retrieve relevant documents
        results = retriever.retrieve(
            query=request.query,
            top_k=request.top_k or settings.DEFAULT_TOP_K,
            filters=request.filters
        )
        
        if not results:
            return QueryResponse(
                answer="I couldn't find any relevant information to answer your question.",
                citations=[],
                contexts=[]
            )
        
        # Generate answer with LLM
        answer = llm_client.generate_answer(request.query, results)
        
        # Build citations
        citations = [
            Citation(
                document_id=doc_id,
                content=content[:500],  # Truncate for response
                metadata=metadata,
                score=score
            )
            for doc_id, content, metadata, score in results
        ]
        
        # Extract contexts
        contexts = [content for _, content, _, _ in results]
        
        logger.info(f"Successfully processed query with {len(citations)} citations")
        
        return QueryResponse(
            answer=answer,
            citations=citations,
            contexts=contexts
        )
        
    except ValueError as e:
        logger.error(f"Configuration error: {e}")
        raise HTTPException(status_code=500, detail=f"Configuration error: {str(e)}")
    except Exception as e:
        logger.error(f"Query processing failed: {e}")
        raise HTTPException(status_code=500, detail=f"Query processing failed: {str(e)}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "backend.main:app",
        host=settings.API_HOST,
        port=settings.API_PORT,
        reload=True
    )
