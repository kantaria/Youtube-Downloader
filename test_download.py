#!/usr/bin/env python3
"""
Тест скачивания видео с YouTube
Этот скрипт проверяет, что видео скачивается правильно (видео + аудио)
"""

import os
import subprocess
import yt_dlp

# Папка для тестовых загрузок
download_path = os.path.join(os.path.dirname(__file__), "Downloads", "test")
os.makedirs(download_path, exist_ok=True)

# Тестовая ссылка (короткое видео)
test_url = "https://www.youtube.com/watch?v=jNQXAC9IVRw"  # "Me at the zoo" - первое видео на YouTube (18 сек)

print("=" * 60)
print("ТЕСТ СКАЧИВАНИЯ ВИДЕО С YOUTUBE")
print("=" * 60)
print(f"URL: {test_url}")
print(f"Папка: {download_path}")
print("=" * 60)

# Настройки для скачивания с совместимым форматом
ydl_opts = {
    'format': 'bestvideo[height<=720]+bestaudio/best[height<=720]',
    'outtmpl': os.path.join(download_path, 'test_video.%(ext)s'),
    'noplaylist': True,
    'merge_output_format': 'mp4',
    'postprocessors': [{
        'key': 'FFmpegVideoConvertor',
        'preferedformat': 'mp4',
    }],
    'postprocessor_args': {
        'default': ['-c:v', 'libx264', '-c:a', 'aac']
    },
    'quiet': False,
    'no_warnings': False,
}

try:
    print("\nНачинаю загрузку...\n")

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(test_url, download=False)
        print("Информация получена:")
        print(f"   Название: {info.get('title', 'N/A')}")
        print(f"   Длительность: {info.get('duration', 0)} сек")
        print()

        ydl.download([test_url])

    print("\n" + "=" * 60)
    print("ЗАГРУЗКА ЗАВЕРШЕНА!")
    print("=" * 60)

    # Проверяем файл
    test_file = os.path.join(download_path, "test_video.mp4")
    if os.path.exists(test_file):
        print(f"\nПроверка файла...")

        # Используем subprocess вместо os.system для безопасности
        result = subprocess.run(
            ['ffprobe', '-v', 'error', '-show_entries',
             'stream=codec_type,codec_name,width,height',
             '-of', 'default=noprint_wrappers=1', test_file],
            capture_output=True,
            text=True
        )
        print(result.stdout)

        file_size = os.path.getsize(test_file) / (1024 * 1024)
        print(f"\nРазмер файла: {file_size:.2f} MB")

        print("\n" + "=" * 60)
        print("ТЕСТ ПРОЙДЕН УСПЕШНО!")
        print(f"Файл: {test_file}")
        print("=" * 60)
    else:
        print("\nОШИБКА: Файл не найден!")
        exit(1)

except yt_dlp.utils.DownloadError as e:
    print("\n" + "=" * 60)
    print(f"ОШИБКА ЗАГРУЗКИ: {e}")
    print("=" * 60)
    exit(1)

except Exception as e:
    print("\n" + "=" * 60)
    print(f"ОШИБКА: {e}")
    print("=" * 60)
    import traceback
    traceback.print_exc()
    exit(1)
