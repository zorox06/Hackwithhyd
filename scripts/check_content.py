"""Check publication assets against the editorial constraints. Run from the root."""

import re
from pathlib import Path
from textwrap import dedent

from PIL import Image

root = Path(__file__).resolve().parents[1]
kit = root / "content"
article = (root / "article.md").read_text(encoding="utf-8")
post = (kit / "linkedin.txt").read_text(encoding="utf-8").strip()
titles = (kit / "title-ideas.txt").read_text(encoding="utf-8").splitlines()

assert len(titles) == len(set(titles)) == 20
assert all("Hindsight" in t and len(t.split()) <= 10 for t in titles)
assert 1200 <= len(article.split()) <= 1500
assert len(re.findall(r"^# ", article, re.MULTILINE)) == 1
assert "hackathon" not in (article + post + "".join(titles)).lower()
for url in [
    "https://github.com/vectorize-io/hindsight",
    "https://hindsight.vectorize.io/",
    "https://vectorize.io/what-is-agent-memory",
]:
    assert f"]({url})" in article
for path in re.findall(r"\]\(([^)]+)\)", article):
    if not path.startswith("https://"):
        assert (root / path).is_file(), path
snippets = re.findall(r"```python\n(.*?)\n```", article, re.DOTALL)
assert 2 <= len(snippets) <= 4
source = "\n".join(p.read_text(encoding="utf-8") for p in (root / "app").glob("*.py"))
for snippet in snippets:
    assert "".join(dedent(snippet).split()) in "".join(source.split())
assert len(post) < 800 and "https://github.com/zorox06/Hackwithhyd" in post
assert 3 <= post.count("#") == post.splitlines()[-1].count("#") <= 5
assert "http" not in "".join(post.splitlines()[:2])
with Image.open(kit / "thumbnail.jpg") as cover:
    assert cover.width * 9 == cover.height * 16
assert (kit / "governmind.mp4").stat().st_size > 100000
assert (kit / "captions.srt").read_text(encoding="utf-8").count(" --> ") > 0
print(
    f"Validated {len(article.split())} words, {len(snippets)} source excerpts and {len(post)} social characters."
)
