"""
Comprehensive test of pdf-inspector against all fixture PDFs.
Tests: classification, markdown extraction, table detection, encoding edge cases.
"""
import sys
import os
import io

# Force UTF-8 on Windows where cp1252 is the default
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

import pdf_inspector
import time
import json

FIXTURE_DIR = os.path.join(os.path.dirname(__file__), "tests", "fixtures")

def fmt_size(path):
    return f"{os.path.getsize(path) / 1024:.1f} KB"

def run_tests():
    pdfs = sorted([f for f in os.listdir(FIXTURE_DIR) if f.endswith(".pdf")])
    results = []

    print("=" * 80)
    print(f"pdf-inspector  -- Testing {len(pdfs)} fixture PDFs")
    print("=" * 80)

    total_start = time.perf_counter()

    for pdf_name in pdfs:
        path = os.path.join(FIXTURE_DIR, pdf_name)
        size = fmt_size(path)
        try:
            t0 = time.perf_counter()
            result = pdf_inspector.process_pdf(path)
            elapsed = (time.perf_counter() - t0) * 1000

            md_len = len(result.markdown) if result.markdown else 0
            snippet = result.markdown[:200].replace("\n", " ") if result.markdown else "(none)"

            results.append({
                "file": pdf_name,
                "size": size,
                "type": result.pdf_type,
                "confidence": getattr(result, "confidence", "N/A"),
                "md_chars": md_len,
                "ms": f"{elapsed:.1f}",
                "snippet": snippet,
                "error": None,
            })

            print(f"\n[PDF] {pdf_name}  [{size}]")
            print(f"   Type       : {result.pdf_type}")
            conf = getattr(result, "confidence", None)
            if conf is not None:
                print(f"   Confidence : {conf:.3f}")
            print(f"   Time       : {elapsed:.1f} ms")
            print(f"   Markdown   : {md_len:,} chars")
            if result.markdown:
                print(f"   Preview    : {snippet[:120]}...")
        except Exception as e:
            results.append({"file": pdf_name, "size": size, "type": "ERROR",
                            "confidence": None, "md_chars": 0, "ms": "0",
                            "snippet": "", "error": str(e)})
            print(f"\n[ERR] {pdf_name}  [{size}]  ERROR: {e}")

    total_elapsed = (time.perf_counter() - total_start) * 1000
    print("\n" + "=" * 80)
    print(f"SUMMARY -- {len(pdfs)} PDFs in {total_elapsed:.1f} ms  ({total_elapsed/len(pdfs):.1f} ms/PDF avg)")
    print("=" * 80)

    # Breakdown by type
    from collections import Counter
    types = Counter(r["type"] for r in results)
    for t, c in sorted(types.items()):
        print(f"  {t:<15}: {c}")

    # Top 5 fastest / slowest
    valid = [r for r in results if r["error"] is None]
    by_speed = sorted(valid, key=lambda r: float(r["ms"]))
    print("\nFastest:")
    for r in by_speed[:3]:
        print(f"   {r['ms']:>8} ms  {r['file']}")
    print("\nSlowest:")
    for r in by_speed[-3:]:
        print(f"   {r['ms']:>8} ms  {r['file']}")

    # Save JSON results
    out_path = os.path.join(os.path.dirname(__file__), "test_results.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    print(f"\nFull results saved to: {out_path}")

    return results

# --- Specific deep-dive tests ---
def test_freon():
    path = os.path.join(FIXTURE_DIR, "thermo-freon12.pdf")
    print("\n" + "=" * 80)
    print("DEEP DIVE: thermo-freon12.pdf  (user's original test)")
    print("=" * 80)
    result = pdf_inspector.process_pdf(path)
    print(f"PDF Type: {result.pdf_type}")
    if result.markdown:
        print("\n--- Markdown (first 800 chars) ---")
        print(result.markdown[:800])

def test_two_col():
    path = os.path.join(FIXTURE_DIR, "wireless_two_col_no_rects.pdf")
    print("\n" + "=" * 80)
    print("DEEP DIVE: wireless_two_col_no_rects.pdf  (multi-column layout)")
    print("=" * 80)
    result = pdf_inspector.process_pdf(path)
    print(f"PDF Type: {result.pdf_type}")
    if result.markdown:
        print("\n--- Markdown (first 800 chars) ---")
        print(result.markdown[:800])

def test_forecast_table():
    path = os.path.join(FIXTURE_DIR, "forecast_table_chart.pdf")
    print("\n" + "=" * 80)
    print("DEEP DIVE: forecast_table_chart.pdf  (table detection)")
    print("=" * 80)
    result = pdf_inspector.process_pdf(path)
    print(f"PDF Type: {result.pdf_type}")
    if result.markdown:
        print("\n--- Markdown (first 1000 chars) ---")
        print(result.markdown[:1000])

def test_encrypted():
    path = os.path.join(FIXTURE_DIR, "encrypted-secret123.pdf")
    print("\n" + "=" * 80)
    print("DEEP DIVE: encrypted-secret123.pdf  (encrypted PDF)")
    print("=" * 80)
    try:
        result = pdf_inspector.process_pdf(path)
        print(f"PDF Type: {result.pdf_type}")
        if result.markdown:
            print(result.markdown[:500])
    except Exception as e:
        print(f"Exception (expected?): {e}")

def test_cid_font():
    path = os.path.join(FIXTURE_DIR, "shinagawa_identity_h.pdf")
    print("\n" + "=" * 80)
    print("DEEP DIVE: shinagawa_identity_h.pdf  (CID/Identity-H font)")
    print("=" * 80)
    result = pdf_inspector.process_pdf(path)
    print(f"PDF Type: {result.pdf_type}")
    if result.markdown:
        print("\n--- Markdown (first 500 chars) ---")
        print(result.markdown[:500])

def test_shifted_cipher():
    path = os.path.join(FIXTURE_DIR, "shifted_cipher_tounicode.pdf")
    print("\n" + "=" * 80)
    print("DEEP DIVE: shifted_cipher_tounicode.pdf  (ToUnicode CMap decoding)")
    print("=" * 80)
    result = pdf_inspector.process_pdf(path)
    print(f"PDF Type: {result.pdf_type}")
    if result.markdown:
        print("\n--- Markdown (first 500 chars) ---")
        print(result.markdown[:500])

def test_multiline_table():
    path = os.path.join(FIXTURE_DIR, "multiline_indent_cell_rect_grid.pdf")
    print("\n" + "=" * 80)
    print("DEEP DIVE: multiline_indent_cell_rect_grid.pdf  (rect-based grid tables)")
    print("=" * 80)
    result = pdf_inspector.process_pdf(path)
    print(f"PDF Type: {result.pdf_type}")
    if result.markdown:
        print("\n--- Markdown (first 1000 chars) ---")
        print(result.markdown[:1000])

if __name__ == "__main__":
    run_tests()
    test_freon()
    test_two_col()
    test_forecast_table()
    test_encrypted()
    test_cid_font()
    test_shifted_cipher()
    test_multiline_table()
