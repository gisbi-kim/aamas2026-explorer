# AAMAS 2026 Explorer

Explore 647 contributions at the [25th International Conference on Autonomous Agents and Multiagent Systems](https://cyprusconferences.org/aamas2026/), held May 25–29 in Paphos, Cyprus.

## Coverage

The conference lists 648 entries across its acceptance tables. One paper appears on two tracks with the same title and authors.

| Official list | Listed | Indexed as this type |
| --- | ---: | ---: |
| [Research track, full papers](https://cyprusconferences.org/aamas2026/accepted-research-track/) | 338 | 338 |
| [Research track, extended abstracts](https://cyprusconferences.org/aamas2026/accepted-research-track/) | 185 | 185 |
| [Blue Sky](https://cyprusconferences.org/aamas2026/accepted-blue-sky/) | 17 | 17 |
| [AAAI](https://cyprusconferences.org/aamas2026/aaai-accepted/) | 19 | 19 |
| [JAAMAS](https://cyprusconferences.org/aamas2026/jaamas-accepted/) | 3 | 3 |
| [Demonstrations](https://cyprusconferences.org/aamas2026/demonstration-accepted/) | 44 | 44 |
| [Doctoral Consortium](https://cyprusconferences.org/aamas2026/doctoral-consortium-accepted/) | 34 | 34 |
| [AI4CBI](https://cyprusconferences.org/aamas2026/ai4cbi-accepted/) | 8 | 7 |

The full paper *CONSENT* also appears under AI4CBI. Its record retains the full-paper type and the AI4CBI track label. Two contributions on epistemic states for BDI agents share one title but have different author lists, schedules and DOIs ([full paper](https://doi.org/10.65109/awud4334) and [Doctoral Consortium](https://doi.org/10.65109/hawu4840)). This yields 646 distinct titles.

The chairs' welcome in the [conference proceedings](https://cyprusconferences.org/aamas2026/conference-proceedings/) reports 1,842 initial abstracts, 1,359 reviewed submissions, 338 full-paper decisions and 193 extended-abstract decisions. The chairs give 25.5% for full papers and about 40% overall, noting withdrawals. Dividing the decision counts by 1,359 gives 24.9% and 39.1%. The published research list contains 185 extended abstracts. The index follows those named entries.

## Schedule and awards

The [detailed programme](https://cyprusconferences.org/aamas2026/detailed-program/) supplies 640 dates and 633 session times in local Cyprus time (UTC+3). Each time range describes a session. The 64 primary blocks include six poster sessions and five demonstration sessions, distinguished by day and morning or afternoon. Seven Thursday demonstrations have a date only because their programme block points to a keynote. Seven AI4CBI-only works have no listed time or date. The `poster` field retains the second Wednesday window for six repeated posters and the poster times for 34 doctoral contributions.

The `track` field follows the named research area on each programme entry when available. The [paper awards](https://cyprusconferences.org/aamas2026/awards/) and [demonstration award](https://cyprusconferences.org/aamas2026/best-demonstration-award/) pages identify four winners, 15 nominees and two other Blue Sky selections.

## Publication metadata

The builder matches 640 entries to [Crossref records for the proceedings](https://api.crossref.org/works?filter=prefix:10.65109,container-title:Proceedings%20of%20the%2025th%20International%20Conference%20on%20Autonomous%20Agents%20and%20Multiagent%20Systems&rows=0) using normalized titles and reviewed title changes. It keeps the conference titles for schedule lookup and uses deposited author lists. Three bylines with encoding errors use the corresponding programme names. The other seven records use the AI4CBI table. Only works on the acceptance lists are included.

[OpenAlex](https://openalex.org/sources/S4306417597) supplies affiliation labels for 627 works. The builder requires the same DOI, normalized publication title and author count. It retains the first raw affiliation string per author and removes repeats within a work. A label can contain multiple organizations. Missing affiliations stay blank. The dataset excludes paper files, abstract text, contact information and withdrawn records.

## Rebuild

Use Python 3.10 or later. Run the following commands from this repository.

```sh
python -m pip install requests beautifulsoup4 lxml
python build.py
```

To reuse source snapshots, run `python build.py --cache ../aamas-sources`. The script validates the programme matches, track counts, awards and public fields before writing `data.json`.

## Using the explorer

[Open the explorer](https://gisbi-kim.github.io/aamas2026-explorer/) · [All conferences](https://gisbi-kim.github.io/conference-explorers/) · [Trends](https://gisbi-kim.github.io/aamas2026-explorer/#trends)

Use the search box to match every entered word across the public metadata. Choose a filter or select a name, session or chart bar to narrow the list. Copy link preserves the view and filters. Bookmarks are kept in this browser only. CSV exports all matching rows across pages.

The charts count distinct records per exact label. Names can have variants or refer to different people. Title terms are lowercased words with a common-word exclusion list. Counts reflect the indexed snapshot. They do not estimate acceptance rates.

The static frontend uses `index.html`, `style.css`, `app.js`, the APRL theme and mascot, and `data.json`. GitHub Pages serves the root of `main`. To verify a refresh, compare the total and session filters with the source, test search and bookmarks, and check that the row count of a filtered CSV matches the displayed total.
