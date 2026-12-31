#!/usr/bin/env python3
"""Redirect Mapper - match old URLs to new ones for a site migration.

Designed by Asad Sharif
"""
import argparse
import csv
import re
import sys
from collections import Counter, defaultdict
from difflib import SequenceMatcher
from math import log
from urllib.parse import unquote, urlsplit

EXTENSION = re.compile(r"\.(html?|php|aspx?|jsp)$", re.I)


def path_of(url):
    """Path plus query string, without the host."""
    parts = urlsplit(url.strip())
    return (parts.path or "/") + (f"?{parts.query}" if parts.query else "")


def simplify(url):
    path = unquote(urlsplit(url.strip()).path).lower()
    path = re.sub(r"/index$", "/", EXTENSION.sub("", path))
    return path.rstrip("/") or "/"


def tokens(path):
    return set(re.findall(r"[^\W_]+", path))


class Matcher:
    def __init__(self, new_urls):
        self.new = [(u, simplify(u)) for u in new_urls]
        self.exact = {path_of(u): u for u in reversed(new_urls)}
        self.simple = {s: u for u, s in reversed(self.new)}
        self.index = defaultdict(set)
        counts = Counter()
        for i, (_, s) in enumerate(self.new):
            for t in tokens(s):
                self.index[t].add(i)
                counts[t] += 1
        # Rare words say more about a page than words found in every URL.
        self.weight = {t: log(1 + len(self.new) / n) for t, n in counts.items()}
        self.default = log(1 + len(self.new))

    def score(self, old, new):
        a, b = tokens(old), tokens(new)

        def total(words):
            return sum(self.weight.get(t, self.default) for t in words)

        overlap = total(a & b) / total(a | b) if a | b else 0
        slug = SequenceMatcher(None, old.rsplit("/", 1)[-1], new.rsplit("/", 1)[-1]).ratio()
        return round(0.6 * overlap + 0.4 * slug, 3)

    def match(self, url):
        """Return (new URL, confidence 0-1, method)."""
        if path_of(url) in self.exact:
            return self.exact[path_of(url)], 1.0, "exact"
        old = simplify(url)
        if old in self.simple:
            return self.simple[old], 0.95, "normalized"
        candidates = {i for t in tokens(old) for i in self.index.get(t, ())}
        best = max(((self.score(old, self.new[i][1]), -i) for i in candidates), default=None)
        if not best:
            return "", 0.0, "none"
        return self.new[-best[1]][0], min(best[0], 0.94), "similar"


def build_map(old_urls, new_urls, threshold=0.6):
    matcher, rows = Matcher(new_urls), []
    for old in old_urls:
        new, score, method = matcher.match(old)
        if method == "none":
            action = "no match"
        elif method == "exact":
            action = "same path"
        else:
            action = "redirect" if score >= threshold else "review"
        rows.append({"old_url": old, "new_url": new, "confidence": score,
                     "method": method, "action": action})
    return rows


def redirect_rules(rows, server):
    """Rules for confident matches. URLs with a query string need manual rules."""
    rules, skipped = [], []
    for r in rows:
        if r["action"] != "redirect":
            continue
        source, target = path_of(r["old_url"]), r["new_url"]
        if re.search(r'[?\s"\\;{}$]', source) or re.search(r'[\s"\\;{}$]', target):
            skipped.append(r["old_url"])
        elif server == "nginx":
            rules.append(f"location = {source} {{ return 301 {target}; }}")
        else:
            rules.append(f"RedirectMatch 301 ^{re.escape(source)}$ {target}")
    return rules, skipped


def read_urls(path):
    with open(path, encoding="utf-8-sig") as f:
        return list(dict.fromkeys(line.strip() for line in f if line.strip()))


def main():
    p = argparse.ArgumentParser(description="Map old URLs to new URLs for a migration.")
    p.add_argument("old", help="text file of old URLs, one per line")
    p.add_argument("new", help="text file of new URLs, one per line")
    p.add_argument("-t", "--threshold", type=float, default=0.6,
                   help="minimum confidence to mark as redirect (0-1)")
    p.add_argument("-o", "--output", default="redirect_map.csv")
    p.add_argument("--rules", choices=["nginx", "apache"], help="print server rules too")
    args = p.parse_args()
    try:
        old, new = read_urls(args.old), read_urls(args.new)
    except OSError as exc:
        sys.exit(f"Error: {exc}")
    if not old or not new:
        sys.exit("Error: both files need at least one URL")
    rows = build_map(old, new, args.threshold)
    with open(args.output, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    for action, n in Counter(r["action"] for r in rows).most_common():
        print(f"{n:>6}  {action}", file=sys.stderr)
    print(f"Map saved to {args.output}", file=sys.stderr)
    if args.rules:
        rules, skipped = redirect_rules(rows, args.rules)
        print("\n".join(rules))
        for url in skipped:
            print(f"Needs a manual rule: {url}", file=sys.stderr)


if __name__ == "__main__":
    main()
