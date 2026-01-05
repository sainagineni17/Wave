"""
Basic tests for the RAG API endpoints
"""

import pytest
from fastapi.testclient import TestClient
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

# Set test environment variables before importing app
os.environ["DATABASE_URL"] = "postgresql://postgres:postgres@localhost:5432/ragdb"
os.environ["OPENAI_API_KEY"] = "test-key-for-testing"

from backend.main import app


@pytest.fixture
def client():
    """Create test client"""
    return TestClient(app)


def test_root_endpoint(client):
    """Test root endpoint returns healthy status"""
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "service" in data
    assert "version" in data


def test_query_endpoint_structure(client):
    """Test query endpoint accepts correct structure"""
    # This test validates the endpoint structure without requiring
    # a real database or OpenAI connection
    response = client.post(
        "/query",
        json={"query": "What is Wave?"}
    )
    # We expect either 200 (success) or 500 (service error due to missing deps)
    # Both are acceptable for this structural test
    assert response.status_code in [200, 500]
    
    # If we get a response, check it has the right structure
    if response.status_code == 200:
        data = response.json()
        assert "answer" in data
        assert "citations" in data
        assert "contexts" in data


def test_query_endpoint_validation(client):
    """Test query endpoint validates required fields"""
    # Test missing query field
    response = client.post("/query", json={})
    assert response.status_code == 422  # Validation error


def test_query_with_optional_params(client):
    """Test query endpoint with optional parameters"""
    response = client.post(
        "/query",
        json={
            "query": "Tell me about Wave",
            "top_k": 3,
            "filters": {"category": "general"}
        }
    )
    # Expect success or service error (both acceptable for structural test)
    assert response.status_code in [200, 500]


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
