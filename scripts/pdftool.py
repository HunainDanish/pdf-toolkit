"""PDF toolkit: merge, split, extract, delete, rotate, compress, watermark, page numbers,
PDF <-> images, password protect/unlock, text extraction. Never overwrites the input.

Needs: pip install pymupdf
Usage: python pdftool.py <command> ... (python pdftool.py -h for the list)
"""
import argparse
import sys
from pathlib import Path

try:
    import pymupdf
except ImportError:  # older installs
    try:
        import fitz as pymupdf
    except ImportError:
        sys.exit("Install PyMuPDF first:  pip install pymupdf")


def human(n):
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1024


def parse_pages(spec, count):
    """'1-3,5,8-' -> zero-based indexes. 1-based, inclusive, 'end'/'-' allowed."""
    if not spec or spec == "all":
        return list(range(count))
    out = []
    for part in spec.replace(" ", "").split(","):
        if not part:
            continue
        if "-" in part:
            a, b = part.split("-", 1)
            a = int(a) if a else 1
            b = count if b in ("", "end") else int(b)
        else:
            a = b = count if part == "end" else int(part)
        if a < 1 or b > count or a > b:
            sys.exit(f"Page range '{part}' is outside 1-{count}")
        out.extend(range(a - 1, b))
    return out


def safe_out(path, default):
    out = Path(path) if path else Path(default)
    out.parent.mkdir(parents=True, exist_ok=True)
    return out


def open_pdf(path, password=None):
    doc = pymupdf.open(path)
    if doc.needs_pass:
        if not password or not doc.authenticate(password):
            sys.exit(f"{path} is password protected: pass --password")
    return doc


def save(doc, out, **kw):
    kw.setdefault("garbage", 3)
    kw.setdefault("deflate", True)
    doc.save(str(out), **kw)
    print(f"wrote {out}  ({doc.page_count} pages, {human(out.stat().st_size)})")


def cmd_info(a):
    for p in a.files:
        doc = pymupdf.open(p)
        size = Path(p).stat().st_size
        print(f"{p}: {doc.page_count} pages, {human(size)}, password={'yes' if doc.needs_pass else 'no'}")
        if doc.needs_pass:
            continue
        m = {k: v for k, v in (doc.metadata or {}).items() if v}
        if m:
            print("  metadata:", m)
        w, h = doc[0].rect.width, doc[0].rect.height
        print(f"  page 1 size: {w:.0f} x {h:.0f} pt ({w / 72 * 25.4:.0f} x {h / 72 * 25.4:.0f} mm)")
        text_pages = sum(1 for pg in doc if pg.get_text().strip())
        imgs = sum(len(pg.get_images()) for pg in doc)
        print(f"  pages with a text layer: {text_pages}/{doc.page_count}; images: {imgs}")
        if text_pages == 0:
            print("  NOTE: no text layer - this looks scanned; text extraction needs OCR")


def cmd_merge(a):
    out = safe_out(a.out, "merged.pdf")
    res = pymupdf.open()
    for p in a.files:
        src = open_pdf(p, a.password)
        res.insert_pdf(src)
    if a.bookmarks:
        toc, page = [], 1
        for p in a.files:
            toc.append([1, Path(p).stem, page])
            page += pymupdf.open(p).page_count
        res.set_toc(toc)
    save(res, out)


def cmd_split(a):
    doc = open_pdf(a.file, a.password)
    outdir = Path(a.outdir or Path(a.file).stem + "_split")
    outdir.mkdir(parents=True, exist_ok=True)
    groups = []
    if a.ranges:
        for r in a.ranges.split(","):
            groups.append((r, parse_pages(r, doc.page_count)))
    else:
        n = a.every or 1
        for s in range(0, doc.page_count, n):
            e = min(s + n, doc.page_count)
            groups.append((f"{s + 1}-{e}" if e - s > 1 else f"{s + 1}", list(range(s, e))))
    for label, pages in groups:
        part = pymupdf.open()
        for i in pages:
            part.insert_pdf(doc, from_page=i, to_page=i)
        save(part, outdir / f"{Path(a.file).stem}_p{label}.pdf")


def _select(a, keep):
    doc = open_pdf(a.file, a.password)
    idx = parse_pages(a.pages, doc.page_count)
    if not keep:
        idx = [i for i in range(doc.page_count) if i not in set(idx)]
    if not idx:
        sys.exit("That would leave no pages")
    doc.select(idx)
    return doc


def cmd_extract(a):
    save(_select(a, True), safe_out(a.out, Path(a.file).stem + "_extract.pdf"))


def cmd_delete(a):
    save(_select(a, False), safe_out(a.out, Path(a.file).stem + "_trimmed.pdf"))


def cmd_reorder(a):
    doc = open_pdf(a.file, a.password)
    idx = parse_pages(a.order, doc.page_count)
    doc.select(idx)
    save(doc, safe_out(a.out, Path(a.file).stem + "_reordered.pdf"))


def cmd_rotate(a):
    doc = open_pdf(a.file, a.password)
    for i in parse_pages(a.pages, doc.page_count):
        doc[i].set_rotation((doc[i].rotation + a.degrees) % 360)
    save(doc, safe_out(a.out, Path(a.file).stem + "_rotated.pdf"))


def cmd_compress(a):
    before = Path(a.file).stat().st_size
    doc = open_pdf(a.file, a.password)
    preset = {"light": (200, 85), "medium": (150, 70), "strong": (100, 55)}[a.level]
    dpi, quality = preset
    if hasattr(doc, "rewrite_images"):
        doc.rewrite_images(dpi_threshold=dpi + 20, dpi_target=dpi, quality=quality, lossy=True, lossless=True)
    else:
        print("NOTE: this PyMuPDF is too old to downsample images (pip install -U pymupdf); only cleaning")
    if a.strip_metadata:
        doc.set_metadata({})
    out = safe_out(a.out, Path(a.file).stem + "_compressed.pdf")
    doc.subset_fonts() if hasattr(doc, "subset_fonts") else None
    save(doc, out, garbage=4, deflate=True, deflate_images=True, deflate_fonts=True, clean=True)
    after = out.stat().st_size
    print(f"{human(before)} -> {human(after)} ({(1 - after / before) * 100:.0f}% smaller)")
    if after >= before:
        print("Already well compressed: keep the original.")


def cmd_watermark(a):
    doc = open_pdf(a.file, a.password)
    for i in parse_pages(a.pages, doc.page_count):
        pg = doc[i]
        r = pg.rect
        size = a.size or max(24, min(r.width, r.height) / 9)
        if a.position == "diagonal":
            tw = pymupdf.get_text_length(a.text, fontname="helv", fontsize=size)
            center = pymupdf.Point(r.width / 2, r.height / 2)
            mat = pymupdf.Matrix(45 if a.angle is None else a.angle)
            pos = center + pymupdf.Point(-tw / 2, size / 3)
            pg.insert_text(pos, a.text, fontsize=size, fontname="helv", color=hex_rgb(a.color),
                           fill_opacity=a.opacity, stroke_opacity=a.opacity, morph=(center, mat), overlay=True)
        else:
            box = pymupdf.Rect(30, r.height - 40, r.width - 30, r.height - 15)
            pg.insert_textbox(box, a.text, fontsize=a.size or 10, fontname="helv", color=hex_rgb(a.color),
                              align=1, fill_opacity=a.opacity, overlay=True)
    save(doc, safe_out(a.out, Path(a.file).stem + "_watermarked.pdf"))


def cmd_number(a):
    doc = open_pdf(a.file, a.password)
    idx = parse_pages(a.pages, doc.page_count)
    total = len(idx)
    for n, i in enumerate(idx, start=a.start):
        pg = doc[i]
        r = pg.rect
        label = a.format.format(n=n, total=total + a.start - 1)
        y = r.height - 22 if a.position.startswith("bottom") else 18
        box = pymupdf.Rect(30, y - 12, r.width - 30, y + 6)
        align = {"left": 0, "center": 1, "right": 2}[a.position.split("-")[1]]
        pg.insert_textbox(box, label, fontsize=a.size, fontname="helv", align=align, overlay=True)
    save(doc, safe_out(a.out, Path(a.file).stem + "_numbered.pdf"))


def cmd_to_images(a):
    doc = open_pdf(a.file, a.password)
    outdir = Path(a.outdir or Path(a.file).stem + "_images")
    outdir.mkdir(parents=True, exist_ok=True)
    for i in parse_pages(a.pages, doc.page_count):
        pix = doc[i].get_pixmap(dpi=a.dpi)
        out = outdir / f"{Path(a.file).stem}_p{i + 1:03d}.{a.format}"
        if a.format == "jpg":
            pix.save(str(out), jpg_quality=90)
        else:
            pix.save(str(out))
        print("wrote", out)


def cmd_from_images(a):
    out = safe_out(a.out, "images.pdf")
    doc = pymupdf.open()
    files = []
    for p in a.files:
        pp = Path(p)
        files += sorted(f for f in pp.iterdir() if f.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff"}) if pp.is_dir() else [pp]
    a4 = pymupdf.paper_rect("a4")
    for f in files:
        img = pymupdf.open(str(f))
        rect = img[0].rect
        if a.page == "a4":
            page = doc.new_page(width=a4.width, height=a4.height) if rect.width <= rect.height else doc.new_page(width=a4.height, height=a4.width)
            m = 24
            page.insert_image(pymupdf.Rect(m, m, page.rect.width - m, page.rect.height - m), filename=str(f), keep_proportion=True)
        else:
            page = doc.new_page(width=rect.width, height=rect.height)
            page.insert_image(page.rect, filename=str(f))
    if not files:
        sys.exit("No images found")
    save(doc, out)


def cmd_protect(a):
    doc = open_pdf(a.file)
    perms = pymupdf.PDF_PERM_ACCESSIBILITY | pymupdf.PDF_PERM_PRINT | pymupdf.PDF_PERM_PRINT_HQ
    if not a.no_copy:
        perms |= pymupdf.PDF_PERM_COPY
    out = safe_out(a.out, Path(a.file).stem + "_protected.pdf")
    save(doc, out, encryption=pymupdf.PDF_ENCRYPT_AES_256, user_pw=a.user_password,
         owner_pw=a.owner_password or a.user_password, permissions=perms)


def cmd_unlock(a):
    doc = open_pdf(a.file, a.password)
    save(doc, safe_out(a.out, Path(a.file).stem + "_unlocked.pdf"), encryption=pymupdf.PDF_ENCRYPT_NONE)


def cmd_text(a):
    doc = open_pdf(a.file, a.password)
    parts = []
    empty = 0
    for i in parse_pages(a.pages, doc.page_count):
        t = doc[i].get_text("text", sort=True)
        if not t.strip():
            empty += 1
        parts.append(f"\n\n--- page {i + 1} ---\n\n{t.strip()}" if a.page_markers else t.strip())
    out = safe_out(a.out, Path(a.file).stem + ".txt")
    out.write_text("\n\n".join(parts).strip() + "\n", encoding="utf-8")
    print(f"wrote {out} ({sum(len(p) for p in parts):,} characters)")
    if empty:
        print(f"NOTE: {empty} page(s) have no text layer (scanned) - they need OCR")


def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    def add(name, fn, help_):
        p = sub.add_parser(name, help=help_)
        p.set_defaults(fn=fn)
        return p

    p = add("info", cmd_info, "pages, size, metadata, scanned or not"); p.add_argument("files", nargs="+")
    p = add("merge", cmd_merge, "join PDFs in the order given")
    p.add_argument("files", nargs="+"); p.add_argument("--out"); p.add_argument("--bookmarks", action="store_true", help="one bookmark per source file"); p.add_argument("--password")
    p = add("split", cmd_split, "split into parts")
    p.add_argument("file"); p.add_argument("--every", type=int, help="pages per part (default 1)")
    p.add_argument("--ranges", help="e.g. 1-3,4-10,11-"); p.add_argument("--outdir"); p.add_argument("--password")
    for name, fn, h in (("extract", cmd_extract, "keep only these pages"), ("delete", cmd_delete, "remove these pages")):
        p = add(name, fn, h); p.add_argument("file"); p.add_argument("pages", help="e.g. 1-3,7,10-end"); p.add_argument("--out"); p.add_argument("--password")
    p = add("reorder", cmd_reorder, "new page order, e.g. 3,1,2,4-end"); p.add_argument("file"); p.add_argument("order"); p.add_argument("--out"); p.add_argument("--password")
    p = add("rotate", cmd_rotate, "rotate pages"); p.add_argument("file"); p.add_argument("--degrees", type=int, default=90, choices=[90, 180, 270])
    p.add_argument("--pages", default="all"); p.add_argument("--out"); p.add_argument("--password")
    p = add("compress", cmd_compress, "shrink file size (downsample images, clean)"); p.add_argument("file")
    p.add_argument("--level", choices=["light", "medium", "strong"], default="medium"); p.add_argument("--strip-metadata", action="store_true"); p.add_argument("--out"); p.add_argument("--password")
    p = add("watermark", cmd_watermark, "stamp text on pages"); p.add_argument("file"); p.add_argument("text")
    p.add_argument("--position", choices=["diagonal", "footer"], default="diagonal"); p.add_argument("--opacity", type=float, default=0.15)
    p.add_argument("--color", default="#ff0000"); p.add_argument("--size", type=float); p.add_argument("--angle", type=float)
    p.add_argument("--pages", default="all"); p.add_argument("--out"); p.add_argument("--password")
    p = add("number", cmd_number, "add page numbers"); p.add_argument("file")
    p.add_argument("--format", default="{n} / {total}", help="uses {n} and {total}"); p.add_argument("--start", type=int, default=1)
    p.add_argument("--position", default="bottom-center", choices=[f"{v}-{h}" for v in ("bottom", "top") for h in ("left", "center", "right")])
    p.add_argument("--size", type=float, default=9); p.add_argument("--pages", default="all"); p.add_argument("--out"); p.add_argument("--password")
    p = add("to-images", cmd_to_images, "render pages to PNG/JPG"); p.add_argument("file"); p.add_argument("--dpi", type=int, default=150)
    p.add_argument("--format", choices=["png", "jpg"], default="png"); p.add_argument("--pages", default="all"); p.add_argument("--outdir"); p.add_argument("--password")
    p = add("from-images", cmd_from_images, "images or a folder of images -> one PDF"); p.add_argument("files", nargs="+")
    p.add_argument("--page", choices=["a4", "fit"], default="a4"); p.add_argument("--out")
    p = add("protect", cmd_protect, "add a password (AES-256)"); p.add_argument("file"); p.add_argument("--user-password", required=True)
    p.add_argument("--owner-password"); p.add_argument("--no-copy", action="store_true"); p.add_argument("--out")
    p = add("unlock", cmd_unlock, "remove a password you know"); p.add_argument("file"); p.add_argument("--password", required=True); p.add_argument("--out")
    p = add("text", cmd_text, "extract text to .txt"); p.add_argument("file"); p.add_argument("--pages", default="all")
    p.add_argument("--page-markers", action="store_true"); p.add_argument("--out"); p.add_argument("--password")

    a = ap.parse_args()
    o = getattr(a, "out", None)
    sources = list(getattr(a, "files", None) or []) + ([a.file] if getattr(a, "file", None) else [])
    if o and any(Path(o).resolve() == Path(s).resolve() for s in sources):
        sys.exit("--out must be a new file: the original is never overwritten")
    a.fn(a)


if __name__ == "__main__":
    main()
