# Portfolio Builder — Day 4 of 99

A small, dependency-free Python portfolio builder: describe yourself once
as structured data, get a completeness score with the gaps listed, and
render a single self-contained HTML page (inline CSS, no JavaScript) in a
light, dark or ocean theme — or export the same profile as Markdown.

Part of a 99-projects series, one original project per day. The project
list was inspiration only; this implementation is original.

## Run

```bash
python3 portfolio.py
```

```
Asha Verma — Python Developer
Completeness: 100/100
Missing: nothing
HTML page would be 2011 bytes (suggested name: asha-verma-portfolio.html); use --output to write it.
```

Build a real page from your own profile JSON:

```bash
python3 portfolio.py --input examples/sample_profile.json --output index.html
python3 portfolio.py --input examples/sample_profile.json --output index.html --theme ocean
python3 portfolio.py --input examples/sample_profile.json --markdown
```

## Use as a library

```python
from portfolio import Experience, Portfolio, Project

portfolio = Portfolio(
    name="Asha Verma",
    role="Python Developer",
    bio="I build small, tested tools that solve one problem well.",
    email="asha@example.com",
    location="Jaipur, India",
    skills=["Python", "HTML", "Testing"],
    projects=[
        Project("Quiz Application", "Streak-scored category quizzes.",
                url="https://github.com/example/quiz-app", tags=["python"]),
    ],
    experience=[Experience("Open-source contributor", "GitHub", period="2026")],
    links={"GitHub": "https://github.com/example"},
    theme="dark",
)

print(portfolio.completeness())   # 0-100
print(portfolio.missing())        # e.g. ['at least 2 projects']
portfolio.save_html("index.html")
portfolio.save_json("profile.json")
portfolio = Portfolio.load_json("profile.json")
```

## Completeness score

| Check | Points |
|---|---|
| Bio of at least 40 characters | 15 |
| Email | 10 |
| Location | 5 |
| At least 3 skills | 15 |
| At least 2 projects | 25 |
| Every project linked | 10 |
| Experience | 10 |
| Profile links | 10 |

## Safety and validation

All profile text is HTML-escaped before rendering, so a bio containing
`<script>` shows up as text, not code. Empty names/roles, malformed
emails, unknown themes, duplicate project titles, and non-http(s) links
(such as `javascript:` URLs) all raise `ValueError`. Skills and project
tags are deduplicated case-insensitively.

## Tests

```bash
python3 -m unittest discover -s tests -v
```
