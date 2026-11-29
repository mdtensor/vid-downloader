#!/usr/bin/env bash

set -Eeuo pipefail

PROGRAM_NAME=${0##*/}
DEFAULT_OUTPUT_DIR="${HOME}/Videos/Video Downloads"
OUTPUT_DIR=$DEFAULT_OUTPUT_DIR
MODE=video
QUALITY=best
BROWSER=
COOKIES_FILE=
ALLOW_PLAYLIST=0
LIST_FORMATS=0
UPDATE_ONLY=0

usage() {
    cat <<EOF
Скачивание разрешённых видео с YouTube и Instagram.

Использование:
  ${PROGRAM_NAME} [параметры] "ССЫЛКА" ["ССЫЛКА" ...]
  ${PROGRAM_NAME} --update

Параметры:
  -o, --output ПАПКА      Папка загрузки
                           По умолчанию: ${DEFAULT_OUTPUT_DIR}
  -a, --audio             Скачать только аудио в MP3
  -q, --quality КАЧЕСТВО  best, 2160, 1440, 1080, 720, 480 или 360
                           По умолчанию: best
  -b, --browser БРАУЗЕР   Взять авторизацию из браузера:
                           firefox, chromium, chrome, brave, edge,
                           opera или vivaldi
  -c, --cookies ФАЙЛ      Использовать cookies.txt (формат Netscape)
  -p, --playlist          Разрешить скачивание плейлиста целиком
      --list-formats      Показать доступные форматы, не скачивая
      --update            Установить или обновить yt-dlp
  -h, --help              Показать эту справку

Примеры:
  ${PROGRAM_NAME} "https://youtu.be/VIDEO_ID"
  ${PROGRAM_NAME} -q 1080 "https://www.youtube.com/watch?v=VIDEO_ID"
  ${PROGRAM_NAME} -a "https://www.instagram.com/reel/REEL_ID/"
  ${PROGRAM_NAME} -b firefox "https://www.instagram.com/reel/REEL_ID/"

Если в ссылке есть знак &, обязательно заключите всю ссылку в кавычки.
Скачивайте только свои материалы или контент, на который у вас есть разрешение.
EOF
}

fail() {
    printf 'Ошибка: %s\n' "$*" >&2
    exit 1
}

need_value() {
    [[ $# -ge 2 && -n ${2:-} ]] || fail "для параметра $1 не указано значение"
}

urls=()
while (($#)); do
    case "$1" in
        -o|--output)
            need_value "$@"
            OUTPUT_DIR=$2
            shift 2
            ;;
        -a|--audio)
            MODE=audio
            shift
            ;;
        -q|--quality)
            need_value "$@"
            QUALITY=$2
            shift 2
            ;;
        -b|--browser)
            need_value "$@"
            BROWSER=${2,,}
            shift 2
            ;;
        -c|--cookies)
            need_value "$@"
            COOKIES_FILE=$2
            shift 2
            ;;
        -p|--playlist)
            ALLOW_PLAYLIST=1
            shift
            ;;
        --list-formats)
            LIST_FORMATS=1
            shift
            ;;
        --update)
            UPDATE_ONLY=1
            shift
            ;;
        -h|--help)
            usage
            exit 0
            ;;
        --)
            shift
            urls+=("$@")
            break
            ;;
        -*)
            fail "неизвестный параметр: $1 (справка: --help)"
            ;;
        *)
            urls+=("$1")
            shift
            ;;
    esac
done

case "$QUALITY" in
    best|2160|1440|1080|720|480|360) ;;
    *) fail "неподдерживаемое качество '$QUALITY'" ;;
esac

case "$BROWSER" in
    ''|firefox|chromium|chrome|brave|edge|opera|vivaldi) ;;
    *) fail "неподдерживаемый браузер '$BROWSER'" ;;
esac

if [[ -n $COOKIES_FILE && -n $BROWSER ]]; then
    fail "используйте либо --browser, либо --cookies, но не оба сразу"
fi
if [[ -n $COOKIES_FILE && ! -r $COOKIES_FILE ]]; then
    fail "файл cookies не найден или недоступен: $COOKIES_FILE"
fi

data_dir="${XDG_DATA_HOME:-${HOME}/.local/share}/video-downloader"
local_ytdlp="${data_dir}/yt-dlp"

install_ytdlp() {
    command -v curl >/dev/null 2>&1 || fail "нужен curl (в Arch Linux: sudo pacman -S curl)"
    command -v python3 >/dev/null 2>&1 || fail "нужен Python 3 (в Arch Linux: sudo pacman -S python)"
    command -v sha256sum >/dev/null 2>&1 || fail "не найдена утилита sha256sum"

    mkdir -p "$data_dir"
    local temporary_file checksum_file expected_hash actual_hash
    temporary_file=$(mktemp "${data_dir}/yt-dlp.download.XXXXXX")
    checksum_file=$(mktemp "${data_dir}/yt-dlp.checksums.XXXXXX")
    trap 'rm -f -- "${temporary_file:-}" "${checksum_file:-}"' RETURN

    printf 'Загружаю официальный yt-dlp…\n'
    curl --fail --location --show-error --silent \
        --proto '=https' --tlsv1.2 \
        'https://github.com/yt-dlp/yt-dlp/releases/latest/download/yt-dlp' \
        --output "$temporary_file"
    curl --fail --location --show-error --silent \
        --proto '=https' --tlsv1.2 \
        'https://github.com/yt-dlp/yt-dlp/releases/latest/download/SHA2-256SUMS' \
        --output "$checksum_file"

    expected_hash=$(awk '$2 == "yt-dlp" || $2 == "*yt-dlp" {print $1; exit}' "$checksum_file")
    [[ $expected_hash =~ ^[[:xdigit:]]{64}$ ]] \
        || fail "не удалось найти контрольную сумму yt-dlp"
    actual_hash=$(sha256sum "$temporary_file" | awk '{print $1}')
    [[ $actual_hash == "$expected_hash" ]] \
        || fail "контрольная сумма yt-dlp не совпала; установка отменена"

    chmod 0755 "$temporary_file"

    "$temporary_file" --version >/dev/null 2>&1 \
        || fail "загруженный yt-dlp не прошёл проверку запуска"
    mv -f -- "$temporary_file" "$local_ytdlp"
    rm -f -- "$checksum_file"
    trap - RETURN
    printf 'yt-dlp установлен: %s\n' "$local_ytdlp"
}

resolve_ytdlp() {
    if [[ -n ${VIDEO_DL_YTDLP:-} ]]; then
        [[ -x $VIDEO_DL_YTDLP ]] || fail "VIDEO_DL_YTDLP не указывает на исполняемый файл"
        YTDLP=$VIDEO_DL_YTDLP
    elif [[ -x $local_ytdlp ]]; then
        YTDLP=$local_ytdlp
    elif command -v yt-dlp >/dev/null 2>&1; then
        YTDLP=$(command -v yt-dlp)
    else
        install_ytdlp
        YTDLP=$local_ytdlp
    fi
}

if ((UPDATE_ONLY)); then
    install_ytdlp
    "$local_ytdlp" --version
    exit 0
fi

((${#urls[@]} > 0)) || {
    usage >&2
    exit 2
}

normalise_url() {
    local candidate=$1
    case "${candidate,,}" in
        youtube.com/*|www.youtube.com/*|m.youtube.com/*|music.youtube.com/*|youtu.be/*|instagram.com/*|www.instagram.com/*)
            candidate="https://${candidate}"
            ;;
    esac
    printf '%s' "$candidate"
}

supported_url() {
    case "${1,,}" in
        http://youtube.com/*|https://youtube.com/*|http://*.youtube.com/*|https://*.youtube.com/*|http://youtu.be/*|https://youtu.be/*|http://instagram.com/*|https://instagram.com/*|http://*.instagram.com/*|https://*.instagram.com/*)
            return 0
            ;;
        *)
            return 1
            ;;
    esac
}

for index in "${!urls[@]}"; do
    urls[$index]=$(normalise_url "${urls[$index]}")
    supported_url "${urls[$index]}" \
        || fail "поддерживаются только ссылки YouTube и Instagram: ${urls[$index]}"
done

command -v ffmpeg >/dev/null 2>&1 \
    || fail "нужен FFmpeg (в Arch Linux: sudo pacman -S ffmpeg)"
resolve_ytdlp
mkdir -p "$OUTPUT_DIR"

download_command=(
    "$YTDLP"
    --ignore-config
    --newline
    --continue
    --retries 10
    --fragment-retries 10
    --concurrent-fragments 4
    --paths "$OUTPUT_DIR"
    --output '%(extractor_key)s/%(uploader,channel|unknown)s/%(upload_date|unknown-date)s - %(title)s [%(id)s].%(ext)s'
    --trim-filenames 180
)

if ((ALLOW_PLAYLIST)); then
    download_command+=(--yes-playlist)
else
    download_command+=(--no-playlist)
fi

if [[ -n $BROWSER ]]; then
    download_command+=(--cookies-from-browser "$BROWSER")
elif [[ -n $COOKIES_FILE ]]; then
    download_command+=(--cookies "$COOKIES_FILE")
fi

if ((LIST_FORMATS)); then
    download_command+=(--list-formats)
elif [[ $MODE == audio ]]; then
    download_command+=(
        --extract-audio
        --audio-format mp3
        --audio-quality 0
        --embed-metadata
    )
else
    if [[ $QUALITY == best ]]; then
        format_selector='bv*[ext=mp4]+ba[ext=m4a]/b[ext=mp4]/bv*+ba/b'
    else
        format_selector="bv*[ext=mp4][height<=${QUALITY}]+ba[ext=m4a]/b[ext=mp4][height<=${QUALITY}]/bv*[height<=${QUALITY}]+ba/b[height<=${QUALITY}]"
    fi
    download_command+=(
        --format "$format_selector"
        --merge-output-format mp4
        --embed-metadata
    )
fi

printf 'Папка: %s\n' "$OUTPUT_DIR"
"${download_command[@]}" -- "${urls[@]}"
printf 'Готово. Файлы находятся в: %s\n' "$OUTPUT_DIR"
