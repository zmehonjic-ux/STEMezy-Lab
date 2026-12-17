import random
import unittest
from importlib.util import find_spec
from pathlib import Path
from tempfile import TemporaryDirectory

from practice import Exercise, build, export, fraction_answer, math_answer, render


class OutputTests(unittest.TestCase):
    def test_no_answer_leaks(self):
        items = [Exercise("Prompt", "SECRET", ("Hidden step",))]
        self.assertEqual(render(items, "en"), "# Practice\n\n## 1\n\nPrompt\n")
        self.assertIn("SECRET", render(items, "en", True))
        self.assertIn("Hidden step", render(items, "en", True))

    def test_existing_directory_is_untouched(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "class"
            export(path, [Exercise("Original", "A", ())], "en")
            with self.assertRaises(FileExistsError):
                export(path, [], "en")
            self.assertIn("Original", (path / "student.md").read_text(encoding="utf8"))

    def test_invalid_requests(self):
        for args in [("algebra", 0, 1), ("fractions", 101, 1),
                     ("algebra", 2, 1, "sr"), ("other", 1, 1)]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                build(*args)


@unittest.skipUnless(find_spec("math_gen") and find_spec("fraction_gen"),
                     "Install requirements-practice.txt for integration tests")
class IntegrationTests(unittest.TestCase):
    def test_examples_are_reproducible(self):
        base = Path(__file__).resolve().parents[1] / "examples"
        for topic, count, seed, lang, folder in [
            ("algebra", 3, 4, "en", "algebra"),
            ("fractions", 4, 42, "sr", "fractions-sr"),
        ]:
            items = build(topic, count, seed, lang)
            self.assertEqual(len(items), count)
            for file, teacher in [("student.md", False), ("teacher.md", True)]:
                sample = (base / folder / file).read_text(encoding="utf8")
                self.assertEqual(render(items, lang, teacher), sample)

    def test_language_preserves_mathematics(self):
        en = build("fractions", 40, 17)
        sr = build("fractions", 40, 17, "sr")
        self.assertEqual([x.answer for x in en], [x.answer for x in sr])
        self.assertTrue(all(a.prompt != b.prompt for a, b in zip(en, sr)))

    def test_invalid_math_keys(self):
        from math_gen.generators import GENERATORS
        for topic, patch in [
            ("quadratic", {"roots": []}),
            ("linear-system", {"solution": (900, 900)}),
            ("sequence", {"sn": 100000}),
        ]:
            task = GENERATORS[topic](random.Random(1))
            task.metadata.update(patch)
            with self.subTest(topic=topic), self.assertRaises(ValueError):
                math_answer(task)

    def test_invalid_fraction_keys(self):
        from fraction_gen.generators import GENERATORS
        for topic, generate in GENERATORS.items():
            task = generate(random.Random(42))
            task.answer += 1
            with self.subTest(topic=topic), self.assertRaises(ValueError):
                fraction_answer(task)

    def test_repeated_root_and_singular_system(self):
        from math_gen.generators import GENERATORS
        task = GENERATORS["quadratic"](random.Random(2))
        task.metadata.update(a=1, b=-6, c=9, roots=[3])
        self.assertEqual(math_answer(task), "x ∈ {3}")
        task = GENERATORS["linear-system"](random.Random(2))
        task.metadata.update(coeffs=(1, 1, 2, 2, 2, 4), solution=(1, 1))
        with self.assertRaises(ValueError):
            math_answer(task)
