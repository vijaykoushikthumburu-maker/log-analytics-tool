"""
log_parser.py
-------------
Parses raw log lines into structured records using a regular expression.

A log line looks like:
    2024-06-01 12:34:56,789 ERROR [order-service] Payment gateway timeout
"""

import re
import glob
import os

# Named-group regex that captures timestamp, level, service and message.
LOG_PATTERN = re.compile(
    r"^(?P<timestamp>\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})(?:,\d{3})?\s+"
    r"(?P<level>[A-Z]+)\s+"
    r"\[(?P<service>[^\]]+)\]\s+"
    r"(?P<message>.*)$"
)


def normalize_message(message: str) -> str:
    """
    Collapse a message into an 'error signature' by stripping out numbers,
    so that 'Order 4821 failed' and 'Order 9930 failed' group together as
    the same recurring issue.
    """
    return re.sub(r"\d+", "#", message).strip()


def parse_line(line: str):
    """Return a dict for one line, or None if the line does not match."""
    match = LOG_PATTERN.match(line.strip())
    if not match:
        return None
    record = match.groupdict()
    record["signature"] = normalize_message(record["message"])
    return record


def parse_file(path: str):
    """Parse a single log file and return a list of record dicts."""
    records = []
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        for line in f:
            record = parse_line(line)
            if record:
                records.append(record)
    return records


def parse_directory(data_dir: str = "data", pattern: str = "*.log"):
    """Parse every matching log file in a directory."""
    records = []
    for path in glob.glob(os.path.join(data_dir, pattern)):
        records.extend(parse_file(path))
    return records


if __name__ == "__main__":
    parsed = parse_directory()
    print(f"Parsed {len(parsed)} records.")
    for r in parsed[:3]:
        print(r)
