import google.generativeai as genai

# 1. The AI Function
def ask_ai_category(subject, body):
    # Pro-tip: Move the key to an environment variable later!
    genai.configure(api_key="AIzaSyB8YImGDMSXZGDq0af3RUzqGIBXWfigSMo")
    model = genai.GenerativeModel('gemini-pro')
    
    prompt = f"Classify this email into ONE word: Spam, Placement, Bill, or Personal. \nSubject: {subject} \nBody: {body[:200]}"
    
    try:
        response = model.generate_content(prompt)
        return response.text.strip()
    except Exception as e:
        print(f"AI Error: {e}")
        return "Unclassified"

# 2. The Body Extractor Function (THE ONE YOU ARE MISSING!)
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