# filename: scrape_colleges.py
# pip install cloudscraper

import base64, json, time, os, re, urllib.parse
from typing import Dict, List, Tuple
import cloudscraper

# 1) Paste the FULL request URL for PAGE 1 from DevTools (the one that worked)
START_URL = "https://collegedunia.com/web-api/listing?data=eyJ1cmwiOiJpbmRpYS1jb2xsZWdlcyIsInBhZ2UiOjI0NiwidmlldyI6InRhYmxlIiwiaGFzX3RleHRfcmFua2luZyI6ZmFsc2V9"

# 2) Paste the entire Cookie header value from DevTools (same tab/session)
COOKIES_STR = "idu=dGpveXVpbHFpNGptZmR5NW43aA==; __qca=P1-3ad289ae-6121-440d-b71f-d4a970500661; _ga=GA1.1.1622237452.1757506779; _ga_W07XG29WGJ=deleted; popupCount=2; _ga_W07XG29WGJ=GS2.1.s1757930668$o16$g1$t1757930734$j60$l0$h0"

SLEEP_SECONDS = 0.4
MAX_PAGES = 2000  # safe upper bound; we stop automatically when API returns empty

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "en-US,en;q=0.9",
    "Referer": "https://collegedunia.com/india-colleges",
    "Origin": "https://collegedunia.com",
    "Connection": "keep-alive",
}

def parse_cookie_string(cookie_str: str) -> Dict[str, str]:
    cookies = {}
    for part in cookie_str.split(";"):
        if "=" in part:
            k, v = part.strip().split("=", 1)
            cookies[k.strip()] = v.strip()
    return cookies

def decode_payload_from_url(url: str) -> dict:
    qs = urllib.parse.urlparse(url).query
    data_param = dict(urllib.parse.parse_qsl(qs)).get("data")
    if not data_param:
        raise ValueError("No 'data' query parameter found in START_URL.")
    payload_json = base64.urlsafe_b64decode(data_param + "==").decode()
    return json.loads(payload_json)

def encode_payload(payload: dict) -> str:
    return base64.urlsafe_b64encode(json.dumps(payload, separators=(",", ":")).encode()).decode()

def build_url(base_url: str, payload: dict) -> str:
    return f"{base_url.split('?')[0]}?data={encode_payload(payload)}"

def extract_rows(js: dict) -> List[dict]:
    # Try common keys; fall back to scanning for first list of dicts
    for key in ("data", "rows", "items", "list", "results"):
        val = js.get(key)
        if isinstance(val, list) and (not val or isinstance(val[0], dict)):
            return val
    def scan(obj):
        if isinstance(obj, list) and (len(obj) == 0 or isinstance(obj[0], dict)):
            return obj
        if isinstance(obj, dict):
            for v in obj.values():
                r = scan(v)
                if r is not None:
                    return r
        return None
    return scan(js) or []

def main():
    if not COOKIES_STR.strip():
        print("ERROR: COOKIES_STR is empty. Paste your cookie header value from DevTools.")
        return
    if "listing?data=" not in START_URL:
        print("ERROR: START_URL must be the exact 'listing?data=...' URL from DevTools (page 1).")
        return

    base_url = START_URL.split("?")[0]
    payload = decode_payload_from_url(START_URL)

    # Make sure page starts at 1 (or whatever your working request had)
    payload["page"] = int(payload.get("page", 1))

    scraper = cloudscraper.create_scraper()
    scraper.headers.update(HEADERS)
    scraper.cookies.update(parse_cookie_string(COOKIES_STR))

    os.makedirs("pages", exist_ok=True)
    all_rows: List[dict] = []

    for i in range(MAX_PAGES):
        page_num = payload["page"]
        url = build_url(base_url, payload)

        r = scraper.get(url, timeout=25)
        r.raise_for_status()

        txt = r.text
        m = re.search(r"\{.*\}\s*$", txt, flags=re.S)
        if m:
            txt = m.group(0)
        js = json.loads(txt)

        with open(f"pages/page_{page_num}.json", "w", encoding="utf-8") as f:
            json.dump(js, f, ensure_ascii=False, indent=2)

        rows = extract_rows(js)
        if not rows:
            print(f"Page {page_num}: empty. Stopping.")
            break

        all_rows.extend(rows)
        print(f"✓ Page {page_num} fetched — total rows: {len(all_rows)}")

        # If response tells us total pages, stop early
        total = js.get("total") or js.get("meta", {}).get("total")
        if isinstance(total, int) and len(all_rows) >= total:
            print("Reached reported total; stopping.")
            break

        payload["page"] = page_num + 1
        time.sleep(SLEEP_SECONDS)

    with open("colleges_full.json", "w", encoding="utf-8") as f:
        json.dump(all_rows, f, ensure_ascii=False, indent=2)
    print(f"\nDone. Saved {len(all_rows)} rows to colleges_full.json")

if __name__ == "__main__":
    main()
