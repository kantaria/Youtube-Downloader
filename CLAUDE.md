# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

YouTube Downloader is a desktop/web application for downloading YouTube videos. It has two modes:
- **Desktop GUI**: CustomTkinter-based application (`youtube_downloader.py`)
- **Web Interface**: Flask-based web app (`web_app.py`) for browser/Docker usage

The app uses yt-dlp Python API directly (not subprocess) for reliable video+audio downloads with optional H.264+AAC transcoding.

## Commands

### Run Desktop GUI (macOS)
```bash
./run.sh
# or double-click "YouTube Downloader.command"
```

### Run Web Version
```bash
./venv/bin/python3 web_app.py
# Accessible at http://localhost:8020
```

### Docker
```bash
docker-compose up -d
# Web version runs on port 8020
```

### Install Dependencies
```bash
python3 -m venv venv
./venv/bin/pip install -r requirements.txt
```

### Test Download Functionality
```bash
./venv/bin/python3 test_download.py
```

### Verify Downloaded Files
```bash
./check_files.sh
# Uses ffprobe to check video/audio streams
```

## Architecture

```
├── youtube_downloader.py  # Desktop GUI (CustomTkinter + yt-dlp)
├── web_app.py             # Flask web API with browser UI
├── templates/index.html   # Web UI template
├── Downloads/             # Default download directory
└── venv/                  # Python virtual environment
```

**Key patterns:**
- Both apps share the same download logic using yt-dlp Python API
- Downloads run in background threads with progress callbacks
- `progress_hooks` and `postprocessor_hooks` provide UI feedback
- Compatible format option transcodes to H.264+AAC using FFmpeg

**Dependencies:** customtkinter, yt-dlp, flask, flask-cors, ffmpeg (system)

## yt-dlp Configuration

The format string `bestvideo[height<=QUALITY]+bestaudio/best[height<=QUALITY]/best` ensures video+audio are downloaded (not audio-only).

Compatible format adds FFmpeg postprocessors:
```python
'postprocessor_args': {
    'default': ['-c:v', 'libx264', '-preset', 'medium', '-crf', '23', '-c:a', 'aac', '-b:a', '192k']
}
```
