import argparse
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
import string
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

    def at_sentence_beginning(self) -> bool:
        return not self.context[0] or self.context[0][-1].endswith(".")


@dataclass
class WordAnalysis:
    word: str
    num_occurrences: int = 0
    num_capitalized: int = 0
    num_sentence_beginning: int = 0

    def register(self, token: str, prev_token: str | None):
        self.num_occurrences += 1
        if token[0].isupper():
            self.num_capitalized += 1
        if not prev_token or prev_token[-1] == ".":
            self.num_sentence_beginning += 1


@dataclass
class Chapter:
    number: int
    name: str
    soup: bs4.BeautifulSoup

    def analyze_words(self) -> dict[str, WordAnalysis]:
        analysis = {}
        prev_token = None
        for token in self.soup.text.split():
            word = token.strip(string.punctuation + string.whitespace)
            if not word:
                continue
            if word not in analysis:
                analysis[word] = WordAnalysis(word)
            analysis[word].register(token, prev_token)
            prev_token = token
        return analysis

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
freqs = Counter(
    name.text for name in possible_names if not name.at_sentence_beginning()
)

for name, cnt in freqs.most_common(25):
    print(f"{cnt:7} {name}")
