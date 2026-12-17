#!/usr/bin/env python3
"""Optimize artwork images and generate crawler-readable static share pages."""
import html
import json
from pathlib import Path
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "works.json"
TEMPLATE = ROOT / "work.html"
SITE = "https://xksan.github.io/one-thangka/"

def meta(value: str) -> str:
    return html.escape(value, quote=True)

data = json.loads(DATA.read_text(encoding="utf-8"))
template = TEMPLATE.read_text(encoding="utf-8")
works = data.get("works", [])

# Create compact WebP delivery copies. Keep the original source artwork in assets/.
for work in works:
    if work.get("status") != "published":
        continue
    source_rel = str(work.get("image", "")).strip()
    if not source_rel:
        continue
    source = ROOT / source_rel
    if not source.is_file():
        raise FileNotFoundError(f"Artwork image not found: {source_rel}")
    optimized_rel = f"assets/optimized/{Path(source_rel).stem}.webp"
    optimized = ROOT / optimized_rel
    optimized.parent.mkdir(parents=True, exist_ok=True)
    with Image.open(source) as opened:
        image = ImageOps.exif_transpose(opened).convert("RGB")
        image.thumbnail((1800, 1800), Image.Resampling.LANCZOS)
        image.save(optimized, "WEBP", quality=84, method=6)
    work["image"] = optimized_rel
    print(f"Optimized {source_rel} -> {optimized_rel} ({optimized.stat().st_size:,} bytes)")

# The deployed JSON points to optimized files; repository source data stays unchanged.
DATA.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\\n", encoding="utf-8")

for work in works:
    if work.get("status") != "published":
        continue
    work_id = str(work.get("id", "")).strip()
    if not work_id:
        continue

    title_cn = str(work.get("title", "Artwork")).strip()
    title_en = str(work.get("englishTitle", "")).strip()
    artist = str(work.get("artist", "")).strip()
    dimensions = str(work.get("dimensions", "")).strip()
    materials = work.get("materials", [])
    materials_text = " · ".join(str(item) for item in materials) if isinstance(materials, list) else str(materials or "").strip()
    page_title = f"{title_cn} — {title_en} | ONE THANGKA" if title_en else f"{title_cn} | ONE THANGKA"
    description = " · ".join(part for part in [
        f"{artist} 创作" if artist else "", dimensions, materials_text,
        "ONE THANGKA 一日一幅艺术档案"
    ] if part)
    image_url = SITE + str(work.get("image", "")).lstrip("/")
    page_url = SITE + f"works/{work_id}/"

    page = template.replace("<head>", '<head>\\n<base href="../../">', 1)
    page = page.replace(
        '<meta name="description" content="ONE THANGKA — Artwork archive.">',
        f'<meta name="description" content="{meta(description)}">'
    )
    page = page.replace(
        '<meta property="og:title" content="ONE THANGKA — Artwork Archive">',
        f'<meta property="og:title" content="{meta(page_title)}">'
    )
    page = page.replace(
        '<meta property="og:description" content="A closer look at a work of thangka art.">',
        f'<meta property="og:description" content="{meta(description)}">'
    )
    page = page.replace(
        '<meta property="og:image" content="">',
        f'<meta property="og:image" content="{meta(image_url)}">'
    )
    page = page.replace(
        '<title>Artwork — ONE THANGKA</title>',
        f'<title>{meta(page_title)}</title>'
    )
    page = page.replace(
        '<meta property="og:site_name" content="ONE THANGKA">',
        '<meta property="og:site_name" content="ONE THANGKA">\\n'
        f'<meta property="og:url" content="{meta(page_url)}">\\n'
        '<meta name="twitter:card" content="summary_large_image">\\n'
        f'<meta name="twitter:title" content="{meta(page_title)}">\\n'
        f'<meta name="twitter:description" content="{meta(description)}">\\n'
        f'<meta name="twitter:image" content="{meta(image_url)}">\\n'
        f'<link rel="canonical" href="{meta(page_url)}">'
    )

    output = ROOT / "works" / work_id / "index.html"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(page, encoding="utf-8")
    print(f"Generated {output.relative_to(ROOT)}")
