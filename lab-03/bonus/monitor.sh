#!/usr/bin/env bash

# System resource and process monitor

LOG_FILE="${LOG_FILE:-monitor.log}"
CPU_LIMIT="${CPU_LIMIT:-80}"
RAM_LIMIT="${RAM_LIMIT:-80}"
DISK_LIMIT="${DISK_LIMIT:-90}"
DISK_PATH="${DISK_PATH:-D:}"
PROCESSES="${PROCESSES:-}"

ERRORS=0
OS_TYPE=$(uname -s)
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
METRICS_FILE="$SCRIPT_DIR/windows_metrics.ps1"

log_message() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $1" | tee -a "$LOG_FILE"
}

is_windows() {
    [[ "$OS_TYPE" == MINGW* || "$OS_TYPE" == MSYS* || "$OS_TYPE" == CYGWIN* ]]
}

get_metric() {
    local metric="$1"

    powershell.exe -NoProfile -ExecutionPolicy Bypass \
        -File "$METRICS_FILE" -Metric "$metric" 2>/dev/null |
        tr -d '\r' | awk -F= -v key="$metric" '$1 == key {print $2}'
}

check_value() {
    local name="$1"
    local value="$2"
    local limit="$3"

    if [[ ! "$value" =~ ^[0-9]+([.][0-9]+)?$ ]]; then
        log_message "ERROR: Cannot determine $name usage."
        ERRORS=$((ERRORS + 1))
        return
    fi

    if awk -v v="$value" -v l="$limit" 'BEGIN {exit !(v>l)}'; then
        log_message "ALERT: $name usage is ${value}% (limit: ${limit}%)."
        ERRORS=$((ERRORS + 1))
    else
        log_message "$name usage: ${value}%"
    fi
}

check_cpu() {
    local cpu

    if is_windows; then
        cpu=$(get_metric CPU)
    elif command -v mpstat >/dev/null 2>&1; then
        cpu=$(mpstat 1 1 | awk '/Average:/ && $2 == "all" {print 100-$NF}')
    else
        log_message "ERROR: Install sysstat to check CPU."
        ERRORS=$((ERRORS + 1))
        return
    fi

    check_value CPU "$cpu" "$CPU_LIMIT"
}

check_ram() {
    local ram

    if is_windows; then
        ram=$(get_metric RAM)
    else
        ram=$(free | awk '/Mem:/ {printf "%.2f", ($3/$2)*100}')
    fi

    check_value RAM "$ram" "$RAM_LIMIT"
}

check_disk() {
    local disk

    if is_windows; then
        disk=$(get_metric DISK)
    else
        disk=$(df -P "$DISK_PATH" | awk 'NR==2 {gsub(/%/,"",$5); print $5}')
    fi

    check_value DISK "$disk" "$DISK_LIMIT"
}

check_processes() {
    if [[ -z "$PROCESSES" ]]; then
        log_message "Process check skipped: PROCESSES is empty."
        return
    fi

    IFS=',' read -ra process_list <<< "$PROCESSES"

    for process in "${process_list[@]}"; do
        if is_windows; then
            if tasklist.exe /FI "IMAGENAME eq $process" 2>/dev/null |
                grep -qi "$process"; then
                log_message "Process is running: $process"
            else
                log_message "ALERT: Process not running: $process"
                ERRORS=$((ERRORS + 1))
            fi
        elif pgrep -x "$process" >/dev/null 2>&1; then
            log_message "Process is running: $process"
        else
            log_message "ALERT: Process not running: $process"
            ERRORS=$((ERRORS + 1))
        fi
    done
}

main() {
    log_message "Monitoring started."

    check_cpu
    check_ram
    check_disk
    check_processes

    log_message "Monitoring finished. Errors: $ERRORS"

    if (( ERRORS > 0 )); then
        exit 1
    fi

    exit 0
}

main
