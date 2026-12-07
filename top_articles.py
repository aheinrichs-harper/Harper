"""
Fetch the top 1000 most visited English Wikipedia articles for each month
in the previous 12 months (one API request per month, using "all-days"),
then save the raw JSON and an XML version of the data.

Output: top_articles.json, top_articles.xml
"""

import json
import re
import time
import urllib.request
import xml.etree.ElementTree as ET
from datetime import date

BASE_URL = (
    "https://wikimedia.org/api/rest_v1/metrics/pageviews/top/"
    "{project}/{access}/{year}/{month:02d}/all-days"
)
PROJECT = "en.wikipedia"
ACCESS = "all-access"
# Wikimedia asks API clients to send a descriptive User-Agent.
# Replace the email below with your own.
HEADERS = {"User-Agent": "ClassAssignment/1.0 (student project; fc62577@mail.harpercollege.edu)"}


def previous_12_months(today=None):
    """Return [(year, month), ...] for the 12 full months before the current one, oldest first."""
    today = today or date.today()
    year, month = today.year, today.month
    months = []
    for _ in range(12):
        month -= 1
        if month == 0:
            month = 12
            year -= 1
        months.append((year, month))
    return list(reversed(months))


def fetch_month(year, month):
    """Make ONE request for ONE month and return the list of article dicts."""
    url = BASE_URL.format(project=PROJECT, access=ACCESS, year=year, month=month)
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.load(resp)
    return data["items"][0]["articles"]  # up to 1000 entries: article, views, rank


def clean(text):
    """Remove characters that are illegal in XML 1.0."""
    return re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", str(text))


def build_xml(results):
    root = ET.Element("topArticles", project=PROJECT, access=ACCESS)
    for (year, month), articles in results.items():
        month_el = ET.SubElement(root, "month", year=str(year), month=f"{month:02d}")
        for a in articles:
            art = ET.SubElement(month_el, "article", rank=str(a["rank"]))
            ET.SubElement(art, "title").text = clean(a["article"])
            ET.SubElement(art, "views").text = str(a["views"])
    ET.indent(root, space="  ")
    return ET.ElementTree(root)


def main():
    results = {}
    for year, month in previous_12_months():
        print(f"Requesting {year}-{month:02d} ...")
        try:
            results[(year, month)] = fetch_month(year, month)
            print(f"  got {len(results[(year, month)])} articles")
        except Exception as exc:
            print(f"  failed: {exc}")
        time.sleep(1)  # be polite to the API

    # JSON version
    json_out = {f"{y}-{m:02d}": arts for (y, m), arts in results.items()}
    with open("top_articles.json", "w", encoding="utf-8") as f:
        json.dump(json_out, f, indent=2, ensure_ascii=False)

    # XML version
    build_xml(results).write("top_articles.xml", encoding="utf-8", xml_declaration=True)
    print("Saved top_articles.json and top_articles.xml")


if __name__ == "__main__":
    main()