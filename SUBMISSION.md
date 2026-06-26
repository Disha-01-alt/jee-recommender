# Competition Submission Sheet — JEE Recommender Portal (UTMT AI Club)

## ✅ Ready-to-paste fields

### Brief summary of the algo (bullet points)
- **Inputs**: JEE Advanced rank, JEE Mains rank, gender, home state, and career-interest tags (coding / electronics / core / research / MBA / interdisciplinary / undecided).
- **Pipeline**: fetch official JEE-2025 cutoff Excel → clean & type each row → auto-tag every branch with interest categories → eligibility filter → rank window → admit-chance → score → explainable guidance.
- **Correct counselling model**: IIT seats matched on **JEE Advanced** rank (All-India quota); NIT/IIIT/GFTI seats on **JEE Mains** rank with proper **Home-State vs Other-State** quota logic (institute→state resolver).
- **Gender-aware seat pools**: female candidates see Female-only + Gender-Neutral seats; others see Gender-Neutral only (mirrors JoSAA).
- **Smart rank window**: hides options whose cutoff is far *above* the rank (unreachable, >30% past closing) or far *below* it (trivial safety, opening >6× better than needed) — so only relevant options show.
- **Admit-chance bands**: each option labelled **High / Good / Moderate / Reach** from where the rank sits relative to last year's opening–closing band, with a probability estimate.
- **Interest-driven ranking**: composite score = **0.45·admit-chance + 0.35·interest-match + 0.20·institute-prestige**, sorted best-first.
- **Data-driven prestige**: computed from the data itself (median closing rank), not hard-coded.
- **Explainable**: every suggestion carries a plain-English "why this is preferable for you" note — fully deterministic, no black-box ML.
- **Deployable**: FastAPI + Pydantic validation, vanilla-JS portal, Docker single-container, 15 passing tests, MIT-licensed.

### Live Deployed Application Link
→ paste your Render/Railway URL (see steps below), e.g. `https://jee-recommender.onrender.com`

### Project Codebase GitHub Repository URL
→ paste your repo URL after pushing (see steps below)

> The repo README already explains the algorithm approach in detail (architecture
> diagram + 5-stage breakdown), as the form requires.

---

## 🔧 What YOU need to do (3 steps)

### 1. Push the code to GitHub
```bash
cd ~/Documents/jee-recommender
# create an EMPTY repo on github.com first (no README), then:
git branch -M main
git remote add origin https://github.com/<your-username>/jee-recommender.git
git push -u origin main
```
Use that repo URL for **Project Codebase GitHub Repository URL**.

### 2. Deploy live (free — Render, ~5 min)
- Go to https://render.com → New → **Web Service** → connect the GitHub repo.
- Environment: **Docker** (a Dockerfile is included — it just works).
  - *Or* Runtime Python: Build `pip install -r requirements.txt`,
    Start `uvicorn app.main:app --host 0.0.0.0 --port $PORT`.
- Deploy → copy the URL into **Live Deployed Application Link**.
- (Railway / Fly.io / any container host work the same way.)

### 3. Record the demo video (1–2 min)
Screen-record this flow and upload to YouTube (unlisted) or Google Drive (link-shareable):
1. Open the live portal.
2. Enter a rank (e.g. Advanced 1500), pick gender + home state, tap a couple of interest chips.
3. Hit **Get Recommendations** → show the ranked list, admit-chance colours, the filter chips, and a guidance line.
4. Briefly show `/docs` (the auto API documentation).
Paste the link into **Short Demo Video Link**.

---

## 👤 Personal fields (fill yourself)
| Field | Your answer |
|---|---|
| Team Name | … |
| Member Names | … |
| Lead Team Member Name | … |
| Lead Team Member Email | dishasahu786forstudy@gmail.com (or your choice) |
| WhatsApp Number | … |
| Academic Program | … |
| College Name | … |
| Expected Graduating Year | … |
| Lead Member LinkedIn URL | … |
| Lead Member GitHub URL | … |
