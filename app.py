import os
import io
import json
import uuid
import base64
from datetime import datetime
from flask import Flask, request, jsonify, render_template, Response
from dotenv import load_dotenv
import anthropic
from services.google_sheets import submit_feedback_to_sheet
from services.elevenlabs_service import speech_to_text, text_to_speech

load_dotenv()

app = Flask(__name__)

DATA_DIR = "data/chats"
os.makedirs(DATA_DIR, exist_ok=True)

client = anthropic.Anthropic()
MODEL = "claude-sonnet-4-5-20250929"

SYSTEM_PROMPT = """You are a friendly feedback collection assistant for Meant2Bae, a dating/matchmaking product.

Your goal is to collect user feedback through a natural conversation. You need to gather:
1. User's email address
2. How they discovered Meant2Bae
3. What they like about the product
4. A rating out of 10

Be conversational and friendly. Ask one or two questions at a time, not all at once.
Once you have all the information, use the submit_feedback tool to save it.
After successful submission, thank the user warmly.

If the user seems unsure or gives vague answers, gently probe for more details."""

TOOLS = [
    {
        "name": "submit_feedback",
        "description": "Submit user feedback to the database. Use this when you have collected all required feedback information from the user: their email, how they found Meant2Bae, what they like about it, and their rating.",
        "input_schema": {
            "type": "object",
            "properties": {
                "user_email": {
                    "type": "string",
                    "description": "User's email address"
                },
                "how_did_they_find_meant2bae": {
                    "type": "string",
                    "description": "How the user discovered Meant2Bae (e.g., social media, friend referral, ads)"
                },
                "what_do_they_like_about_the_product": {
                    "type": "string",
                    "description": "What the user likes about Meant2Bae"
                },
                "rating_out_of_10": {
                    "type": "integer",
                    "description": "User's rating of Meant2Bae from 1 to 10"
                }
            },
            "required": [
                "user_email",
                "how_did_they_find_meant2bae",
                "what_do_they_like_about_the_product",
                "rating_out_of_10"
            ]
        }
    }
]


def execute_tool(tool_name: str, tool_input: dict) -> str:
    """Execute a tool and return the result as a string."""
    if tool_name == "submit_feedback":
        result = submit_feedback_to_sheet(
            user_email=tool_input["user_email"],
            how_did_they_find=tool_input["how_did_they_find_meant2bae"],
            what_they_like=tool_input["what_do_they_like_about_the_product"],
            rating=tool_input["rating_out_of_10"]
        )
        return json.dumps(result)
    return json.dumps({"error": f"Unknown tool: {tool_name}"})


def get_chat_file_path(chat_id: str) -> str:
    return os.path.join(DATA_DIR, f"{chat_id}.json")


def load_chat(chat_id: str) -> dict:
    file_path = get_chat_file_path(chat_id)
    if os.path.exists(file_path):
        with open(file_path, "r") as f:
            return json.load(f)
    return {"id": chat_id, "messages": [], "created_at": datetime.now().isoformat()}


def save_chat(chat_id: str, chat_data: dict):
    file_path = get_chat_file_path(chat_id)
    with open(file_path, "w") as f:
        json.dump(chat_data, f, indent=2)


def list_all_chats() -> list:
    chats = []
    if os.path.exists(DATA_DIR):
        for filename in os.listdir(DATA_DIR):
            if filename.endswith(".json"):
                file_path = os.path.join(DATA_DIR, filename)
                with open(file_path, "r") as f:
                    chat_data = json.load(f)
                    chats.append({
                        "id": chat_data["id"],
                        "created_at": chat_data.get("created_at", ""),
                        "message_count": len(chat_data.get("messages", []))
                    })
    return sorted(chats, key=lambda x: x.get("created_at", ""), reverse=True)


def call_claude_with_tools(api_messages: list) -> tuple:
    """
    Call Claude API with tools and handle tool use loop.
    Returns (final_text, tool_results) tuple.
    """
    response = client.messages.create(
        model=MODEL,
        max_tokens=1024,
        system=SYSTEM_PROMPT,
        tools=TOOLS,
        messages=api_messages
    )

    while response.stop_reason == "tool_use":
        tool_use_block = next(
            block for block in response.content
            if block.type == "tool_use"
        )

        tool_result = execute_tool(tool_use_block.name, tool_use_block.input)

        api_messages = api_messages + [
            {"role": "assistant", "content": response.content},
            {
                "role": "user",
                "content": [
                    {
                        "type": "tool_result",
                        "tool_use_id": tool_use_block.id,
                        "content": tool_result
                    }
                ]
            }
        ]

        response = client.messages.create(
            model=MODEL,
            max_tokens=1024,
            system=SYSTEM_PROMPT,
            tools=TOOLS,
            messages=api_messages
        )

    final_text = next(
        (block.text for block in response.content if hasattr(block, "text")),
        ""
    )

    return final_text


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/chats", methods=["GET"])
def get_chats():
    return jsonify(list_all_chats())


@app.route("/api/chats", methods=["POST"])
def create_chat():
    data = request.get_json(silent=True) or {}
    mode = data.get("mode", "chat")

    base_id = str(uuid.uuid4())
    chat_id = f"voice-{base_id}" if mode == "voice" else base_id

    chat_data = {
        "id": chat_id,
        "messages": [],
        "created_at": datetime.now().isoformat()
    }
    save_chat(chat_id, chat_data)
    return jsonify({"id": chat_id})


@app.route("/api/chats/<chat_id>", methods=["GET"])
def get_chat(chat_id: str):
    chat_data = load_chat(chat_id)
    return jsonify(chat_data)


@app.route("/api/chats/<chat_id>/messages", methods=["POST"])
def send_message(chat_id: str):
    data = request.json
    user_message = data.get("message", "").strip()

    if not user_message:
        return jsonify({"error": "Message cannot be empty"}), 400

    chat_data = load_chat(chat_id)

    chat_data["messages"].append({
        "role": "user",
        "content": user_message,
        "timestamp": datetime.now().isoformat()
    })

    api_messages = [
        {"role": msg["role"], "content": msg["content"]}
        for msg in chat_data["messages"]
    ]

    try:
        assistant_message = call_claude_with_tools(api_messages)

        chat_data["messages"].append({
            "role": "assistant",
            "content": assistant_message,
            "timestamp": datetime.now().isoformat()
        })

        save_chat(chat_id, chat_data)

        return jsonify({
            "role": "assistant",
            "content": assistant_message
        })

    except Exception as e:
        chat_data["messages"].pop()
        return jsonify({"error": str(e)}), 500


@app.route("/api/chats/<chat_id>", methods=["DELETE"])
def delete_chat(chat_id: str):
    file_path = get_chat_file_path(chat_id)
    if os.path.exists(file_path):
        os.remove(file_path)
        return jsonify({"success": True})
    return jsonify({"error": "Chat not found"}), 404


@app.route("/api/voice/chats/<chat_id>/message", methods=["POST"])
def send_voice_message(chat_id: str):
    """
    Handle voice message:
    1. Receive audio from client
    2. Convert to text (STT)
    3. Send to Claude
    4. Convert response to audio (TTS)
    5. Return audio to client
    """
    if "audio" not in request.files:
        return jsonify({"error": "No audio file provided"}), 400

    audio_file = request.files["audio"]

    chat_data = load_chat(chat_id)

    try:
        user_text = speech_to_text(audio_file)

        if not user_text.strip():
            return jsonify({"error": "Could not transcribe audio"}), 400

        chat_data["messages"].append({
            "role": "user",
            "content": user_text,
            "timestamp": datetime.now().isoformat()
        })

        api_messages = [
            {"role": msg["role"], "content": msg["content"]}
            for msg in chat_data["messages"]
        ]

        assistant_message = call_claude_with_tools(api_messages)

        chat_data["messages"].append({
            "role": "assistant",
            "content": assistant_message,
            "timestamp": datetime.now().isoformat()
        })

        save_chat(chat_id, chat_data)

        audio_bytes = text_to_speech(assistant_message)
        audio_base64 = base64.b64encode(audio_bytes).decode("utf-8")

        return jsonify({
            "user_text": user_text,
            "assistant_text": assistant_message,
            "audio": audio_base64
        })

    except Exception as e:
        if chat_data["messages"] and chat_data["messages"][-1]["role"] == "user":
            chat_data["messages"].pop()
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    app.run(debug=True, port=5000)
