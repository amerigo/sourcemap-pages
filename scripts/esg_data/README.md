# ESG score data

`scripts/esg_scores.py` reads these three files and writes `site/esg-scores/companies.json`, which the page loads.

## esg_scored.json

A JSON array with one object per company reviewed.

| Field | Type | Rule |
|---|---|---|
| `n` | string | Company name as in the Forbes Global 2000. Unique. No `\|` character. |
| `country` | string | As Forbes gives it. Not copied to the page. |
| `vertical` | string | A key of `esg_verticals.json`. |
| `rank` | integer or null | Forbes Global 2000 rank. Tied companies share a rank. |
| `reviewed` | string | Review date, `YYYY-MM-DD`. |
| `sc` | array of 8 | Integer 0 to 4, or `null` when the pages on that dimension were not read. |
| `notes` | array of 8 strings | One note per score, in the same order, with page numbers. |
| `src` | array | One `[title, address, published]` per document read. The address starts with `https://`. |

The eight scores are always in this order: Scope 1 and 2 targets, Scope 3, Renewable electricity, Human rights, Supplier assessments, Water and waste, Disclosure and assurance, Supply chain traceability.

A 0 means the documents were read and show nothing. `null` means the evidence may exist but was not read. `null` is left out of the average.

The page computes averages, quartiles and grades. Do not store them.

## esg_verticals.json

One entry per vertical: `{"Automotive": {"forbes": ["Consumer Durables"]}}`. `forbes` lists the Forbes industry names that map to the vertical when they differ from its name. `"traceability": false` marks a vertical without physical supply chains: the build shows Supply chain traceability as not applicable for its companies and leaves it out of their averages.

## esg_not_scored.json

Companies with no document that could be read: `{"n", "vertical", "rank", "country", "reason"}`. They appear on the page as "Not scored yet". The reason is not shown.

## Rebuild

```
python3 scripts/esg_scores.py
python3 scripts/esg_page_template.py
```

The first command stops with a message if an entry breaks a rule above.
