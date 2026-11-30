# InsightIQ — Screenshot Checklist for Report

> Take these screenshots on the **live deployed site** at https://insightiq-web.onrender.com  
> Use Chrome full-screen (F11) for clean screenshots. Suggested tool: Windows Snipping Tool (`Win+Shift+S`).

---

## Screenshot 1 — Login / Register Page

**URL:** `https://insightiq-web.onrender.com/login`

**Must be visible:**
- [ ] InsightIQ logo / brand name
- [ ] Email and password input fields with labels
- [ ] "Sign in" / "Create account" button
- [ ] Toggle between Login and Register mode

**Caption for report:** *"InsightIQ Authentication — JWT-based register and login flow"*

---

## Screenshot 2 — Datasets Page (after upload)

**URL:** `https://insightiq-web.onrender.com/datasets`

**Must be visible:**
- [ ] File upload dropzone (drag & drop area)
- [ ] At least one dataset card in the list
- [ ] Dataset name, row count, column count, health score badge
- [ ] "Active version" label

**Caption for report:** *"Dataset Management — Upload, list, and version tracking"*

---

## Screenshot 3 — Data Health Report

**URL:** `https://insightiq-web.onrender.com/health`

**Must be visible:**
- [ ] Overall Health Score (large number, e.g. "91.2")
- [ ] All 5 score cards: Completeness, Uniqueness, Validity, Uniformity, Overall
- [ ] "Identified Health Anomalies" section with at least 2 anomalies listed
- [ ] Per-column profile table (column name, type, null %, unique %)

**Caption for report:** *"Data Health Dashboard — 0–100 score with per-dimension breakdown and anomaly detection"*

---

## Screenshot 4 — Cleaning Studio

**URL:** `https://insightiq-web.onrender.com/clean`

**Must be visible:**
- [ ] At least 3 recipe rows with checkboxes
- [ ] Each recipe shows: action type, affected column, estimated impact
- [ ] "Execute Cleaning Pipeline" button
- [ ] *(After execution)* Before/after health score and row count delta

**Caption for report:** *"Cleaning Studio — Non-destructive recipe-based data cleaning with health score improvement"*

---

## Screenshot 5 — EDA Charts

**URL:** `https://insightiq-web.onrender.com/eda`

**Must be visible:**
- [ ] At least one Plotly chart (histogram, bar chart, or correlation heatmap)
- [ ] Column selector / chart type label
- [ ] Chart title and axis labels

Take **two separate screenshots**:
- 5a: A numeric column → Distribution (Histogram + Box Plot)
- 5b: The date column → "Time-Series Event Count" monthly bar chart *(Bug Fix #3)*

**Caption for report:** *"Automated EDA — Semantic type-aware chart recommendation (histogram for numeric, time-series for datetime)"*

---

## Screenshot 6 — AI Analyst Answer

**URL:** `https://insightiq-web.onrender.com/analyst`

**Must be visible:**
- [ ] Question input box with a question typed
- [ ] Conclusion section (plain-English answer)
- [ ] "Calculation Performed" section (shows the operation and result)
- [ ] "Columns Used" and "Limitations" sections
- [ ] *(If applicable)* Plotly chart below the answer

Take **two separate screenshots**:
- 6a: "What is the total revenue?" — aggregate answer
- 6b: "Which region has the highest sales?" — ranking answer with correct max value *(Bug Fix #2)*

**Caption for report:** *"AI Analyst — Evidence-first query answering: LLM plans, Pandas executes, LLM explains"*

---

## Screenshot 7 — Version History

**URL:** `https://insightiq-web.onrender.com/versions`

**Must be visible:**
- [ ] At least 2 versions (e.g. "v1_raw" and "Cleaned (v1_raw)")
- [ ] Created-at timestamp for each version
- [ ] Health score for each version
- [ ] "Switch to this version" button

**Caption for report:** *"Dataset Version Manager — Immutable non-destructive version chain"*

---

## Screenshot 8 — API Documentation (Swagger)

**URL:** `https://insightiq-api-nixg.onrender.com/docs`

**Must be visible:**
- [ ] "InsightIQ API" title with version number
- [ ] Multiple route groups: Authentication, Datasets, Profiling, Cleaning, EDA, AI Analyst
- [ ] At least 10 endpoint rows visible

**Caption for report:** *"FastAPI Backend — Auto-generated OpenAPI/Swagger documentation for all 20+ endpoints"*

---

## Screenshot 9 — Render Dashboard (Deployment Evidence)

**URL:** `https://dashboard.render.com`

**Must be visible:**
- [ ] `insightiq-api` service with green "Live" badge
- [ ] `insightiq-web` service with green "Live" badge
- [ ] Deploy timestamp
- [ ] GitHub repo linked

**Caption for report:** *"Production Deployment — Both services live on Render (FastAPI Docker + React Static Site)"*

---

## Report Sections Where to Use These

| Screenshot | Report Section |
|------------|---------------|
| 1 — Login | Authentication & Security |
| 2 — Datasets | Data Ingestion Module |
| 3 — Health Report | Data Quality Engine |
| 4 — Cleaning | Data Cleaning Module |
| 5a, 5b — EDA | Exploratory Analysis Engine |
| 6a, 6b — Analyst | AI Analyst Engine |
| 7 — Versions | Version Management |
| 8 — Swagger | System Architecture / API Design |
| 9 — Render | Deployment & Infrastructure |
