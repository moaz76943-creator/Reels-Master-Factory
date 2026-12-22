# configs/

`example.config.json` documents every knob the tools accept, with dummy
placeholder values only. It is a reference, not a live configuration.

Rules:

- Copy it to a local file outside version control (for example
  `config.local.json`, which `.gitignore` should exclude) and put real
  values there.
- Never commit real API keys, account names, e-mail addresses, or personal
  absolute paths. Run `python3 scripts/secret_scan.py .` before sharing
  the tree.
- The numeric defaults mirror the pipeline spec: 1080x1920, 30 fps,
  cultural reels >= 25 s, language reels >= 10 s, -14 LUFS, silence gaps
  <= 0.22 s, karaoke cues of 2-3 words, visual change about every 2.5 s.
  Changing a number here does not change the tools; pass the matching
  command-line flag (see each tool's `--help`).
