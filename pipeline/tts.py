import os

def _split_text(text, max_bytes=4500):
    chunks, current, size = [], [], 0
    for word in text.split():
        word_size = len(word.encode("utf-8"))
        if current and size + 1 + word_size > max_bytes:
            chunks.append(" ".join(current)); current, size = [], 0
        if word_size > max_bytes:
            raise ValueError("A single TTS token exceeds the provider input limit")
        current.append(word); size += word_size + (1 if len(current) > 1 else 0)
    if current: chunks.append(" ".join(current))
    return chunks

def synthesize(text, output_path):
    if not text.strip(): raise ValueError("TTS input cannot be empty")
    if not os.getenv("GOOGLE_APPLICATION_CREDENTIALS"):
        raise RuntimeError("GOOGLE_APPLICATION_CREDENTIALS is not configured")
    from google.cloud import texttospeech
    client = texttospeech.TextToSpeechClient()
    voice = texttospeech.VoiceSelectionParams(language_code="en-US", name=os.getenv("TTS_VOICE", "en-US-Neural2-D"))
    audio_config = texttospeech.AudioConfig(audio_encoding=texttospeech.AudioEncoding.MP3)
    audio_parts = []
    for chunk in _split_text(text):
        response = client.synthesize_speech(input=texttospeech.SynthesisInput(text=chunk), voice=voice, audio_config=audio_config)
        if not response.audio_content: raise RuntimeError("Google TTS returned empty audio")
        audio_parts.append(response.audio_content)
    with open(output_path, "wb") as f: f.write(b"".join(audio_parts))
