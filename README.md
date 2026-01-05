# Wave

A social networking platform with AI-powered question answering capabilities.

## Features

- 💬 Real-time chat rooms
- 👥 User authentication
- 🤖 **NEW: AI Assistant** - Ask questions and get intelligent answers with citations
- 🔍 Semantic search powered by RAG (Retrieval-Augmented Generation)

## AI Assistant (RAG Backend)

Wave now includes an intelligent AI assistant that can answer questions about the platform using advanced retrieval and generation techniques.

### Quick Start

1. **Start the services:**
   ```bash
   docker-compose up -d
   ```

2. **Configure your OpenAI API key:**
   - Copy `.env.example` to `.env`
   - Add your OpenAI API key

3. **Load sample data:**
   ```bash
   python -m backend.ingest
   ```

4. **Open Wave and click "🤖 Ask AI Assistant"**

For detailed setup instructions, see [backend/README.md](backend/README.md)

## Original Wave Features

- Enter your nickname and join chat rooms
- Create new rooms with the #Add Room button
- Real-time messaging with Firebase
- Responsive design for mobile and desktop

## Project Structure

```
Wave/
├── index.html              # Main login page
├── kwitter_room.html       # Chat room interface with AI assistant
├── kwitter.js             # Login functionality
├── kwitter_room.js        # Room management
├── rag_widget.js          # AI assistant interface
├── style.css              # Styling
├── backend/               # RAG backend service
│   ├── main.py           # FastAPI application
│   ├── retrieval.py      # Hybrid search
│   ├── llm.py            # LLM integration
│   ├── ingest.py         # Data ingestion
│   └── README.md         # Detailed backend docs
├── scripts/
│   └── create_schema.sql # Database schema
└── docker-compose.yml    # Service orchestration
```

## Development

### Frontend Only
Simply open `index.html` in a browser for the basic chat functionality.

### With AI Assistant
See [backend/README.md](backend/README.md) for complete setup instructions.

## License

Educational project - Wave social platform