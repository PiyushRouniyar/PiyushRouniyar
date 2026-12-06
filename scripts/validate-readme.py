"""Validate README.md compatibility, asset integrity, size budgets, and external links."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from urllib.parse import unquote

import requests
from PIL import Image, ImageSequence

ROOT = Path(__file__).resolve().parent.parent
README_PATH = ROOT / "README.md"
ASSETS_DIR = ROOT / "assets"
RUMBLING_DIR = ASSETS_DIR / "rumbling"

GIF_LIMITS_MB: dict[str, float] = {
    "eren-rumbling-hero.gif": 5.0,
    "colossal-army.gif": 3.0,
    "apocalyptic-landscape.gif": 3.0,
    "rumbling-footer.gif": 3.0,
    "rumbling-divider.gif": 0.6,
    "ash-steam.gif": 0.6,
}
TOTAL_ASSETS_LIMIT_MB = 15.0

# Static fallback files documented in docs/asset-guide.md (kept intentionally)
DOCUMENTED_FALLBACK_RELPATHS = {
    "assets/rumbling/hero/eren-rumbling-hero.png",
    "assets/rumbling/static/colossal-army.png",
    "assets/rumbling/static/apocalyptic-landscape.png",
    "assets/rumbling/static/rumbling-footer.png",
    "assets/rumbling/static/github-intelligence-fallback.png",
}

FORBIDDEN_HTML_PATTERNS = [
    (re.compile(r"<script\b", re.I), "Contains <script> tag"),
    (re.compile(r"<style\b", re.I), "Contains <style> tag"),
    (re.compile(r"<iframe\b", re.I), "Contains <iframe> tag"),
    (re.compile(r"<video\b", re.I), "Contains <video> tag"),
    (re.compile(r"\bon[a-z]+\s*=", re.I), "Contains inline JS event handler"),
    (re.compile(r"javascript:", re.I), "Contains javascript: URI"),
]

PLACEHOLDER_PATTERNS = [
    re.compile(r"\bTODO\b"),
    re.compile(r"\bTBD\b"),
    re.compile(r"lorem\s+ipsum", re.I),
    re.compile(r"example\.com", re.I),
    re.compile(r"\bplaceholder\b", re.I),
]


def extract_refs(markdown: str) -> tuple[list[tuple[str, str]], list[str]]:
    """Return (image_refs, link_urls) extracted from HTML and Markdown tags."""
    img_refs: list[tuple[str, str]] = []
    for m in re.finditer(r"<img\b([^>]*)>", markdown, re.I | re.S):
        attrs = m.group(1)
        src_m = re.search(r'src=["\']([^"\']+)["\']', attrs, re.I)
        alt_m = re.search(r'alt=["\']([^"\']*)["\']', attrs, re.I)
        if src_m:
            img_refs.append((src_m.group(1), alt_m.group(1) if alt_m else ""))
    for m in re.finditer(r"!\[([^\]]*)\]\(([^)\s]+)\)", markdown):
        img_refs.append((m.group(2), m.group(1)))

    links: list[str] = []
    for m in re.finditer(r'href=["\']([^"\']+)["\']', markdown, re.I):
        links.append(m.group(1))
    for m in re.finditer(r"(?<!!)\[[^\]]+\]\(([^)\s]+)\)", markdown):
        links.append(m.group(1))

    return img_refs, links


def check_url(url: str) -> tuple[bool, str]:
    """Verify an external HTTP/HTTPS URL responds cleanly."""
    headers = {"User-Agent": "Mozilla/5.0 (compatible; ReadmeValidator/1.0)"}
    try:
        r = requests.get(url, headers=headers, timeout=15, allow_redirects=True)
        # LinkedIn commonly returns 999 to automated requests; note cleanly
        if r.status_code == 999 and "linkedin.com" in url:
            return True, "HTTP 999 (LinkedIn bot-wall, URL syntax valid)"
        if 200 <= r.status_code < 400:
            return True, f"HTTP {r.status_code}"
        return False, f"HTTP {r.status_code}"
    except Exception as exc:  # noqa: BLE001
        return False, f"Request error: {exc}"


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate README.md and asset suite.")
    parser.add_argument("--skip-network", action="store_true", help="Skip external HTTP URL verification")
    args = parser.parse_args()

    errors: list[str] = []
    warnings: list[str] = []

    if not README_PATH.exists():
        print("ERROR: README.md does not exist.")
        return 1

    text = README_PATH.read_text(encoding="utf-8")

    # 1. Compatibility & placeholder checks
    for pattern, label in FORBIDDEN_HTML_PATTERNS:
        if pattern.search(text):
            errors.append(f"GitHub compatibility violation: {label}")
    for pattern in PLACEHOLDER_PATTERNS:
        if pattern.search(text):
            errors.append(f"Placeholder text detected matching /{pattern.pattern}/")

    # 2. Image & link checks
    img_refs, link_urls = extract_refs(text)
    used_local_relpaths: set[str] = set()
    external_urls: set[str] = set()

    for src, alt in img_refs:
        if not alt.strip():
            errors.append(f"Image missing alt text: {src}")
        if src.startswith(("http://", "https://")):
            external_urls.add(src)
        else:
            clean_rel = unquote(src).lstrip("./")
            target = (ROOT / clean_rel).resolve()
            if not target.exists():
                errors.append(f"Missing local image: {src}")
            else:
                used_local_relpaths.add(clean_rel.replace("\\", "/"))

    for href in link_urls:
        if href.startswith(("http://", "https://")):
            external_urls.add(href)
        elif href.startswith(("mailto:", "#")):
            continue
        else:
            clean_rel = unquote(href).lstrip("./")
            if not (ROOT / clean_rel).exists():
                errors.append(f"Missing local link target: {href}")
            else:
                used_local_relpaths.add(clean_rel.replace("\\", "/"))

    # 3. Empty directories & orphan asset detection
    if RUMBLING_DIR.exists():
        for d in sorted(RUMBLING_DIR.rglob("*")):
            if d.is_dir() and not any(d.iterdir()):
                errors.append(f"Empty directory under assets/rumbling: {d.relative_to(ROOT)}")

    total_bytes = 0
    for asset in sorted(ASSETS_DIR.rglob("*")):
        if not asset.is_file():
            continue
        rel = asset.relative_to(ROOT).as_posix()
        size = asset.stat().st_size
        total_bytes += size
        if size == 0:
            errors.append(f"Zero-byte asset: {rel}")
        if rel not in used_local_relpaths and rel not in DOCUMENTED_FALLBACK_RELPATHS:
            errors.append(f"Unused orphan asset (neither in README nor documented fallbacks): {rel}")

        if asset.suffix.lower() == ".gif":
            limit_mb = GIF_LIMITS_MB.get(asset.name, 3.0)
            if size > limit_mb * 1024 * 1024:
                errors.append(f"GIF exceeds budget ({size/(1024*1024):.2f} MB > {limit_mb:.2f} MB): {rel}")
            with Image.open(asset) as im:
                n_frames = sum(1 for _ in ImageSequence.Iterator(im))
                if n_frames < 2:
                    errors.append(f"GIF has fewer than 2 frames: {rel}")

    total_mb = total_bytes / (1024 * 1024)
    print(f"Total assets/ size: {total_mb:.2f} MB (limit {TOTAL_ASSETS_LIMIT_MB:.2f} MB)")
    if total_mb > TOTAL_ASSETS_LIMIT_MB:
        errors.append(f"Total asset footprint {total_mb:.2f} MB exceeds {TOTAL_ASSETS_LIMIT_MB:.2f} MB")

    # 4. Network checks
    if not args.skip_network:
        print(f"Checking {len(external_urls)} external URLs...")
        for url in sorted(external_urls):
            ok, msg = check_url(url)
            status = "OK" if ok else "FAIL"
            print(f"  [{status}] {msg} -> {url}")
            if not ok:
                errors.append(f"External URL failed ({msg}): {url}")

    if warnings:
        print("\nWarnings:")
        for w in warnings:
            print(f"  - {w}")

    if errors:
        print("\nValidation FAILED:")
        for e in errors:
            print(f"  - {e}")
        return 1

    print("\nValidation PASSED with 0 errors.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
