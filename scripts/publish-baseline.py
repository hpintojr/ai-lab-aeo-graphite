"""Publish reviewed, completed search runs; requires openpyxl for Excel export."""
import csv
import json
import re
from collections import Counter, defaultdict
from datetime import datetime, timezone
from html import escape
from pathlib import Path
from urllib.parse import urlsplit

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / "public"
FILES = PUBLIC / "files"
ARCHIVE = ROOT.parent / "mercury-aeo-private-evidence"
BASE = "https://ai-lab-aeo-graphite.vercel.app"
REVIEW = ROOT / "scripts/baseline-review.json"


def classify(url, title, review):
    parsed = urlsplit(url)
    host = (parsed.hostname or "").lower().removeprefix("www.")
    domain = next((d for d in review["parent_domains"] if host == d or host.endswith("." + d)), host)
    path = parsed.path.lower()
    if domain in {"reddit.com", "youtube.com", "youtu.be"}:
        return domain, "Community / video", "Community / video"
    if domain in review["editorial"]:
        return domain, "Editorial / review", "Editorial / review"
    if host.startswith("community."):
        kind = "Community / forum"
    elif host.startswith(("help.", "support.", "docs.", "knowledge.", "developers.", "learn.")) or re.search(r"/(help|docs|support|knowledge|hc|kb)/", path):
        kind = "Help / docs"
    elif "demo" in title.lower() or "/demo" in path:
        kind = "Demo"
    elif "pricing" in path or "pricing" in title.lower():
        kind = "Pricing"
    elif host.startswith(("blog.", "guides.")) or re.search(r"/(blog|guides?|resources|learn|news)/", path):
        kind = "Article / guide"
    elif re.search(r"/(features?|products?|solutions?|industries|services?)/", path):
        kind = "Product / service"
    else:
        kind = "Other / unclassified"
    category = "Corporate / product" if domain in review["corporate"] else "Other / unclassified"
    return domain, category, kind


def texts_and_links(response):
    parts = [p for o in response["output"] for p in o.get("content", []) if p["type"] == "output_text"]
    answer = "\n\n".join(p["text"] for p in parts)
    links = {a["url"]: a.get("title", "") for p in parts for a in p.get("annotations", [])
             if a["type"] == "url_citation"}
    return answer, links


def replace_once(source, pattern, replacement):
    result, count = re.subn(pattern, lambda _: replacement, source, count=1, flags=re.S)
    if count != 1:
        raise ValueError("Missing section: " + pattern)
    return result


def main():
    review = json.loads(REVIEW.read_text(encoding="utf-8"))
    tracker = FILES / "aeo-tracker.csv"
    with tracker.open(encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    book = load_workbook(FILES / "aeo-tracker.xlsx")
    domains, categories = Counter(), Counter()
    by_prompt = defaultdict(list)
    stamps = []
    cited_answers = 0
    evidence_dir = PUBLIC / "evidence"
    evidence_dir.mkdir(exist_ok=True)
    for index, row in enumerate(rows, start=2):
        pid, slot = row["Prompt ID"], int(row["Run slot"])
        name = f"{pid}-{slot:02}"
        saved = json.loads((ARCHIVE / (name + ".json")).read_text(encoding="utf-8"))
        response = saved["response"]
        assert saved["request"]["input"] == row["Buyer prompt"]
        assert response["status"] == "completed"
        assert any(o["type"] == "web_search_call" and o.get("status") == "completed" for o in response["output"])
        answer, links = texts_and_links(response)
        assert answer.strip()
        decision = review["mentions"].get(name)
        if re.search(r"mercury", answer + " " + " ".join(links), re.I) and decision is None:
            raise ValueError("Review Mercury identity in " + name)
        visible, rank, accuracy = decision or [0, None, "N/A"]
        kinds = set()
        cited = set()
        for url, title in links.items():
            domain, category, kind = classify(url, title, review)
            cited.add((domain, category))
            kinds.add(kind)
        for domain, category in cited:
            domains[domain] += 1
            categories[category] += 1
        cited_answers += bool(links)
        stamp = datetime.fromtimestamp(response["created_at"], timezone.utc).isoformat()
        stamps.append(stamp)
        record = dict(prompt_id=pid, run=slot, question=row["Buyer prompt"], model=response["model"],
                      captured_utc=stamp, answer=answer, citations=links, mercury_mentioned=visible,
                      explicit_position=rank, positioning_accuracy=accuracy)
        (evidence_dir / (name + ".json")).write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")
        url = BASE + "/evidence/" + name + ".json"
        values = [pid, row["Buyer prompt"], slot, stamp, response["model"], url, visible, rank,
                  "\n".join(links), ", ".join(sorted(kinds)), accuracy, "US · OpenAI Responses API web search"]
        for key, value in zip(row, values):
            row[key] = "" if value is None else value
        for col, value in enumerate(values, start=1):
            book["Run Log"].cell(index, col).value = value
        book["Run Log"].cell(index, 6).hyperlink = url
        by_prompt[pid].append((visible, rank, accuracy, kinds))
    with tracker.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    source = (PUBLIC / "index.html").read_text(encoding="utf-8")
    body = []
    weekly = book["Weekly Prompt Tracking"]
    for i, (pid, runs) in enumerate(sorted(by_prompt.items()), start=2):
        n = len(runs)
        hits = sum(r[0] for r in runs)
        ranks = [r[1] for r in runs if r[1]]
        judged = [r[2] for r in runs if r[2] in ("Accurate", "Inaccurate")]
        kinds = Counter(k for r in runs for k in r[3])
        types = ", ".join(f"{k} ({v})" for k, v in kinds.most_common()) or "No annotated citations"
        acc = f"{judged.count('Accurate')}/{len(judged)} accurate" if judged else "N/A"
        weekly.cell(i, 6).value = types
        weekly.cell(i, 7).value = acc
        label = escape(str(weekly.cell(i, 2).value))
        cells = [pid+" · "+label, f"{n} / 10", f"{hits/n:.0%} ({hits}/{n})",
                 f"{sum(ranks)/len(ranks):.1f} (n={len(ranks)})" if ranks else "N/A", escape(types), acc]
        body.append("<tr>"+"".join("<td>"+v+"</td>" for v in cells)+"</tr>")
    hits = sum(r[0] for runs in by_prompt.values() for r in runs)
    info = (f'<p class="baseline-note">OpenAI Responses API · GPT-5.4 mini · US · December 12, 2026 (Pacific). '
            f'{len(rows)} independent completed searches; {hits} correct-product mentions; '
            f'{cited_answers} answers with annotated citations. N/A indicates no assessable observation. '
            'Page-type counts show distinct answers citing that type. '
            '<a href="/files/aeo-tracker.csv">Download run-by-run evidence links</a>.</p>')
    pattern = r'(<h3>Weekly prompt tracking</h3>)(?:<p class="baseline-note">.*?</p>)?(.*?<tbody>).*?</tbody>'
    source = re.sub(pattern, lambda m: m[1]+info+m[2]+"\n".join(body)+"</tbody>", source, count=1, flags=re.S)
    for name in ("Corporate / product", "Editorial / review", "Community / video", "Other / unclassified"):
        categories.setdefault(name, 0)
    total = sum(categories.values())
    bars = "".join(f'<div class="bar-row"><div class="bar-label"><span>{escape(k)}</span><span>{v/total:.1%}</span></div>'
                   f'<div class="bar-track"><div class="bar-fill" style="width:{100*v/total:.2f}%"></div></div></div>'
                   for k,v in categories.most_common())
    ranking = "".join(f"<li>{escape(d)} · {n} runs</li>" for d,n in domains.most_common(8))
    chart = ('<div class="bb-grid-2"><article class="bb-card"><h3>Domain category breakdown</h3>'
             f'<p>Share of {total} domain–answer pairs. Each publisher counts once per answer. '
             'Other includes unclassified sources.</p>'+bars+'</article><article class="bb-card"><h3>Top cited domains</h3>'
             '<p>Ranked by distinct answers citing the domain.</p><ol>'+ranking+'</ol>'
             '<a href="/files/aeo-tracker.xlsx">Download full ranking →</a></article></div>')
    source = replace_once(source, r'<div class="bb-grid-2"><article class="bb-card"><h3>Domain category breakdown</h3>.*?</a></article></div>', chart)
    (PUBLIC / "index.html").write_text(source, encoding="utf-8")
    sheet = book["Top Cited Domains"]
    for i,(d,n) in enumerate(domains.most_common(),start=2):
        cat = classify("https://"+d,"",review)[1]
        for j,value in enumerate([d,cat,n,"2026-12-12 PT","GPT-5.4 mini","See Run Log"],start=1):
            sheet.cell(i,j).value=value
    book.save(FILES / "aeo-tracker.xlsx")
    print(f"{len(rows)} runs; {hits} mentions; {cited_answers} cited answers; {len(domains)} domains; {min(stamps)} to {max(stamps)}")


if __name__ == "__main__":
    main()
