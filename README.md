# 🎓 JEE Institute & Branch Recommender

An **open-source, intelligent recommendation pipeline** — served through a
**FastAPI** web portal — that suggests the right **institutes and branches** for a
JEE candidate based on their **rank, gender, home state, and career interests**.

It reads the official **[JEE 2025 cutoffs](https://github.com/atmabodha/OpenNLP/blob/main/IIT-JEE/JEE_2025_Cutoffs.xlsx)**
(IITs, NITs, IIITs and GFTIs), filters out options that are unrealistically out of
reach or far beneath the candidate, and ranks what's left with a transparent,
explainable score that is **biased toward the student's stated goals**.

> Built to be deployable as-is on **UTMT** (single container, no external services,
> MIT-licensed).

---

## ✨ What makes it good

| Feature | Detail |
|---|---|
| **Correct counselling model** | IIT seats are matched on **JEE Advanced** rank (All-India quota); NIT/IIIT/GFTI seats on **JEE Mains** rank with the proper **Home-State vs Other-State** quota logic. |
| **Gender-aware** | Female candidates see both Female-only and Gender-Neutral pools; others see Gender-Neutral only — exactly how JoSAA seat pools work. |
| **Smart rank window** | Hides options that are *much* above the rank (unreachable reaches) or *much* below it (trivial safeties), as requested. Fully tunable. |
| **Admit-chance bands** | Every option is labelled **High / Good / Moderate / Reach** from where the rank sits relative to last year's opening–closing band. |
| **Interest-driven ranking** | Branches are tagged (`coding`, `circuit`, `core`, `research`, `mba`, `interdisciplinary`) and the ranking is boosted toward the candidate's chosen future plans. |
| **Explainable guidance** | Each suggestion comes with a one-line "why this is preferable for you" note. |
| **Data-driven prestige** | Institute prestige is computed from the data itself (median closing rank), not hard-coded. |
| **Production-ready** | FastAPI + Pydantic validation, 15 unit/API tests, Dockerfile, healthcheck, one-command run. |

---

## 🚀 Quick start

### Option A — one command (local)
```bash
./run.sh                       # creates venv, installs deps, serves on :8000
```

### Option B — Docker
```bash
docker compose up --build      # → http://localhost:8000
```

### Option C — manual
```bash
pip install -r requirements.txt
python scripts/fetch_data.py   # (optional) refresh the cutoff data
uvicorn app.main:app --reload
```

Then open **http://localhost:8000** and fill in the form.
Interactive API docs are auto-generated at **`/docs`**.

---

## 🧠 How the recommendation works

```
            ┌─────────────┐   ┌──────────────┐   ┌──────────────┐   ┌─────────┐
candidate → │ ELIGIBILITY │ → │  RANK WINDOW │ → │ ADMIT CHANCE │ → │  SCORE  │ → ranked list
            │ gender·exam │   │ hide far     │   │ High/Good/   │   │ chance+ │   + guidance
            │ ·quota·state│   │ above/below  │   │ Moderate/    │   │ interest│
            └─────────────┘   └──────────────┘   │ Reach        │   │ +prestige│
                                                 └──────────────┘   └─────────┘
```

1. **Eligibility** — keep only rows the candidate can actually be allotted:
   the right exam/rank (Advanced for IITs, Mains otherwise), the right gender pool,
   and the right quota (`AI` for IITs; `HS` if the candidate's home state matches the
   institute's state else `OS` for NIT/GFTI; national `AI` seats at IIITs open to all).
2. **Rank window** — drop options whose cutoff is more than `MAX_REACH` (default **30%**)
   worse than the rank (unreachable) or whose opening rank is more than
   `MAX_BENEATH_FACTOR` (default **6×**) better-than-needed (clutter). *(see `app/recommender.py`)*
3. **Admit chance** — `rank ≤ opening → High`, inside band `→ Good`, just past
   closing `→ Moderate`, further past `→ Reach`, with a probability estimate.
4. **Score** — `0.45·admit-chance + 0.35·interest-match + 0.20·prestige`, sorted best-first.
5. **Guidance** — a plain-English note combining interest fit, brand and safety.

Everything is **deterministic and explainable** — no opaque ML black box — which
matters for a tool students will trust with a life decision.

---

## 🔌 API

`GET /api/meta` → dropdown data + dataset stats.

`POST /api/recommend`
```jsonc
{
  "advanced_rank": 1500,        // JEE Advanced CRL (for IITs) — optional
  "mains_rank": 9000,           // JEE Mains CRL (for NIT/IIIT/GFTI) — optional
  "gender": "Female",           // Male | Female | Other
  "home_state": "Tamil Nadu",   // for HS/OS quota
  "interests": ["coding","research"],
  "limit": 80
}
```
Returns a ranked `recommendations[]` (institute, branch, quota, cutoff band,
admit chance, interest match, score, guidance) plus a human-readable `summary`.
At least one of `advanced_rank` / `mains_rank` is required (validated → `422`).

---

## 📊 Data & honest limitations

- Source: **`data/JEE_2025_Cutoffs.xlsx`** — 2,410 rows · 128 institutes
  (IITs, NITs, IIITs, GFTIs), refreshable via `scripts/fetch_data.py`.
- The 2025 sheet contains **OPEN (general) category** seats only — there is **no
  reserved-category (OBC/SC/ST/EWS/PwD) data**, so the tool is currently general-category
  only and says so in the UI/summary. The architecture already carries a `seat_type`
  field, so adding categories is a drop-in once that data exists.
- Cutoffs move year to year — results are **guidance**, to be verified on
  [JoSAA](https://josaa.nic.in). The reach window deliberately allows a margin for this.
- Home-state resolution for institutes is keyword-based and covers all but a couple of
  GFTIs (which fall back to a national/open treatment).

---

## 🗂 Project layout
```
jee-recommender/
├── app/
│   ├── main.py          # FastAPI app + endpoints
│   ├── recommender.py   # eligibility → window → chance → score → guidance
│   ├── data_loader.py   # Excel → typed, tagged records (cached)
│   └── states.py        # Indian states + institute→state resolver
├── static/index.html    # the candidate-facing portal (zero-build, vanilla JS)
├── data/                # JEE_2025_Cutoffs.xlsx
├── scripts/fetch_data.py
├── tests/               # 15 pytest unit + API tests
├── Dockerfile · docker-compose.yml · run.sh
└── requirements.txt
```

## ✅ Tests
```bash
python -m pytest -q          # 15 passed
```

## 📜 License
MIT — free to deploy, modify and extend.
