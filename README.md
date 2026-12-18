# PDF toolkit

![cover](assets/cover.png)

Do any everyday PDF job offline - merge, split, extract or delete pages, reorder, rotate, compress (shrink file size for email/upload limits), watermark, add page numbers, convert PDF pages to images and images/scans to PDF, add or remove a password, and extract text. Use when the user wants to combine, cut, shrink, stamp, number, lock/unlock, convert or pull text from PDF files, instead of uploading private documents to an online PDF site.

An agent skill in the open **SKILL.md** format. It works with Claude Code, Codex CLI, Cursor, Gemini CLI, VS Code Copilot and other agents that load skills.

## Install

**Claude Code** (personal skills folder):

```bash
git clone https://github.com/HunainDanish/pdf-toolkit.git ~/.claude/skills/pdf-toolkit
```

Windows (PowerShell):

```powershell
git clone https://github.com/HunainDanish/pdf-toolkit.git "$env:USERPROFILE\.claude\skills\pdf-toolkit"
```

Other agents: copy this folder into the agent's skills directory. Then just ask your agent for the task; it loads the skill when it fits.

Also on the Agensi marketplace: https://www.agensi.io/creators/hunain-danish

## What's inside

- `SKILL.md` - the instructions your agent follows
- `scripts/pdftool.py` - merge, split, extract, delete, reorder, rotate, compress, watermark, page numbers, PDF<->images, password protect/unlock, text extraction

## Author

Hunain Danish - Full-stack & AI engineer. [LinkedIn](https://www.linkedin.com/in/hunaindanish) · [Portfolio](https://hunain-danish.vercel.app)

## License

MIT
