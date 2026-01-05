/**
 * RAG Widget JavaScript
 * Handles AI assistant queries to the RAG backend
 */

// Configuration - Use relative URL if on same host, otherwise use environment variable
const RAG_API_URL = window.RAG_API_URL || '/query';

/**
 * Toggle the RAG widget modal
 */
function toggleRAGWidget() {
    const modal = document.getElementById('ragModal');
    if (modal.style.display === 'none' || modal.style.display === '') {
        modal.style.display = 'block';
        // Clear previous results when opening
        document.getElementById('ragResponse').style.display = 'none';
        document.getElementById('ragQuery').value = '';
    } else {
        modal.style.display = 'none';
    }
}

/**
 * Send query to RAG backend and display results
 */
async function askRAG() {
    const query = document.getElementById('ragQuery').value.trim();
    
    if (!query) {
        alert('Please enter a question');
        return;
    }
    
    // Show loading state
    document.getElementById('ragLoading').style.display = 'block';
    document.getElementById('ragResponse').style.display = 'none';
    document.getElementById('ragSubmitBtn').disabled = true;
    
    try {
        // Call RAG API
        const response = await fetch(RAG_API_URL, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                query: query,
                top_k: 5
            })
        });
        
        if (!response.ok) {
            throw new Error(`API error: ${response.status}`);
        }
        
        const data = await response.json();
        
        // Display answer
        document.getElementById('ragAnswer').textContent = data.answer;
        
        // Display citations
        const citationsList = document.getElementById('ragCitationsList');
        citationsList.innerHTML = '';
        
        if (data.citations && data.citations.length > 0) {
            data.citations.forEach((citation, index) => {
                const citationDiv = document.createElement('div');
                citationDiv.style.marginBottom = '10px';
                citationDiv.style.padding = '10px';
                citationDiv.style.backgroundColor = '#e9ecef';
                citationDiv.style.borderRadius = '5px';
                citationDiv.style.color = '#333';
                
                const content = citation.content.length > 200 
                    ? citation.content.substring(0, 200) + '...' 
                    : citation.content;
                
                citationDiv.innerHTML = `
                    <strong>[${index + 1}]</strong> ${content}
                    <br><small>Score: ${citation.score.toFixed(3)}</small>
                `;
                
                citationsList.appendChild(citationDiv);
            });
        } else {
            citationsList.innerHTML = '<p style="color: #666;">No sources found</p>';
        }
        
        // Show response
        document.getElementById('ragResponse').style.display = 'block';
        
    } catch (error) {
        console.error('RAG query error:', error);
        
        // Show error message
        document.getElementById('ragAnswer').textContent = 
            'Sorry, I encountered an error processing your question. ' +
            'Please make sure the RAG backend is running (docker-compose up).';
        document.getElementById('ragCitationsList').innerHTML = '';
        document.getElementById('ragResponse').style.display = 'block';
    } finally {
        // Hide loading state
        document.getElementById('ragLoading').style.display = 'none';
        document.getElementById('ragSubmitBtn').disabled = false;
    }
}

// Allow Enter key to submit (Shift+Enter for new line)
document.addEventListener('DOMContentLoaded', function() {
    const queryInput = document.getElementById('ragQuery');
    if (queryInput) {
        queryInput.addEventListener('keydown', function(e) {
            if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                askRAG();
            }
        });
    }
    
    // Close modal on background click
    const modal = document.getElementById('ragModal');
    if (modal) {
        modal.addEventListener('click', function(e) {
            if (e.target === modal) {
                toggleRAGWidget();
            }
        });
    }
});
