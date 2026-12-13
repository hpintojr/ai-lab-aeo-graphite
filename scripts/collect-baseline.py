"""Resume the validated Mercury pilot configuration, with a $5 total batch ceiling."""
import concurrent.futures
import csv
import json
import os
import time
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT.parent / "mercury-aeo-private-evidence"
PILOT = json.loads((ARCHIVE / "P01-01.json").read_text())
CAP = 5.0
# Reserve the model's full 400k input window, 1200 output tokens and one search.
RESERVE = 0.32


def capture(slot):
    name, prompt, sequence = slot
    marker = ARCHIVE / f"{name}-{sequence:02}.pending"
    dest = marker.with_suffix(".json")
    request = dict(PILOT["request"], input=prompt, model=PILOT["response"]["model"])
    with marker.open("x") as handle:
        json.dump(request, handle)
    call = Request("https://api.openai.com/v1/responses", json.dumps(request).encode(),
                   {"Authorization": "Bearer " + os.environ["OPENAI_API_KEY"],
                    "Content-Type": "application/json"})
    for attempt in range(6):
        try:
            with urlopen(call, timeout=180) as response:
                data = json.load(response)
            break
        except HTTPError as exc:
            if exc.code != 429 or attempt == 5:
                raise
            time.sleep(max(12, int(exc.headers.get("Retry-After", 0))))
    temp = dest.with_suffix(".writing")
    temp.write_text(json.dumps(dict(prompt_id=name, slot=sequence, request=request,
                                    response=data), ensure_ascii=False), encoding="utf-8")
    temp.replace(dest)
    marker.unlink()


def upper_cost():
    cost = RESERVE * len(list(ARCHIVE.glob("*.pending")))
    for item in ARCHIVE.rglob("P??-??.json"):
        response = json.loads(item.read_text(encoding="utf-8"))["response"]
        use = response["usage"]
        cost += .01 + (use["input_tokens"]*.75 + use["output_tokens"]*4.5)/1e6
    return cost


def main():
    with (ROOT / "public/files/aeo-tracker.csv").open(encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    slots = [(r["Prompt ID"], r["Buyer prompt"], int(r["Run slot"])) for r in rows]
    assert len(set(slots)) == len(slots) == 150
    # Retain billable incomplete attempts, but reopen their slots for collection.
    for item in ARCHIVE.glob("P??-??.json"):
        response = json.loads(item.read_text(encoding="utf-8"))["response"]
        if response["status"] != "completed":
            attempt_dir = ARCHIVE / "incomplete" / response["id"]
            attempt_dir.mkdir(parents=True, exist_ok=True)
            item.rename(attempt_dir / item.name)
    todo = [s for s in slots if not any(ARCHIVE.glob(f"{s[0]}-{s[2]:02}.*"))]
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        while todo:
            n = min(4, len(todo), int((CAP-upper_cost())/RESERVE))
            if n < 1:
                print("Budget reservation limit reached.", flush=True)
                break
            list(pool.map(capture, todo[:n]))
            del todo[:n]
            print(f"{len(list(ARCHIVE.glob('P??-??.json')))} saved", flush=True)


if __name__ == "__main__":
    main()
