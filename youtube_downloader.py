import customtkinter as ctk
import threading
import os
import sys
from http.server import HTTPServer, BaseHTTPRequestHandler
import json
from urllib.parse import urlparse

# Импортируем yt-dlp напрямую как библиотеку
try:
    import yt_dlp
except ImportError:
    print("ОШИБКА: yt-dlp не установлен!")
    print("Установите его командой: pip install yt-dlp")
    print("Или: ./venv/bin/pip install yt-dlp")
    sys.exit(1)


class StatusHandler(BaseHTTPRequestHandler):
    """Простой HTTP сервер для статуса приложения"""
    def do_GET(self):
        if self.path == '/status' or self.path == '/':
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            response = {
                "status": "running",
                "service": "YouTube Downloader",
                "version": "1.0.0"
            }
            self.wfile.write(json.dumps(response).encode('utf-8'))
        else:
            self.send_response(404)
            self.end_headers()
    
    def log_message(self, format, *args):
        pass  # Отключаем логирование HTTP запросов


def start_status_server(port=8020):
    """Запуск HTTP сервера для статуса в отдельном потоке"""
    def run_server():
        server = HTTPServer(('127.0.0.1', port), StatusHandler)
        server.serve_forever()
    
    thread = threading.Thread(target=run_server, daemon=True)
    thread.start()
    print(f"Status server started on port {port}")


class YouTubeDownloader(ctk.CTk):
    def __init__(self):
        super().__init__()
        
        self.title("YouTube Downloader")
        self.geometry("700x500")
        
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")
        
        # Папка для загрузок (в директории проекта)
        self.download_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Downloads")
        os.makedirs(self.download_path, exist_ok=True)
        
        self.setup_ui()
    
    def setup_ui(self):
        # Заголовок
        self.title_label = ctk.CTkLabel(
            self, 
            text="YouTube Video Downloader", 
            font=ctk.CTkFont(size=24, weight="bold")
        )
        self.title_label.pack(pady=20)
        
        # Поле для ссылки
        self.url_entry = ctk.CTkEntry(
            self, 
            placeholder_text="Вставь ссылку на YouTube видео...",
            width=600,
            height=40,
            font=ctk.CTkFont(size=14)
        )
        self.url_entry.pack(pady=10)
        
        # Выбор качества
        self.quality_var = ctk.StringVar(value="1080")
        self.quality_frame = ctk.CTkFrame(self)
        self.quality_frame.pack(pady=10)
        
        ctk.CTkLabel(self.quality_frame, text="Качество:").pack(side="left", padx=5)
        
        qualities = [("4K", "2160"), ("1080p", "1080"), ("720p", "720"), ("480p", "480")]
        for text, value in qualities:
            ctk.CTkRadioButton(
                self.quality_frame, 
                text=text, 
                variable=self.quality_var, 
                value=value
            ).pack(side="left", padx=10)
        
        # Опция совместимого формата
        self.compatible_var = ctk.BooleanVar(value=True)
        self.compatible_check = ctk.CTkCheckBox(
            self,
            text="Совместимый формат (H.264 + AAC) - рекомендуется для всех плееров",
            variable=self.compatible_var,
            font=ctk.CTkFont(size=12)
        )
        self.compatible_check.pack(pady=5)
        
        # Кнопка скачивания
        self.download_btn = ctk.CTkButton(
            self, 
            text="Скачать видео",
            width=200,
            height=45,
            font=ctk.CTkFont(size=16, weight="bold"),
            command=self.start_download
        )
        self.download_btn.pack(pady=20)
        
        # Прогресс
        self.progress_label = ctk.CTkLabel(
            self, 
            text="",
            font=ctk.CTkFont(size=12)
        )
        self.progress_label.pack(pady=5)
        
        self.progress_bar = ctk.CTkProgressBar(self, width=600)
        self.progress_bar.pack(pady=10)
        self.progress_bar.set(0)
        
        # Статус
        self.status_text = ctk.CTkTextbox(self, width=600, height=120)
        self.status_text.pack(pady=10)
        
        # Путь загрузки
        self.path_label = ctk.CTkLabel(
            self,
            text=f"📁 Сохранение в: {self.download_path}",
            font=ctk.CTkFont(size=11)
        )
        self.path_label.pack(pady=5)
    
    def log(self, message):
        """Логирование сообщений в текстовое поле (thread-safe)"""
        self.after(0, self._log_impl, message)

    def _log_impl(self, message):
        """Внутренняя реализация логирования (вызывается в главном потоке)"""
        self.status_text.insert("end", message + "\n")
        self.status_text.see("end")

    def _update_progress(self, value, text=None, color=None):
        """Thread-safe обновление прогресс-бара"""
        self.after(0, self._update_progress_impl, value, text, color)

    def _update_progress_impl(self, value, text, color):
        """Внутренняя реализация обновления прогресса"""
        if value is not None:
            self.progress_bar.set(value)
        if text is not None:
            self.progress_label.configure(text=text)
        if color is not None:
            self.progress_bar.configure(progress_color=color)

    def _update_label(self, text, **kwargs):
        """Thread-safe обновление label"""
        self.after(0, lambda: self.progress_label.configure(text=text, **kwargs))
    
    def _is_valid_youtube_url(self, url):
        """Проверка валидности YouTube URL"""
        try:
            parsed = urlparse(url)
            allowed_domains = ['youtube.com', 'www.youtube.com', 'youtu.be', 'm.youtube.com']
            return parsed.scheme in ['http', 'https'] and parsed.netloc in allowed_domains
        except Exception:
            return False

    def start_download(self):
        url = self.url_entry.get().strip()

        if not url:
            self.log("❌ Вставь ссылку на видео!")
            return

        if not self._is_valid_youtube_url(url):
            self.log("❌ Это не похоже на ссылку YouTube")
            self.log("   Допустимые домены: youtube.com, youtu.be, m.youtube.com")
            return

        self.download_btn.configure(state="disabled", text="Загрузка...")
        self.progress_bar.set(0)
        self.status_text.delete("1.0", "end")

        # Копируем значения перед запуском потока для избежания race condition
        quality = self.quality_var.get()
        use_compatible = self.compatible_var.get()

        thread = threading.Thread(target=self.download_video, args=(url, quality, use_compatible))
        thread.daemon = True
        thread.start()
    
    def progress_hook(self, d):
        """Callback для отображения прогресса загрузки (вызывается из фонового потока)"""
        if d['status'] == 'downloading':
            try:
                # Получаем процент загрузки
                if 'total_bytes' in d and d['total_bytes'] > 0:
                    percent = (d['downloaded_bytes'] / d['total_bytes']) * 100
                elif 'total_bytes_estimate' in d and d['total_bytes_estimate'] > 0:
                    percent = (d['downloaded_bytes'] / d['total_bytes_estimate']) * 100
                else:
                    percent = 0

                # Thread-safe обновление UI
                self._update_progress(percent / 100, f"⬇️ Загрузка: {percent:.1f}%")

            except (KeyError, TypeError, ZeroDivisionError):
                pass

        elif d['status'] == 'finished':
            self.log("✅ Загрузка файлов завершена.")
            self._update_progress(None, "⏳ Ожидание обработки...", "orange")

    def postprocessor_hook(self, d):
        """Callback для отображения статуса обработки ffmpeg (вызывается из фонового потока)"""
        if d['status'] == 'started':
            self.log("⚙️ ЗАПУСК FFMPEG: Объединение и конвертация...")
            # Thread-safe обновление UI
            self.after(0, self._start_processing_animation)

        elif d['status'] == 'finished':
            self.log("⚙️ Обработка завершена.")
            # Thread-safe обновление UI
            self.after(0, self._finish_processing_animation)

    def _start_processing_animation(self):
        """Запуск анимации обработки (вызывается в главном потоке)"""
        self.progress_label.configure(
            text="⚠️ ИДЕТ ОБРАБОТКА! НЕ ОТКРЫВАЙТЕ ФАЙЛ!",
            text_color="red",
            font=ctk.CTkFont(size=14, weight="bold")
        )
        self.progress_bar.configure(progress_color="red")
        self.progress_bar.start()

    def _finish_processing_animation(self):
        """Завершение анимации обработки (вызывается в главном потоке)"""
        self.progress_bar.stop()
        self.progress_bar.configure(progress_color="green")
        self.progress_bar.set(1)
    
    def download_video(self, url, quality, use_compatible):
        """Скачивание видео используя yt-dlp API"""
        try:
            self.log(f"🎯 Выбранное качество: {quality}p")
            self.log(f"🔧 Совместимый формат: {'Да (H.264)' if use_compatible else 'Нет'}")
            self.log("🚀 Начинаю загрузку...")
            
            # Формат: скачиваем лучшее качество, перекодируем если нужна совместимость
            format_string = f'bestvideo[height<={quality}]+bestaudio/best[height<={quality}]/best'

            # Настройки yt-dlp
            ydl_opts = {
                'format': format_string,
                'js_runtimes': {'node': {}},  # Required for YouTube n-parameter challenge solving
                'outtmpl': os.path.join(self.download_path, '%(title).200s.%(ext)s'),
                'progress_hooks': [self.progress_hook],
                'postprocessor_hooks': [self.postprocessor_hook],
                'noplaylist': True,
                'keepvideo': False,
                'ignoreerrors': False,
            }

            # Если нужен совместимый формат - перекодируем в H.264 + AAC
            if use_compatible:
                # Merge to mkv first, then convert to mp4 with H.264+AAC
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
            
            # Создаем объект yt-dlp и скачиваем
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                self.log("📥 Получаю информацию о видео...")
                info = ydl.extract_info(url, download=False)
                title = info.get('title', 'Неизвестно')
                duration = info.get('duration', 0)
                
                # Показываем доступные форматы для отладки
                formats = info.get('formats', [])
                video_formats = [f for f in formats if f.get('vcodec') != 'none']
                audio_formats = [f for f in formats if f.get('acodec') != 'none']
                
                self.log(f"📺 Название: {title}")
                self.log(f"⏱️ Длительность: {duration // 60}:{duration % 60:02d}")
                self.log(f"🎬 Доступно видео форматов: {len(video_formats)}")
                self.log(f"🔊 Доступно аудио форматов: {len(audio_formats)}")
                self.log("")
                
                # Скачиваем
                self.log("⬇️ Начинаю скачивание файлов...")
                result = ydl.download([url])
                
                # Проверяем результат
                if result == 0:
                    self.log("✅ Скачивание успешно завершено")
                else:
                    self.log(f"⚠️ Скачивание завершилось с кодом: {result}")
            
            # Очищаем временные файлы если остались
            self.cleanup_temp_files()
            
            self.log("")
            self.log("=" * 50)
            self.log("✅ ВИДЕО УСПЕШНО СКАЧАНО!")
            self.log(f"📁 Файл сохранён в: {self.download_path}")
            self.log("=" * 50)
            # Thread-safe обновление UI
            self._update_progress(1, "100% - Готово!", "green")

        except yt_dlp.utils.DownloadError as e:
            self.log("")
            self.log("=" * 50)
            self.log(f"❌ ОШИБКА ЗАГРУЗКИ: {str(e)}")
            self.log("=" * 50)

        except Exception as e:
            self.log("")
            self.log("=" * 50)
            self.log(f"❌ ОШИБКА: {str(e)}")
            self.log("=" * 50)
            import traceback
            self.log(traceback.format_exc())

        finally:
            # Thread-safe обновление кнопки
            self.after(0, lambda: self.download_btn.configure(state="normal", text="Скачать видео"))
    
    def cleanup_temp_files(self):
        """Очистка временных файлов после скачивания"""
        import glob
        # Удаляем временные файлы с расширениями .fXXX
        temp_patterns = [
            os.path.join(self.download_path, '*.f[0-9]*.mp4'),
            os.path.join(self.download_path, '*.f[0-9]*.webm'),
            os.path.join(self.download_path, '*.f[0-9]*.m4a'),
            os.path.join(self.download_path, '*.temp.mp4'),
        ]

        for pattern in temp_patterns:
            for temp_file in glob.glob(pattern):
                try:
                    os.remove(temp_file)
                    self.log(f"🗑️ Удален временный файл: {os.path.basename(temp_file)}")
                except OSError as e:
                    self.log(f"⚠️ Не удалось удалить {os.path.basename(temp_file)}: {e}")


if __name__ == "__main__":
    # Запускаем HTTP сервер для статуса (порт из переменной окружения или 8020)
    try:
        status_port = int(os.environ.get('STATUS_PORT', 8020))
        if not (1 <= status_port <= 65535):
            raise ValueError("Port out of range")
    except ValueError:
        status_port = 8020

    start_status_server(status_port)

    app = YouTubeDownloader()
    app.mainloop()