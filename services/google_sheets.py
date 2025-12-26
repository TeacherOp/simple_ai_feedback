import os
import json
from datetime import datetime
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build

TOKEN_FILE = "google_token.json"


def get_credentials():
    """Load and refresh credentials from token file."""
    if not os.path.exists(TOKEN_FILE):
        raise FileNotFoundError(
            f"{TOKEN_FILE} not found. Run generate_google_token.py first."
        )

    with open(TOKEN_FILE, "r") as f:
        token_data = json.load(f)

    credentials = Credentials(
        token=token_data["token"],
        refresh_token=token_data["refresh_token"],
        token_uri=token_data["token_uri"],
        client_id=token_data["client_id"],
        client_secret=token_data["client_secret"],
        scopes=token_data["scopes"]
    )

    if credentials.expired and credentials.refresh_token:
        credentials.refresh(Request())
        token_data["token"] = credentials.token
        with open(TOKEN_FILE, "w") as f:
            json.dump(token_data, f, indent=2)

    return credentials


def get_sheets_service():
    """Create Google Sheets API service."""
    credentials = get_credentials()
    return build("sheets", "v4", credentials=credentials)


def submit_feedback_to_sheet(
    user_email: str,
    how_did_they_find: str,
    what_they_like: str,
    rating: int
) -> dict:
    """
    Submit feedback data to Google Sheet.

    Returns dict with success status and message.
    """
    sheet_id = os.getenv("SHEET_ID")
    if not sheet_id:
        return {"success": False, "error": "SHEET_ID not configured"}

    try:
        service = get_sheets_service()
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        values = [[
            user_email,
            how_did_they_find,
            what_they_like,
            rating,
            timestamp
        ]]

        body = {"values": values}

        service.spreadsheets().values().append(
            spreadsheetId=sheet_id,
            range="Sheet1!A:E",
            valueInputOption="USER_ENTERED",
            insertDataOption="INSERT_ROWS",
            body=body
        ).execute()

        return {
            "success": True,
            "message": "Feedback submitted successfully"
        }

    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }
