
import argparse
import json
import re
from collections import Counter
from datetime import datetime

LOG_PATTERN = re.compile(
    r'^(?P<ip>\S+) \S+ \S+ '
    r'\[(?P<date>[^\]]+)\] '
    r'"(?P<request>[^"]*)" '
    r'(?P<status>\d{3}) '
    r'(?P<size>\S+) '
    r'"(?P<referer>[^"]*)" '
    r'"(?P<agent>[^"]*)"$'
)


def parse_log_line(line):
    match = LOG_PATTERN.match(line.strip())

    if not match:
        return None

    data = match.groupdict()

    try:
        date = datetime.strptime(
            data["date"],
            "%d/%b/%Y:%H:%M:%S %z"
        )

        status = int(data["status"])

        return {
            "ip": data["ip"],
            "date": date,
            "status": status
        }

    except (ValueError, TypeError):
        return None


def analyze_logs(file_path, top_n=10):
    ip_counter = Counter()
    status_counter = Counter()
    hour_counter = Counter()

    total_lines = 0
    valid_lines = 0
    invalid_lines = 0

    with open(file_path, "r", encoding="utf-8", errors="replace") as file:
        for line in file:
            total_lines += 1

            record = parse_log_line(line)

            if record is None:
                invalid_lines += 1
                continue

            valid_lines += 1

            ip_counter[record["ip"]] += 1

            status_class = f'{record["status"] // 100}xx'
            status_counter[status_class] += 1

            hour_counter[record["date"].hour] += 1

    top_ips = [
        {"ip": ip, "requests": count}
        for ip, count in ip_counter.most_common(top_n)
    ]

    status_classes = {
        category: status_counter.get(category, 0)
        for category in ["2xx", "3xx", "4xx", "5xx"]
    }

    peak_hour = None

    if hour_counter:
        peak_hour = max(
            hour_counter,
            key=lambda hour: (hour_counter[hour], -hour)
        )

    return {
        "total_lines": total_lines,
        "valid_lines": valid_lines,
        "invalid_lines": invalid_lines,
        "top_ips": top_ips,
        "status_classes": status_classes,
        "hourly_requests": {
            f"{hour:02d}:00": hour_counter.get(hour, 0)
            for hour in range(24)
        },
        "peak_hour": (
            f"{peak_hour:02d}:00" if peak_hour is not None else None
        ),
        "peak_hour_requests": (
            hour_counter[peak_hour] if peak_hour is not None else 0
        )
    }


def format_text(report):
    lines = [
        "APACHE LOG ANALYSIS",
        "=" * 40,
        f'Total lines: {report["total_lines"]}',
        f'Valid lines: {report["valid_lines"]}',
        f'Invalid lines: {report["invalid_lines"]}',
        "",
        "TOP IP ADDRESSES:",
    ]

    if report["top_ips"]:
        for index, item in enumerate(report["top_ips"], start=1):
            lines.append(
                f'{index}. {item["ip"]}: {item["requests"]} requests'
            )
    else:
        lines.append("No valid IP addresses.")

    lines.extend([
        "",
        "HTTP STATUS CLASSES:"
    ])

    for category, count in report["status_classes"].items():
        lines.append(f"{category}: {count}")

    lines.extend([
        "",
        f'PEAK HOUR: {report["peak_hour"] or "No data"}',
        f'Requests during peak hour: {report["peak_hour_requests"]}'
    ])

    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(
        description="Apache Combined Log Analyzer"
    )

    parser.add_argument(
        "-i", "--input",
        required=True,
        help="Path to Apache log file"
    )

    parser.add_argument(
        "-o", "--output",
        help="Path to output file"
    )

    parser.add_argument(
        "-f", "--format",
        choices=["text", "json"],
        default="text",
        help="Output format"
    )

    parser.add_argument(
        "-n", "--top",
        type=int,
        default=10,
        help="Number of top IP addresses"
    )

    args = parser.parse_args()

    if args.top < 1:
        parser.error("--top must be greater than zero")

    try:
        report = analyze_logs(args.input, args.top)

        if args.format == "json":
            result = json.dumps(
                report,
                indent=4,
                ensure_ascii=False
            )
        else:
            result = format_text(report)

        if args.output:
            with open(args.output, "w", encoding="utf-8") as file:
                file.write(result + "\n")
            print(f"Report saved to: {args.output}")
        else:
            print(result)

    except FileNotFoundError:
        parser.error(f"Input file not found: {args.input}")
    except PermissionError:
        parser.error("Permission denied while accessing a file")


if __name__ == "__main__":
    main()
