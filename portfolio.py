"""Portfolio Builder — Day 4 of a 99-projects series.

Build a personal portfolio page from structured data: validate a profile,
score how complete it is, and render it as a single self-contained HTML
file (inline CSS, no JavaScript, no dependencies) or as Markdown.

Original implementation; the project list was inspiration only.
"""

from __future__ import annotations

import argparse
import html
import json
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path
from urllib.parse import urlparse

THEMES = {
    "light": {"bg": "#ffffff", "fg": "#1a1a2e", "muted": "#5a5a72", "accent": "#2563eb", "card": "#f4f6fb"},
    "dark": {"bg": "#12121c", "fg": "#f2f2f8", "muted": "#a7a7bd", "accent": "#7dd3fc", "card": "#1d1d2c"},
    "ocean": {"bg": "#062a33", "fg": "#eaf7f9", "muted": "#9fc7cd", "accent": "#2dd4bf", "card": "#0a3a45"},
}

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _check_url(url: str, label: str) -> str:
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError(f"{label} must be an http(s) URL, got {url!r}")
    return url


def slugify(text: str) -> str:
    """Turn a name into a safe file-name slug, e.g. 'Asha Verma' -> 'asha-verma'."""
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug or "portfolio"


@dataclass
class Project:
    title: str
    description: str
    url: str = ""
    tags: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        if not self.title.strip():
            raise ValueError("project title must not be empty")
        if not self.description.strip():
            raise ValueError(f"project {self.title!r} needs a description")
        if self.url:
            _check_url(self.url, f"project {self.title!r} url")
        seen: set[str] = set()
        tags = []
        for tag in self.tags:
            key = tag.strip().lower()
            if key and key not in seen:
                seen.add(key)
                tags.append(tag.strip())
        self.tags = tags


@dataclass
class Experience:
    role: str
    organisation: str
    period: str = ""
    summary: str = ""

    def __post_init__(self) -> None:
        if not self.role.strip() or not self.organisation.strip():
            raise ValueError("experience needs both a role and an organisation")


@dataclass
class Portfolio:
    name: str
    role: str
    bio: str = ""
    email: str = ""
    location: str = ""
    skills: list[str] = field(default_factory=list)
    projects: list[Project] = field(default_factory=list)
    experience: list[Experience] = field(default_factory=list)
    links: dict[str, str] = field(default_factory=dict)
    theme: str = "light"

    def __post_init__(self) -> None:
        if not self.name.strip():
            raise ValueError("name must not be empty")
        if not self.role.strip():
            raise ValueError("role must not be empty")
        if self.email and not _EMAIL_RE.match(self.email):
            raise ValueError(f"invalid email address: {self.email!r}")
        if self.theme not in THEMES:
            raise ValueError(f"theme must be one of {sorted(THEMES)}, got {self.theme!r}")
        for label, url in self.links.items():
            if not label.strip():
                raise ValueError("link labels must not be empty")
            _check_url(url, f"link {label!r}")
        # Dedupe skills case-insensitively, keeping the first spelling.
        seen: set[str] = set()
        skills = []
        for skill in self.skills:
            key = skill.strip().lower()
            if key and key not in seen:
                seen.add(key)
                skills.append(skill.strip())
        self.skills = skills
        titles = [p.title.strip().lower() for p in self.projects]
        if len(titles) != len(set(titles)):
            raise ValueError("project titles must be unique")

    # -- completeness -----------------------------------------------------

    def _checks(self) -> list[tuple[str, bool, int]]:
        """(label, done, weight) for each part of a convincing portfolio."""
        return [
            ("bio", len(self.bio.strip()) >= 40, 15),
            ("email", bool(self.email), 10),
            ("location", bool(self.location.strip()), 5),
            ("at least 3 skills", len(self.skills) >= 3, 15),
            ("at least 2 projects", len(self.projects) >= 2, 25),
            ("project links", bool(self.projects) and all(p.url for p in self.projects), 10),
            ("experience", bool(self.experience), 10),
            ("profile links", bool(self.links), 10),
        ]

    def completeness(self) -> int:
        """Score 0-100 for how complete the portfolio is."""
        return sum(weight for _, done, weight in self._checks() if done)

    def missing(self) -> list[str]:
        """Labels of the completeness checks not yet satisfied."""
        return [label for label, done, _ in self._checks() if not done]

    # -- rendering --------------------------------------------------------

    def render_markdown(self) -> str:
        lines = [f"# {self.name}", "", f"**{self.role}**"]
        meta = " · ".join(x for x in (self.location, self.email) if x)
        if meta:
            lines += ["", meta]
        if self.bio:
            lines += ["", self.bio]
        if self.skills:
            lines += ["", "## Skills", "", ", ".join(self.skills)]
        if self.projects:
            lines += ["", "## Projects"]
            for p in self.projects:
                title = f"[{p.title}]({p.url})" if p.url else p.title
                lines += ["", f"### {title}", "", p.description]
                if p.tags:
                    lines += ["", "Tags: " + ", ".join(p.tags)]
        if self.experience:
            lines += ["", "## Experience"]
            for e in self.experience:
                head = f"### {e.role} — {e.organisation}"
                if e.period:
                    head += f" ({e.period})"
                lines += ["", head]
                if e.summary:
                    lines += ["", e.summary]
        if self.links:
            lines += ["", "## Links", ""]
            lines += [f"- [{label}]({url})" for label, url in self.links.items()]
        return "\n".join(lines) + "\n"

    def render_html(self) -> str:
        t = THEMES[self.theme]
        esc = html.escape
        sections: list[str] = []

        meta_bits = []
        if self.location:
            meta_bits.append(esc(self.location))
        if self.email:
            meta_bits.append(f'<a href="mailto:{esc(self.email)}">{esc(self.email)}</a>')
        header = [f"<h1>{esc(self.name)}</h1>", f'<p class="role">{esc(self.role)}</p>']
        if meta_bits:
            header.append(f'<p class="meta">{" · ".join(meta_bits)}</p>')
        if self.bio:
            header.append(f"<p>{esc(self.bio)}</p>")
        if self.links:
            links = " ".join(
                f'<a class="chip" href="{esc(url)}">{esc(label)}</a>'
                for label, url in self.links.items()
            )
            header.append(f'<nav class="links">{links}</nav>')
        sections.append("<header>\n" + "\n".join(header) + "\n</header>")

        if self.skills:
            chips = "".join(f'<li class="chip">{esc(s)}</li>' for s in self.skills)
            sections.append(f'<section><h2>Skills</h2><ul class="chips">{chips}</ul></section>')

        if self.projects:
            cards = []
            for p in self.projects:
                title = (
                    f'<a href="{esc(p.url)}">{esc(p.title)}</a>' if p.url else esc(p.title)
                )
                card = [f"<h3>{title}</h3>", f"<p>{esc(p.description)}</p>"]
                if p.tags:
                    tags = "".join(f'<li class="chip">{esc(tag)}</li>' for tag in p.tags)
                    card.append(f'<ul class="chips">{tags}</ul>')
                cards.append('<article class="card">' + "".join(card) + "</article>")
            sections.append(
                "<section><h2>Projects</h2>" + "".join(cards) + "</section>"
            )

        if self.experience:
            items = []
            for e in self.experience:
                head = f"{esc(e.role)} — {esc(e.organisation)}"
                if e.period:
                    head += f' <span class="meta">({esc(e.period)})</span>'
                item = f"<h3>{head}</h3>"
                if e.summary:
                    item += f"<p>{esc(e.summary)}</p>"
                items.append(f'<article class="card">{item}</article>')
            sections.append(
                "<section><h2>Experience</h2>" + "".join(items) + "</section>"
            )

        css = (
            f"body{{background:{t['bg']};color:{t['fg']};font-family:system-ui,sans-serif;"
            "margin:0 auto;max-width:44rem;padding:2rem 1rem;line-height:1.55}"
            f"a{{color:{t['accent']}}}"
            ".role{font-size:1.25rem;font-weight:600;margin:.25rem 0}"
            f".meta{{color:{t['muted']}}}"
            f".card{{background:{t['card']};border-radius:.75rem;padding:1rem 1.25rem;margin:.75rem 0}}"
            ".chips{list-style:none;display:flex;flex-wrap:wrap;gap:.5rem;padding:0}"
            f".chip{{border:1px solid {t['accent']};border-radius:999px;padding:.15rem .7rem}}"
            ".links{display:flex;flex-wrap:wrap;gap:.5rem;margin-top:1rem}"
        )
        return (
            "<!DOCTYPE html>\n"
            '<html lang="en">\n<head>\n<meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
            f"<title>{esc(self.name)} — {esc(self.role)}</title>\n"
            f"<style>{css}</style>\n</head>\n<body>\n"
            + "\n".join(sections)
            + "\n</body>\n</html>\n"
        )

    # -- serialisation ------------------------------------------------------

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "Portfolio":
        data = dict(data)
        data["projects"] = [Project(**p) for p in data.get("projects", [])]
        data["experience"] = [Experience(**e) for e in data.get("experience", [])]
        return cls(**data)

    def save_json(self, path: str | Path) -> None:
        Path(path).write_text(json.dumps(self.to_dict(), indent=2) + "\n", encoding="utf-8")

    @classmethod
    def load_json(cls, path: str | Path) -> "Portfolio":
        return cls.from_dict(json.loads(Path(path).read_text(encoding="utf-8")))

    def save_html(self, path: str | Path) -> Path:
        path = Path(path)
        path.write_text(self.render_html(), encoding="utf-8")
        return path

    def suggested_filename(self) -> str:
        return f"{slugify(self.name)}-portfolio.html"


def sample_portfolio() -> Portfolio:
    return Portfolio(
        name="Asha Verma",
        role="Python Developer",
        bio="I build small, tested tools that solve one problem well, "
        "and I ship one original project every day.",
        email="asha@example.com",
        location="Jaipur, India",
        skills=["Python", "HTML", "Testing", "Git"],
        projects=[
            Project(
                "Online Bookstore",
                "Browse, search and order books from the command line.",
                url="https://github.com/example/online-bookstore",
                tags=["python", "cli"],
            ),
            Project(
                "Quiz Application",
                "Category quizzes with streak scoring and a missed-question review.",
                url="https://github.com/example/quiz-app",
                tags=["python", "games"],
            ),
        ],
        experience=[
            Experience(
                "Open-source contributor",
                "GitHub",
                period="2026",
                summary="Publishing one original, tested project per day.",
            )
        ],
        links={"GitHub": "https://github.com/example"},
        theme="dark",
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build a portfolio page from profile data.")
    parser.add_argument("--input", help="profile JSON file (default: built-in sample)")
    parser.add_argument("--output", help="write the HTML page to this file")
    parser.add_argument("--theme", choices=sorted(THEMES), help="override the profile theme")
    parser.add_argument("--markdown", action="store_true", help="print Markdown instead of a summary")
    args = parser.parse_args(argv)

    portfolio = Portfolio.load_json(args.input) if args.input else sample_portfolio()
    if args.theme:
        portfolio.theme = args.theme

    if args.markdown:
        print(portfolio.render_markdown(), end="")
        return 0

    print(f"{portfolio.name} — {portfolio.role}")
    print(f"Completeness: {portfolio.completeness()}/100")
    missing = portfolio.missing()
    print("Missing: " + (", ".join(missing) if missing else "nothing"))
    if args.output:
        path = portfolio.save_html(args.output)
        print(f"Wrote {path} ({len(portfolio.render_html())} bytes, theme: {portfolio.theme})")
    else:
        print(f"HTML page would be {len(portfolio.render_html())} bytes "
              f"(suggested name: {portfolio.suggested_filename()}); use --output to write it.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
