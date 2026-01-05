import psycopg2
from psycopg2.extras import Json, RealDictCursor
from pgvector.psycopg2 import register_vector
from typing import List, Dict, Any, Optional, Tuple
import logging
from .settings import settings

logger = logging.getLogger(__name__)


class Database:
    """Database connection and operations handler"""
    
    def __init__(self):
        self.connection = None
        
    def connect(self):
        """Establish database connection"""
        try:
            self.connection = psycopg2.connect(settings.DATABASE_URL)
            register_vector(self.connection)
            logger.info("Database connection established")
        except Exception as e:
            logger.error(f"Failed to connect to database: {e}")
            raise
    
    def disconnect(self):
        """Close database connection"""
        if self.connection:
            self.connection.close()
            logger.info("Database connection closed")
    
    def get_connection(self):
        """Get database connection, creating if needed"""
        if not self.connection or self.connection.closed:
            self.connect()
        return self.connection
    
    def insert_document(
        self, 
        content: str, 
        embedding: List[float], 
        metadata: Dict[str, Any] = None
    ) -> int:
        """Insert a document with embedding and metadata"""
        conn = self.get_connection()
        metadata = metadata or {}
        
        try:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO documents (content, embedding, metadata)
                    VALUES (%s, %s, %s)
                    ON CONFLICT DO NOTHING
                    RETURNING id
                    """,
                    (content, embedding, Json(metadata))
                )
                result = cur.fetchone()
                conn.commit()
                return result[0] if result else None
        except Exception as e:
            conn.rollback()
            logger.error(f"Failed to insert document: {e}")
            raise
    
    def upsert_document(
        self,
        content: str,
        embedding: List[float],
        metadata: Dict[str, Any] = None,
        doc_id: Optional[int] = None
    ) -> int:
        """Insert or update a document"""
        conn = self.get_connection()
        metadata = metadata or {}
        
        try:
            with conn.cursor() as cur:
                if doc_id:
                    cur.execute(
                        """
                        INSERT INTO documents (id, content, embedding, metadata)
                        VALUES (%s, %s, %s, %s)
                        ON CONFLICT (id) DO UPDATE SET
                            content = EXCLUDED.content,
                            embedding = EXCLUDED.embedding,
                            metadata = EXCLUDED.metadata,
                            updated_at = CURRENT_TIMESTAMP
                        RETURNING id
                        """,
                        (doc_id, content, embedding, Json(metadata))
                    )
                else:
                    cur.execute(
                        """
                        INSERT INTO documents (content, embedding, metadata)
                        VALUES (%s, %s, %s)
                        RETURNING id
                        """,
                        (content, embedding, Json(metadata))
                    )
                result = cur.fetchone()
                conn.commit()
                return result[0] if result else None
        except Exception as e:
            conn.rollback()
            logger.error(f"Failed to upsert document: {e}")
            raise
    
    def vector_search(
        self, 
        query_embedding: List[float], 
        top_k: int = 5,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[Tuple[int, str, Dict[str, Any], float]]:
        """Perform vector similarity search"""
        conn = self.get_connection()
        
        try:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                if filters:
                    # Build metadata filter conditions
                    filter_conditions = " AND ".join([
                        f"metadata @> %s" for _ in filters.items()
                    ])
                    filter_values = [Json({k: v}) for k, v in filters.items()]
                    
                    cur.execute(
                        f"""
                        SELECT id, content, metadata, 
                               1 - (embedding <=> %s) as similarity
                        FROM documents
                        WHERE {filter_conditions}
                        ORDER BY embedding <=> %s
                        LIMIT %s
                        """,
                        [query_embedding] + filter_values + [query_embedding, top_k]
                    )
                else:
                    cur.execute(
                        """
                        SELECT id, content, metadata, 
                               1 - (embedding <=> %s) as similarity
                        FROM documents
                        ORDER BY embedding <=> %s
                        LIMIT %s
                        """,
                        (query_embedding, query_embedding, top_k)
                    )
                
                results = cur.fetchall()
                return [
                    (row['id'], row['content'], row['metadata'], row['similarity'])
                    for row in results
                ]
        except Exception as e:
            logger.error(f"Vector search failed: {e}")
            raise
    
    def text_search(
        self,
        query: str,
        top_k: int = 5,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[Tuple[int, str, Dict[str, Any], float]]:
        """Perform full-text search using trigram similarity"""
        conn = self.get_connection()
        
        try:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                if filters:
                    filter_conditions = " AND ".join([
                        f"metadata @> %s" for _ in filters.items()
                    ])
                    filter_values = [Json({k: v}) for k, v in filters.items()]
                    
                    cur.execute(
                        f"""
                        SELECT id, content, metadata,
                               similarity(content, %s) as score
                        FROM documents
                        WHERE {filter_conditions} AND content %% %s
                        ORDER BY score DESC
                        LIMIT %s
                        """,
                        [query] + filter_values + [query, top_k]
                    )
                else:
                    cur.execute(
                        """
                        SELECT id, content, metadata,
                               similarity(content, %s) as score
                        FROM documents
                        WHERE content %% %s
                        ORDER BY score DESC
                        LIMIT %s
                        """,
                        (query, query, top_k)
                    )
                
                results = cur.fetchall()
                return [
                    (row['id'], row['content'], row['metadata'], row['score'])
                    for row in results
                ]
        except Exception as e:
            logger.error(f"Text search failed: {e}")
            raise


# Global database instance
db = Database()
