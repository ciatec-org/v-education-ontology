"""Renders a strip of a page of a PDF in sources/br-bncc/ for visual checking.

Usage: python -P tools/br_bncc/view_page.py <file in sources/br-bncc> <PDF page> "<text to locate>" <output.png> [height] [occurrence]

Writes the strip of the page that starts at the text (full width, `height` points down,
default 80), at 150 dpi. `occurrence` picks among several occurrences of the text on the page (0 = the first).
Example: python -P tools/br_bncc/view_page.py BNCC_reparado.pdf 311 "EF07MA33" ma33.png
"""
import sys
from pathlib import Path

import pymupdf as fitz

ROOT = Path(__file__).resolve().parents[2]


def main():
    if len(sys.argv) < 5:
        sys.exit(__doc__)
    file, pn, txt, output = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4]
    height = float(sys.argv[5]) if len(sys.argv) > 5 else 80
    k = int(sys.argv[6]) if len(sys.argv) > 6 else 0
    p = fitz.open(str(ROOT / 'sources' / 'br-bncc' / file))[pn - 1]
    found = p.search_for(txt)
    if len(found) <= k:
        sys.exit(f'"{txt}" appears {len(found)} time(s) on PDF page {pn}')
    r = found[k]
    p.get_pixmap(dpi=150, clip=fitz.Rect(0, r.y0 - 8, p.rect.x1, r.y0 + height)).save(output)
    print('ok', output)


if __name__ == '__main__':
    main()
