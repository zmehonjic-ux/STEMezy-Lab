"""Every text a learner or a teacher can meet in the class trial has a translation."""
import ast
import re
import unittest
from pathlib import Path

from checkpoints import checkpoints
from error_patterns import FACTORS, SLIPS, SUBSTITUTE
from lesson import HINT, NO_CONSTANT, NO_LINEAR_TERM
from pilot import NOT_YET, RECHECK
from questions import ONE_SOLUTION, SAME_SQUARE, ZERO_PRODUCT
from texts import LANGUAGES, WORDS, dictionary

ROOT = Path(__file__).parent.parent
MATHS = r"\{\w+\}|Wi-Fi|PIN|CSV|Python|Windows|4ac|2a|(?<!\w)[abcDx](?![a-zA-Z])"


def read(name):
    return (ROOT / name).read_text(encoding="utf-8")


def in_pages():
    for name in ("trial", "teacher", "slips"):
        page, script = read(f"web/{name}.html"), read(f"web/{name}.js")
        yield from re.findall(r"\bdata-t(?: [^>]*)?>([^<]+)<", page)
        yield from re.findall(r'data-label="([^"]+)"', page)
        for call in re.findall(r"\bt\((?:[^()]|\([^()]*\))*\)", script):
            yield from re.findall(r"'([^']{3,})'", call)
        for table in re.findall(r"const (?:CAUSES|RESULTS) = \{(.*?)\n\};", script, re.S):
            yield from re.findall(r": '([^']+)'", table)
    yield from re.findall(r"'([A-Z][^']+ [^']+\.)'", read("web/words.js"))


def in_errors():
    for node in ast.walk(ast.parse(read("trial.py"))):
        if isinstance(node, ast.Call) and getattr(node.func, "id", "") == "HTTPException":
            yield node.args[1].value


def in_lessons():
    yield from (text for pair in SLIPS.values() for text in pair if text)
    yield from (SUBSTITUTE, FACTORS, HINT["quadratic"], NO_CONSTANT, NO_LINEAR_TERM)
    yield from (ONE_SOLUTION, SAME_SQUARE, ZERO_PRODUCT, NOT_YET, RECHECK)
    for step in checkpoints("quadratic", dict(a=1, b=5, c=6)):
        yield from (step.label, step.retry)
    source = read("lesson.py")
    yield from re.findall(r'Verdict\("missing", "([^"]+)"', source)
    advice = source[source.index("def recommendation"):source.index("def saved")]
    yield from re.findall(r'"([A-Z][a-z ]+)"', advice)


class TextTests(unittest.TestCase):
    def test_every_text_is_translated_and_used(self):
        used = {*in_pages(), *in_errors(), *in_lessons()} - {"Invalid address."}
        self.assertGreater(len(used), 140)
        self.assertEqual(used - set(WORDS), set(), "without a translation")
        self.assertEqual(set(WORDS) - used, set(), "no longer used")

    def test_translations(self):
        self.assertEqual(LANGUAGES, ("en", "bs", "sr"))
        self.assertEqual(dictionary("en"), {})
        for english, (bosnian, serbian) in WORDS.items():
            with self.subTest(english):
                for text in (bosnian, serbian):
                    self.assertEqual(sorted(re.findall(r"\{\w+\}", english)), sorted(re.findall(r"\{\w+\}", text)))
                self.assertNotRegex(bosnian, r"[Ѐ-ӿ]")
                self.assertNotRegex(re.sub(MATHS, "", serbian), r"[A-Za-zČĆŠŽĐčćšžđ]")
        self.assertIn("jednačin", dictionary("bs")["Solve the equation"])
        self.assertIn("једначин", dictionary("sr")["Solve the equation"])


if __name__ == "__main__":
    unittest.main()
