#!/usr/bin/env python3
"""extract_texts.py — 把 books/ 里所有 EPUB 的正文提取成纯文本，供摘要提炼与入库"""
import glob
import html
import json
import os
import re
import sys
import zipfile

sys.stdout.reconfigure(encoding="utf-8")

REPO = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(REPO, "sync_texts")
os.makedirs(OUT, exist_ok=True)


def strip_tags(xhtml):
    s = re.sub(r"<(script|style)[^>]*>.*?</\1>", "", xhtml, flags=re.S | re.I)
    s = re.sub(r"<[^>]+>", "\n", s)
    s = html.unescape(s)
    s = re.sub(r"[ \t\u3000]+", " ", s)
    s = re.sub(r"\n\s*\n+", "\n", s)
    return s.strip()


manifest = []
for f in sorted(glob.glob(os.path.join(REPO, "books", "*.epub"))):
    fn = os.path.basename(f)
    try:
        z = zipfile.ZipFile(f)
        body = z.read("OEBPS/article.xhtml").decode("utf-8", "replace")
        m = re.search(r"<h1>(.*?)</h1>", body, re.S)
        title = re.sub(r"<[^>]+>", "", m.group(1)).strip() if m else fn[:-5]
        text = strip_tags(body)
        author = fn.split("-")[0] if "-" in fn else ""
        slug = re.sub(r'[\\/:*?"<>|]+', "_", fn[:-5])[:60]
        txt_path = os.path.join(OUT, slug + ".txt")
        with open(txt_path, "w", encoding="utf-8") as fh:
            fh.write(text)
        manifest.append({"file": fn, "title": title, "author": author,
                         "chars": len(text), "txt": txt_path})
        print("[ok] %s (%d chars)" % (fn, len(text)))
    except Exception as e:
        print("[err] %s : %s" % (fn, e))

with open(os.path.join(REPO, "sync_manifest.json"), "w", encoding="utf-8") as fh:
    json.dump(manifest, fh, ensure_ascii=False, indent=1)
print("total: %d -> %s" % (len(manifest), OUT))
