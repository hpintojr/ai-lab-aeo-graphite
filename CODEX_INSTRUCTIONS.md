# Mercury CRM · AI Lab 06

Serve `public/` as the document root. From the checkout run `python -m http.server 8080 --directory public` and visit http://localhost:8080/. Vercel publishes this directory directly.

## Verify the dashboard

Open each query value: overview, prompts, tracking, strategy and measurement. Combine both filters in Prompt Research. On /script/ test A−, A+ and dark mode. Check all four downloads at /downloads/. Prompt IDs connect the dashboard, workbook, strategy brief and run log. Data labels distinguish Graphite case benchmarks, proposed gaps and observed Mercury results.

## Run the audit

Use one workbook copy for each engine and week. Keep prompt text fixed; use a fresh memory-off chat per run. Save the answer evidence and enter 1 or 0 under Mercury mentioned. Enter rank only for an explicitly ordered mention. For each domain, count distinct runs citing it. After review, update the tracking table and domain ranking in public/index.html with the week, model, denominator and evidence. Refresh the downloadable files when the prompt panel changes.

## Activate recording

Add presentation.mp4 and presentation-poster.jpg to public/media/ and deploy. The recording script page detects a successful video response and replaces the placeholder with a native player. Both files must use the exact names. Until a signed artifact exists, submission and signature remain separate from the website.

## Portfolio

Replace the Lab 06 object in hpintojr/hpintojr at scripts/mcx-ai-labs/labs.json with portfolio_sync/lab06_entry.json. From that repository run `node scripts/mcx-ai-labs/build.mjs`. Review the hub, previous lab navigation and generated Lab 06 page. Keep the video field null until a recording is available.
