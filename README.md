# vid-downloader

Небольшой Bash-скрипт для скачивания разрешённых видео с YouTube и Instagram
через [yt-dlp](https://github.com/yt-dlp/yt-dlp).

## Возможности

- видео в максимальном качестве или с ограничением до 2160p–360p;
- извлечение аудио в MP3;
- авторизация через Firefox, Chromium, Chrome, Brave, Edge, Opera и Vivaldi;
- скачивание плейлистов только при явном включении;
- автоматическая установка и проверка SHA-256 официального `yt-dlp`;
- работа без `sudo` после установки скрипта.

## Требования

- Linux;
- Bash;
- Python 3;
- FFmpeg;
- curl.

Для Arch Linux:

```bash
sudo pacman -S python ffmpeg curl
```

## Установка

```bash
sudo install -m 755 vid.sh /usr/local/bin/vid
```

## Использование

```bash
vid 'https://youtu.be/VIDEO_ID'
vid -q 1080 'https://www.youtube.com/watch?v=VIDEO_ID'
vid -a 'https://www.instagram.com/reel/REEL_ID/'
vid -b firefox 'https://www.instagram.com/reel/REEL_ID/'
vid --help
```

Ссылки с символом `&` необходимо заключать в кавычки.

Скачивайте только свои материалы или контент, на который у вас есть разрешение.
