import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from portfolio import Experience, Portfolio, Project, sample_portfolio, slugify


def minimal(**overrides):
    data = {"name": "Test Person", "role": "Developer"}
    data.update(overrides)
    return Portfolio(**data)


class ValidationTests(unittest.TestCase):
    def test_name_and_role_required(self):
        with self.assertRaises(ValueError):
            minimal(name="  ")
        with self.assertRaises(ValueError):
            minimal(role="")

    def test_bad_email_rejected(self):
        with self.assertRaises(ValueError):
            minimal(email="not-an-email")

    def test_unknown_theme_rejected(self):
        with self.assertRaises(ValueError):
            minimal(theme="neon")

    def test_bad_link_url_rejected(self):
        with self.assertRaises(ValueError):
            minimal(links={"Site": "javascript:alert(1)"})

    def test_project_needs_title_description_and_valid_url(self):
        with self.assertRaises(ValueError):
            Project("", "desc")
        with self.assertRaises(ValueError):
            Project("Title", " ")
        with self.assertRaises(ValueError):
            Project("Title", "desc", url="ftp://example.com")

    def test_experience_needs_role_and_organisation(self):
        with self.assertRaises(ValueError):
            Experience("Dev", "")

    def test_duplicate_project_titles_rejected(self):
        with self.assertRaises(ValueError):
            minimal(projects=[Project("Same", "a"), Project("same", "b")])

    def test_skills_deduped_case_insensitively(self):
        p = minimal(skills=["Python", "python", " Git ", ""])
        self.assertEqual(p.skills, ["Python", "Git"])


class CompletenessTests(unittest.TestCase):
    def test_sample_is_complete(self):
        sample = sample_portfolio()
        self.assertEqual(sample.completeness(), 100)
        self.assertEqual(sample.missing(), [])

    def test_minimal_scores_zero_and_lists_gaps(self):
        p = minimal()
        self.assertEqual(p.completeness(), 0)
        self.assertIn("at least 2 projects", p.missing())
        self.assertIn("bio", p.missing())

    def test_partial_score(self):
        p = minimal(email="a@example.com", location="Jaipur")
        self.assertEqual(p.completeness(), 15)


class RenderingTests(unittest.TestCase):
    def test_html_is_self_contained_and_themed(self):
        page = sample_portfolio().render_html()
        self.assertTrue(page.startswith("<!DOCTYPE html>"))
        self.assertIn("<style>", page)
        self.assertNotIn("<script", page)
        self.assertIn("#12121c", page)  # dark theme background
        self.assertIn("Online Bookstore", page)

    def test_html_escapes_user_content(self):
        p = minimal(name="<script>alert(1)</script>", bio="<b>bold</b>")
        page = p.render_html()
        self.assertNotIn("<script>alert(1)</script>", page)
        self.assertIn("&lt;script&gt;", page)

    def test_empty_sections_omitted(self):
        page = minimal().render_html()
        self.assertNotIn("<h2>Projects</h2>", page)
        self.assertNotIn("<h2>Skills</h2>", page)

    def test_markdown_rendering(self):
        md = sample_portfolio().render_markdown()
        self.assertIn("# Asha Verma", md)
        self.assertIn("## Projects", md)
        self.assertIn("[Online Bookstore](https://github.com/example/online-bookstore)", md)


class SerialisationTests(unittest.TestCase):
    def test_dict_round_trip(self):
        sample = sample_portfolio()
        clone = Portfolio.from_dict(sample.to_dict())
        self.assertEqual(clone.to_dict(), sample.to_dict())

    def test_json_and_html_files(self):
        sample = sample_portfolio()
        with tempfile.TemporaryDirectory() as tmp:
            json_path = Path(tmp) / "profile.json"
            sample.save_json(json_path)
            self.assertEqual(Portfolio.load_json(json_path).name, "Asha Verma")
            self.assertEqual(json.loads(json_path.read_text())["theme"], "dark")
            html_path = sample.save_html(Path(tmp) / sample.suggested_filename())
            self.assertIn("Asha Verma", html_path.read_text(encoding="utf-8"))

    def test_slugify(self):
        self.assertEqual(slugify("Asha Verma!"), "asha-verma")
        self.assertEqual(slugify("!!!"), "portfolio")
        self.assertEqual(sample_portfolio().suggested_filename(), "asha-verma-portfolio.html")


if __name__ == "__main__":
    unittest.main()
