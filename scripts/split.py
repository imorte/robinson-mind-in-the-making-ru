#!/usr/bin/env python3
"""
Split original/index.html into per-chapter Markdown files in chapters/.
"""

import re
import sys
from pathlib import Path
from bs4 import BeautifulSoup, Tag
import markdownify

ROOT = Path(__file__).parent.parent
SRC = ROOT / "original" / "index.html"
OUT = ROOT / "chapters"

# h2 ids that mark chapter/section boundaries we want to keep
CHAPTER_H2_PATTERN = re.compile(r"id00(040|041|060|088|098|112|149|180|211|226|245|255|303|316|340|355|393|419|458)")

CHAPTER_SLUGS = {
    "id00040": None,  # skip: decorative repeat of book title, no body content
    "id00041": ("01", "on_the_purpose_of_this_volume"),
    "id00060": ("02", "three_disappointed_methods_of_reform"),
    "id00088": ("03", "on_various_kinds_of_thinking"),
    "id00098": ("04", "rationalizing"),
    "id00112": ("05", "how_creative_thought_transforms_the_world"),
    "id00149": ("06", "our_animal_heritage"),
    "id00180": ("07", "our_savage_mind"),
    "id00211": ("08", "beginning_of_critical_thinking"),
    "id00226": ("09", "influence_of_plato_and_aristotle"),
    "id00245": ("10", "origin_of_the_mediaeval_civilization"),
    "id00255": ("11", "our_mediaeval_intellectual_inheritance"),
    "id00303": ("12", "the_scientific_revolution"),
    "id00316": ("13", "how_scientific_knowledge_has_revolutionized_conditions_of_life"),
    "id00340": ("14", "the_sickness_of_an_acquisitive_society"),
    "id00355": ("15", "the_philosophy_of_safety_and_sanity"),
    "id00393": ("16", "some_historical_reflections_on_the_philosophy_of_repression"),
    "id00419": ("17", "what_of_it"),
    "id00458": ("18", "appendix"),
}


def to_markdown(elements: list) -> str:
    html = "".join(str(e) for e in elements)
    md = markdownify.markdownify(html, heading_style="ATX", strip=["style", "script"])
    # collapse 3+ blank lines into 2
    md = re.sub(r"\n{3,}", "\n\n", md)
    return md.strip()


def main():
    html = SRC.read_text(encoding="utf-8")
    soup = BeautifulSoup(html, "html.parser")

    # find the body content, skip PG header/footer
    body = soup.find("body")

    # collect all top-level elements between pg-header and pg-footer
    pg_header = body.find(id="pg-header")
    pg_footer = body.find(id="pg-footer")

    # walk siblings of body children, collect elements between header and footer
    all_elements = list(body.children)

    content_elements = []
    in_content = False
    for el in all_elements:
        if isinstance(el, Tag) and el.get("id") == "pg-header":
            in_content = True
            continue
        if isinstance(el, Tag) and el.get("id") == "pg-footer":
            break
        if in_content:
            content_elements.append(el)

    # split into sections at chapter h2 boundaries
    sections: list[tuple[str, list]] = []
    current_id = None
    current_elements = []

    for el in content_elements:
        if isinstance(el, Tag) and el.name == "h2" and el.get("id") in CHAPTER_SLUGS:
            if current_id is not None:
                sections.append((current_id, current_elements))
            current_id = el.get("id")
            current_elements = [el]
        else:
            current_elements.append(el)

    if current_id is not None:
        sections.append((current_id, current_elements))

    # collect preface content: everything before the first chapter boundary
    preface_elements = []
    first_chapter_h2 = next(
        el for el in content_elements
        if isinstance(el, Tag) and el.name == "h2" and el.get("id") in CHAPTER_SLUGS
    )
    for el in content_elements:
        if el is first_chapter_h2:
            break
        preface_elements.append(el)

    OUT.mkdir(exist_ok=True)

    preface_md = to_markdown(preface_elements)
    (OUT / "00_preface.md").write_text(preface_md, encoding="utf-8")
    print(f"  wrote 00_preface.md  ({len(preface_md):,} chars)")

    for h2_id, elements in sections:
        if CHAPTER_SLUGS[h2_id] is None:
            continue
        num, slug = CHAPTER_SLUGS[h2_id]
        filename = f"{num}_{slug}.md"
        md = to_markdown(elements)
        (OUT / filename).write_text(md, encoding="utf-8")
        print(f"  wrote {filename}  ({len(md):,} chars)")

    print(f"\nDone. {len(sections)} files in {OUT}/")


if __name__ == "__main__":
    main()
