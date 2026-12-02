---
name: remote-lookup
description: Find which TV models a remote control works with, from a photo. Use when the user sends a remote photo and asks "models batao" / which TVs it supports. Fast fixed recipe; saves results to remote-db.
---

# Remote lookup (fast recipe)

Target: 2-5 minutes, <= 10 tool calls, <= $0.30 Apify. Stop as soon as models are confirmed.
Reply in the user's language (Hindi/Hinglish). Database: `remote-db/remotes.json` + `remote-db/images/`.

## 0. Check the database first (0 calls to the web)
`grep -i` the printed code / look in `remote-db/remotes.json`. If already there, answer from it.

## 1. Printed model code on the remote? (1-2 calls, in parallel)
- `apify--web-search`: `"<CODE>" compatible models` (countryCode IN)
- `apify--web-search`: `site:<brand official site> <CODE>`
Official brand page = final answer. Otherwise go to step 3 with the top 1-2 seller links.
(If user says "visually" / "without model number", skip to step 2 and mask the text.)

## 2. Google Lens (1 run, ~$0.02)
- `python3 remote-db/tools/remote_tools.py prep <photo> --crop x1,y1,x2,y2 [--mask y1,y2]` (fractions; mask printed codes/brand when asked for visual-only). Preview: /tmp/remote_prep_preview.jpg
- `call-actor borderline/google-lens` with `searchTypes:["exact-match","visual-match"]`, `imagesBase64:[<data uri>]`, waitSecs 45; poll once with get-actor-run waitSecs 45.
- `get-dataset-items` -> it will overflow to a file -> `python3 remote-db/tools/remote_tools.py parse <file>`.
- Codes/models seen >= 3 times = candidates. For shared bodies (Samsung BN59, etc.) decide the country variant by OTT keys (ZEE5 = India, Hulu = US, Rakuten = EU).

## 3. Seller compatibility lists (1-2 calls, parallel)
`apify--web-fetch` (formats ["text"]) on the top 1-2 Flipkart/Amazon.in listings from step 1/2; read "Compatible Models".

## 4. Only if still unsure: series siblings (1 call)
Brand price-list / user-manual PDF -> same-series models; manual key list shows which models use a DIFFERENT remote (mismatch).

## 5. Only if user asks to confirm a specific model via video (~$0.10/model)
transcript (`johnvc/YoutubeTranscripts`) -> timestamp of "remote" -> `streamers/youtube-video-downloader` (360p, maxTotalChargeUsd 0.5) -> `kantolabs/video-frame-extractor` timestamps mode on the downloaded file URL -> look at 2-3 frames.

## Never (wasted time last time)
Amazon/Flipkart search pages, TV-listing galleries, YouTube thumbnails/embeds, promo videos, retrying a blocked call more than once, viewing frames one-by-one without a timestamp.

## 6. Save + answer
Add remote (id Rxx, look, aka codes, image) and tv_models (status confirmed/likely/unverified/mismatch + evidence) to `remote-db/remotes.json`, copy photo to `remote-db/images/`, commit + push.
Answer format: one table of models with ✅/🟡/❌, 2-3 source links. Short.
