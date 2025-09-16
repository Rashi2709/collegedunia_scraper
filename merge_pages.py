import os, json, glob

PAGES_DIR = "pages"
OUT_JSON = "colleges_full.json"

def main():
    files = sorted(
        glob.glob(os.path.join(PAGES_DIR, "page_*.json")),
        key=lambda p: int(os.path.splitext(os.path.basename(p))[0].split("_")[1])
    )
    if not files:
        print("⚠️ No page files found in ./pages")
        return

    all_colleges = []
    seen = set()

    for path in files:
        try:
            with open(path, "r", encoding="utf-8") as f:
                js = json.load(f)

            # In your screenshot, the list is under "colleges"
            rows = js.get("colleges") or js.get("data") or []
            if not rows:
                print(f"{os.path.basename(path)}: no colleges")
                continue

            for r in rows:
                cid = r.get("college_id") or r.get("id")
                if cid and cid in seen:
                    continue
                if cid:
                    seen.add(cid)
                all_colleges.append(r)

            print(f"{os.path.basename(path)}: +{len(rows)} (total {len(all_colleges)})")

        except Exception as e:
            print(f"{os.path.basename(path)}: ERROR {e}")

    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(all_colleges, f, ensure_ascii=False, indent=2)

    print(f"\n✅ Done. Wrote {len(all_colleges)} colleges to {OUT_JSON}")

if __name__ == "__main__":
    main()
