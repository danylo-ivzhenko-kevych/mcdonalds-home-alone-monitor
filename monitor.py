"""Monitor McDonald's Finland pages for the "Home Alone" item and notify via Telegram."""

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

import requests
from playwright.sync_api import sync_playwright

ITEM_KEYWORD = "home alone"
UNAVAILABLE_MARKERS = ["loppuunmyyty", "ei saatavilla", "sold out"]

# Wolt restaurant pages: McDonald's site has no per-restaurant stock info.
# Turku Länsikeskus was removed: no delivery listing found on Wolt or Foodora.
RESTAURANTS = {
    "McDonald's Raisio (Haunistentie)": "https://wolt.com/en/fin/raisio/restaurant/mcdonlads-raisio",
    "McDonald's Turku Aninkaistenkatu (Sata)": "https://wolt.com/en/fin/turku/restaurant/mcdonalds-turku",
}

# Names of the Home Alone items, listed in the "not available" message.
# "Home Alone Big Mac® -ateria" is from McDonald's Finland product page.
# TODO: confirm the two McNuggets names against the live Home Alone category.
ITEM_NAMES = [
    "Home Alone Big Mac® -ateria",
    "Home Alone Chicken McNuggets® 9 kpl -ateria",
    "Home Alone Veggie McNuggets® 9 kpl -ateria",
]

STATE_FILE = Path(__file__).parent / "state.json"
TELEGRAM_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "")


def load_state() -> dict:
    if STATE_FILE.exists():
        return json.loads(STATE_FILE.read_text(encoding="utf-8"))
    return {}


def save_state(state: dict) -> None:
    STATE_FILE.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")


def fetch_page_text(page, url: str) -> str:
    page.goto(url, wait_until="domcontentloaded", timeout=60_000)
    page.wait_for_timeout(5_000)  # Wolt renders the menu with JavaScript
    return page.inner_text("body")


def item_available(text: str) -> bool:
    """True if the item is mentioned and no unavailable marker appears near it.

    Heuristic: looks at the 300 characters around each "Home Alone" mention.
    TODO: tighten this once the real item card markup is known.
    """
    lowered = text.lower()
    start = 0
    while True:
        idx = lowered.find(ITEM_KEYWORD, start)
        if idx == -1:
            return False
        window = lowered[max(0, idx - 300): idx + 300]
        if not any(marker in window for marker in UNAVAILABLE_MARKERS):
            return True
        start = idx + len(ITEM_KEYWORD)


def send_telegram(message: str) -> None:
    if not TELEGRAM_TOKEN or not TELEGRAM_CHAT_ID:
        raise RuntimeError("TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID must be set")
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    response = requests.post(url, data={"chat_id": TELEGRAM_CHAT_ID, "text": message}, timeout=30)
    response.raise_for_status()


def send_test_messages() -> int:
    """Send one sample of each alert so the message format can be checked in Telegram."""
    sample_name = "McDonald's Raisio (Haunistentie)"
    items = "\n".join(f"• {item}" for item in ITEM_NAMES)
    send_telegram(f"🍔 [TEST] Home Alone є в наявності!\n📍 {sample_name}\nМожна їхати забирати.")
    send_telegram(f"❌ [TEST] Меню немає в наявності\n📍 {sample_name}\n\nПозиції Home Alone:\n{items}")
    print("Test messages sent.")
    return 0


def main() -> int:
    if os.environ.get("SEND_TEST") == "1":
        return send_test_messages()

    state = load_state()
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    errors = 0

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        try:
            for name, url in RESTAURANTS.items():
                try:
                    text = fetch_page_text(page, url)
                    available = item_available(text)
                except Exception as exc:  # keep going if one restaurant fails
                    errors += 1
                    print(f"[{name}] error: {exc}", file=sys.stderr)
                    continue

                previous = state.get(name, {}).get("available")
                if available:
                    # Sent on every run while the item is in stock (every 15 min).
                    send_telegram(f"🍔 Home Alone є в наявності!\n📍 {name}\nМожна їхати забирати.")
                elif previous is True:
                    # Sent once, when the item goes out of stock.
                    items = "\n".join(f"• {item}" for item in ITEM_NAMES)
                    send_telegram(f"❌ Меню немає в наявності\n📍 {name}\n\nПозиції Home Alone:\n{items}")
                state[name] = {"available": available, "checked_at": now}
                print(f"[{name}] available={available} previous={previous}")
        finally:
            browser.close()

    save_state(state)
    return 1 if errors == len(RESTAURANTS) else 0


if __name__ == "__main__":
    sys.exit(main())
