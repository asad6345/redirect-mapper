import re
from pathlib import Path

from redirect_mapper import build_map, read_urls, redirect_rules, simplify

EX = Path(__file__).parents[1] / "examples"


def example():
    return build_map(read_urls(EX / "old_urls.txt"), read_urls(EX / "new_urls.txt"))


def test_example_matches():
    r = {row["old_url"].split("old.example")[1]: row for row in example()}
    assert r["/contact"]["action"] == "same path"
    assert r["/about.html"]["method"] == "normalized"
    assert r["/blog/2021/technical-seo-guide"]["new_url"].endswith("/blog/technical-seo-guide/")
    assert r["/blog/2021/technical-seo-guide"]["action"] == "redirect"
    assert r["/products/blue-running-shoes.php"]["new_url"].endswith("/running-shoes-blue/")
    assert r["/careers"]["action"] == "no match"


def test_simplify():
    assert simplify("https://a.example/Blog/index.php") == "/blog"
    assert simplify("https://a.example") == "/"


def test_low_confidence_goes_to_review():
    row = build_map(["https://a.example/shop/red-hat"], ["https://b.example/shop/garden-chair"])[0]
    assert row["action"] == "review"


def test_rules():
    rows = example()
    nginx, _ = redirect_rules(rows, "nginx")
    assert "location = /about.html { return 301 https://new.example/about/; }" in nginx
    apache, _ = redirect_rules(rows, "apache")
    pattern = next(x for x in apache if "about" in x).split()[2]
    assert re.match(pattern, "/about.html") and not re.match(pattern, "/aboutXhtml")


def test_query_urls_are_not_turned_into_rules():
    rows = build_map(["https://a.example/item.php?id=5"], ["https://b.example/item/"])
    assert redirect_rules(rows, "nginx") == ([], ["https://a.example/item.php?id=5"])
