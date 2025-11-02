# poll_emails.py
import time
import re
import base64
import json
import os
import requests
from gmail_auth import get_gmail_service
from dotenv import load_dotenv

# Optional: load env variables from .env
load_dotenv()

# Config (you can override in .env)
BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:5000/predict_email")
POLL_INTERVAL = int(os.getenv("POLL_INTERVAL", "30"))  # seconds
MARK_READ = os.getenv("MARK_READ", "true").lower() in ("1", "true", "yes")
SHOW_NOTIFICATIONS = os.getenv("SHOW_NOTIFICATIONS", "true").lower() in ("1", "true", "yes")

try:
    from plyer import notification
    PLYER_AVAILABLE = True
except Exception:
    PLYER_AVAILABLE = False

SERVICE = get_gmail_service()

def extract_links(text):
    if not text:
        return []
    return re.findall(r'(https?://\S+)', text)

def get_unread_messages():
    try:
        results = SERVICE.users().messages().list(userId='me', labelIds=['INBOX', 'UNREAD']).execute()
        return results.get('messages', [])
    except Exception as e:
        print("❌ Error fetching message list:", e)
        return []

def decode_part_data(data):
    if not data:
        return ""
    try:
        decoded = base64.urlsafe_b64decode(data.encode()).decode(errors="replace")
        return decoded
    except Exception as e:
        # fallback
        try:
            return base64.b64decode(data).decode(errors="replace")
        except Exception:
            return ""

def extract_body_from_payload(payload):
    # payload may have parts or be single-part
    body = ""
    if not payload:
        return ""
    if 'parts' in payload:
        for part in payload['parts']:
            mime = part.get('mimeType', '')
            # prefer plain text
            if mime == 'text/plain' and part.get('body', {}).get('data'):
                body = decode_part_data(part['body'].get('data'))
                return body
            # sometimes nested parts
            if 'parts' in part:
                nested = extract_body_from_payload(part)
                if nested:
                    return nested
            # also accept text/html as fallback
            if mime == 'text/html' and part.get('body', {}).get('data') and not body:
                body = decode_part_data(part['body'].get('data'))
    else:
        body = decode_part_data(payload.get('body', {}).get('data', ''))
    return body

def get_message_details(msg_id):
    try:
        msg = SERVICE.users().messages().get(userId='me', id=msg_id, format='full').execute()
    except Exception as e:
        print("❌ Error fetching message:", msg_id, e)
        return "", "", []

    headers = msg.get('payload', {}).get('headers', [])
    subject = next((h['value'] for h in headers if h.get('name') == 'Subject'), '(no subject)')

    body = extract_body_from_payload(msg.get('payload', {}))
    # strip html tags if needed (simple)
    if '<' in body and '>' in body:
        body = re.sub(r'<[^>]+>', '', body)

    urls = extract_links(body)
    return subject, body, urls

def mark_as_read(msg_id):
    try:
        SERVICE.users().messages().modify(userId='me', id=msg_id, body={'removeLabelIds': ['UNREAD']}).execute()
    except Exception as e:
        print("⚠️ Could not mark message read:", e)

def notify(title, message):
    # Print in terminal always
    print(f"{title} — {message}")
    if SHOW_NOTIFICATIONS and PLYER_AVAILABLE:
        try:
            notification.notify(title=title, message=message, timeout=6)
        except Exception:
            pass

def send_to_backend(subject, body, urls):
    payload = {'subject': subject, 'body': body, 'urls': ','.join(urls)}
    try:
        resp = requests.post(BACKEND_URL, json=payload, timeout=15)
        if resp.status_code == 200:
            # try to parse json safely
            try:
                return resp.json()
            except Exception:
                return {'result': str(resp.text)}
        else:
            return {'error': f'backend returned {resp.status_code}'}
    except Exception as e:
        return {'error': f'connection error: {e}'}

def main():
    print("🚀 Gmail poller started. Poll interval:", POLL_INTERVAL, "seconds")
    processed_cache = set()  # cache message ids in this run to avoid duplicates

    while True:
        messages = get_unread_messages()
        if not messages:
            # no unread messages
            time_to_sleep = POLL_INTERVAL
        else:
            for msg in messages:
                msg_id = msg.get('id')
                if not msg_id or msg_id in processed_cache:
                    continue
                subject, body, urls = get_message_details(msg_id)
                print("Processing:", subject)
                result = send_to_backend(subject, body, urls)
                # handle response and show notification if phishing
                if isinstance(result, dict):
                    res_text = result.get('result') or result.get('error') or json.dumps(result)
                else:
                    res_text = str(result)

                # Example: detect keywords; adjust according to your backend's actual response
                low = res_text.lower() if res_text else ""
                if 'phish' in low or 'suspicious' in low or 'malicious' in low or 'danger' in low:
                    notify("⚠️ Phishing suspected", f"{subject} — {res_text}")
                else:
                    notify("✅ Email checked", f"{subject} — {res_text}")

                # Optionally mark as read so we don't reprocess
                if MARK_READ:
                    mark_as_read(msg_id)

                processed_cache.add(msg_id)

            time_to_sleep = POLL_INTERVAL

        time.sleep(time_to_sleep)

if __name__ == "__main__":
    main()
