#!/usr/bin/env python3
"""Embed scene images (base64) into the legend HTML template.

Usage:
  python embed_images.py --template <template.html> --output <output.html> image1.png image2.png ... image6.png

Images are inserted in order into placeholders {{IMG1}} .. {{IMG6}} as
data:image/png;base64 URIs, producing a single self-contained HTML file.
"""
import argparse
import base64
import mimetypes
import os
import sys


def main() -> int:
    ap = argparse.ArgumentParser(description="Embed images into legend template")
    ap.add_argument("--template", required=True)
    ap.add_argument("--output", required=True)
    ap.add_argument("images", nargs="+")
    args = ap.parse_args()

    if not (1 <= len(args.images) <= 8):
        print("ERROR: expected 1-8 images", file=sys.stderr)
        return 2

    with open(args.template, encoding="utf-8") as f:
        html = f.read()

    for i, path in enumerate(args.images, 1):
        if not os.path.isfile(path):
            print(f"ERROR: image not found: {path}", file=sys.stderr)
            return 2
        mime = mimetypes.guess_type(path)[0] or "image/png"
        with open(path, "rb") as f:
            b64 = base64.b64encode(f.read()).decode()
        placeholder = "{{IMG%d}}" % i
        if placeholder not in html:
            print(f"ERROR: placeholder {placeholder} not in template", file=sys.stderr)
            return 2
        html = html.replace(placeholder, f"data:{mime};base64," + b64)

    if "{{IMG" in html:
        print("ERROR: some placeholders were not replaced", file=sys.stderr)
        return 2

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"OK {os.path.getsize(args.output) // 1024} KB -> {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
