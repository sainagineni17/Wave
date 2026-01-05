# Wave RAG Backend

A minimal Retrieval-Augmented Generation (RAG) backend service for the Wave application.

## Overview

This backend provides AI-powered question answering capabilities using:
- **FastAPI** for the REST API
- **PostgreSQL with pgvector** for hybrid retrieval (vector + full-text search)
- **BGE-M3** embeddings via sentence-transformers
- **OpenAI GPT models** for answer generation with citations
- **Optional reranking** with bge-reranker for improved relevance

## Features

- 🔍 Hybrid retrieval combining semantic and keyword search
- 📝 Citation-backed answers with source references
- 🎯 Optional reranking for better result quality
- 🔧 Configurable via environment variables
- 🐳 Docker Compose setup for easy deployment

## Quick Start

### Prerequisites

- Python 3.11+
- Docker and Docker Compose
- OpenAI API key

### 1. Clone and Setup

```bash
cd /path/to/Wave
```

### 2. Create Environment File

```bash
cp .env.example .env
```

Edit `.env` and add your OpenAI API key:
```
OPENAI_API_KEY=sk-your-actual-key-here
```

### 3. Start Services with Docker Compose

```bash
docker-compose up -d
```

This will:
- Start PostgreSQL with pgvector extension
- Apply the database schema automatically
- Start the FastAPI backend service

### 4. Run Ingestion Script

Ingest sample documents into the database:

```bash
# Create a virtual environment (if not using Docker)
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r backend/requirements.txt

# Run ingestion
python -m backend.ingest
```

### 5. Test the API

```bash
# Health check
curl http://localhost:8000/health

# Query example
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{
    "query": "What is Wave?",
    "top_k": 3
  }'
```

## Manual Setup (without Docker)

### 1. Install PostgreSQL with pgvector

```bash
# On Ubuntu/Debian
sudo apt-get install postgresql postgresql-contrib
```

Install pgvector extension following: https://github.com/pgvector/pgvector

### 2. Create Database and Apply Schema

```bash
psql -U postgres -c "CREATE DATABASE ragdb;"
psql -U postgres -d ragdb -f scripts/create_schema.sql
```

### 3. Install Python Dependencies

```bash
python -m venv venv
source venv/bin/activate
pip install -r backend/requirements.txt
```

### 4. Configure Environment

```bash
cp .env.example .env
# Edit .env with your settings
```

### 5. Run Ingestion

```bash
python -m backend.ingest
```

### 6. Start API Server

```bash
uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
```

## API Endpoints

### POST /query

Main RAG endpoint for querying with retrieval and generation.

**Request:**
```json
{
  "query": "What is Wave?",
  "filters": {"category": "general"},  // optional
  "top_k": 5  // optional
}
```

**Response:**
```json
{
  "answer": "Wave is a social networking platform... [1][2]",
  "citations": [
    {
      "document_id": 1,
      "content": "Wave is a social networking...",
      "metadata": {"topic": "platform"},
      "score": 0.89
    }
  ],
  "contexts": ["Full context text 1", "Full context text 2"]
}
```

### GET /health

Health check endpoint with service status.

**Response:**
```json
{
  "status": "healthy",
  "database": "connected",
  "embedding_model": "BAAI/bge-m3",
  "llm_model": "gpt-4o-mini",
  "reranker_enabled": false
}
```

## Configuration

All settings can be configured via environment variables in `.env`:

### Database
- `DATABASE_URL`: PostgreSQL connection string

### Embeddings
- `EMBEDDING_MODEL`: HuggingFace model name (default: BAAI/bge-m3)
- `EMBEDDING_DIMENSION`: Embedding vector size (default: 1024)

### Reranker (Optional)
- `USE_RERANKER`: Enable reranking (default: false)
- `RERANKER_MODEL`: Reranker model name (default: BAAI/bge-reranker-v2-m3)

### LLM
- `OPENAI_API_KEY`: Your OpenAI API key (required)
- `OPENAI_API_BASE`: API endpoint (default: https://api.openai.com/v1)
- `LLM_MODEL`: Model name (default: gpt-4o-mini)
- `LLM_TEMPERATURE`: Response randomness (default: 0.7)
- `LLM_MAX_TOKENS`: Max response length (default: 1000)

### Retrieval
- `DEFAULT_TOP_K`: Number of documents to retrieve (default: 5)
- `HYBRID_SEARCH_WEIGHT`: Vector search weight, 0-1 (default: 0.5)

### API
- `API_HOST`: Host to bind to (default: 0.0.0.0)
- `API_PORT`: Port to listen on (default: 8000)
- `CORS_ORIGINS`: Comma-separated allowed origins (default: *). 
  - ⚠️ **SECURITY**: Set to specific domains in production (e.g., `https://yourdomain.com,https://www.yourdomain.com`)

## Running Tests

```bash
pip install pytest httpx
pytest backend/tests/test_api.py -v
```

## Architecture

```
┌─────────────┐
│   Client    │
└──────┬──────┘
       │
       │ POST /query
       │
┌──────▼──────────┐
│   FastAPI App   │
└──────┬──────────┘
       │
       ├─────────────────┐
       │                 │
┌──────▼────────┐ ┌─────▼──────┐
│   Retrieval   │ │     LLM    │
│  (BGE-M3 +    │ │  (OpenAI)  │
│   pgvector)   │ │            │
└──────┬────────┘ └─────┬──────┘
       │                │
┌──────▼────────────────▼──┐
│   PostgreSQL+pgvector    │
└──────────────────────────┘
```

## Security Considerations

### Production Deployment

⚠️ **Important**: The default configuration is designed for development. For production:

1. **CORS Configuration**
   - Set `CORS_ORIGINS` to specific domains only
   - Never use `*` in production
   ```bash
   CORS_ORIGINS=https://yourdomain.com,https://www.yourdomain.com
   ```

2. **API Keys**
   - Never commit `.env` file with actual API keys
   - Use secret management services (AWS Secrets Manager, etc.)
   - Rotate keys regularly

3. **Database**
   - Use strong passwords
   - Enable SSL/TLS connections
   - Restrict network access
   - Regular backups

4. **Frontend Configuration**
   - Update `window.RAG_API_URL` in `kwitter_room.html` to your production API endpoint
   - Use HTTPS for all API calls

## Troubleshooting

### Models not downloading
- Check internet connection
- Models are cached in `~/.cache/huggingface/`
- First run may take time to download models

### Database connection issues
- Verify PostgreSQL is running: `docker-compose ps`
- Check DATABASE_URL in .env
- Ensure pgvector extension is installed

### OpenAI API errors
- Verify OPENAI_API_KEY is set correctly
- Check API quota and billing
- Ensure model name is valid (e.g., gpt-4o-mini)

## Development

### Project Structure

```
backend/
├── __init__.py
├── main.py           # FastAPI app and endpoints
├── settings.py       # Configuration management
├── models.py         # Pydantic models
├── database.py       # Database operations
├── retrieval.py      # Hybrid retrieval logic
├── llm.py           # LLM client
├── ingest.py        # Document ingestion script
├── requirements.txt  # Python dependencies
└── tests/
    ├── __init__.py
    └── test_api.py   # API tests
```

### Adding New Documents

Use the ingestion script as a template:

```python
from backend.database import db
from backend.retrieval import retriever

# Load model
retriever.embedding_model.load()

# Generate embedding
embedding = retriever.embedding_model.encode("Your document text")

# Insert document
doc_id = db.insert_document(
    content="Your document text",
    embedding=embedding,
    metadata={"category": "example"}
)
```

## License

Part of the Wave application project.
