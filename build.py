"""Build the AAMAS 2026 explorer from conference lists and public bibliographic metadata."""

import argparse
import html
import json
import re
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

import requests
from bs4 import BeautifulSoup
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

BASE = "https://cyprusconferences.org/aamas2026/"
VOLUME = "Proceedings of the 25th International Conference on Autonomous Agents and Multiagent Systems"
LISTS = {
    "accepted-research-track": ("Full Paper", "Extended Abstract"),
    "accepted-blue-sky": ("Blue Sky",),
    "aaai-accepted": ("AAAI",),
    "jaamas-accepted": ("JAAMAS",),
    "demonstration-accepted": ("Demonstration",),
    "doctoral-consortium-accepted": ("Doctoral Consortium",),
    "ai4cbi-accepted": ("AI4CBI",),
}
# The same team appears on the accepted and scheduled versions.
SCHEDULE_ALIASES = {
    "coadaptivevaluealignment": "bidirectionalvaluealignment",
    "advancingmultiagentragsystemwith": "advancingmultiagentragsystemswith",
    "imasx2jointagentselection": "imas2jointagentselection",
}
# Reviewed programme-to-proceedings title changes. Check author surnames too.
REVISIONS = {
    "fromfaultdiagnosistoagency": "orjt7684",
    "vesnachallengesandachievements": "jypa1233",
    "neuralmeanfieldgamesextending": "wclx3778",
    "allocationproportionalityofowabased": "jadb9518",
    "marlinmultiagentreinforcement": "rqeq9663",
    "comouatrustregionmodelbased": "jclp2243",
    "thewebtooltrapunderstanding": "hzer2072",
}
# Broken characters in three deposit bylines. Read the corresponding programme names.
PROGRAMME_NAMES = {"mdlz8000", "qtxj5819", "hdbt9412"}


def clean(value):
    value = html.unescape(value)
    for source, replacement in [
        (r"$\gamma$", "γ"), ("$gamma$", "γ"), (r"$\mu$", "μ"), (r"$\omega$", "ω"),
        ("$^2$", "²"), ("$^{+}$", "+"), ("$L_p$", "Lₚ"), ("â€“", "–"),
    ]:
        value = value.replace(source, replacement)
    return " ".join(value.replace("$", "").split())


def key(value):
    plain = unicodedata.normalize("NFKD", clean(value).lower())
    return re.sub("[^a-z0-9]", "", plain)


def text(tag):
    return clean(tag.get_text(" ", strip=True))


def day_of(day):
    return f"2026-05-{int(day.split()[1]):02}"


def get(client, cache, name, url, params=None):
    path = cache / name if cache else None
    if path and path.is_file():
        return path.read_bytes()
    response = client.get(url, params=params, timeout=90)
    response.raise_for_status()
    data = response.content
    if path:
        path.parent.mkdir(exist_ok=True, parents=True)
        if name == "crossref.json":
            obj = response.json()
            obj["message"]["items"] = [
                q for q in obj["message"]["items"] if eligible(q)
            ]
            data = json.dumps(obj, ensure_ascii=False).encode()
        elif name.startswith("openalex"):
            obj = response.json()
            obj["results"] = [
                item for item in obj["results"]
                if not re.search(r"withdrawn|@", item.get("title") or "", re.I)
            ]
            data = json.dumps(obj, ensure_ascii=False).encode()
        path.write_bytes(data)
    return data


def accepted_lists(page):
    rows = []
    for stem, categories in LISTS.items():
        tables = page(stem).select("table")
        for table, category in zip(tables, categories, strict=True):
            for tr in table.select("tr")[1:]:
                title, names = (text(td) for td in tr.select("td"))
                assert title and names
                rows.append((category, title, names))
    assert len(rows) == 648
    return rows


def programme(doc):
    source = doc.decode("utf-8")
    def constant(name):
        value = source.split(f"const {name} = ", 1)[1].lstrip()
        return json.JSONDecoder().raw_decode(value)[0]

    days = constant("PROGRAM_DATA")
    overview = constant("OVERVIEW")
    slots = defaultdict(list)
    for day in days:
        date = day_of(day["day"])
        for block in day["slots"]:
            for session in block["sessions"]:
                if not session["papers"]:
                    continue
                code = session["code"]
                for paper in session["papers"]:
                    if paper.get("is_heading"):
                        if "Presentation Session 1:" in paper["title"]:
                            pitch = ("DC 1", "11:00–12:30", "10:15–11:00")
                        elif "Presentation Session 2:" in paper["title"]:
                            pitch = ("DC 2", "14:00–15:30", "15:30–16:15")
                        continue
                    info = {"date": date, "room": clean(session["room"])}
                    if code == "DC":
                        label, span, poster = pitch
                        info.update(session="Doctoral Consortium · Student Pitches " + label[-1],
                                    code=label, time=span, poster=f"May 25 · {poster} · {info['room']}")
                    else:
                        info.update(session=clean(session["display"]), code=code,
                                    time=clean(block["slot"].split("·")[-1]))
                    if paper.get("track"):
                        info["track"] = clean(paper["track"]).replace("Simluation", "Simulation")
                    slots[key(paper["title"])].append(("DC" if code == "DC" else "talk", paper, info))

    for source_name, label in [("POSTER_DEMO_PAPERS", "poster"), ("DEMO_PAPERS", "demo")]:
        for day, blocks in constant(source_name).items():
            for index, papers in blocks.items():
                start, name, kind, *_ = overview[day][int(index)]
                info = {"date": day_of(day)}
                if kind == "papers":
                    info.update(time=start, session="Poster Session" if label == "poster" else "Demonstration Session")
                else:
                    # Thursday block 6 points to the keynote. Its demo entries
                    # have a known date but no trustworthy published time.
                    assert day == "Thursday, 28 May" and index == "6" and name == "Keynote"
                    if label == "poster":
                        assert all(key(p["title"]) in slots for p in papers)
                        continue
                for paper in papers:
                    slots[key(paper["title"])].append((label, paper, info.copy()))

    result = {}
    for title, appearances in slots.items():
        lookup = title
        for scheduled, accepted in SCHEDULE_ALIASES.items():
            if title.startswith(scheduled):
                lookup = title.replace(scheduled, accepted, 1)
        for kind, paper, info in appearances:
            token = (lookup, kind == "DC")
            if token in result:
                # Both Wednesday poster windows list six identical IDs.
                original, first = result[token]
                assert kind == "poster" and original["paper_id"] == paper["paper_id"]
                assert first["date"] == info["date"] == "2026-05-27"
                first["poster"] = "May 27 · " + info["time"]
            else:
                result[token] = (paper, info)
    assert len(result) == 640
    return result


def eligible(article):
    title = article.get("title", [""])[0]
    return bool(title) and "withdrawn" not in title.lower() and "@" not in title


def publication_index(fetch):
    data = fetch("crossref.json", "https://api.crossref.org/works", {
        "filter": "prefix:10.65109,container-title:" + VOLUME,
        "select": "DOI,title,author,container-title,type,page,published", "rows": 1000,
    })["message"]
    assert data["total-results"] <= 1000
    by_doi = {}
    by_title = defaultdict(list)
    for item in data["items"]:
        if not eligible(item):
            continue
        assert item["container-title"] == [VOLUME] and item["type"] == "proceedings-article"
        doi = item["DOI"].lower()
        assert re.fullmatch(r"10\.65109/[a-z]{4}[0-9]{4}", doi)
        by_doi[doi] = item
        by_title[key(item["title"][0])].append(doi)
    return by_doi, by_title


def affiliations(fetch, publications):
    labels = {}
    page = 1
    while True:
        data = fetch(f"openalex{page}.json", "https://api.openalex.org/works", {
            "filter": "primary_location.source.id:S4306417597,publication_year:2026",
            "select": "doi,title,authorships,publication_year", "per_page": 100, "page": page,
        })
        for item in data["results"]:
            doi = (item.get("doi") or "").lower().removeprefix("https://doi.org/")
            article = publications.get(doi)
            if not article or key(item.get("title") or "") != key(article["title"][0]):
                continue
            if len(item["authorships"]) != len(article["author"]):
                continue
            orgs = {}
            for author in item["authorships"]:
                # Use the paper's first literal affiliation per author, avoiding
                # additional address variants and inferred organization names.
                raw = author.get("raw_affiliation_strings") or []
                if raw:
                    name = clean(raw[0]).replace("Toru?", "Toruń")
                    if name and not re.search(r"@|https?://|\?", name):
                        orgs.setdefault(name.casefold(), name)
            if orgs:
                labels[doi] = list(orgs.values())
        if page * 100 >= data["meta"]["count"]:
            return labels
        page += 1


def article_for(title, scheduled, names, category, publications, indexed):
    candidates = set(indexed.get(key(title), [])) | set(indexed.get(key(scheduled), []))
    if len(candidates) == 2:
        assert candidates == {"10.65109/hawu4840", "10.65109/awud4334"}
        return "10.65109/hawu4840" if category == "Doctoral Consortium" else "10.65109/awud4334"
    if candidates:
        assert len(candidates) == 1
        return candidates.pop()
    for prefix, suffix in REVISIONS.items():
        if key(title).startswith(prefix):
            doi = "10.65109/" + suffix
            authors = publications[doi]["author"]
            assert len(names.split(",")) == len(authors)
            assert all(key(author["family"]) in key(names) for author in authors)
            return doi
    raise ValueError("Review missing title match for " + title)


def make_rows(accepted, schedule, publications, indexed, labels):
    rows = []
    research = {}
    ai4cbi = 0
    for category, title, names in accepted:
        if category == "AI4CBI":
            ai4cbi += 1
            if key(title) in research:
                row, original_names = research[key(title)]
                assert names == original_names and title == row["title"]
                row["track"] = "AI4CBI"
                continue
            rows.append({"id": f"AI4CBI-{ai4cbi:02}", "title": title, "type": category, "track": category,
                         "authors": [name.strip() for name in names.split(",")], "url": BASE + "ai4cbi-accepted/"})
            continue
        paper, info = schedule.pop((key(title), category == "Doctoral Consortium"))
        scheduled = clean(paper["title"])
        doi = article_for(title, scheduled, names, category, publications, indexed)
        # Retain conference titles, including Greek and superscript characters.
        if key(scheduled) == "coadaptivevaluealignment":
            title = scheduled
        elif category == "Demonstration":
            title = scheduled
        article = publications[doi]
        authors = [clean(" ".join(a.get(k, "") for k in ("given", "family", "suffix")))
                   for a in article["author"]]
        if doi.split("/")[1] in PROGRAMME_NAMES:
            authors = [clean(a) for a in re.split("[,;]", paper["authors"])]
            assert len(authors) == len(article["author"])
        row = {"id": doi.split("/")[1].upper(), "title": title, "type": category,
               "authors": authors, **info, "url": "https://doi.org/" + doi}
        if doi in labels:
            row["affiliations"] = labels[doi]
        if category == "Full Paper":
            research[key(title)] = (row, names)
        rows.append(row)
    assert not schedule
    return rows


def add_awards(rows, page):
    paper = page("awards").select_one("article")
    demo = page("best-demonstration-award").select_one("article")
    awards = []
    for li in paper.select("li"):
        section = text(li.find_previous("h2"))
        if section == "Best Paper Nominees":
            label = "Best Paper Nominee"
        elif section == "Best Student Paper Nominees":
            label = "Best Student Paper Nominee"
        else:
            assert section == "Best Blue Sky Papers"
            label = "Blue Sky Ideas Award" if "Award Winner" in text(li) else "Best Blue Sky Papers"
        awards.append((key(text(li)), label))
    for title, award in [("developingguidelinesforhumanllmagentteams", "Best Paper Award"),
                         ("planningaheadwithrsa", "Pragnesh Jay Modi Best Student Paper Award"),
                         ("craftutopia", "Best Demonstration Award")]:
        content = key(text(demo if title == "craftutopia" else paper))
        matches = [key(row["title"]) for row in rows if key(row["title"]).startswith(title)]
        assert len(matches) == 1 and matches[0] in content
        awards.append((matches[0], award))
    for snippet, label in awards:
        matches = [row for row in rows if key(row["title"]) in snippet]
        assert len(matches) == 1 and "award" not in matches[0]
        matches[0]["award"] = label
    assert len(awards) == 21


def build(client, cache):
    def page(stem):
        raw = get(client, cache, stem + ".html", BASE + stem + "/")
        return BeautifulSoup(raw.decode("utf-8"), "lxml")

    def fetch(name, url, params):
        return json.loads(get(client, cache, name, url, params))

    accepted = accepted_lists(page)
    schedule = programme(get(client, cache, "detailed-program.html", BASE + "detailed-program/"))
    publications, indexed = publication_index(fetch)
    labels = affiliations(fetch, publications)
    rows = make_rows(accepted, schedule, publications, indexed, labels)
    # Split repeated morning and afternoon poster/demo blocks in the session filter.
    for row in rows:
        if row.get("session") in ("Poster Session", "Demonstration Session"):
            period = "AM" if int(row["time"].split(":")[0]) < 12 else "PM"
            row["session"] += f" · May {row['date'][-2:]} {period}"
    assert len({row["session"] for row in rows if row.get("session")}) == 64
    add_awards(rows, page)
    assert len(rows) == len({row["id"] for row in rows}) == 647
    assert len({key(row["title"]) for row in rows}) == 646
    assert Counter(row["type"] for row in rows) == {
        "Full Paper": 338, "Extended Abstract": 185, "Blue Sky": 17, "AAAI": 19,
        "JAAMAS": 3, "Doctoral Consortium": 34, "Demonstration": 44, "AI4CBI": 7,
    }
    assert sum("date" in row for row in rows) == 640
    assert sum("time" in row for row in rows) == 633
    assert all(r["authors"] and all(r["authors"]) for r in rows)
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, help="Optional directory for source snapshots")
    args = parser.parse_args()
    with requests.Session() as client:
        retry = Retry(total=4, backoff_factor=2, status_forcelist=(429, 500, 502, 503, 504))
        client.mount("https://", HTTPAdapter(max_retries=retry))
        rows = build(client, args.cache)
    data = json.dumps(rows, ensure_ascii=False, indent=2) + "\n"
    assert not re.search(r"@|\.pdf\b|<[^>]*>|\ufffd|withdrawn|[\x80-\x9f]", data, re.I)
    Path(__file__).with_name("data.json").write_text(data, encoding="utf-8", newline="\n")
    print(f"{len(rows)} works, {sum('affiliations' in r for r in rows)} with affiliations, "
          f"{sum('award' in r for r in rows)} award and nomination labels")


if __name__ == "__main__":
    main()
