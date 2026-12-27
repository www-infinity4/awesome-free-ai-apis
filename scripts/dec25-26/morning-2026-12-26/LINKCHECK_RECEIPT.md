# 100-link catalog live check — Dec 26 morning

Catalog: toy-api-brain (#2377 merged, phone 10/10). Full 100/100 checked today, not sample.

## Result accounting (100 total)
- 81 live: 79 direct 2xx/3xx + Kaggle learn/datasets 200 with browser user-agent (404 to bot UA only)
- 11 bot/auth blocked 403 (publisher DOI pages, MIT Press, Intel, OpenCV, VEX) — blocked here, not proven dead
- 3 publisher 503/403 but Crossref confirms the works exist (McCulloch-Pitts era Springer DOI, Rumelhart Nature DOI, Merolla TrueNorth Science DOI)
- 1 WRONG DOI, fixed: Akopyan TrueNorth was 10.1109/JRD.2015.2390217 (404, Crossref not found) -> correct 10.1109/TCAD.2015.2474396 (resolves, IEEE 202)
- 1 MOVED, fixed: Nav2 navigation.ros.org (connection closed) -> docs.nav2.org (200)
- 3 unreachable from this machine, not proven dead: Scholarpedia Neuromorphic engineering + Integrate-and-fire (timeout; pages exist in search index), ImageNet (connection closed both http/https)

## Fix packet
catalog-fix/src/toy-api-brain-catalog.mjs — only the 2 definite fixes above.
Tests: node --test catalog test = 4/4 pass, still exactly 100 links.
Not pushed. Fold into next approved push; merge only checks enumerated pass + mergeable rechecked.
Wiring + Kris phone tap still owed. Bots catalog metadata only.
