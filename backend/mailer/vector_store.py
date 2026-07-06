import os
import requests
import chromadb
from django.conf import settings

# Initialize a persistent ChromaDB client to avoid losing vectors on restart
chroma_client = chromadb.PersistentClient(path=os.path.join(settings.BASE_DIR, 'chroma_db'))

# Explicitly disable the default built-in embedding model (all-MiniLM)
# We will generate embeddings manually via Ollama and pass them in
collection = chroma_client.get_or_create_collection(
    name="emails",
    embedding_function=None 
)

def get_ollama_embedding(text):
    """Call Ollama explicitly to get the vector for a string."""
    base_url = os.environ.get('OLLAMA_API_URL', 'http://localhost:11434/api/generate')
    # Make sure we hit the embeddings endpoint
    ollama_url = base_url.replace('/api/generate', '/api/embeddings')
    if not ollama_url.endswith('/api/embeddings'):
        ollama_url = 'http://localhost:11434/api/embeddings'
    try:
        response = requests.post(ollama_url, json={
            "model": "nomic-embed-text",
            "prompt": text
        }, timeout=30)
        response.raise_for_status()
        return response.json().get("embedding")
    except Exception as e:
        print(f"Embedding error: {e}")
        return None

def add_email_to_index(user_email, message_id, subject, body_preview):
    """Generate vector and upsert it into ChromaDB, strictly isolating by user_email."""
    # Use a wider 1000-char context window for better semantic search quality
    search_text = f"Subject: {subject}\nBody: {body_preview[:1000]}"
    
    embedding = get_ollama_embedding(search_text)
    if not embedding:
        return False
        
    # Upsert prevents duplicates on re-sync
    collection.upsert(
        ids=[message_id],
        embeddings=[embedding],
        metadatas=[{"user_owner": user_email}] # CRITICAL: Isolation metadata
    )
    return True

def search_emails(user_email, query, top_k=5):
    """Embed the search query and return matching message IDs for this specific user."""
    query_embedding = get_ollama_embedding(query)
    
    if not query_embedding:
        return []
        
    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=top_k,
        where={"user_owner": user_email} # CRITICAL: Strict cross-user isolation
    )
    
    # Returns a list of message_ids
    if results and results['ids'] and len(results['ids']) > 0:
        return results['ids'][0]
    return []
