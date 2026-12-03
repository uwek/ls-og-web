#!/usr/bin/env python3
"""Local changes applied on top of the mirrored demo.logseq.com build.

Run standalone:  python3 -I scripts/patch.py .
mirror.py calls apply() automatically after every mirror run.
Each patch is idempotent.
"""
import os, re, sys

YT_URL = r"https://www.youtube.com/watch?v\x3dBhHfF0P9A80"  # as written inside the JS string

# Tutorial video in the onboarding journal (all languages): embed -> plain URL,
# so nothing is loaded from YouTube unless the link is clicked.
YT_PATTERNS = [
    # {{youtube https://...}} and {{youtube <https://...>}}  (\x3c / \x3e = < >)
    re.compile(r"\{\{youtube (?:\\x3c)?https://www\.youtube\.com/watch\?v\\x3dBhHfF0P9A80\\x26ab_channel\\x3dShuOmi(?:\\x3e)?\}\}"),
    # Indonesian variant: ![Video YouTube](https://...)  -> rendered as <img>
    re.compile(r"!\[Video YouTube\]\(https://www\.youtube\.com/watch\?v\\x3dBhHfF0P9A80\\x26ab_channel\\x3dShuOmi\)"),
]


def _patch_file(path, fn):
    if not os.path.exists(path):
        print("patch: missing", path, file=sys.stderr)
        return
    with open(path, encoding="utf-8") as f:
        old = f.read()
    new = fn(old)
    if new != old:
        with open(path, "w", encoding="utf-8") as f:
            f.write(new)


# How many path segments the SPA redirect in 404.html keeps (see README, "Hosting in einem anderen Verzeichnis"):
#   0 = domain root, e.g. https://lsog.latemus.de/ (current, same as the original)
#   1 = GitHub Project Pages, e.g. https://uwek.github.io/ls-og-web/
SEGMENT_COUNT = 0


def patch_404(s):
    line = "var segmentCount = %d;" % SEGMENT_COUNT
    if SEGMENT_COUNT:
        line += " // ls-og-web: App liegt %d Verzeichnisebene(n) tief" % SEGMENT_COUNT
    # works on the original file and on an already patched one
    return re.sub(r"var segmentCount = \d+;[^\n]*", lambda m: line, s, count=1)


def patch_main(s):
    n = 0
    for pat in YT_PATTERNS:
        s, k = pat.subn(lambda m: YT_URL, s)
        n += k
    # Syntax cheat sheet: the rendered example <img> (32x32) -> bundled copy of the same logo.
    # The md/org example *text* next to it stays unchanged (it is only displayed, not loaded).
    s, k = re.subn(r'(\[wlc,"right",Ls,32,cu,32\],null\),WO,)"https://asset\.logseq\.com/static/img/logo\.png"',
                   r'\1"./img/logo.png"', s)
    n += k
    # Lazy-loaded libs: the web build prefixes "/static/js/..." with https://asset.logseq.com
    # (reveal.js there answers 403). Load the bundled copies from ./js/ instead.
    for lib in ("katex.min.js", "mhchem.min.js", "reveal.js"):
        s, k = re.subn(r'v_a\("/static/js/%s"\)' % re.escape(lib), '"./js/%s"' % lib, s)
        n += k
    # Slide view: Logseq starts reveal.js with keyboardCondition "focused", so the advertised
    # "press F for fullscreen" only works after clicking into the slide. Let F (keyCode 70)
    # work whenever the slide view is open; all other keys still need the slide focused.
    # reveal.js itself ignores keys while a textarea/contenteditable is active (block editing).
    s, k = re.subn(r'(\[Dlc,!0,Elc,!0,fL,!1,Flc,!0,Glc,"slide",Hlc,)"focused"',
                   r'\1function(e){var r=document.querySelector(".reveal");'
                   r'return!!r&&(r.classList.contains("focused")||70===e.keyCode)}', s)
    n += k
    print("patch: main.js replacements:", n)
    return s


def apply(out):
    _patch_file(os.path.join(out, "404.html"), patch_404)
    _patch_file(os.path.join(out, "js", "main.js"), patch_main)


if __name__ == "__main__":
    apply(sys.argv[1] if len(sys.argv) > 1 else ".")
