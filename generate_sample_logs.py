"""
generate_sample_logs.py
------------------------
Creates a realistic application log file so the project runs out-of-the-box
without needing access to any real production logs.

Run:  python generate_sample_logs.py
Output: data/app.log
"""

import os
import random
from datetime import datetime, timedelta

# Services and the kinds of messages each one typically emits.
SERVICES = {
    "order-service":     ["Order placed successfully", "Order validation failed",
                           "Payment gateway timeout", "Inventory check passed"],
    "payment-service":   ["Payment processed", "Card declined", "Payment gateway timeout",
                           "Refund issued"],
    "auth-service":      ["User login successful", "Invalid credentials",
                           "Token expired", "Password reset requested"],
    "inventory-service": ["Stock updated", "Stock level low", "Database connection lost",
                           "SKU not found"],
    "batch-job":         ["Batch started", "Batch completed", "Batch abend - null pointer",
                           "Records loaded"],
}

# Each message maps to a severity level.
LEVEL_BY_MESSAGE = {
    "Order placed successfully": "INFO",   "Order validation failed": "WARN",
    "Payment gateway timeout": "ERROR",    "Inventory check passed": "INFO",
    "Payment processed": "INFO",           "Card declined": "WARN",
    "Refund issued": "INFO",               "User login successful": "INFO",
    "Invalid credentials": "WARN",         "Token expired": "WARN",
    "Password reset requested": "INFO",    "Stock updated": "INFO",
    "Stock level low": "WARN",             "Database connection lost": "CRITICAL",
    "SKU not found": "ERROR",              "Batch started": "INFO",
    "Batch completed": "INFO",             "Batch abend - null pointer": "ERROR",
    "Records loaded": "INFO",
}

OUTPUT_FILE = os.path.join("data", "app.log")
NUM_LINES = 5000


def generate(num_lines: int = NUM_LINES) -> None:
    os.makedirs("data", exist_ok=True)
    start = datetime.now() - timedelta(days=14)

    lines = []
    current = start
    for _ in range(num_lines):
        # advance time by a random gap so events spread across ~14 days
        current += timedelta(seconds=random.randint(30, 360))
        service = random.choice(list(SERVICES.keys()))
        message = random.choice(SERVICES[service])
        level = LEVEL_BY_MESSAGE[message]

        # Make errors a bit "bursty" by occasionally repeating a failure
        if level in ("ERROR", "CRITICAL") and random.random() < 0.4:
            for _ in range(random.randint(1, 4)):
                ts = current.strftime("%Y-%m-%d %H:%M:%S") + f",{random.randint(0, 999):03d}"
                lines.append(f"{ts} {level} [{service}] {message}")
                current += timedelta(seconds=random.randint(1, 20))

        ts = current.strftime("%Y-%m-%d %H:%M:%S") + f",{random.randint(0, 999):03d}"
        lines.append(f"{ts} {level} [{service}] {message}")

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    print(f"Wrote {len(lines)} log lines to {OUTPUT_FILE}")


if __name__ == "__main__":
    generate()
