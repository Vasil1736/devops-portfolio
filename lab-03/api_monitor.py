
import json
import os
import socket
import ssl
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime

CONFIG_FILE = "lab-03/config/targets.json"
RESULTS_FILE = "lab-03/results.json"


def check_target(target):
    name = target["name"]
    url = target["url"]
    expected_status = target.get("expected_status", 200)
    timeout = target.get("timeout", 5)
    max_response_time = target.get("max_response_time", 2)

    result = {
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "target": name,
        "url": url,
        "status": None,
        "latency": None,
        "failure_type": None
    }

    for attempt in range(2):
        start = time.time()

        try:
            request = urllib.request.Request(
                url,
                headers={"User-Agent": "DevOps-API-Monitor"}
            )

            with urllib.request.urlopen(request, timeout=timeout) as response:
                status = response.status

            latency = round(time.time() - start, 3)

            result["status"] = status
            result["latency"] = latency

            if status != expected_status:
                result["failure_type"] = "unexpected_status"
            elif latency > max_response_time:
                result["failure_type"] = "slow_response"

            break

        except urllib.error.HTTPError as error:
            latency = round(time.time() - start, 3)
            result["status"] = error.code
            result["latency"] = latency

            if error.code != expected_status:
                result["failure_type"] = "unexpected_status"
            elif latency > max_response_time:
                result["failure_type"] = "slow_response"

            break

        except (urllib.error.URLError, TimeoutError, ssl.SSLError, OSError) as error:
            latency = round(time.time() - start, 3)
            result["latency"] = latency

            reason = error

            if isinstance(error, urllib.error.URLError):
                reason = error.reason

            if isinstance(reason, ssl.SSLCertVerificationError):
                failure = "certificate_error"
            elif isinstance(reason, socket.gaierror):
                failure = "dns_error"
            elif isinstance(reason, ConnectionRefusedError):
                failure = "connection_refused"
            elif isinstance(reason, (socket.timeout, TimeoutError)):
                failure = "timeout"
            elif isinstance(reason, ssl.SSLError):
                failure = "certificate_error"
            else:
                failure = "network_error"

            result["failure_type"] = failure

            if attempt == 0 and failure in (
                "dns_error",
                "connection_refused",
                "timeout",
                "network_error"
            ):
                continue

            break

    if result["failure_type"] is None:
        print(f"[OK] {name}: {result['status']} ({result['latency']} s)")
    else:
        print(f"[ERROR] {name}: {result['failure_type']}")

    return result


def send_alert(result):
    webhook = os.getenv("DISCORD_WEBHOOK_URL")

    if not webhook:
        return

    message = (
        f"API Monitor: {result['target']}\n"
        f"Помилка: {result['failure_type']}\n"
        f"Статус: {result['status']}\n"
        f"Час відповіді: {result['latency']} s"
    )

    data = json.dumps({"content": message}).encode("utf-8")

    request = urllib.request.Request(
        webhook,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    try:
        urllib.request.urlopen(request, timeout=5)
    except (urllib.error.URLError, TimeoutError, ssl.SSLError, OSError) as error:
        print(f"[WARNING] Не вдалося надіслати сповіщення: {error}")


def main():
    try:
        with open(CONFIG_FILE, "r", encoding="utf-8") as file:
            config = json.load(file)
    except FileNotFoundError:
        print(f"Помилка: файл конфігурації не знайдено: {CONFIG_FILE}")
        return 2
    except json.JSONDecodeError:
        print("Помилка: неправильний формат JSON")
        return 2

    results = []

    for target in config["targets"]:
        result = check_target(target)
        results.append(result)

        if result["failure_type"] is not None:
            send_alert(result)

    try:
        with open(RESULTS_FILE, "w", encoding="utf-8") as file:
            json.dump(results, file, indent=4, ensure_ascii=False)
    except OSError as error:
        print(f"Помилка запису результатів: {error}")
        return 2

    failed = sum(1 for result in results if result["failure_type"])

    print(f"\nПеревірено: {len(results)}")
    print(f"Помилок: {failed}")
    print(f"Результати збережено у {RESULTS_FILE}")

    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
