FROM python:3.11-slim

WORKDIR /app

# Install system dependencies for GUI and ffmpeg (needed for video processing)
RUN apt-get update && apt-get install -y \
    python3-tk \
    ffmpeg \
    xvfb \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first for better caching
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy application files
COPY . .

# Create Downloads directory
RUN mkdir -p Downloads

# Note: GUI applications in Docker require X11 forwarding or a virtual display
# For headless operation, you can use xvfb
# For GUI access, you need to mount X11 socket: -v /tmp/.X11-unix:/tmp/.X11-unix -e DISPLAY=$DISPLAY
# Запускаем веб-версию по умолчанию
CMD ["python3", "web_app.py"]

