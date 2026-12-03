# The World on Thursday 3 December 2026 — in one image

[![news-image-20261203](https://make.fun/badge/news-image-20261203.svg)](https://make.fun/bounty/news-image-20261203)
[![rank](https://make.fun/badge/news-image-20261203/wasu-tenan/news-image-20261203/rank.svg)](https://make.fun/bounty/news-image-20261203)
[![reward](https://make.fun/badge/news-image-20261203/wasu-tenan/news-image-20261203/reward.svg)](https://make.fun/bounty/news-image-20261203)

A cream broadsheet front page summing up Thursday 3 December 2026's world
news in a single 1024×1024 image: 35 stories across 6 regions, a world map
with pins, a KPI strip and two lead cards, a DATE CHECK box and a region
legend. Every story happened, or was first reported, on 2–3 December 2026;
contested tolls are attributed, never stated as settled fact.

Lead stories: Kim Jong Un's first state visit to China in 44 years, with Xi
Jinping pledging backing and no mention of denuclearisation; Russia pounds
Ukraine, killing 19 in a day and damaging the German embassy and Kyiv's
opera house; a Senegal migrant boat runs out of food and water off
Mauritania, with 224 feared dead per a Bargny official while the IOM is
still verifying the toll; the Epstein files bill clears Congress 419–4 in
the House and by unanimous consent in the Senate and now sits on Trump's
desk; Ukraine secures $400M in new aid at NATO talks in Brussels.

## How it is built

`main.py` (Python 3.13, standard library only — no Pillow) draws the whole
page from scratch: a 5×7 bitmap font, flat-shape scene illustrations per
lead card, a dotted world map from a hand-drawn land mask, and a deterministic
PNG writer. It writes `entry.png` to `$MAKEFUN_OUTPUT_DIR` (default
`/output`). Two runs produce byte-identical output.

```sh
MAKEFUN_OUTPUT_DIR=out python3 main.py
```

Entry for the [news-image-20261203](https://make.fun/bounty/news-image-20261203)
bounty. Referral code: `2mmz0hmg`.
