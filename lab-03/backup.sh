#!/usr/bin/env bash

set -euo pipefail

# Журнал
LOG_FILE="${BACKUP_LOG:-backup.log}"

# Значення параметрів
SOURCE=""
DEST=""
KEEP=5
DRY_RUN=false

# Довідка
show_help() {
    echo "Використання:"
    echo "  ./backup.sh --source <шлях> --dest <шлях> [--keep N] [--dry-run]"
    echo ""
    echo "Параметри:"
    echo "  --source   Тека для резервного копіювання"
    echo "  --dest     Тека для збереження архівів"
    echo "  --keep     Кількість останніх копій (типово 5)"
    echo "  --dry-run  Показати дії без змін"
    echo "  --help     Показати довідку"
    echo ""
    echo "Приклад:"
    echo "  ./backup.sh --source ./project --dest ./backups --keep 3"
}

# Журналювання
log_message() {
    local message="$1"
    local timestamp
    timestamp=$(date '+%Y-%m-%d %H:%M:%S')

    echo "[$timestamp] $message" | tee -a "$LOG_FILE"
}

# Обробка параметрів
while [[ $# -gt 0 ]]; do
    case "$1" in
        --source)
            [[ $# -ge 2 ]] || { echo "Помилка: вкажіть шлях після --source"; exit 2; }
            SOURCE="$2"
            shift 2
            ;;
        --dest)
            [[ $# -ge 2 ]] || { echo "Помилка: вкажіть шлях після --dest"; exit 2; }
            DEST="$2"
            shift 2
            ;;
        --keep)
            [[ $# -ge 2 ]] || { echo "Помилка: вкажіть число після --keep"; exit 2; }
            KEEP="$2"
            shift 2
            ;;
        --dry-run)
            DRY_RUN=true
            shift
            ;;
        --help)
            show_help
            exit 0
            ;;
        *)
            echo "Помилка: невідомий параметр $1"
            exit 2
            ;;
    esac
done

# Перевірка параметрів
if [[ -z "$SOURCE" || -z "$DEST" ]]; then
    echo "Помилка: необхідно вказати --source і --dest"
    exit 2
fi

if [[ ! "$KEEP" =~ ^[1-9][0-9]*$ ]]; then
    echo "Помилка: --keep має бути додатним цілим числом"
    exit 2
fi

if [[ ! -d "$SOURCE" ]]; then
    log_message "ERROR: source directory does not exist: $SOURCE"
    echo "Помилка: тека джерела не існує: $SOURCE"
    exit 3
fi

if [[ ! -r "$SOURCE" || ! -x "$SOURCE" ]]; then
    echo "Помилка: немає доступу до читання теки: $SOURCE"
    exit 3
fi

SOURCE=$(cd "$SOURCE" && pwd)
SOURCE_NAME=$(basename "$SOURCE")

# Заборона зберігати архіви всередині джерела
if [[ "$DEST" != /* ]]; then
    DEST="$PWD/$DEST"
fi

DEST=$(realpath -m "$DEST")

case "$DEST/" in
    "$SOURCE/"*)
        echo "Помилка: тека призначення не повинна бути всередині джерела"
        exit 2
        ;;
esac

ARCHIVE_NAME="${SOURCE_NAME}-$(date '+%Y-%m-%d-%H%M%S').tar.gz"
ARCHIVE_PATH="$DEST/$ARCHIVE_NAME"

# Створення списку архівів цього джерела
get_archives() {
    find "$DEST" -maxdepth 1 -type f \
        -name "${SOURCE_NAME}-????-??-??-??????.tar.gz" \
        -print | sort
}

if [[ "$DRY_RUN" == false ]]; then
    mkdir -p "$DEST"
else
    echo "Режим DRY-RUN: зміни не виконуються"
    echo "Було б створено: $ARCHIVE_PATH"
fi

# Перевірка доступу до призначення
if [[ "$DRY_RUN" == false && ! -w "$DEST" ]]; then
    echo "Помилка: немає доступу до теки призначення"
    exit 4
fi

# Створення архіву
if [[ "$DRY_RUN" == false ]]; then
    if ! tar -czf "$ARCHIVE_PATH" -C "$(dirname "$SOURCE")" "$SOURCE_NAME"; then
        log_message "ERROR: помилка створення архіву"
        exit 5
    fi
fi

# Ротація архівів
if [[ "$DRY_RUN" == false ]]; then
    mapfile -t ARCHIVES < <(get_archives)
else
    if [[ -d "$DEST" ]]; then
        mapfile -t ARCHIVES < <(get_archives)
    else
        ARCHIVES=()
    fi
fi

if [[ "$DRY_RUN" == true ]]; then
    echo "Наявних архівів: ${#ARCHIVES[@]}"
    TOTAL=$((${#ARCHIVES[@]} + 1))
    REMOVE=$((TOTAL > KEEP ? TOTAL - KEEP : 0))

    if (( REMOVE > 0 )); then
        echo "Було б видалено:"
        for ((i=0; i<REMOVE; i++)); do
            echo "  ${ARCHIVES[$i]}"
        done
    else
        echo "Видалення не потрібне"
    fi

    echo "Розмір майбутнього архіву: буде визначено після створення"
    exit 0
fi

mapfile -t ARCHIVES < <(get_archives)

if (( ${#ARCHIVES[@]} > KEEP )); then
    REMOVE=$((${#ARCHIVES[@]} - KEEP))

    for ((i=0; i<REMOVE; i++)); do
        rm -- "${ARCHIVES[$i]}"
    done
else
    REMOVE=0
fi

SIZE=$(du -h "$ARCHIVE_PATH" | cut -f1)

log_message "SUCCESS: source=$SOURCE_NAME, archive=$ARCHIVE_NAME, size=$SIZE, removed=$REMOVE"
