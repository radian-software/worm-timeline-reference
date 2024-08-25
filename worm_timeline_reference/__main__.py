import argparse
from dataclasses import dataclass
from pathlib import Path
from typing import cast
import warnings
import xml.etree.ElementTree as ET

import bs4
from bs4.builder import XMLParsedAsHTMLWarning


warnings.filterwarnings("ignore", category=XMLParsedAsHTMLWarning)


@dataclass
class Chapter:
    number: int
    name: str
    soup: bs4.BeautifulSoup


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
for idx, chapter in enumerate(toc.findall("./ncx:navMap/ncx:navPoint", ns)):
    src = epub / cast(str, cast(ET.Element, chapter.find("ncx:content", ns)).get("src"))
    name = cast(
        str,
        cast(
            ET.Element,
            cast(ET.Element, chapter.find("ncx:navLabel", ns)).find("ncx:text", ns),
        ).text,
    )
    assert str(src.resolve()).startswith(str(epub.resolve())), f"naughty path: {src}"
    with open(src) as f:
        soup = bs4.BeautifulSoup(f, "lxml")
    chapters.append(Chapter(idx, name, soup))
