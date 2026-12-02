#!/usr/bin/env python3
"""Fast helpers for TV-remote lookup.

Commands
  prep  <photo> [--crop x1,y1,x2,y2] [--mask y1,y2 ...] [--width 86]
        Crop the remote, black out printed text bands (so Lens matches by look only),
        shrink, and print a data: URI ready for borderline/google-lens imagesBase64.
        Coordinates are fractions (0-1) of the original image.
  parse <lens_dataset_json>
        Summarise a google-lens dataset dump: remote codes, TV model codes,
        India listings (Flipkart / Amazon.in / JioMart / Meesho) and top links.
"""
import base64, collections, io, json, re, sys

from PIL import Image, ImageDraw

TV_RE = re.compile(
    r"\b(?:UA|UN|QA|QN|UE|KD|KDL|OLED)\d{2}[A-Z]{1,3}\d{3,4}[A-Z]*\b"   # Samsung/Sony/LG style
    r"|\b\d{2}[A-Z]{1,2}-?[A-Z]?\d{4}[A-Z]*\b",                      # BPL/Onkyo style e.g. 55UE5530, 43U-E5330
    re.I)
REMOTE_RE = re.compile(r"\b(?:BN59|AA59|AKB|RMT|RC|LED)[- ]?\d{3,6}[A-Z]{0,3}\b|\bRemote No\.?\s*\d+\b|\bBPL-V\d\b", re.I)
INDIA = ("Flipkart", "Amazon.in", "JioMart", "Meesho", "IndiaMART", "Reliance Digital")


def prep(path, crop=None, masks=(), width=86):
    im = Image.open(path).convert("RGB")
    W, H = im.size
    if crop:
        x1, y1, x2, y2 = crop
        im = im.crop((int(x1 * W), int(y1 * H), int(x2 * W), int(y2 * H)))
        oy, oh = y1, (y2 - y1)
    else:
        oy, oh = 0.0, 1.0
    d = ImageDraw.Draw(im)
    for y1, y2 in masks:  # mask coords in original-image fractions
        a = int((y1 - oy) / oh * im.height)
        b = int((y2 - oy) / oh * im.height)
        d.rectangle((0, a, im.width, b), fill=(25, 25, 25))
    im = im.resize((width, int(width * im.height / im.width)), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=45, optimize=True)
    im.save("/tmp/remote_prep_preview.jpg", quality=80)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def parse(path, top=15):
    d = json.load(open(path))
    items = d.get("items", d if isinstance(d, list) else [])
    remotes, tvs, india, rows = collections.Counter(), collections.Counter(), [], []
    for it in items:
        for key in ("exact-match", "visual-match"):
            block = it.get(key)
            if not block:
                continue
            for r in block.get("results", []):
                t, s, link = r.get("title") or "", r.get("source") or "", r.get("link") or ""
                for m in REMOTE_RE.findall(t):
                    remotes[m.upper().replace(" ", "-")] += 1
                for m in TV_RE.findall(t):
                    tvs[m.upper()] += 1
                if any(x in s for x in INDIA) or ".in/" in link:
                    india.append(f"{t} | {s}")
                rows.append((key[:5], t, s, link))
    print("REMOTE CODES:", remotes.most_common(top))
    print("TV MODELS:", tvs.most_common(40))
    print(f"INDIA LISTINGS ({len(india)}):")
    for x in dict.fromkeys(india):
        print("  -", x)
    print("FIRST LINKS (direct, non-google):")
    n = 0
    for k, t, s, link in rows:
        if link.startswith("http") and "google.com/goto" not in link:
            print(f"  [{k}] {t} | {s} | {link[:140]}")
            n += 1
            if n >= top:
                break


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a or a[0] not in ("prep", "parse"):
        print(__doc__); sys.exit(1)
    if a[0] == "parse":
        parse(a[1])
    else:
        crop, masks, width, path = None, [], 86, a[1]
        i = 2
        while i < len(a):
            if a[i] == "--crop":
                crop = [float(v) for v in a[i + 1].split(",")]; i += 2
            elif a[i] == "--mask":
                masks.append(tuple(float(v) for v in a[i + 1].split(","))); i += 2
            elif a[i] == "--width":
                width = int(a[i + 1]); i += 2
            else:
                i += 1
        print(prep(path, crop, masks, width))
