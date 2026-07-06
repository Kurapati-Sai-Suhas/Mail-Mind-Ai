import os
import requests

# 1. The AI Function
def ask_ai_category(subject, body):
    ollama_url = os.environ.get('OLLAMA_API_URL', 'http://localhost:11434/api/generate')
    
    prompt = f"Classify this email into ONE word: Spam, Placement, Bill, or Personal. \nSubject: {subject} \nBody: {body[:200]}"
    
    payload = {
        "model": "llava",
        "prompt": prompt,
        "stream": False
    }
    
    try:
        response = requests.post(ollama_url, json=payload, timeout=10)
        response.raise_for_status()
        data = response.json()
        result = data.get("response", "").strip()
        # Clean up output just in case the model is wordy
        for category in ["Spam", "Placement", "Bill", "Personal"]:
            if category.lower() in result.lower():
                return category
        return "Unclassified"
    except Exception as e:
        print(f"AI Error: {e}")
        return "Unclassified"

# 2. The Body Extractor Function
def get_body_helper(msg):
    body = ""
    if msg.is_multipart():
        for part in msg.walk():
            content_type = part.get_content_type()
            # Look for the plain text version
            if content_type == "text/plain":
                try:
                    body = part.get_payload(decode=True).decode(errors='ignore')
                    break
                except:
                    continue
    else:
        # Simple non-multipart email
        body = msg.get_payload(decode=True).decode(errors='ignore')
    
    return body if body else "No content found"