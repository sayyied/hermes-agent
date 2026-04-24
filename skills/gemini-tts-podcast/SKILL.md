---
name: gemini-tts-podcast
title: Gemini TTS — Multi-Speaker Podcast Generation
category: media
triggers: [podcast, multi-speaker, tts, text-to-speech, voice generation, gemini tts, dialogue]
description: Generate multi-speaker audio (podcasts, dialogues) using Gemini 3.1 Flash TTS with native multi-speaker support. No stitching required.
---

# Gemini TTS — Multi-Speaker Podcast Generation

## When To Use
- Generating podcasts, dialogues, or any multi-voice audio from a script
- Need expressive, controllable TTS with different voices per speaker
- Want a single API call for an entire conversation (no per-segment stitching)

## Prerequisites
- **Google API key** (native, starts with `AIza...`) — NOT an OpenRouter key
  - Free tier available at https://aistudio.google.com/apikey
  - The `GEMINI_API_KEY` in `~/.hermes/tools/podcastfy/.env` is an OpenRouter key — **will not work** for native Gemini TTS
- `pip install google-genai` (not `google-generativeai`)

## API Key
```
# Active key stored in MEMORY.md — check there first.
# If expired, get a new one at https://aistudio.google.com/apikey
# NEVER use the OpenRouter key from podcastfy/.env — it's sk-or-... format, rejected by Google.
```

## Quick Start — Multi-Speaker

```python
from google import genai
from google.genai import types
import wave, os

client = genai.Client(api_key="YOUR_GOOGLE_KEY")

prompt = """TTS the following conversation between Alex and Maya:

Alex: Hey Maya, have you tried the new Gemini TTS?
Maya: Not yet! I heard it supports seventy languages now."""

response = client.models.generate_content(
    model="gemini-3.1-flash-tts-preview",
    contents=prompt,
    config=types.GenerateContentConfig(
        response_modalities=["AUDIO"],
        speech_config=types.SpeechConfig(
            multi_speaker_voice_config=types.MultiSpeakerVoiceConfig(
                speaker_voice_configs=[
                    types.SpeakerVoiceConfig(
                        speaker='Alex',
                        voice_config=types.VoiceConfig(
                            prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name='Kore')
                        )
                    ),
                    types.SpeakerVoiceConfig(
                        speaker='Maya',
                        voice_config=types.VoiceConfig(
                            prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name='Puck')
                        )
                    ),
                ]
            )
        )
    )
)

# Save as WAV (24kHz mono PCM)
audio_data = response.candidates[0].content.parts[0].inline_data.data
with wave.open("output.wav", "wb") as wf:
    wf.setnchannels(1)
    wf.setsampwidth(2)
    wf.setframerate(24000)
    wf.writeframes(audio_data)
```

## Available Voices (30 total)
| Voice | Tone |
|-------|------|
| Zephyr | Bright |
| Puck | Upbeat |
| Kore | Firm |
| Fenrir | Excitable |
| + 26 more | |

Full list: https://ai.google.dev/gemini-api/docs/speech-generation

## Audio Tags (Inline)
Embed in text for expressive control:
- `[short pause]`, `[long pause]` — pacing
- `[whisper]` — whispered delivery
- `[laugh]`, `[chuckle]` — vocal expressions
- `[breath]`, `[inhale]` — breathing sounds

## Scene Direction
Set environment and mood at the top of your prompt:
```
Scene: A lively coffee shop. Background chatter.
Joe (warm, slightly amused): How's the new project going?
Jane (energetic, faster pace): Oh man, you won't believe what happened...
```

## Models
| Model | Multi-Speaker | Pricing (per 1M tokens) |
|-------|:---:|---|
| `gemini-3.1-flash-tts-preview` | ✓ | Input $1.00, Output $20.00 (~$1.50/hr audio) |
| `gemini-2.5-flash-preview-tts` | ✓ | Input $0.50, Output $10.00 (~$0.90/hr audio) |
| `gemini-2.5-pro-preview-tts` | ✓ | Input $1.00, Output $20.00 (~$1.50/hr) |

25 audio tokens = 1 second of audio. 32K token context window.

## Converting Output for Telegram
```bash
# OGG voice message (Telegram)
ffmpeg -y -i output.wav -c:a libopus -b:a 64k output.ogg

# MP3 (general use)
ffmpeg -y -i output.wav -c:a libmp3lame -b:a 128k output.mp3
```

## Pitfalls
1. **Wrong key format**: Google's SDK rejects OpenRouter (`sk-or-...`) keys. Must be native Google (`AIza...`).
2. **No streaming**: TTS does not support streaming — chunk long podcasts into segments.
3. **Model names change**: Use exact model IDs from docs, not aliases. As of 2026-04-20: `gemini-3.1-flash-tts-preview`.
4. **Speaker names must match**: The `speaker` field in `SpeakerVoiceConfig` must match the names used in the prompt text exactly.
5. **File parameter ordering**: N/A for TTS (this is an STT pitfall, but worth noting for the reverse workflow).

## Podcastfy Pipeline Integration

Gemini 3.1 Flash TTS is integrated into the podcastfy pipeline as a drop-in TTS backend.

### Files Modified
- **Provider**: `~/.hermes/tools/podcastfy/venv/lib/python3.11/site-packages/podcastfy/tts/providers/gemini_genai.py`
- **Factory**: `~/.hermes/tools/podcastfy/venv/lib/python3.11/site-packages/podcastfy/tts/factory.py` — registered as `gemini_genai`
- **TextToSpeech**: `~/.hermes/tools/podcastfy/venv/lib/python3.11/site-packages/podcastfy/text_to_speech.py` — routes to multi-speaker generation
- **Server**: `~/.hermes/tools/podcastfy/podcast_server.py` — accepts `tts_model` param per request
- **Config**: `~/.hermes/tools/podcastfy/.env` — `GEMINI_API_KEY`, `GEMINI_VOICE1`, `GEMINI_VOICE2`, `DEFAULT_TTS_MODEL`

### Usage via Server
```bash
# Start server
cd ~/.hermes/tools/podcastfy && source venv/bin/activate && python podcast_server.py

# Generate podcast with Gemini TTS
curl -X POST http://localhost:8765/generate \
  -H "Content-Type: application/json" \
  -d '{"topic": "Your topic", "tts_model": "gemini_genai"}'
```

### Usage via Python
```python
from podcastfy.text_to_speech import TextToSpeech
tts = TextToSpeech(model='gemini_genai')
tts.convert_to_speech(transcript_text, "output.mp3")
```

### Transcript Format (podcastfy)
podcastfy LLM generates `<Person1>/<Person2>` tagged transcripts:
```
<Person1> Welcome to the show!</Person1>
<Person2> Great to be here!</Person2>
```
The provider's `_parse_transcript()` converts these to Gemini's multi-speaker format.

### Integration Pitfalls
1. **Model name vs provider name**: `TextToSpeech(model='gemini_genai')` passes the string as both provider name AND model. The factory must NOT forward it as the model parameter, or Gemini API returns 404 for `models/gemini_genai`. Fixed in factory: when `model` is None/unset, don't pass it — let the provider use its default (`gemini-3.1-flash-tts-preview`).
2. **Mismatched closing tags**: The LLM sometimes generates `<Person1>text</Person2>` (wrong closing tag). The provider handles this with lenient fallback parsing — detects when strict matching finds fewer turns than opening tags, then switches to lenient pattern `r'<(Person[12])>(.*?)</Person[12]>'`.
3. **google-genai vs google-cloud**: The `geminimulti` provider uses `google.cloud.texttospeech_v1beta1` (old Studio API). The `gemini_genai` provider uses `google.genai` (new generative API). Completely different SDKs and capabilities.
4. **Config object**: `TextToSpeech` passes voice config via `conversation_config["text_to_speech"]["gemini_voice1"]`. The server builds this config when `tts_model == 'gemini_genai'`.
5. **Stale OpenRouter key in .env**: The podcastfy `.env` can hold a dead key while the main Hermes config has a working one. Always verify the key actually authenticates before debugging 503 errors — a 401 "User not found" means the key is revoked, not that the service is down.
6. **Missing API key in content_extractor.py**: `genai.Client()` called with no args uses default credentials which may fail. Fix: explicitly pass the API key from env.
7. **Gemini model 2.5 → 3.1 migration**: Two files hardcode `gemini-2.5-flash`:
   - `content_extractor.py` in `generate_topic_content`
   - `content_generator.py` default `model_name` param
   Both should be `gemini-3.1-flash-lite-preview` for content generation. TTS uses `gemini-3.1-flash-tts-preview`.
8. **GEMINI_GENAI_API_KEY attribute error**: The client code constructs the config key name from the tts_model string. For `gemini_genai` this creates `GEMINI_GENAI_API_KEY` which doesn't exist. Fix: strip `_GENAI` from the key name to get `GEMINI_API_KEY`, with env var fallback.

### .env Configuration
```
GEMINI_API_KEY=<native Google key starting with AQ.>
GEMINI_VOICE1=Kore
GEMINI_VOICE2=Puck
DEFAULT_TTS_MODEL=gemini_genai
```

## Comparison vs Alternatives
| Solution | Multi-Speaker | Price | Best For |
|---|---|---|---|
| Gemini TTS (podcastfy) | Native | ~$0.90-1.50/hr | Scripted podcasts, full pipeline |
| Gemini TTS (standalone) | Native | ~$0.90-1.50/hr | Custom scripts, fine control |
| xAI TTS | Stitching | $4.20/1M chars | Single-voice, cheapest |
| ElevenLabs | Projects (stitch) | $5-11/1M chars | High quality, voice cloning |
| Fish Audio | Unclear | $15/1M bytes | Best quality on TTS-Arena2 |
| Dia (self-host) | Native `[S1]/[S2]` | Free | Lightweight, lower quality |
