# InsightIQ — 5-Minute Viva Demo Script

> **Goal:** Show the full data-to-decision workflow live on the deployed site in under 5 minutes.  
> **URL:** https://insightiq-web.onrender.com  
> **Warm-up:** Open the site and log in **at least 2 minutes before** your demo starts (free-tier cold start).

---

## ⏱️ Minute 0 — Before You Begin

- [ ] Open **https://insightiq-web.onrender.com** in Chrome (full screen, no tabs visible)
- [ ] Log in with your registered account
- [ ] Have the **Sample Dirty Sales CSV** ready to upload (or use a pre-uploaded dataset)
- [ ] Keep **https://insightiq-api-nixg.onrender.com/health** open in a second tab as a backend status indicator

---

## ⏱️ Minute 1 — Upload & Data Health (60 seconds)

**What to say:**
> "InsightIQ begins with one click — upload any CSV or Excel file up to 25 MB. The system automatically detects column types and computes a Data Health Score."

**What to do:**
1. Click **"Datasets"** in the sidebar
2. Drag and drop (or click upload) the Sales CSV
3. Click on the dataset → go to **"Data Health"**
4. Point out the **5 score cards**: Overall Health, Completeness, Uniqueness, Validity, Uniformity
5. Scroll down — show the **"Identified Health Anomalies"** list

**Key talking point:**
> "The score is calculated deterministically — no AI involved. Completeness contributes 30%, uniqueness 25%, validity 25%, and uniformity 20%. This gives a reproducible, explainable quality metric."

---

## ⏱️ Minute 2 — Cleaning Studio (60 seconds)

**What to say:**
> "InsightIQ generates targeted cleaning recipes — specific, reversible actions. It never overwrites your original data."

**What to do:**
1. Click **"Clean"** in the sidebar
2. Show the recipe list — each with a checkbox, description, and estimated impact
3. Check a few recipes (nulls, duplicates — **outlier capping is now on by default**)
4. Click **"Execute Cleaning Pipeline"**
5. Show the **before/after health score delta** and row count change

**Key talking point:**
> "This is non-destructive — a new dataset version is created. You can switch back to any previous version at any time from the Version History tab."

---

## ⏱️ Minute 3 — Automated EDA (45 seconds)

**What to say:**
> "InsightIQ automatically recommends the right chart for each column type — no manual configuration needed."

**What to do:**
1. Click **"EDA"** in the sidebar
2. Show the **numeric summary cards** (mean, median, std, outlier count)
3. Select a numeric column → show the **distribution histogram + box plot**
4. Select the date column → show the **monthly event-count bar chart** *(Bug Fix #3)*
5. If time allows, show the **correlation heatmap**

**Key talking point:**
> "The chart engine uses semantic type inference — not just pandas dtypes. It knows the difference between a numeric ID and a true measure."

---

## ⏱️ Minute 4 — AI Analyst (75 seconds)

**What to say:**
> "Now the AI Analyst. This is InsightIQ's most important differentiator — the LLM never computes numbers and never runs generated code."

**What to do:**
1. Click **"AI Analyst"** in the sidebar
2. Click the demo chip: **"What is the total revenue?"**
   - Show the answer: conclusion → calculation performed → columns used → limitations
3. Click the demo chip: **"Which region has the highest sales?"**
   - Confirm it shows **max**, not sum *(Bug Fix #2)*
4. Type a custom question: **"What is the average price?"**
   - Show Gemini's natural-language explanation

**Key talking point:**
> "The pipeline is: Question → Gemini plans a JSON ExecutionPlan → our validator checks column names and types → Pandas executes deterministically → Gemini explains the result. The LLM touches planning and explanation only. Computation is 100% Pandas."

**If Gemini is slow/unavailable:**
> "InsightIQ has a rule-based fallback planner that activates automatically. Zero demo crashes — by design."

---

## ⏱️ Minute 5 — Architecture & Security (30 seconds)

**What to say:**
> "Let me quickly show the backend."

**What to do:**
1. Open **https://insightiq-api-nixg.onrender.com/docs**
2. Point out the router groups: auth, datasets, profiling, cleaning, eda, analyst, compliance
3. Mention: "JWT authentication, Row Level Security on Supabase, DPDP Act erasure endpoint — all deployed and tested."

**Close with:**
> "InsightIQ is a fully deployed production stack — React frontend on Render CDN, FastAPI backend in Docker, Supabase PostgreSQL with Row Level Security, and 61 automated tests. Everything you see is live."

---

## 🎯 5 Questions Known to Work on the Live Site

These are tested with the Sample Dirty Sales dataset:

| # | Question | Expected Answer Type |
|---|----------|---------------------|
| 1 | `What is the total revenue?` | Aggregate (sum) with numeric result |
| 2 | `What is the highest price?` | Aggregate (max) — single value |
| 3 | `Which region has the highest sales?` | Ranking — top regions by max sales |
| 4 | `What is the average discount?` | Aggregate (mean) with numeric result |
| 5 | `Show the sales trend over time` | Trend — time-series line chart |

---

## ⚠️ Emergency Fallbacks

| Problem | Fallback |
|---------|---------|
| Site won't load | Open `/health` endpoint — if that responds, refresh frontend |
| AI Analyst timeout | Rule-based planner activates automatically — answer still appears |
| Upload fails | Use a pre-uploaded dataset from the list |
| Blank page after login | Hard refresh (`Ctrl+Shift+R`) |
