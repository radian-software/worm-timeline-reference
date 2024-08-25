import argparse
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Tuple, cast
import warnings
import xml.etree.ElementTree as ET

import bs4
from bs4.builder import XMLParsedAsHTMLWarning


warnings.filterwarnings("ignore", category=XMLParsedAsHTMLWarning)


@dataclass
class PossibleName:
    text: str
    context: Tuple[list[str], list[str]]


@dataclass
class Chapter:
    number: int
    name: str
    soup: bs4.BeautifulSoup

    def possible_names(self) -> list[PossibleName]:
        names = []
        tokens = soup.text.split()
        for idx, word in enumerate(tokens):
            if not word:
                continue
            if word[0].isupper():
                names.append(
                    PossibleName(
                        word, (tokens[idx - 10 : idx], tokens[idx + 1 : idx + 11])
                    )
                )
        return names


@dataclass
class Character:
    name: str


parser = argparse.ArgumentParser()
parser.add_argument("epub_directory")
args = parser.parse_args()

epub = Path(args.epub_directory) / "OEBPS"
toc = ET.parse(epub / "toc.ncx")
ns = {"ncx": "http://www.daisy.org/z3986/2005/ncx/"}

chapters = []
possible_names = []
for idx, chapter in enumerate(toc.findall("./ncx:navMap/ncx:navPoint", ns)):
    name = cast(
        str,
        cast(
            ET.Element,
            cast(ET.Element, chapter.find("ncx:navLabel", ns)).find("ncx:text", ns),
        ).text,
    )
    print(f"Processing {idx} - {name} ...")
    src = epub / cast(str, cast(ET.Element, chapter.find("ncx:content", ns)).get("src"))
    assert str(src.resolve()).startswith(str(epub.resolve())), f"naughty path: {src}"
    with open(src) as f:
        soup = bs4.BeautifulSoup(f, "lxml")
    chapter = Chapter(idx, name, soup)
    chapters.append(chapter)
    possible_names.extend(chapter.possible_names())

print("Collating...")
freqs = Counter(name.text for name in possible_names)

for name, cnt in freqs.most_common(25):
    print(f"{cnt:7} {name}")
