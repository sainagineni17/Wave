"""
Ingestion script for loading sample documents into the RAG system.

This script demonstrates how to:
1. Connect to the database
2. Generate embeddings for documents
3. Insert documents with metadata using ON CONFLICT handling
"""

import sys
import os
from typing import List, Dict, Any

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.database import db
from backend.retrieval import retriever
from backend.settings import settings
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# Sample documents for demonstration
SAMPLE_DOCUMENTS = [
    {
        "content": "Wave is a social networking platform that allows users to share messages and connect with others in real-time. Users can join different chat rooms and participate in discussions.",
        "metadata": {"topic": "platform", "category": "general"}
    },
    {
        "content": "To use Wave, first enter your nickname on the login page. Then you can join existing chat rooms or create new ones. The platform supports real-time messaging using Firebase.",
        "metadata": {"topic": "usage", "category": "tutorial"}
    },
    {
        "content": "Wave uses Firebase for backend services including real-time database and authentication. The frontend is built with HTML, CSS, and JavaScript.",
        "metadata": {"topic": "technology", "category": "technical"}
    },
    {
        "content": "Chat rooms in Wave are organized by topics. Users can add new rooms using the #Add Room button. All rooms appear in the trending rooms section.",
        "metadata": {"topic": "features", "category": "general"}
    },
    {
        "content": "Wave's user interface is responsive and works on mobile devices. It uses Bootstrap for styling and jQuery for DOM manipulation.",
        "metadata": {"topic": "ui", "category": "technical"}
    },
    {
        "content": "The RAG (Retrieval-Augmented Generation) system in Wave allows users to query information and get AI-generated answers based on stored documents. It uses pgvector for semantic search.",
        "metadata": {"topic": "rag", "category": "technical"}
    },
    {
        "content": "Wave's RAG backend uses FastAPI for the API layer, Postgres with pgvector for vector storage, and OpenAI's GPT models for answer generation.",
        "metadata": {"topic": "rag", "category": "technical"}
    },
    {
        "content": "To improve search results, Wave's RAG system uses hybrid retrieval combining vector similarity search with full-text search. Results are optionally reranked for better relevance.",
        "metadata": {"topic": "rag", "category": "technical"}
    },
    {
        "content": "Citations in Wave's RAG responses ensure that every answer is backed by source documents. Users can verify information by checking the cited sources.",
        "metadata": {"topic": "rag", "category": "features"}
    },
    {
        "content": "Wave prioritizes user experience with a clean interface, fast response times, and reliable messaging. The platform is designed to be intuitive and easy to use.",
        "metadata": {"topic": "ux", "category": "general"}
    }
]


def ingest_documents(documents: List[Dict[str, Any]]) -> None:
    """
    Ingest documents into the database with embeddings
    
    Args:
        documents: List of documents with 'content' and 'metadata' fields
    """
    logger.info(f"Starting ingestion of {len(documents)} documents...")
    
    # Connect to database
    db.connect()
    
    # Load embedding model
    logger.info("Loading embedding model...")
    retriever.embedding_model.load()
    
    ingested_count = 0
    for idx, doc in enumerate(documents, start=1):
        try:
            content = doc["content"]
            metadata = doc.get("metadata", {})
            
            # Generate embedding
            logger.info(f"Processing document {idx}/{len(documents)}")
            embedding = retriever.embedding_model.encode(content)
            
            # Insert into database
            doc_id = db.insert_document(content, embedding, metadata)
            
            if doc_id:
                ingested_count += 1
                logger.info(f"Inserted document {doc_id}: {content[:50]}...")
            else:
                logger.warning(f"Document {idx} already exists, skipped")
                
        except Exception as e:
            logger.error(f"Failed to ingest document {idx}: {e}")
            continue
    
    logger.info(f"Ingestion complete! Successfully ingested {ingested_count}/{len(documents)} documents")
    
    # Disconnect
    db.disconnect()


def main():
    """Main ingestion function"""
    logger.info("=" * 60)
    logger.info("Wave RAG Document Ingestion")
    logger.info("=" * 60)
    logger.info(f"Database URL: {settings.DATABASE_URL}")
    logger.info(f"Embedding Model: {settings.EMBEDDING_MODEL}")
    logger.info("=" * 60)
    
    try:
        ingest_documents(SAMPLE_DOCUMENTS)
        logger.info("\n✓ Ingestion completed successfully!")
    except Exception as e:
        logger.error(f"\n✗ Ingestion failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
