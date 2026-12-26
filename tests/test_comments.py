"""Every code comment must start with NOTE:, TODO:, FIX: or WARN:."""

import re
import tokenize
from pathlib import Path

ROOT = Path(__file__).parents[1]
TAGGED = re.compile(r"(#|//)\s*(NOTE|TODO|FIX|WARN): \S")


def python_comments(path):
    with open(path, "rb") as f:
        for token in tokenize.tokenize(f.readline):
            if token.type == tokenize.COMMENT:
                yield token.start[0], token.string


def line_comments(path):
    for number, line in enumerate(path.read_text().splitlines(), 1):
        text = line.strip()
        if text.startswith(("#", "//")) and not text.startswith(("#!", "#include", "#calc")):
            yield number, text


def test_every_comment_is_tagged():
    files = [p for d in ("src", "tests") for p in (ROOT / d).rglob("*.py")]
    found = [(p, *c) for p in files for c in python_comments(p)]
    other = [ROOT / "pyproject.toml", *(ROOT / ".github").rglob("*.yml")]
    other += [p for p in (ROOT / "src").rglob("*.foam")]
    found += [(p, *c) for p in other for c in line_comments(p)]
    bad = [f"{p.relative_to(ROOT)}:{n} {text}" for p, n, text in found if not TAGGED.match(text)]
    assert not bad, "\n".join(bad)
