#!/bin/bash
# Скрипт для проверки содержимого MP4 файлов

echo "============================================================"
echo "ПРОВЕРКА MP4 ФАЙЛОВ В ПАПКЕ DOWNLOADS"
echo "============================================================"
echo ""

cd "$(dirname "$0")/Downloads"

if [ ! "$(ls -A .)" ]; then
    echo "❌ Папка Downloads пуста"
    exit 1
fi

for file in *.mp4; do
    if [ -f "$file" ]; then
        echo "📁 Файл: $file"
        echo "📊 Размер: $(du -h "$file" | cut -f1)"
        echo ""
        echo "🔍 Содержимое:"
        
        # Проверяем потоки
        VIDEO_COUNT=$(ffprobe -v error -select_streams v -show_entries stream=codec_type -of csv=p=0 "$file" 2>/dev/null | wc -l | tr -d ' ')
        AUDIO_COUNT=$(ffprobe -v error -select_streams a -show_entries stream=codec_type -of csv=p=0 "$file" 2>/dev/null | wc -l | tr -d ' ')
        
        if [ "$VIDEO_COUNT" -gt 0 ]; then
            echo "   ✅ ВИДЕО: Найдено ($VIDEO_COUNT поток)"
            ffprobe -v error -select_streams v:0 -show_entries stream=codec_name,width,height -of default=noprint_wrappers=1:nokey=0 "$file" 2>/dev/null | sed 's/^/      /'
        else
            echo "   ❌ ВИДЕО: НЕ НАЙДЕНО"
        fi
        
        if [ "$AUDIO_COUNT" -gt 0 ]; then
            echo "   ✅ АУДИО: Найдено ($AUDIO_COUNT поток)"
            ffprobe -v error -select_streams a:0 -show_entries stream=codec_name -of default=noprint_wrappers=1:nokey=0 "$file" 2>/dev/null | sed 's/^/      /'
        else
            echo "   ❌ АУДИО: НЕ НАЙДЕНО"
        fi
        
        echo ""
        echo "------------------------------------------------------------"
        echo ""
    fi
done

echo "Проверка завершена!"
