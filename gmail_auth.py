import os
import pickle
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from google.auth.transport.requests import Request

# Scopes required for reading Gmail messages
SCOPES = ['https://www.googleapis.com/auth/gmail.readonly']

def get_gmail_service():
    """
    Authenticates the user and returns a Gmail API service object.
    Saves token.json for future reuse.
    """
    creds = None

    # Load existing token if available
    if os.path.exists('token.json'):
        with open('token.json', 'rb') as token_file:
            creds = pickle.load(token_file)

    # If no valid credentials, run OAuth flow
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(
                'credentials.json', SCOPES)
            creds = flow.run_local_server(port=0)

        # Save the credentials for the next run
        with open('token.json', 'wb') as token_file:
            pickle.dump(creds, token_file)

    # Build the Gmail service
    service = build('gmail', 'v1', credentials=creds)
    return service

if __name__ == "__main__":
    service = get_gmail_service()
    print("✅ Gmail authentication successful! You can now poll emails.")
