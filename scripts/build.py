#!/usr/bin/env python3
"""
Build PDF and EPUB from translated/ using Pandoc.
Requirements: pandoc must be installed (brew install pandoc)
For PDF: also needs a LaTeX engine (brew install --cask basictex) or
         can use --pdf-engine=weasyprint (pip install weasyprint)
Usage:
    python3 scripts/build.py          # build both PDF and EPUB
    python3 scripts/build.py epub     # only EPUB
    python3 scripts/build.py pdf      # only PDF
"""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
SRC = ROOT / "translated"
OUT = ROOT / "output"

METADATA = {
    "title": "Становление разума",
    "subtitle": "О связи интеллекта с социальными реформами",
    "author": "Джеймс Харви Робинсон",
    "lang": "ru",
    "original-title": "The Mind in the Making: The Relation of Intelligence to Social Reform",
}

COVER = ROOT / "8077-cover.png"

# Признаки того, что движок просто не установлен (а не ошибка компиляции)
ENGINE_MISSING_MARKERS = (
    "not found",
    "No such file",
    "find_executable",
    "cannot find",
    "command not found",
    "errnoToString failed",
)


def engine_not_found(stderr: str) -> bool:
    return any(marker in stderr for marker in ENGINE_MISSING_MARKERS)


def get_chapters() -> list[Path]:
    chapters = sorted(SRC.glob("*.md"))
    if not chapters:
        raise SystemExit(
            f"No translated chapters found in {SRC}/\nRun translate.py first."
        )
    return chapters


def build_metadata_args() -> list[str]:
    args = []
    for key, value in METADATA.items():
        args += [f"--metadata={key}:{value}"]
    return args


def build_epub(chapters: list[Path]) -> Path:
    out_path = OUT / "book_ru.epub"
    cmd = [
        "pandoc",
        "--from=markdown",
        "--to=epub3",
        f"--output={out_path}",
        "--toc",
        "--toc-depth=1",
        "--epub-chapter-level=2",
    ]
    if COVER.exists():
        cmd += [f"--epub-cover-image={COVER}"]
    cmd += build_metadata_args()
    cmd += [str(c) for c in chapters]

    print("Building EPUB...")
    print(" ", " ".join(cmd[:6]) + " ...")
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        print("EPUB ERROR:", result.stderr)
        raise SystemExit(1)
    print(f"  -> {out_path}  ({out_path.stat().st_size // 1024} KB)")
    return out_path


def build_pdf(chapters: list[Path]) -> Path:
    out_path = OUT / "book_ru.pdf"

    engines = {
        "xelatex": ["-V", "mainfont=DejaVu Serif"],
        "pdflatex": [],
        "weasyprint": [],
    }

    for engine, extra_vars in engines.items():
        cmd = [
            "pandoc",
            "--from=markdown",
            "--to=pdf",
            f"--output={out_path}",
            f"--pdf-engine={engine}",
            "--toc",
            "--toc-depth=1",
            "-V",
            "geometry:margin=2.5cm",
            "-V",
            "fontsize=12pt",
            "-V",
            "linestretch=1.3",
        ]
        cmd += extra_vars
        cmd += build_metadata_args()
        cmd += [str(c) for c in chapters]

        print(f"Building PDF (engine={engine})...")
        result = subprocess.run(cmd, capture_output=True, text=True)

        if result.returncode == 0:
            print(f"  -> {out_path}  ({out_path.stat().st_size // 1024} KB)")
            return out_path

        if engine_not_found(result.stderr):
            print(f"  {engine} not available, trying next...")
            continue

        # Реальная ошибка компиляции — показываем и останавливаемся
        print(f"PDF ERROR (engine={engine}):")
        print(result.stderr[-2000:])
        raise SystemExit(1)

    raise SystemExit(
        "No PDF engine found.\n"
        "Install LaTeX:     brew install --cask basictex\n"
        "Or WeasyPrint:     pip install weasyprint"
    )


def main():
    targets = sys.argv[1:] or ["epub", "pdf"]
    OUT.mkdir(exist_ok=True)
    chapters = get_chapters()
    print(f"Found {len(chapters)} translated chapters.\n")

    if "epub" in targets:
        build_epub(chapters)
    if "pdf" in targets:
        build_pdf(chapters)

    print("\nAll done.")


if __name__ == "__main__":
    main()
