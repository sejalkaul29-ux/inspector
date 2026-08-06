"""
test_image_vs_text.py
Compare pdf-inspector results across:
  1. text_based PDF  (thermo-freon12.pdf — our known fixture)
  2. fake scanned PDF (image with text rendered by Pillow → img2pdf)
  3. real scanned PDF (downloaded from the web)
"""
import sys, io, os, time, urllib.request
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

import pdf_inspector
from PIL import Image, ImageDraw, ImageFont
import img2pdf

FIXTURE_DIR = os.path.join(os.path.dirname(__file__), "tests", "fixtures")
OUT_DIR     = os.path.join(os.path.dirname(__file__), "tests", "scanned_samples")
os.makedirs(OUT_DIR, exist_ok=True)

SEP = "=" * 72

# ─────────────────────────────────────────────────────────────────────────────
# STEP 1 — Generate a fake "scanned" PDF
#   We render a page of text onto a white image (just like a scanner would)
#   then wrap it in a PDF using img2pdf. There is NO text layer, only pixels.
# ─────────────────────────────────────────────────────────────────────────────
def make_fake_scanned_pdf():
    img_path = os.path.join(OUT_DIR, "fake_scan_page.png")
    pdf_path = os.path.join(OUT_DIR, "fake_scanned.pdf")

    print(f"\n{SEP}")
    print("STEP 1 — Generating fake scanned PDF (image with text, no text layer)")
    print(SEP)

    # A4 at 150 DPI
    W, H = 1240, 1754
    img = Image.new("RGB", (W, H), color=(255, 255, 255))
    draw = ImageDraw.Draw(img)

    # Try to load a system font, fallback to default
    try:
        font_title = ImageFont.truetype("arial.ttf", 60)
        font_body  = ImageFont.truetype("arial.ttf", 36)
        font_small = ImageFont.truetype("arial.ttf", 28)
    except Exception:
        font_title = ImageFont.load_default()
        font_body  = font_title
        font_small = font_title

    lines = [
        ("SCANNED DOCUMENT — Test Invoice", font_title, 80),
        ("", font_body, 160),
        ("Invoice No: INV-2024-00123", font_body, 200),
        ("Date: 01 August 2026", font_body, 250),
        ("Bill To: Acme Corporation, 123 Main St, New York", font_body, 300),
        ("", font_body, 350),
        ("ITEMS:", font_body, 390),
        ("  1. Rust Development Services   x 40 hrs   @ $150   =  $6,000", font_small, 440),
        ("  2. PDF Processing Library        x  1 unit  @ $500   =    $500", font_small, 490),
        ("  3. Cloud Hosting (monthly)       x  3 mo    @ $200   =    $600", font_small, 540),
        ("", font_small, 580),
        ("  Subtotal:  $7,100", font_body, 620),
        ("  Tax (10%): $710", font_body, 670),
        ("  TOTAL:     $7,810", font_title, 730),
        ("", font_body, 800),
        ("Payment Terms: Net 30", font_small, 840),
        ("Bank: HDFC Bank  |  IFSC: HDFC0001234  |  Acc: 9876543210", font_small, 890),
        ("This document was scanned. There is NO selectable text layer.", font_small, 970),
        ("pdf-inspector should detect this as: image_based or scanned", font_small, 1010),
    ]

    for text, font, y in lines:
        if text:
            draw.text((80, y), text, fill=(20, 20, 20), font=font)

    # Add a light grey noise/texture to simulate scanner imperfection
    import random
    for _ in range(2000):
        x = random.randint(0, W - 1)
        y = random.randint(0, H - 1)
        grey = random.randint(200, 240)
        img.putpixel((x, y), (grey, grey, grey))

    img.save(img_path, dpi=(150, 150))
    print(f"  Image created: {img_path}")

    # Wrap into PDF using img2pdf (pure image PDF, zero text operators)
    with open(pdf_path, "wb") as f:
        f.write(img2pdf.convert(img_path))
    print(f"  Scanned PDF  : {pdf_path}")
    return pdf_path


# ─────────────────────────────────────────────────────────────────────────────
# STEP 2 — Download a real scanned PDF from the web
# ─────────────────────────────────────────────────────────────────────────────
SCANNED_URLS = [
    # NASA historical scanned document
    ("nasa_scanned.pdf",
     "https://history.nasa.gov/alsj/a410/A10_FlightPlan.PDF"),
    # US National Archives scanned letter
    ("archives_scanned.pdf",
     "https://www.archives.gov/files/research/recover/images/civil-war-letter.pdf"),
    # Fallback: a well-known scanned test PDF
    ("sample_scanned.pdf",
     "https://www.pdfa.org/wp-content/uploads/2013/05/i19260-002.pdf"),
]

def download_scanned_pdf():
    print(f"\n{SEP}")
    print("STEP 2 — Downloading a real scanned PDF from the internet")
    print(SEP)

    headers = {"User-Agent": "Mozilla/5.0 (pdf-inspector-test)"}

    for fname, url in SCANNED_URLS:
        dest = os.path.join(OUT_DIR, fname)
        if os.path.exists(dest) and os.path.getsize(dest) > 5000:
            print(f"  Already cached: {dest}")
            return dest
        try:
            print(f"  Trying: {url}")
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=15) as resp:
                data = resp.read()
            if len(data) < 5000:
                print(f"  Too small ({len(data)} bytes), skipping...")
                continue
            with open(dest, "wb") as f:
                f.write(data)
            print(f"  Downloaded ({len(data)//1024} KB) -> {dest}")
            return dest
        except Exception as e:
            print(f"  Failed: {e}")

    print("  All URLs failed — will use multi-page fake scanned instead.")
    return None


# ─────────────────────────────────────────────────────────────────────────────
# STEP 3 — Multi-page fake scanned PDF (fallback if download fails)
# ─────────────────────────────────────────────────────────────────────────────
def make_multipage_scanned_pdf():
    pdf_path = os.path.join(OUT_DIR, "multipage_scanned.pdf")
    print(f"\n  Creating multi-page scanned PDF: {pdf_path}")
    pages = []
    for i in range(3):
        img_path = os.path.join(OUT_DIR, f"scan_page_{i+1}.png")
        W, H = 1240, 1754
        img = Image.new("RGB", (W, H), color=(252, 252, 248))
        draw = ImageDraw.Draw(img)
        try:
            font = ImageFont.truetype("arial.ttf", 40)
            font_sm = ImageFont.truetype("arial.ttf", 28)
        except Exception:
            font = ImageFont.load_default()
            font_sm = font

        draw.text((80, 80),  f"PAGE {i+1} OF 3 — SCANNED REPORT", fill=(10,10,10), font=font)
        draw.text((80, 160), f"Section {i+1}: Analysis Results", fill=(30,30,30), font=font)
        for j in range(10):
            draw.text((80, 260 + j*60),
                      f"  Row {j+1}: Value A = {100+j*7}   Value B = {200+j*13}   Status = OK",
                      fill=(40,40,40), font=font_sm)
        img.save(img_path, dpi=(150, 150))
        pages.append(img_path)

    with open(pdf_path, "wb") as f:
        f.write(img2pdf.convert(pages))
    print(f"  Multi-page scanned PDF created: {pdf_path}")
    return pdf_path


# ─────────────────────────────────────────────────────────────────────────────
# STEP 4 — Run pdf-inspector and show results
# ─────────────────────────────────────────────────────────────────────────────
def inspect(label, path):
    print(f"\n{SEP}")
    print(f"INSPECTING: {label}")
    print(f"File: {path}")
    size_kb = os.path.getsize(path) / 1024
    print(f"Size: {size_kb:.1f} KB")
    print(SEP)

    try:
        t0 = time.perf_counter()
        result = pdf_inspector.process_pdf(path)
        elapsed = (time.perf_counter() - t0) * 1000

        print(f"  pdf_type           : {result.pdf_type}")
        print(f"  confidence         : {result.confidence:.3f}")
        print(f"  page_count         : {result.page_count}")
        print(f"  processing_time_ms : {elapsed:.1f} ms")
        print(f"  has_encoding_issues: {result.has_encoding_issues}")
        print(f"  is_complex_layout  : {result.is_complex_layout}")
        print(f"  pages_needing_ocr  : {result.pages_needing_ocr}")
        print(f"  pages_with_tables  : {result.pages_with_tables}")
        print(f"  pages_with_columns : {result.pages_with_columns}")

        md = result.markdown
        if md:
            print(f"  markdown_chars     : {len(md):,}")
            print(f"\n  --- Markdown preview (first 400 chars) ---")
            print(md[:400])
        else:
            print(f"  markdown           : (none — no text layer)")

        return result
    except Exception as e:
        print(f"  ERROR: {e}")
        return None


# ─────────────────────────────────────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print(SEP)
    print("pdf-inspector: text_based vs scanned/image_based COMPARISON TEST")
    print(SEP)

    # Known text-based PDF
    text_pdf  = os.path.join(FIXTURE_DIR, "thermo-freon12.pdf")
    # Generate fake scanned PDF
    fake_pdf  = make_fake_scanned_pdf()
    # Download real scanned PDF
    real_pdf  = download_scanned_pdf()
    if real_pdf is None:
        real_pdf = make_multipage_scanned_pdf()

    # Run inspector on all three
    r1 = inspect("TEXT-BASED PDF (thermo-freon12.pdf)", text_pdf)
    r2 = inspect("FAKE SCANNED PDF (image with text, no text layer)", fake_pdf)
    r3 = inspect("REAL SCANNED PDF (downloaded)", real_pdf)

    # ── Final comparison table ──
    print(f"\n{SEP}")
    print("SIDE-BY-SIDE COMPARISON")
    print(SEP)
    print(f"{'Attribute':<25} {'TEXT-BASED':>15} {'FAKE SCANNED':>15} {'REAL SCANNED':>15}")
    print("-" * 72)

    def val(r, attr):
        if r is None: return "ERROR"
        v = getattr(r, attr, "N/A")
        if isinstance(v, float): return f"{v:.3f}"
        if isinstance(v, list):  return str(v) if v else "[]"
        if v is None: return "(none)"
        return str(v)

    for attr in ["pdf_type", "confidence", "page_count",
                 "has_encoding_issues", "is_complex_layout",
                 "pages_needing_ocr"]:
        print(f"  {attr:<23} {val(r1,attr):>15} {val(r2,attr):>15} {val(r3,attr):>15}")

    md_len = lambda r: str(len(r.markdown)) if r and r.markdown else "0"
    print(f"  {'markdown_chars':<23} {md_len(r1):>15} {md_len(r2):>15} {md_len(r3):>15}")

    print(f"\n{SEP}")
    print("ROUTING DECISION (what a real pipeline would do):")
    print(SEP)
    for label, r in [("Text PDF", r1), ("Fake Scanned", r2), ("Real Scanned", r3)]:
        if r is None:
            print(f"  {label:<15}: ERROR")
        elif r.pdf_type == "text_based" and r.confidence > 0.8:
            print(f"  {label:<15}: -> LOCAL EXTRACTION (fast, free, done!)")
        else:
            ocr_pages = r.pages_needing_ocr if r.pages_needing_ocr else "all"
            print(f"  {label:<15}: -> SEND TO OCR  (pages needing OCR: {ocr_pages})")
