---
name: video-transcriber
description: >
  Download video/audio from URLs (YouTube, X/Twitter, etc.) and transcribe to text.
  Uses yt-dlp for media fetch, audio normalization, and Whisper for transcription.
  Perfect for: podcast episodes, X videos, YouTube tutorials, interviews, lectures.
version: 1.0.0
author: Hermes Agent
metadata:
  hermes:
    tags: [media, transcription, youtube, audio, whisper]
    related_skills: [whisper, youtube-content]
---

# Video Transcriber

Download video/audio from URLs and transcribe to text. Supports YouTube, X/Twitter, TikTok, and most video platforms.

**Pipeline:** URL → yt-dlp (media fetch) → audio normalization → Whisper (transcribe)

## Prerequisites

Requires yt-dlp and openai-whisper Python packages installed in the Hermes venv.

## Usage

### Transcribe a video

```bash
# Basic transcription
python3 ~/.hermes/skills/video-transcriber/transcribe.py "https://youtube.com/watch?v=..."

# With custom Whisper model (tiny/base/small/medium/large)
python3 ~/.hermes/skills/video-transcriber/transcribe.py "URL" --model medium

# Output to specific file
python3 ~/.hermes/skills/video-transcriber/transcribe.py "URL" --output transcript.txt

# Include timestamps
python3 ~/.hermes/skills/video-transcriber/transcribe.py "URL" --timestamps
```

### Supported URLs

- YouTube (videos, shorts, playlists)
- X/Twitter videos
- TikTok
- Instagram reels/posts
- Vimeo
- Most sites supported by yt-dlp

## Output Format

```
[00:00:00] First words spoken...
[00:00:15] Next segment...
[00:01:30] And so on...
```

Or without timestamps:
```
Full transcript text as a continuous paragraph...
```

## Notes

- Downloads audio as WAV (16kHz, mono) for Whisper compatibility
- Automatically cleans up temporary files after transcription
- Whisper model sizes: tiny (39M) → base (74M) → small (244M) → medium (769M) → large (1550M)
- Default is "base" for speed/quality balance
- For long videos, transcription may take several minutes
