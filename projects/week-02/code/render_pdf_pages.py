import argparse
import pathlib
import pymupdf

ap = argparse.ArgumentParser(description="Render selected pages of an image-only PDF to 300 dpi grayscale PNGs.")
ap.add_argument("pdf", help="Path to the PDF file")
ap.add_argument("--out", default="artifacts/rendered_pages", help="Output directory")
ap.add_argument("--start", type=int, default=1, help="First 1-based page number")
ap.add_argument("--end", type=int, default=None, help="Last 1-based page number (inclusive)")
args = ap.parse_args()

out = pathlib.Path(args.out)
out.mkdir(parents=True, exist_ok=True)
doc = pymupdf.open(args.pdf)
end = args.end or doc.page_count
for i in range(args.start - 1, min(end, doc.page_count)):
    pix = doc[i].get_pixmap(dpi=300, colorspace=pymupdf.csGRAY)
    pix.save(out / f"page-{i + 1:03d}.png")
print(f"rendered pages {args.start}-{min(end, doc.page_count)} to {out}")
