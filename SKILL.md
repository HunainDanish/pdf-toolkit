---
name: pdf-toolkit
description: Do any everyday PDF job offline - merge, split, extract or delete pages, reorder, rotate, compress (shrink file size for email/upload limits), watermark, add page numbers, convert PDF pages to images and images/scans to PDF, add or remove a password, and extract text. Use when the user wants to combine, cut, shrink, stamp, number, lock/unlock, convert or pull text from PDF files, instead of uploading private documents to an online PDF site.
---

# PDF toolkit

Everything runs on the user's computer with one script, so private files (contracts, IDs, bank
statements) are never uploaded anywhere. The original file is **never overwritten**: every command
writes a new file.

Setup once: `pip install pymupdf` (Python 3.9+).

## 1. Look first

```
python scripts/pdftool.py info file.pdf [more.pdf ...]
```
Shows pages, file size, page size, whether it has a password, and whether it is **scanned** (no text
layer). Tell the user anything surprising (e.g. "this is a scan, so text extraction will be empty").

## 2. Pick the command

Pages are 1-based and inclusive: `1-3,7,10-end`.

| Job | Command |
|---|---|
| Combine files in order | `merge a.pdf b.pdf c.pdf --out combined.pdf [--bookmarks]` |
| Split into single pages / every N / ranges | `split file.pdf [--every 5] [--ranges 1-3,4-10,11-end]` |
| Keep only some pages | `extract file.pdf 2,5-7 --out part.pdf` |
| Remove pages | `delete file.pdf 1,9` |
| New page order | `reorder file.pdf 3,1,2,4-end` |
| Rotate | `rotate file.pdf --degrees 90 --pages 2-3` |
| Shrink file size | `compress file.pdf --level light/medium/strong [--strip-metadata]` |
| Watermark | `watermark file.pdf "CONFIDENTIAL" [--position footer] [--opacity 0.15] [--color "#ff0000"]` |
| Page numbers | `number file.pdf --format "Page {n} of {total}" --position bottom-right [--start 1]` |
| PDF -> images | `to-images file.pdf --dpi 150 --format png/jpg [--pages 1-3]` |
| Images / scans -> PDF | `from-images photo1.jpg photo2.jpg` or `from-images ./scans --page a4/fit --out scans.pdf` |
| Add a password | `protect file.pdf --user-password ... [--no-copy]` (AES-256) |
| Remove a password | `unlock file.pdf --password ...` |
| Text out | `text file.pdf --page-markers --out file.txt` |

Every command takes `--out` (or `--outdir`) and `--password` for protected inputs.

## 3. Rules

- **Compress**: start with `medium`. Report before -> after size. If the result is not smaller, say the
  file is already optimised and keep the original. `strong` lowers image quality to 100 dpi: check one
  page with `to-images` before sending it to the user's client or a government portal.
- **Size limits**: for an upload limit (e.g. "under 2 MB"), run `medium`, then `strong`, then split if
  still too big, and tell the user which pages went into which part.
- **Passwords**: only remove a password the user says is theirs and gives you. Never try to guess or
  crack one. Don't repeat the password back in chat.
- **Scans**: `text` on a scanned PDF returns nothing. Say so and offer OCR with another tool (e.g.
  `ocrmypdf`) instead of pretending.
- **Order matters for merge**: confirm the order when the file names don't make it obvious (show the list).
- Never edit the visible content of a document to change what it says (amounts, dates, names,
  signatures). Refuse requests to alter official documents.

## 4. Deliver

List each output file with its page count and size, and the exact command used, so the user can repeat it.
