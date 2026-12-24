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

## site.json

Changes the website without logging in to the hosting. The website reads it about every 5 minutes. The file is the full list of what is switched on, so taking something out undoes it.

    {
      "notice": {"text": "Boxing Day tips are ready", "link": "/boxing-day-football-tips", "until": "2026-12-26 18:00"},
      "pages": {"/corners-tips": {"title": "15 to 58 characters", "desc": "50 to 160 characters"}},
      "hide": ["article-name-to-hide"]
    }

- `notice` shows one line at the top of every page until the UK time given, at most 14 days ahead. Use `null` for none.
- `pages` sets the title and description Google sees. " - Footy Profit" is added to the title by the website, so leave it out.
- `hide` takes an article off the website. Removing the name brings it back.
- Keep every entry already there unless asked to undo it.
- It cannot change prices, payments, members' tips, page design or code.

## Checking the website

https://footyprofit.co.uk/site-status.json shows when each daily job last ran (`ok` is false if it is late), the latest final score, and whether `site.json` was accepted. `left_out` lists anything it refused.
