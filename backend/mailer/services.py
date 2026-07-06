import os
import time
import json
import requests
import email
from email.header import decode_header
import imaplib
from datetime import datetime
from django.utils.timezone import make_aware

from .models import EmailRecord, SyncHistory
from .vector_store import add_email_to_index

def ask_ai_category(subject, sender, body):
    ollama_url = os.environ.get('OLLAMA_API_URL', 'http://localhost:11434/api/generate')
    
    prompt = f"""You are an email categorization assistant. 
Classify the following email into exactly one of these categories: Spam, Placement, Bill, Personal.
Rules:
- Spam: promotional, urgent marketing, phishing
- Placement: job applications, interviews, recruiter outreach
- Bill: invoices, statements, receipts, payment reminders
- Personal: direct human emails, updates

You must return ONLY a JSON object with exactly three keys:
- "category": (string) one of Spam, Placement, Bill, Personal.
- "confidence": (integer) from 0 to 100 representing how confident you are.
- "reason": (string) a short 5-10 word reason.

Email Subject: {subject}
Sender: {sender}
Body Preview: {body[:300]}
"""
    
    payload = {
        "model": "llama3",
        "prompt": prompt,
        "format": "json", # ENFORCE JSON FORMAT API-SIDE
        "stream": False
    }
    
    start_time = time.time()
    try:
        response = requests.post(ollama_url, json=payload, timeout=15)
        response.raise_for_status()
        latency = int((time.time() - start_time) * 1000)
        
        data = response.json()
        raw_output = data.get("response", "").strip()
        
        # Robust parsing
        parsed = json.loads(raw_output)
        category = parsed.get("category", "Unclassified")
        confidence = parsed.get("confidence", 0)
        reason = parsed.get("reason", "No reason provided")
        
        # Fallbacks for malformed category or low confidence
        if category not in ["Spam", "Placement", "Bill", "Personal"]:
            category = "Unclassified"
        
        if type(confidence) is not int or confidence < 60:
            category = "Unclassified"
            reason += " (Confidence below 60% threshold)"
            
        return category, reason, confidence, latency
        
    except (json.JSONDecodeError, KeyError, TypeError) as e:
        print(f"JSON Parse Error: {e}")
        return "Unclassified", "Failed to parse AI JSON response", 0, None
    except Exception as e:
        print(f"AI Error: {e}")
        return "Unclassified", "AI Timeout or Unavailable", 0, None

def get_body_helper(msg):
    body = ""
    if msg.is_multipart():
        for part in msg.walk():
            content_type = part.get_content_type()
            if content_type == "text/plain":
                try:
                    body = part.get_payload(decode=True).decode(errors='ignore')
                    break
                except:
                    continue
    else:
        body = msg.get_payload(decode=True).decode(errors='ignore')
    return body if body else "No content found"

def decode_subject(msg):
    subject_parts = decode_header(msg.get('Subject', 'No Subject'))
    subject = ''
    for content, encoding in subject_parts:
        if isinstance(content, bytes):
            subject += content.decode(encoding or 'utf-8', errors='ignore')
        else:
            subject += content
    return subject

def sync_emails_for_user(user_email, app_password):
    history = SyncHistory(user_owner=user_email)
    
    try:
        mail = imaplib.IMAP4_SSL('imap.gmail.com')
        mail.login(user_email, app_password)
        mail.select('inbox')
        
        status, messages = mail.search(None, 'ALL')
        if status != 'OK':
            raise Exception("Failed to search inbox")
            
        email_ids = messages[0].split()
        latest_email_ids = email_ids[-10:] if len(email_ids) > 10 else email_ids
        
        for e_id in latest_email_ids:
            message_unique_id = f"{user_email}_{e_id.decode('utf-8')}"
            
            if EmailRecord.objects.filter(message_id=message_unique_id).exists():
                history.emails_skipped += 1
                continue
                
            status, data = mail.fetch(e_id, '(RFC822)')
            if status != 'OK':
                continue
                
            raw_email = data[0][1]
            if isinstance(raw_email, bytes):
                msg = email.message_from_bytes(raw_email)
            else:
                msg = email.message_from_string(str(raw_email))
                
            subject = decode_subject(msg)
            sender = msg.get('From', 'Unknown Sender')
            email_body = get_body_helper(msg)
            
            try:
                from email.utils import parsedate_to_datetime
                received_at = parsedate_to_datetime(msg.get('Date'))
            except:
                received_at = make_aware(datetime.now())
                
            category, reason, confidence, latency = ask_ai_category(subject, sender, email_body)
            
            EmailRecord.objects.create(
                user_owner=user_email,
                message_id=message_unique_id,
                subject=subject,
                sender=sender,
                body=email_body[:500],
                category=category,
                received_at=received_at,
                is_read=False,
                prediction_source='ai' if category != 'Unclassified' else 'fallback_rule',
                reason_snippet=reason,
                confidence_score=confidence,
                classification_latency_ms=latency
            )
            
            # Embed vector for semantic search!
            add_email_to_index(user_email, message_unique_id, subject, email_body)
            
            if category == 'Unclassified':
                history.classification_failures += 1
            else:
                history.classification_successes += 1
                
            history.emails_fetched += 1
            
        mail.logout()
        
    except Exception as e:
        print(f"Sync error: {e}")
        
    history.save()
    return history
