#!/bin/bash
# YouTube Downloader - Quick Start
# Double-click to start server and open browser

cd "$(dirname "$0")"

PORT=${STATUS_PORT:-8020}

# Check if server is already running
if curl -s http://localhost:$PORT > /dev/null 2>&1; then
    echo "Server already running!"
    open http://localhost:$PORT
    exit 0
fi

echo "Starting YouTube Downloader..."

# Start server in background using venv python
./venv/bin/python3 web_app.py &
SERVER_PID=$!

# Wait for server to start (max 30 seconds)
echo "Waiting for server to start..."
for i in {1..30}; do
    if curl -s http://localhost:$PORT > /dev/null 2>&1; then
        echo "Server started!"
        open http://localhost:$PORT
        echo ""
        echo "Server running at http://localhost:$PORT"
        echo "Press Ctrl+C to stop"
        wait $SERVER_PID
        exit 0
    fi
    sleep 1
done

echo "Failed to start server"
kill $SERVER_PID 2>/dev/null
exit 1
