"""Capture P01 slot 1 once. Keep raw evidence outside the published site."""

import json
import os
import re
import tempfile
from pathlib import Path
from urllib.request import Request, urlopen


def main():
    root = Path(__file__).resolve().parents[1]
    pack = (root / "public/files/prompt-pack.md").read_text(encoding="utf-8")
    prompts = re.findall(r"^## (P\d\d) · [^\n]+\n\s*\n([^\n]+)", pack, re.M)
    if len(prompts) != 15 or prompts[0][0] != "P01":
        raise SystemExit("Check the prompt pack before collection.")
    key = os.getenv("OPENAI_API_KEY")
    if not key:
        raise SystemExit("OPENAI_API_KEY is unavailable. No request sent.")
    archive = root.parent / "mercury-aeo-private-evidence"
    archive.mkdir(exist_ok=True)
    evidence = archive / "P01-01.json"
    if evidence.exists():
        raise SystemExit("Pilot response already saved. Review before continuing.")
    pending = archive / "P01-01.pending"
    request = {
        "model": "gpt-5.4-mini",
        "input": prompts[0][1],
        "tools": [{"type": "web_search", "search_context_size": "low",
                   "user_location": {"type": "approximate", "country": "US"}}],
        "tool_choice": "required",
        "max_tool_calls": 1,
        "max_output_tokens": 1200,
        "store": False,
    }
    with pending.open("x", encoding="utf-8") as marker:
        json.dump(request, marker, indent=2)
    call = Request("https://api.openai.com/v1/responses", json.dumps(request).encode(),
                   {"Authorization": "Bearer " + key, "Content-Type": "application/json"})
    # Preserve the pending marker on uncertain delivery to avoid a second charge.
    with urlopen(call, timeout=180) as response:
        result = json.load(response)
    with tempfile.NamedTemporaryFile(mode="w", dir=archive, encoding="utf-8",
                                     delete=False) as saved:
        json.dump({"prompt_id": "P01", "slot": 1, "request": request,
                   "response": result}, saved, indent=2, ensure_ascii=False)
    Path(saved.name).replace(evidence)
    pending.unlink()
    print("Pilot evidence saved. Review status, web search, text, citations and usage.")


if __name__ == "__main__":
    main()
