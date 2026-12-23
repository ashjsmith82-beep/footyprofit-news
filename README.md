# footyprofit-news

Team news and articles for https://footyprofit.co.uk. The website reads `news.json` from the `main` branch about every 15 minutes. It treats everything as plain text, adds or updates items, and never deletes any.

Run `python3 check.py` before every commit. Do not push if it reports a problem.

## news.json

    {
      "matches": {
        "2026-12-26-aston-villa-v-leeds-united": {
          "comp": "Premier League",
          "at": "2026-12-23 17:15",
          "home": {"team": "Aston Villa", "out": [["Player", "knee"]], "doubt": [["Player", "illness"]], "say": "What the manager said."},
          "away": {"team": "Leeds United", "out": [], "doubt": [], "say": ""},
          "note": "One sentence on what the absences mean.",
          "src": [["Source name", "https://..."]]
        }
      },
      "articles": [
        {"slug": "short-name-2026", "title": "", "desc": "", "at": "2026-12-23 17:15",
         "body": [["p", "Paragraph"], ["h", "Heading"], ["m", "2026-12-26-aston-villa-v-leeds-united"]],
         "src": [["Source name", "https://..."]]}
      ]
    }

- A match key is the date, then the home and away teams exactly as in the website's match address. `/aston-villa-v-leeds-united-prediction-2026-12-26` becomes `2026-12-26-aston-villa-v-leeds-united`.
- `at` is UK time and must not be in the future. An item replaces the website's copy only if its `at` is the same or later.
- `m` in an article links to that match page. The match must have team news on the website.
- Lengths: title 70 characters, desc 155, note and say 500.
