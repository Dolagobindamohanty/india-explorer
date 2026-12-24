"""Generate additive WebP derivatives for static photographs.

Original JPEG/PNG paths and ``public/assets/places/sources.json`` attribution
records are never modified. Every raster asset gets 480w and 960w WebP
siblings (capped at the source dimensions), and ``data/image-manifest.json``
records exact dimensions so server-rendered HTML can emit ``<picture>``,
``srcset``, ``sizes``, ``width`` and ``height`` without runtime image I/O.

Usage:
    python scripts/build_webp.py           # generate missing derivatives
    python scripts/build_webp.py --check   # verify derivatives + manifest only
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / 'public' / 'assets'
MANIFEST = ROOT / 'data' / 'image-manifest.json'
TARGET_WIDTHS = (480, 960)
QUALITY = 80
RASTER_SUFFIXES = {'.jpg', '.jpeg', '.png'}


def source_files():
    for folder in ('places', 'states'):
        for path in sorted((ASSETS / folder).iterdir()):
            if path.is_file() and path.suffix.lower() in RASTER_SUFFIXES:
                yield path


def variant_name(path: Path, width: int) -> Path:
    return path.with_name(f'{path.stem}-{width}.webp')


def build():
    manifest: dict[str, list] = {}
    created = 0
    total_bytes = 0
    for path in source_files():
        key = f"{path.parent.name}/{path.name}"
        with Image.open(path) as original:
            image = ImageOps.exif_transpose(original)
            width, height = image.size
            variants: list[list] = []
            for target in TARGET_WIDTHS:
                out_width = min(target, width)
                out_height = max(1, round(height * out_width / width))
                out = variant_name(path, target)
                if not out.exists():
                    resized = image if out_width == width else image.resize((out_width, out_height), Image.Resampling.LANCZOS)
                    if resized.mode not in ('RGB', 'RGBA'):
                        resized = resized.convert('RGBA' if 'A' in resized.getbands() else 'RGB')
                    resized.save(out, format='WEBP', quality=QUALITY, method=4)
                    created += 1
                total_bytes += out.stat().st_size
                variants.append([out_width, out_height, f'/assets/{path.parent.name}/{out.name}'])
        # Both derivative filenames always exist so client-side rendering can
        # construct WebP URLs deterministically without shipping the manifest.
        # Deduplicate only the srcset entries when the source is <= 480 px wide.
        deduped: list[list] = []
        for variant in variants:
            if not any(existing[0] == variant[0] for existing in deduped):
                deduped.append(variant)
        manifest[key] = [width, height, deduped]
    MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, separators=(',', ':')) + '\n', encoding='utf-8')
    print(f'WebP derivatives: {len(manifest)} sources, {created} created, {total_bytes / 1048576:.1f} MB on disk')
    print(f'Manifest: {MANIFEST.relative_to(ROOT)} ({MANIFEST.stat().st_size / 1024:.1f} KB)')


def check():
    if not MANIFEST.exists():
        raise SystemExit('Missing data/image-manifest.json; run python scripts/build_webp.py')
    manifest = json.loads(MANIFEST.read_text(encoding='utf-8'))
    errors: list[str] = []
    expected = {f'{path.parent.name}/{path.name}' for path in source_files()}
    for key in sorted(expected - manifest.keys()):
        errors.append(f'missing manifest entry: {key}')
    for key, entry in manifest.items():
        if key not in expected:
            errors.append(f'stale manifest entry: {key}')
            continue
        width, height, variants = entry
        if not variants or not isinstance(variants, list):
            errors.append(f'no variants: {key}')
            continue
        for vw, vh, url in variants:
            if not url.startswith('/assets/') or not url.endswith('.webp'):
                errors.append(f'bad variant url: {key} -> {url}')
                continue
            target = ROOT / 'public' / 'assets' / url.removeprefix('/assets/')
            if not target.is_file():
                errors.append(f'missing derivative: {target}')
            with Image.open(target) as image:
                if image.size != (vw, vh):
                    errors.append(f'wrong dimensions: {target} is {image.size}, expected {(vw, vh)}')
    if errors:
        print(f'WebP check FAILED ({len(errors)} problems):')
        for error in errors[:20]:
            print(' ', error)
        raise SystemExit(1)
    print(f'WebP check OK: {len(manifest)} sources, {sum(len(v[2]) for v in manifest.values())} derivatives')


if __name__ == '__main__':
    check() if '--check' in sys.argv else build()
