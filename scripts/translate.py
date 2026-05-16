#!/usr/bin/env python3
"""
Translate chapters/ → translated/ using Claude API.

Usage:
    python3 scripts/translate.py              # translate all chapters
    python3 scripts/translate.py 03 07        # translate specific chapters by number prefix
    python3 scripts/translate.py --force      # re-translate even if output exists
"""

import sys
import time
from pathlib import Path
import anthropic

ROOT = Path(__file__).parent.parent
SRC = ROOT / "chapters"
OUT = ROOT / "translated"

MODEL = "claude-sonnet-4-6"

SYSTEM_PROMPT = """\
Ты — профессиональный переводчик с английского на русский язык. \
Переводи академическую прозу начала XX века точно и литературно: \
сохраняй стиль автора, длину абзацев и структуру. \
Markdown-разметку (заголовки ##, курсив *, жирный **) сохраняй без изменений. \
Не добавляй пояснений, предисловий или комментариев от себя — только перевод."""

TRANSLATE_PROMPT = """\
Переведи следующий фрагмент книги «The Mind in the Making» Джеймса Харви Робинсона на русский язык. \
Сохраняй Markdown-форматирование.

{text}"""


def translate_chapter(client: anthropic.Anthropic, text: str, filename: str) -> str:
    print(f"  translating {filename} ({len(text):,} chars)...", flush=True)
    start = time.time()

    message = client.messages.create(
        model=MODEL,
        max_tokens=8192,
        system=SYSTEM_PROMPT,
        messages=[
            {"role": "user", "content": TRANSLATE_PROMPT.format(text=text)}
        ],
    )

    elapsed = time.time() - start
    result = message.content[0].text
    print(f"    done in {elapsed:.1f}s  ({len(result):,} chars, "
          f"in={message.usage.input_tokens} out={message.usage.output_tokens})")
    return result


def main():
    args = sys.argv[1:]
    force = "--force" in args
    filters = [a for a in args if not a.startswith("--")]

    chapters = sorted(SRC.glob("*.md"))
    if filters:
        chapters = [c for c in chapters if any(c.name.startswith(f) for f in filters)]

    if not chapters:
        print("No chapters found.")
        return

    OUT.mkdir(exist_ok=True)
    client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY from env

    translated = 0
    skipped = 0
    for chapter_path in chapters:
        out_path = OUT / chapter_path.name
        if out_path.exists() and not force:
            print(f"  skipping {chapter_path.name} (already translated, use --force to redo)")
            skipped += 1
            continue

        text = chapter_path.read_text(encoding="utf-8")
        result = translate_chapter(client, text, chapter_path.name)
        out_path.write_text(result, encoding="utf-8")
        translated += 1

    print(f"\nDone. {translated} translated, {skipped} skipped.")


if __name__ == "__main__":
    main()
