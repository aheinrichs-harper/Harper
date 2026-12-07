"""
Read top_articles.json (created by top_articles.py), then:
  1. Sum views per article across all months and show the top 1000.
  2. Group articles into "learning projects" (title without subpages) with
     a RegEx and show the top 100 projects.

Sorting for both reports: views descending, then title alphabetically on ties.

Usage:  python analyze_articles.py
"""

import json
import re

INPUT_FILE = "top_articles.json"

# Title[/Subpage...]  ->  group 1 is the title, group 2 (optional) is the subpage path
TITLE_PATTERN = re.compile(r"^([^/]+)(?:/(.+))?$")


def load_articles(path):
    """Parse the JSON file and sum views per article across all months."""
    with open(path, encoding="utf-8") as f:
        data = json.load(f)  # {"2025-12": [{"article":..., "views":..., "rank":...}, ...], ...}

    totals = {}
    for month, articles in data.items():
        for entry in articles:
            title = entry["article"]
            totals[title] = totals.get(title, 0) + entry["views"]
    return totals


def group_by_project(article_views):
    """Return {learning project: summed views of the page and all its subpages}."""
    projects = {}
    for title, views in article_views.items():
        match = TITLE_PATTERN.match(title)
        project = match.group(1) if match else title  # fallback for odd titles like "/foo"
        projects[project] = projects.get(project, 0) + views
    return projects


def sort_items(d):
    """Views descending, then key alphabetically for ties."""
    return sorted(d.items(), key=lambda kv: (-kv[1], kv[0]))


def display(heading, items, limit):
    print(f"\n{heading}")
    print("=" * len(heading))
    for rank, (name, views) in enumerate(items[:limit], start=1):
        print(f"{rank:>4}. {name}  -  {views:,}")


def main():
    article_views = load_articles(INPUT_FILE)
    display("Top 1000 articles (summed over all months)", sort_items(article_views), 1000)

    project_views = group_by_project(article_views)
    display("Top 100 learning projects", sort_items(project_views), 100)


if __name__ == "__main__":
    main()