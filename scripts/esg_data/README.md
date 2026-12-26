# ESG score data

`scripts/esg_scores.py` reads the files below and writes `site/esg-scores/companies.json`, which the page loads.

## esg_scored.json

A JSON array with one object per company reviewed.

| Field | Type | Rule |
|---|---|---|
| `n` | string | Company name as in the Forbes Global 2000. Unique. No `\|` character. |
| `country` | string | As Forbes gives it. Not copied to the page. |
| `vertical` | string | A key of `esg_verticals.json`. |
| `rank` | integer or null | Forbes Global 2000 rank. Tied companies share a rank. `null` for a company that is not on the list, such as the supplier companies added in December 2026. |
| `reviewed` | string | Review date, `YYYY-MM-DD`. |
| `sc` | array of 8 | Integer 0 to 4, or `null` when the pages on that dimension were not read. |
| `notes` | array of 8 strings | One note per score, in the same order, with page numbers. |
| `src` | array | One `[title, address, published]` per document read. The address is the company's own, or an official filing. `http://` is accepted only where the company site has no secure address. |

The eight scores are always in this order: Scope 1 and 2 targets, Scope 3, Renewable electricity, Human rights, Supplier assessments, Water and waste, Disclosure and assurance, Supply chain traceability.

A 0 means the documents were read and show nothing. `null` means the evidence may exist but was not read. `null` is left out of the average.

The page computes averages, quartiles and grades. Do not store them.

`"first_reading": true` marks a scorecard scored only from passages that a word search selected. The page shows its scores and evidence, gives it no grade, and leaves it out of quartiles and vertical averages. Read the full report, rescore the eight dimensions, and delete the field.

## restricted_list.json

Companies on a US government restricted entity list: `n`, `country`, `vertical`, `rank`, `src` (`[title, address]` of the official notice), and `checked`, the date the list was checked. The build publishes no grade, score, note, or labor review for them, even when another file has one. Remove a company only when the government removes it from the list.

## labor_reviews.json

One object per company: `n`, `sector`, `reviewed`, `sc` (nine scores, 0 to 4 or `null`), `notes` (nine), `src`. The nine topics are in `LABOR_TOPICS` in `esg_scores.py`.

## report_topics.json

Written by `scripts/esg_topics.py`: for each report, the pages that mention each of 34 topics. A topic found is not a score.

## uk_register.json

Written by `scripts/esg_register.py` from the yearly files of the UK modern slavery statement registry. It has no email addresses and no names of people.

## esg_verticals.json

One entry per vertical: `{"Automotive": {"forbes": ["Consumer Durables"]}}`. `forbes` lists the Forbes industry names that map to the vertical when they differ from its name. `"traceability": false` marks a vertical without physical supply chains: the build shows Supply chain traceability as not applicable for its companies and leaves it out of their averages.

## sector_rules.json

The rules that act on a grade after the quartile is set. The page applies them in this order: quartile, at least a C, at most a B.

- `high_bar`: the verticals where an A needs two conditions.
- `also_high_bar`: companies in other verticals that need the same two conditions.
- `conditions`: per company, `[traceability met, labor problems disclosed, reason]`. A company in a `high_bar` vertical without an entry gets at most a B, and the page says that the conditions have not been checked yet.
- `findings`: court and agency findings on labor. `caps` is true when the finding limits the grade to a B. The limit ends by itself two years after `date`, unless `status` says it is under appeal. Give the end of a case with its start, and never name a private person.
- `findings_searched`: the number of companies searched for findings.
- `company_notes`: lines of text shown with the grade, each with a source address or an empty string.

Update `status` when an appeal is decided or an order is lifted.

## esg_not_scored.json

Companies with no document that could be read: `{"n", "vertical", "rank", "country", "reason"}`. They appear on the page as "Not scored yet". The reason is not shown.

## Rebuild

```
python3 scripts/esg_scores.py
python3 scripts/esg_page_template.py
```

The first command stops with a message if an entry breaks a rule above.

## Screened companies

`site/esg-scores/screened/` is made outside this repository from the screening database and copied in. `index.json` has the first name key of each file and the totals. Each `NNN.txt` has up to 4,000 lines, sorted by name key, with tab-separated fields: name, second name, country code, result and checks, reason, source links, match confidence, place. The result is `H`, `M` or `N` followed by a number: 1 for government lists run in full, 2 for US enforcement records, 4 for the statement registers, 8 for an official file of the company's country, added together. Replace the whole folder when the database is rebuilt.
