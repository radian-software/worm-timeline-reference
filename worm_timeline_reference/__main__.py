import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path
import re
import string
from typing import Tuple, cast
import warnings
import xml.etree.ElementTree as ET

import bs4
from bs4.builder import XMLParsedAsHTMLWarning


warnings.filterwarnings("ignore", category=XMLParsedAsHTMLWarning)


# FIXME: next step is probably to handle punctuation more strictly to
# reduce false positives. Read in runs of capitalized words, but treat
# any punctuation as a break, unless it's a period after one of a
# specific set of allowlisted abbreviations.


@dataclass
class PossibleName:
    text: str
    context: Tuple[list[str], list[str]]

    def at_sentence_beginning(self) -> bool:
        return not self.context[0] or self.context[0][-1].endswith(".")


@dataclass
class Chapter:
    number: int
    name: str
    soup: bs4.BeautifulSoup


@dataclass
class WordAnalyzer:
    num_occurrences: dict[str, int] = field(default_factory=lambda: defaultdict(int))
    num_capitalized: dict[str, int] = field(default_factory=lambda: defaultdict(int))
    num_sentence_beginning: dict[str, int] = field(
        default_factory=lambda: defaultdict(int)
    )
    capitalizations: dict[str, Counter] = field(
        default_factory=lambda: defaultdict(Counter)
    )

    last_token: str | None = None
    cur_run_raw: list[str] = field(default_factory=list)
    cur_run: list[str] = field(default_factory=list)

    def handle_chapter(self, chapter: Chapter):
        self.handle_break()
        for token in chapter.soup.text.split():
            for subtoken in token.split("—"):
                self.handle_token(subtoken)

    def handle_token(self, token: str):
        word_raw = token.strip(string.punctuation + string.whitespace + "“”…‘’—")
        word = word_raw.lower().removesuffix("’s").removesuffix("s")
        if not word:
            return
        self.num_occurrences[word] += 1
        if not self.last_token:
            self.num_sentence_beginning[word] += 1
        if word_raw[0].isupper():
            self.num_capitalized[word] += 1
            self.capitalizations[word].update({word_raw})
        if re.search(r"\.[^a-z0-9]*$", token) and (
            "”" in token or word_raw[0].islower()
        ):
            self.last_token = None
        else:
            self.last_token = token

    def handle_break(self):
        self.last_token = None

    def is_proper(self, word: str) -> bool:
        if word in {
            # first person
            "i",
            "i’d",
            "i’m",
            "i’ll",
            "i’ve",
            # acronyms
            "a.i",
            "cpr",
            "dvd",
            "id",
            "pr",
            "tv",
            # days
            "monday",
            "tuesday",
            "wednesday",
            "thursday",
            "friday",
            "saturday",
            "sunday",
            # months
            "january",
            "february",
            "march",
            "april",
            "may",
            "june",
            "july",
            "august",
            "september",
            "october",
            "november",
            "december",
        }:
            return False
        # 90% of occurrences are capitalized, not counting the ones
        # that appear to be at the start of a sentence.
        try:
            return (self.num_capitalized[word] - self.num_sentence_beginning[word]) / (
                self.num_occurrences[word] - self.num_sentence_beginning[word]
            ) >= 0.9
        except ZeroDivisionError:
            return False

    def count_proper(self, word: str) -> int:
        return self.num_capitalized[word]

    def most_common_form(self, word: str) -> str:
        return self.capitalizations[word].most_common(1)[0][0]

    def get_proper(self) -> dict[str, int]:
        all_proper = [word for word in self.num_occurrences if self.is_proper(word)]
        all_proper.sort(key=self.count_proper, reverse=True)
        return {
            self.most_common_form(word): self.count_proper(word) for word in all_proper
        }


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
analysis = WordAnalyzer()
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
    analysis.handle_chapter(chapter)


print("Collating...")
all_proper = analysis.get_proper()

for idx, (name, cnt) in enumerate(analysis.get_proper().items()):
    print(f"{cnt:7} {name}")
    if idx % 30 == 0:
        input()
        print()
