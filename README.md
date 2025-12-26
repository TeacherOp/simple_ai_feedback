# Claude AI Chatbot with Tool Use Demo

A Flask-based chatbot demonstrating Claude AI's tool use capabilities. Features both text and voice chat modes, with feedback collection that automatically saves to Google Sheets.

## What This Demo Shows

1. **Claude API Integration** - Basic chat with Claude AI
2. **Tool Use / Function Calling** - Claude collects user feedback and submits it using a tool
3. **Voice Mode** - Speech-to-text and text-to-speech using ElevenLabs
4. **Google Sheets Integration** - Automated feedback storage

## Features

- Text chat with Claude AI
- Voice chat (click-to-record)
- Feedback collection through natural conversation
- Automatic submission to Google Sheets
- Neo-brutalism UI design
- Chat history persistence (JSON files)

## Prerequisites

- Python 3.9+
- Anthropic API key
- ElevenLabs API key (for voice mode)
- Google Cloud project with Sheets API enabled (for feedback storage)

## Setup

### 1. Clone and Install

```bash
git clone <repository-url>
cd demoformagent
pip install -r requirements.txt
```

### 2. Configure Environment

```bash
cp .env.example .env
```

Edit `.env` with your API keys:

```
ANTHROPIC_API_KEY=sk-ant-...
GOOGLE_CLIENT_ID=your-google-client-id
GOOGLE_CLIENT_SECRET=your-google-client-secret
SHEET_ID=your-google-sheet-id
ELEVENLABS_API_KEY=your-elevenlabs-key
```

### 3. Google Sheets Setup

1. Create a Google Cloud project
2. Enable the Google Sheets API
3. Create OAuth 2.0 credentials (Desktop app)
4. Add `http://localhost:8080/` to authorized redirect URIs
5. Create a Google Sheet with columns:
   - `user_email`
   - `how_did_they_find_meant2bae`
   - `what_do_they_like_about_the_product`
   - `rating_out_of_10`
   - `timestamp`
6. Copy the Sheet ID from the URL

### 4. Generate Google Token

```bash
python generate_google_token.py
```

This opens a browser for OAuth consent. After authorization, `google_token.json` is created.

## Running

```bash
python app.py
```

Open `http://localhost:5000` in your browser.

## Usage

### Text Chat
1. Click "+ New Chat"
2. Type messages in the input field
3. Press Enter or click Send

### Voice Chat
1. Click "+ New Voice"
2. Click the MIC button to start recording
3. Speak your message
4. Click MIC again to stop
5. Wait for Claude's audio response

### Feedback Collection

The chatbot is configured to collect feedback about "Meant2Bae". It will conversationally ask for:
- Email address
- How you discovered the product
- What you like about it
- Rating out of 10

Once all info is collected, it automatically saves to your Google Sheet.

## Project Structure

```
demoformagent/
├── app.py                      # Flask application
├── generate_google_token.py    # One-time OAuth setup
├── requirements.txt
├── .env.example
├── templates/
│   └── index.html              # Chat UI
├── static/
│   └── style.css               # Neo-brutalism styling
├── services/
│   ├── google_sheets.py        # Google Sheets integration
│   └── elevenlabs_service.py   # Speech-to-text / text-to-speech
├── data/
│   └── chats/                  # Chat history (JSON files)
└── docs/
    └── claude-tool-use-guide.md
```

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/` | Serve chat UI |
| GET | `/api/chats` | List all chats |
| POST | `/api/chats` | Create new chat |
| GET | `/api/chats/<id>` | Get chat history |
| POST | `/api/chats/<id>/messages` | Send text message |
| DELETE | `/api/chats/<id>` | Delete chat |
| POST | `/api/voice/chats/<id>/message` | Send voice message |

## Tool Definition

The `submit_feedback` tool schema:

```python
{
    "name": "submit_feedback",
    "description": "Submit user feedback to the database",
    "input_schema": {
        "type": "object",
        "properties": {
            "user_email": {"type": "string"},
            "how_did_they_find_meant2bae": {"type": "string"},
            "what_do_they_like_about_the_product": {"type": "string"},
            "rating_out_of_10": {"type": "integer"}
        },
        "required": [...]
    }
}
```

## Technologies

- **Backend**: Flask, Python
- **AI**: Claude API (Anthropic)
- **Voice**: ElevenLabs (STT & TTS)
- **Storage**: Google Sheets API, JSON files
- **Frontend**: Vanilla JS, CSS (Neo-brutalism)
