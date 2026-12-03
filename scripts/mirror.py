#!/usr/bin/env python3
"""Mirror demo.logseq.com: seed known files, then follow references found in text assets."""
import json, os, re, sys, urllib.request, urllib.parse, concurrent.futures as cf

BASE = "https://demo.logseq.com/"
OUT = sys.argv[1]
UA = {"User-Agent": "Mozilla/5.0 (mirror script)"}

def get(url, tries=5):
    import time
    for i in range(tries):
        req = urllib.request.Request(url, headers=UA)
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.status, r.headers.get("content-type", ""), r.read()
        except urllib.error.HTTPError as e:
            res = (e.code, "", b"")
            if e.code not in (429, 500, 502, 503, 504): return res
        except Exception as e:  # timeouts, resets: transient, retry
            res = (0, str(e), b"")
        time.sleep(1.5 * (i + 1))
    return res

def jsd_files(pkg, ver, prefix):
    s, _, b = get(f"https://data.jsdelivr.com/v1/package/npm/{pkg}@{ver}/flat")
    if s != 200:
        print("jsdelivr fail", pkg, s); return []
    return [f["name"][len(prefix):] for f in json.loads(b)["files"] if f["name"].startswith(prefix)]

seeds = set()
seeds.add("")  # index.html
# resources/ copied to static root (gulp syncResourceFile)
s, _, b = get("https://api.github.com/repos/logseq/og/git/trees/master?recursive=1")
for t in json.loads(b)["tree"]:
    p = t["path"]
    if t["type"] == "blob" and p.startswith("resources/"):
        rel = p[len("resources/"):]
        # marketplace.html: Electron-only, DOM-XSS via ?repo= (renders untrusted README via innerHTML)
        skip = ("forge.config.js", "package.json", "entitlements.plist", "electron.html", "marketplace.html")
        if not rel.startswith(("android/", "ios/", "windows/", "icons/")) and rel not in skip:
            seeds.add(rel)
for n in ["katex.min.js", "mhchem.min.js", "html2canvas.min.js", "interact.min.js", "reveal.js", "shepherd.min.js",
          "marked.min.js", "highlight.min.js", "lightning-fs.min.js", "amplify.js", "main.js", "code-editor.js",
          "excalidraw.js", "tldraw.js", "eventemitter3.umd.min.js", "photoswipe.umd.min.js", "photoswipe-lightbox.umd.min.js",
          "pdfjs/pdf.mjs", "pdfjs/pdf.worker.mjs", "pdfjs/pdf_viewer.mjs", "worker.js"]:
    seeds.add("js/" + n)
for n in jsd_files("@excalidraw/excalidraw", "0.16.1", "/dist/excalidraw-assets/"):
    if "/" not in n and not n.startswith("i18n-") or n.startswith("locales/"): pass
    if not re.search(r"(^|/)i18n-", n): seeds.add("js/excalidraw-assets/" + n)
for n in jsd_files("pdfjs-dist", "4.2.67", "/cmaps/"):
    seeds.add("js/pdfjs/cmaps/" + n)
for n in jsd_files("inter-ui", "3.19.3", "/Inter (web)/"):
    seeds.add("css/Inter (web)/" + n)
for n in jsd_files("@tabler/icons", "1.119.0", "/iconfont/fonts/"):
    seeds.add("css/fonts/" + n)
for n in jsd_files("katex", "0.16.11", "/dist/fonts/"):
    if n.endswith(".woff2"): seeds.add("css/fonts/" + n)
for n in jsd_files("reveal.js", "4.6.1", "/dist/theme/fonts/source-sans-pro/"):
    seeds.add("css/" + n)
seeds.update(["css/inter.css", "css/style.css", "css/tabler-icons.min.css"])

TEXT_EXT = (".js", ".mjs", ".css", ".html", ".json")
ASSET_RE = re.compile(r"""["'`(]\s*((?:\.{0,2}/)?[A-Za-z0-9_\-./@ ()%]+?\.(?:js|mjs|css|woff2?|ttf|eot|svg|png|jpe?g|gif|webp|ico|json|bcmap|wasm|edn|html|map|mp3|md))(?:[?#][^"'`)\s]*)?\s*["'`)]""")

done, queue = set(), set(seeds)
stats = {"ok": 0, "miss": []}

OUT_REAL = os.path.realpath(OUT)

def safe_rel(rel):
    """Return a normalized relative path, or None if it could leave OUT.

    rel is already URL-decoded and must not be decoded again."""
    rel = rel.split("?")[0].split("#")[0]
    if not rel:
        return "index.html"
    parts = rel.split("/")
    if rel.startswith(("/", "\\")) or "\\" in rel or "\x00" in rel or any(p in ("", ".", "..") for p in parts):
        return None
    return rel

def local_path(rel):
    """Absolute target path inside OUT, or None if the path is unsafe."""
    rel = safe_rel(rel)
    if rel is None:
        return None
    p = os.path.realpath(os.path.join(OUT_REAL, rel))
    if os.path.commonpath([p, OUT_REAL]) != OUT_REAL or p == OUT_REAL:
        return None
    return p

def fetch(rel):
    url = BASE + urllib.parse.quote(rel.split("?")[0], safe="/@()")
    s, ct, body = get(url)
    # SPA/CF serves index.html for unknown paths -> treat html for non-html path as miss
    if s != 200 or (b"<div id=\"root\"></div>" in body[:3000] and rel not in ("", "index.html")):
        return rel, None
    return rel, body

def refs(rel, body):
    out = set()
    try: txt = body.decode("utf-8", "ignore")
    except Exception: return out
    base_dir = BASE + (rel.rsplit("/", 1)[0] + "/" if "/" in rel else "")
    for m in ASSET_RE.finditer(txt):
        ref = m.group(1).strip()
        if ref.startswith("//") or "://" in ref or " " in ref and "Inter" not in ref: continue
        if not (ref.startswith(".") or "/" in ref): continue  # bare names are too noisy
        for b in ([base_dir] if ref.startswith(".") else [base_dir, BASE]):
            u = urllib.parse.urljoin(b, ref)
            if u.startswith(BASE):
                r = urllib.parse.unquote(u[len(BASE):].split("?")[0].split("#")[0])
                if r and safe_rel(r): out.add(r)
    return out

with cf.ThreadPoolExecutor(16) as ex:
    while queue:
        batch = [q for q in queue if q not in done]; queue = set()
        done.update(batch)
        for rel, body in ex.map(fetch, batch):
            if body is None:
                stats["miss"].append(rel); continue
            p = local_path(rel)
            if p is None:
                print("SKIP unsafe path:", repr(rel), file=sys.stderr); continue
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "wb") as f: f.write(body)
            stats["ok"] += 1
            if rel == "" or rel.endswith(TEXT_EXT):
                for r in refs(rel, body):
                    if r not in done: queue.add(r)
        print("round done, fetched", stats["ok"], "pending", len(queue), flush=True)

import tempfile
miss_file = os.path.join(tempfile.gettempdir(), "ls-og-web-missing.txt")
with open(miss_file, "w") as f:
    f.write("\n".join(sorted(stats["miss"])))
print("missing list:", miss_file)
# GitHub Project Pages lives under /ls-og-web/ -> SPA redirect must keep one path segment
p404 = os.path.join(OUT_REAL, "404.html")
if os.path.exists(p404):
    s404 = open(p404, encoding="utf-8").read().replace("var segmentCount = 0;", "var segmentCount = 1; // ls-og-web: Project Pages unter /ls-og-web/")
    open(p404, "w", encoding="utf-8").write(s404)
print("OK", stats["ok"], "MISS", len(stats["miss"]))
