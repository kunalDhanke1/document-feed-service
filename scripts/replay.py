
"""Replay the supplied JSONL fixture in file order.

Required environment variables:
ALDER_FEED_TOKEN
BIRCH_FEED_TOKEN
API_URL (optional)
"""

import json
import os
import sys
import urllib.request
import urllib.error


BASE_URL = os.environ.get("API_URL", "http://127.0.0.1:8000")

FEED_TOKENS = {
    "alder_feed": os.environ["ALDER_FEED_TOKEN"],
    "birch_feed": os.environ["BIRCH_FEED_TOKEN"],
}


def send_event(feed, event, line_number):
    token = FEED_TOKENS.get(feed)

    if not token:
        print(f"Line {line_number}: Unknown feed {feed}")
        return

    body = json.dumps(event).encode("utf-8")

    request = urllib.request.Request(
        BASE_URL + "/events",
        data=body,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(request) as response:
            result = response.read().decode()
            print(f"Line {line_number}: HTTP {response.status} - {result}")

    except urllib.error.HTTPError as error:
        result = error.read().decode()
        print(f"Line {line_number}: HTTP {error.code} - {result}")

    except Exception as error:
        print(f"Line {line_number}: Request failed - {error}")


def main():
    if len(sys.argv) != 2:
        print("Usage: python scripts/replay.py events.jsonl")
        sys.exit(1)

    fixture_path = sys.argv[1]

    with open(fixture_path, encoding="utf-8") as fixture:
        for line_number, line in enumerate(fixture, start=1):

            if not line.strip():
                continue

            try:
                record = json.loads(line)

                feed = record["feed"]
                event = record["event"]

                send_event(feed, event, line_number)

            except (json.JSONDecodeError, KeyError, TypeError) as error:
                print(f"Line {line_number}: Invalid fixture record - {error}")


if __name__ == "__main__":
    main()
