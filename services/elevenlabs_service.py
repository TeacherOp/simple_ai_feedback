import os
from elevenlabs.client import ElevenLabs

DEFAULT_VOICE_ID = "JBFqnCBsd6RMkjVDRZzb"
TTS_MODEL = "eleven_multilingual_v2"
STT_MODEL = "scribe_v1"


def get_client():
    """Create ElevenLabs client."""
    api_key = os.getenv("ELEVENLABS_API_KEY")
    if not api_key:
        raise ValueError("ELEVENLABS_API_KEY not set in environment")
    return ElevenLabs(api_key=api_key)


def speech_to_text(audio_file) -> str:
    """
    Convert audio file to text using ElevenLabs STT.

    Args:
        audio_file: File-like object containing audio data

    Returns:
        Transcribed text string
    """
    client = get_client()

    response = client.speech_to_text.convert(
        model_id=STT_MODEL,
        file=audio_file
    )

    return response.text


def text_to_speech(text: str) -> bytes:
    """
    Convert text to speech using ElevenLabs TTS.

    Args:
        text: Text to convert to speech

    Returns:
        Audio data as bytes (MP3 format)
    """
    client = get_client()

    audio_generator = client.text_to_speech.convert(
        text=text,
        voice_id=DEFAULT_VOICE_ID,
        model_id=TTS_MODEL,
        output_format="mp3_44100_128"
    )

    audio_bytes = b"".join(audio_generator)

    return audio_bytes
