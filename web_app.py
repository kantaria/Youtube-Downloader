#!/usr/bin/env python3
"""
Веб-версия YouTube Downloader для работы в браузере
"""
from flask import Flask, request, jsonify, send_from_directory, render_template
from flask_cors import CORS
import yt_dlp
import os
import threading
import time
import uuid
from urllib.parse import urlparse
from collections import OrderedDict

app = Flask(__name__, template_folder='templates')
CORS(app)

# Путь для загрузок
DOWNLOAD_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Downloads")
os.makedirs(DOWNLOAD_PATH, exist_ok=True)

# Thread-safe хранилище статусов загрузок
download_status = OrderedDict()
download_status_lock = threading.Lock()

# Настройки
MAX_DOWNLOAD_STATUS_ENTRIES = 100  # Максимум записей в истории
STATUS_TTL_SECONDS = 3600  # Время жизни записи (1 час)
ALLOWED_QUALITIES = ['144', '240', '360', '480', '720', '1080', '1440', '2160']
ALLOWED_YOUTUBE_DOMAINS = ['youtube.com', 'www.youtube.com', 'youtu.be', 'm.youtube.com']


def is_valid_youtube_url(url):
    """Проверка валидности YouTube URL"""
    try:
        parsed = urlparse(url)
        return parsed.scheme in ['http', 'https'] and parsed.netloc in ALLOWED_YOUTUBE_DOMAINS
    except Exception:
        return False


def cleanup_old_statuses():
    """Удаление старых записей из download_status"""
    current_time = time.time()
    with download_status_lock:
        # Удаляем записи старше TTL
        keys_to_delete = [
            key for key, value in download_status.items()
            if current_time - value.get('created_at', 0) > STATUS_TTL_SECONDS
        ]
        for key in keys_to_delete:
            del download_status[key]

        # Если всё ещё слишком много записей, удаляем самые старые
        while len(download_status) > MAX_DOWNLOAD_STATUS_ENTRIES:
            download_status.popitem(last=False)


def set_download_status(download_id, status_data):
    """Thread-safe установка статуса загрузки"""
    with download_status_lock:
        if download_id in download_status:
            download_status[download_id].update(status_data)
        else:
            status_data['created_at'] = time.time()
            download_status[download_id] = status_data


def get_download_status(download_id):
    """Thread-safe получение статуса загрузки"""
    with download_status_lock:
        return download_status.get(download_id, None)


def download_video(url, quality, compatible, download_id):
    """Загрузка видео в отдельном потоке"""
    try:
        # Always get best quality, re-encode to H.264 if compatible mode
        format_string = f'bestvideo[height<={quality}]+bestaudio/best[height<={quality}]/best'

        ydl_opts = {
            'format': format_string,
            'js_runtimes': {'node': {}},  # Required for YouTube n-parameter challenge solving
            'outtmpl': os.path.join(DOWNLOAD_PATH, '%(title).200s.%(ext)s'),
            'noplaylist': True,
            'keepvideo': False,
            'ignoreerrors': False,
            'progress_hooks': [lambda d: update_progress(download_id, d)],
        }

        if compatible:
            # Merge to mkv first, then convert to mp4 with H.264+AAC
            # This ensures re-encoding happens (VideoConvertor skips if already mp4)
            ydl_opts['merge_output_format'] = 'mkv'
            ydl_opts['postprocessors'] = [
                {
                    'key': 'FFmpegVideoConvertor',
                    'preferedformat': 'mp4',
                },
                {
                    'key': 'FFmpegMetadata',
                }
            ]
            ydl_opts['postprocessor_args'] = {
                'VideoConvertor': ['-c:v', 'libx264', '-preset', 'medium', '-crf', '23', '-c:a', 'aac', '-b:a', '192k']
            }
        else:
            ydl_opts['merge_output_format'] = 'mp4'

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([url])

        set_download_status(download_id, {
            'status': 'finished',
            'message': 'Видео успешно скачано!',
            'progress': 100
        })

    except yt_dlp.utils.DownloadError as e:
        set_download_status(download_id, {
            'status': 'error',
            'message': f'Ошибка загрузки: {str(e)}'
        })

    except Exception as e:
        set_download_status(download_id, {
            'status': 'error',
            'message': 'Произошла ошибка при загрузке'
        })


def update_progress(download_id, d):
    """Обновление прогресса загрузки"""
    if get_download_status(download_id) is None:
        return

    if d['status'] == 'downloading':
        try:
            if 'total_bytes' in d and d['total_bytes'] > 0:
                percent = (d['downloaded_bytes'] / d['total_bytes']) * 100
            elif 'total_bytes_estimate' in d and d['total_bytes_estimate'] > 0:
                percent = (d['downloaded_bytes'] / d['total_bytes_estimate']) * 100
            else:
                percent = 0

            speed = d.get('speed', 0)
            if speed:
                speed_mb = speed / (1024 * 1024)
                message = f'Загрузка: {percent:.1f}% ({speed_mb:.2f} MB/s)'
            else:
                message = f'Загрузка: {percent:.1f}%'

            set_download_status(download_id, {
                'status': 'downloading',
                'progress': percent,
                'message': message
            })

        except (KeyError, TypeError, ZeroDivisionError):
            pass


@app.route('/')
def index():
    """Главная страница"""
    return render_template('index.html')


@app.route('/api/download', methods=['POST'])
def download():
    """API для начала загрузки"""
    try:
        data = request.get_json(silent=True)
        if not data:
            return jsonify({'error': 'Неверный формат данных (ожидается JSON)'}), 400

        url = data.get('url', '').strip()
        quality = data.get('quality', '1080')
        compatible = data.get('compatible', True)

        # Валидация URL
        if not url:
            return jsonify({'error': 'URL не указан'}), 400

        if not is_valid_youtube_url(url):
            return jsonify({'error': 'Это не похоже на ссылку YouTube'}), 400

        # Валидация качества
        if quality not in ALLOWED_QUALITIES:
            return jsonify({'error': f'Недопустимое качество. Разрешены: {", ".join(ALLOWED_QUALITIES)}'}), 400

        # Очистка старых записей
        cleanup_old_statuses()

        download_id = str(uuid.uuid4())

        set_download_status(download_id, {
            'status': 'downloading',
            'progress': 0,
            'message': 'Инициализация...'
        })

        # Запускаем загрузку в отдельном потоке
        thread = threading.Thread(
            target=download_video,
            args=(url, quality, compatible, download_id),
            daemon=True
        )
        thread.start()

        return jsonify({'download_id': download_id})

    except Exception:
        return jsonify({'error': 'Произошла ошибка сервера'}), 500


@app.route('/api/status/<download_id>')
def status(download_id):
    """API для получения статуса загрузки"""
    # Валидация формата UUID
    try:
        uuid.UUID(download_id)
    except ValueError:
        return jsonify({'error': 'Неверный формат ID'}), 400

    status_data = get_download_status(download_id)
    if status_data is None:
        return jsonify({'error': 'Download ID не найден'}), 404

    # Не возвращаем внутренние поля клиенту
    response = {
        'status': status_data.get('status'),
        'progress': status_data.get('progress', 0),
        'message': status_data.get('message', '')
    }
    return jsonify(response)


@app.route('/api/files')
def list_files():
    """Список скачанных файлов"""
    try:
        files = []
        if os.path.exists(DOWNLOAD_PATH):
            for filename in os.listdir(DOWNLOAD_PATH):
                # Пропускаем скрытые файлы и директории
                if filename.startswith('.'):
                    continue
                filepath = os.path.join(DOWNLOAD_PATH, filename)
                if os.path.isfile(filepath):
                    files.append({
                        'name': filename,
                        'size': os.path.getsize(filepath),
                        'path': f'/api/download/{filename}'
                    })
        return jsonify({'files': files})
    except OSError:
        return jsonify({'error': 'Ошибка при чтении списка файлов'}), 500


@app.route('/api/download/<path:filename>')
def download_file(filename):
    """Скачать файл"""
    # Защита от path traversal
    if '..' in filename or filename.startswith('/') or filename.startswith('\\'):
        return jsonify({'error': 'Недопустимое имя файла'}), 400

    # Проверяем, что файл существует и находится в DOWNLOAD_PATH
    safe_path = os.path.join(DOWNLOAD_PATH, filename)
    real_path = os.path.realpath(safe_path)

    # Убеждаемся, что real_path находится внутри DOWNLOAD_PATH
    if not real_path.startswith(os.path.realpath(DOWNLOAD_PATH)):
        return jsonify({'error': 'Доступ запрещён'}), 403

    if not os.path.exists(real_path) or not os.path.isfile(real_path):
        return jsonify({'error': 'Файл не найден'}), 404

    return send_from_directory(DOWNLOAD_PATH, filename, as_attachment=True)


if __name__ == '__main__':
    try:
        port = int(os.environ.get('STATUS_PORT', 8020))
        if not (1 <= port <= 65535):
            raise ValueError("Port out of range")
    except ValueError:
        port = 8020

    print(f"Starting YouTube Downloader web app on port {port}")
    app.run(host='0.0.0.0', port=port, debug=False)
