# Submission Checklist — Track 1: Investor Marketplace

- [x] **Name:** Kushal Subedi
- [x] **Email:** subedikushal@proton.me
- [x] **Affiliation:** PhD Student in Computer Science, Kennesaw State University (Georgia, US)
- [x] **Website:** https://ksubedi.com.np/
- [x] **Resume URL:** https://ksubedi.com.np/resume/ (Direct PDF: https://ksubedi.com.np/resume.pdf)
- [x] **LinkedIn profile URL:** https://www.linkedin.com/in/subedikushal/
- [x] **GitHub profile URL:** https://github.com/subedikushal
- [x] **Track number and name:** Track 1 — Investor Marketplace
- [x] **Deployed URL (no login wall):** https://maya-deal-ranker.vercel.app
- [x] **Demo login:** None required (open workspace; use **Assumptions & Settings → Reset Demo Listings** anytime to restore the 30 clean seed listings)
- [x] **Repo URL (public):** https://github.com/subedikushal/maya-deal-ranker
- [x] **Video walkthrough URL (3 to 5 minutes):** https://youtu.be/9k7UaXLqh_8
- [x] **AI interaction history:** [`ai-history/antigravity_transcript.md`](ai-history/antigravity_transcript.md) (sanitized full Antigravity transcript)
- [x] **AI log in the repo:** [`AI_LOG.md`](AI_LOG.md)
- [x] **Decision log in the repo:** [`DECISION_LOG.md`](DECISION_LOG.md)
- [x] **Start and end time of the 24 hours (with timezone):** `2026-12-23 12:41 CST – 2026-12-23 22:38 CST` (~10 hours elapsed inside the 24-hour window, from 1 hour before initial session start through final video-link commit `aafc127`)
- [x] **Roughly how many hours actually worked:** `~5 hours`

---

## Video Walkthrough Overview (`3m 31s` — https://youtu.be/9k7UaXLqh_8)

Recorded end-to-end in **native mobile portrait** live on **https://maya-deal-ranker.vercel.app** from Maya's perspective:

1. **The user & parking-lot problem (`0:00 – 0:16`):** 30 listings land in Maya's inbox; DealLens immediately narrows them to 8 viable deals on her phone.
2. **Residential ZIP protection & Top 3 overview (`0:18 – 0:38`):** Shows the **11 PO-Box ZIPs held back** notice (of 13 non-ZCTA seed rows, 11 emit `NON_ZCTA_ZIP` — 8 Active/New + 3 Pending `P012`, `P025`, `P028` — and 2 Active rows `P002`, `P003` emit `NON_RESIDENTIAL_ZIP`) and separate **Buy & Hold** vs. **Flip** recommendations.
3. **Plain-English ranking intuition (`0:41 – 1:22`):** Walks through **Assumptions & Settings**, **ARV** conservative spread check, **Deal Score (0–100)** fixed anchors, and **Data Trust** via tap-friendly `(i)` glossary sheets.
4. **Top 3 walkthrough (`1:22 – 2:08`):** Reviews `#1 P021` (`754 Mesquite Dr`, `86.9`, `$804/mo`), `#2 P004` (`2765 Walnut Dr`, `69.6`, `90% · Strong`), and `#3 P023` (`1238 Ash Dr`, `55.0`, **Verify** amber HOA dues cue).
5. **Inspect `#1 P021`, `+20% Repairs` stress test & note (`2:08 – 2:41`):** Shows **Key Returns** (`Local Tax (Dallas / DISD) 2.15%`), taps **`+20% Repairs`** (`Base vs Stressed`: `$93,739 → $86,829`, `−$6,910`, cash flow `$804` unchanged, `PASS`), and saves `"Confirm roof age"` to Neon Postgres.
6. **Shortlist, side-by-side comparison & trust benchmark (`2:41 – 3:31`):** Stars `#1 P021` into **Your 3 Picks (1 / 3)**, opens **Compare Top 3** (12 curated rows with green winner highlights), and opens **Why Trust DealLens?** (52-week test on `2,080` unseen listings: `62.6%` winners, `11.0%` blowups, `1.9%` bad picks, `23/23` verified checks).

> *For detailed write-ups of **what I cut**, **concrete AI mistakes caught**, and **what I would build next**, see [DECISION_LOG.md](DECISION_LOG.md) and [AI_LOG.md](AI_LOG.md).*
