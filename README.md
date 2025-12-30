# YouTube Downloader

A modern YouTube video downloader with both desktop GUI and web interface options. Built with Python, using yt-dlp for reliable video+audio downloads.

## Features

- **Dual Interface**: Desktop GUI (CustomTkinter) and Web UI (Flask)
- **Quality Selection**: 4K, 1080p, 720p, 480p, and lower resolutions
- **Compatible Format Mode**: Transcodes to H.264 + AAC for universal playback
- **Video + Audio**: Always downloads complete files with both streams
- **Real-time Progress**: Live download progress tracking
- **Docker Support**: Run the web version in a container

## Quick Start

### Option 1: Desktop GUI (macOS)

Double-click `YouTube Downloader.command` or run:

```bash
./run.sh
```

### Option 2: Web Interface

```bash
# Using virtual environment
./venv/bin/python3 web_app.py

# Open in browser
open http://localhost:8020
```

### Option 3: Docker

```bash
docker-compose up -d

# Access at http://localhost:8020
```

## Installation

### Prerequisites

- Python 3.8+
- FFmpeg (required for video processing)

### macOS

```bash
# Install FFmpeg
brew install ffmpeg

# Clone the repository
git clone git@github.com:kantaria/Youtube-Downloader.git
cd Youtube-Downloader

# Create virtual environment
python3 -m venv venv

# Install dependencies
./venv/bin/pip install -r requirements.txt
```

### Linux

```bash
# Install FFmpeg (Ubuntu/Debian)
sudo apt-get update && sudo apt-get install -y ffmpeg python3-tk

# Clone and setup
git clone git@github.com:kantaria/Youtube-Downloader.git
cd Youtube-Downloader
python3 -m venv venv
./venv/bin/pip install -r requirements.txt
```

### Windows

```powershell
# Install FFmpeg via Chocolatey or download from https://ffmpeg.org
choco install ffmpeg

# Clone and setup
git clone git@github.com:kantaria/Youtube-Downloader.git
cd Youtube-Downloader
python -m venv venv
.\venv\Scripts\pip install -r requirements.txt

# Run web version
.\venv\Scripts\python web_app.py
```

## Usage

### Desktop Application

1. Launch the app using `./run.sh` or double-click `YouTube Downloader.command`
2. Paste a YouTube URL
3. Select desired quality (4K, 1080p, 720p, 480p)
4. Enable "Compatible Format" for H.264+AAC encoding (recommended)
5. Click "Download Video"
6. Find your video in the `Downloads/` folder

### Web Interface

1. Start the server: `./venv/bin/python3 web_app.py`
2. Open http://localhost:8020 in your browser
3. Paste a YouTube URL
4. Select quality and format options
5. Click Download
6. Monitor progress in real-time
7. Download the file when ready

### Docker Deployment

```bash
# Build and run
docker-compose up -d

# View logs
docker-compose logs -f

# Stop
docker-compose down
```

Downloaded files are persisted in the `./Downloads` volume.

## Project Structure

```
Youtube-Downloader/
├── youtube_downloader.py  # Desktop GUI application
├── web_app.py             # Flask web server
├── templates/
│   └── index.html         # Web UI template
├── Downloads/             # Downloaded videos (gitignored)
├── Dockerfile             # Container configuration
├── docker-compose.yml     # Docker orchestration
├── requirements.txt       # Python dependencies
├── run.sh                 # Launch script (Linux/macOS)
└── YouTube Downloader.command  # macOS launcher
```

## Compatible Format Mode

When enabled, videos are transcoded to H.264 (video) + AAC (audio) format. This ensures:

- Universal playback on all devices and players
- Compatibility with video editors (Final Cut Pro, DaVinci Resolve, etc.)
- Proper playback in QuickTime, VLC, and other players

**Trade-offs:**
- Longer download time (transcoding required)
- Slight quality reduction from re-encoding

## API Endpoints (Web Version)

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | Web UI |
| `/download` | POST | Start a download |
| `/status/<id>` | GET | Check download progress |
| `/downloads` | GET | List completed downloads |
| `/downloads/<filename>` | GET | Download a file |

### Example API Usage

```bash
# Start a download
curl -X POST http://localhost:8020/download \
  -H "Content-Type: application/json" \
  -d '{"url": "https://www.youtube.com/watch?v=VIDEO_ID", "quality": "1080", "compatible": true}'

# Check status
curl http://localhost:8020/status/<download_id>
```

## Troubleshooting

### Video won't play
- Enable "Compatible Format (H.264 + AAC)" option
- Try a different player (VLC recommended)

### Download errors
- Ensure FFmpeg is installed: `ffmpeg -version`
- Update yt-dlp: `./venv/bin/pip install --upgrade yt-dlp`

### No audio in downloaded file
- Check file with: `ffprobe -v error -show_entries stream=codec_type Downloads/filename.mp4`
- Enable Compatible Format mode and re-download

### Web interface not loading
- Check if port 8020 is available
- View logs: `docker-compose logs` (if using Docker)

## Verify Downloaded Files

```bash
# Check video/audio streams
ffprobe -v error -show_entries stream=codec_type,codec_name -of default=noprint_wrappers=1 "Downloads/video.mp4"

# Expected output:
# codec_name=h264
# codec_type=video
# codec_name=aac
# codec_type=audio
```

## Requirements

- Python 3.8+
- FFmpeg
- yt-dlp
- CustomTkinter (for desktop GUI)
- Flask + Flask-CORS (for web interface)

## License

This project is licensed under the GNU General Public License v3.0 - see the [LICENSE](LICENSE) file for details.

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.
