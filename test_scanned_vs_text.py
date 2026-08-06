"""
Create a real multi-page scanned PDF (3 pages: invoice, medical report, research notes)
and compare pdf-inspector results against a text-based PDF.
"""
import sys, io, os, time
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

from PIL import Image, ImageDraw, ImageFont
import img2pdf
import pdf_inspector

OUT = os.path.join(os.path.dirname(__file__), "tests", "scanned_samples")
os.makedirs(OUT, exist_ok=True)

SEP = "=" * 72

# ─── Build a 3-page image-only PDF ──────────────────────────────────────────
def make_scanned():
    pages_content = [
        # Page 1 — Invoice
        [
            ("INVOICE #2024-007", 70, 80),
            ("Date: August 2026", 40, 170),
            ("Bill To: Acme Corp, 123 Main St, New York NY 10001", 34, 230),
            ("", 0, 0),
            ("Item 1: Consulting Services    40 hrs  x  $150  =  $6,000", 32, 310),
            ("Item 2: Software License        1 unit  x  $500  =    $500", 32, 360),
            ("Item 3: Cloud Hosting           3 mo    x  $200  =    $600", 32, 410),
            ("", 0, 0),
            ("Subtotal:  $7,100", 40, 480),
            ("Tax (10%): $710", 40, 540),
            ("TOTAL DUE: $7,810", 65, 610),
            ("Payment due within 30 days.", 30, 710),
            ("Bank: HDFC  IFSC: HDFC0001234  Acc: 9876543210", 28, 760),
            ("[This page is a scanned image — no selectable text]", 26, 900),
        ],
        # Page 2 — Medical Report
        [
            ("PATIENT MEDICAL REPORT", 65, 80),
            ("Patient: John Doe   DOB: 01-Jan-1985   ID: MR-4421", 34, 170),
            ("Date of Visit: 02 August 2026", 34, 230),
            ("", 0, 0),
            ("Chief Complaint: Elevated blood pressure", 34, 300),
            ("Diagnosis: Mild Hypertension (Stage 1)", 34, 360),
            ("", 0, 0),
            ("Vitals:", 38, 440),
            ("  Blood Pressure : 140 / 90 mmHg", 32, 490),
            ("  Heart Rate     : 78 bpm", 32, 540),
            ("  Temperature    : 98.4 F", 32, 590),
            ("", 0, 0),
            ("Prescription: Lisinopril 10 mg once daily", 34, 660),
            ("Follow-up: 15 September 2026", 34, 710),
            ("", 0, 0),
            ("Signed: Dr. A. Smith  MD                ________", 32, 790),
        ],
        # Page 3 — Research Notes
        [
            ("RESEARCH NOTES", 65, 80),
            ("Topic: PDF Classification & Routing at Scale", 38, 160),
            ("Date: August 2026", 32, 230),
            ("", 0, 0),
            ("Tool Tested: pdf-inspector v0.2.6 (Rust + PyO3)", 34, 300),
            ("", 0, 0),
            ("RESULTS:", 44, 380),
            ("  text_based PDFs  -> extracted locally in ~8 ms avg", 32, 440),
            ("  scanned PDFs     -> flagged, routed to OCR", 32, 490),
            ("  mixed PDFs       -> per-page OCR list generated", 32, 540),
            ("", 0, 0),
            ("Benchmark (200 PDFs on Apple M4 Pro):", 34, 620),
            ("  pdf-inspector : 0.47s  (overall score 0.875)", 32, 670),
            ("  pymupdf4llm   : 17.1s  (overall score 0.735)", 32, 720),
            ("  markitdown    : 16.2s  (overall score 0.589)", 32, 770),
            ("", 0, 0),
            ("Conclusion: Use pdf-inspector to route, save ~95% OCR cost!", 32, 860),
        ],
    ]

    img_paths = []
    for i, items in enumerate(pages_content):
        W, H = 1240, 1754
        img = Image.new("RGB", (W, H), (255, 255, 253))
        draw = ImageDraw.Draw(img)

        # scanner border
        draw.rectangle([15, 15, W-15, H-15], outline=(210, 210, 210), width=3)

        for text, size, y in items:
            if not text or size == 0:
                continue
            try:
                font = ImageFont.truetype("arial.ttf", size)
            except Exception:
                font = ImageFont.load_default()
            draw.text((80, y), text, fill=(12, 12, 12), font=font)

        # page footer
        try:
            ft = ImageFont.truetype("arial.ttf", 24)
        except Exception:
            ft = ImageFont.load_default()
        draw.text((W//2 - 60, H - 50), f"Page {i+1} of {len(pages_content)}",
                  fill=(160, 160, 160), font=ft)

        # light scanner noise
        import random
        for _ in range(1500):
            px = random.randint(0, W-1)
            py = random.randint(0, H-1)
            g = random.randint(220, 250)
            img.putpixel((px, py), (g, g, g))

        p = os.path.join(OUT, f"scanned_p{i+1}.png")
        img.save(p, dpi=(150, 150))
        img_paths.append(p)

    pdf_path = os.path.join(OUT, "real_multipage_scanned.pdf")
    with open(pdf_path, "wb") as f:
        f.write(img2pdf.convert(img_paths))
    return pdf_path


def inspect(label, path):
    print(f"\n{SEP}")
    print(f"  {label}")
    print(f"  File : {os.path.basename(path)}   ({os.path.getsize(path)//1024} KB)")
    print(SEP)
    t0 = time.perf_counter()
    r = pdf_inspector.process_pdf(path)
    ms = (time.perf_counter() - t0) * 1000
    print(f"  pdf_type            : {r.pdf_type}")
    print(f"  confidence          : {r.confidence:.3f}")
    print(f"  page_count          : {r.page_count}")
    print(f"  time                : {ms:.1f} ms")
    print(f"  pages_needing_ocr   : {r.pages_needing_ocr}")
    print(f"  pages_with_tables   : {r.pages_with_tables}")
    print(f"  pages_with_columns  : {r.pages_with_columns}")
    print(f"  has_encoding_issues : {r.has_encoding_issues}")
    print(f"  is_complex_layout   : {r.is_complex_layout}")
    if r.markdown:
        print(f"  markdown_chars      : {len(r.markdown):,}")
        print(f"\n  --- Markdown preview (first 500 chars) ---")
        print(r.markdown[:500])
    else:
        print(f"  markdown            : (NONE — no text layer detected)")
    return r, ms


if __name__ == "__main__":
    print(SEP)
    print("  pdf-inspector: TEXT-BASED vs SCANNED COMPARISON")
    print(SEP)

    # Step 1 — make scanned PDF
    print(f"\n[STEP 1] Generating 3-page scanned PDF (invoice + medical + research)...")
    scanned_path = make_scanned()
    print(f"  Created: {scanned_path}  ({os.path.getsize(scanned_path)//1024} KB)")

    # Step 2 — inspect both
    text_path = os.path.join(os.path.dirname(__file__), "tests", "fixtures", "thermo-freon12.pdf")

    print(f"\n[STEP 2] Running pdf-inspector on both PDFs...")
    r1, ms1 = inspect("[TEXT-BASED] thermo-freon12.pdf", text_path)
    r2, ms2 = inspect("[SCANNED]    real_multipage_scanned.pdf", scanned_path)

    # Step 3 — side-by-side table
    print(f"\n{SEP}")
    print("  SIDE-BY-SIDE COMPARISON")
    print(SEP)
    print(f"  {'Attribute':<26} {'TEXT-BASED':>20} {'SCANNED (3-pg)':>20}")
    print(f"  {'-'*66}")

    def fmt(v):
        if isinstance(v, float): return f"{v:.3f}"
        if isinstance(v, list): return str(v) if v else "[]"
        if v is None: return "(none)"
        return str(v)

    for attr in ["pdf_type", "confidence", "page_count",
                 "has_encoding_issues", "is_complex_layout",
                 "pages_needing_ocr", "pages_with_tables"]:
        print(f"  {attr:<26} {fmt(getattr(r1,attr)):>20} {fmt(getattr(r2,attr)):>20}")

    md1 = len(r1.markdown) if r1.markdown else 0
    md2 = len(r2.markdown) if r2.markdown else 0
    print(f"  {'markdown_chars':<26} {str(md1):>20} {str(md2):>20}")
    print(f"  {'processing_time':<26} {f'{ms1:.1f} ms':>20} {f'{ms2:.1f} ms':>20}")

    # Step 4 — routing decision
    print(f"\n{SEP}")
    print("  WHAT A REAL PIPELINE WOULD DO:")
    print(SEP)
    for label, r, ms in [("TEXT-BASED", r1, ms1), ("SCANNED", r2, ms2)]:
        if r.pdf_type == "text_based" and r.confidence > 0.8:
            chars = len(r.markdown) if r.markdown else 0
            print(f"  {label:<12}  ->  LOCAL EXTRACTION  ({ms:.0f}ms, {chars:,} chars, FREE)")
        else:
            print(f"  {label:<12}  ->  SEND TO OCR SERVICE  (pages: {r.pages_needing_ocr})")
    print()
