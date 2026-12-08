# Morphy Chess Academy — GitHub-Only Instagram Content Automation

A centralized, zero-server, ₹0-target-cost Instagram automation platform for **Morphy Chess Academy** running natively on **GitHub Actions + GitHub Pages + Python + Stockfish + Playwright + Gemini API Free Tier + Official Instagram Graph API**.

No desktop PC, laptop, local PostgreSQL database, Docker runtime, or 24/7 server is required.

---

## Architecture Overview

```mermaid
flowchart TD
    Cron["GitHub Actions Cron\n(12:30 UTC = 6:00 PM IST)"] --> Runner
    Manual["Manual Workflow Dispatch\n(Test Mode / Publish Mode)"] --> Runner

    subgraph Runner["GitHub Actions Runner (ubuntu-latest)"]
        Gen["generate_content.py\n(Gemini Free Tier + Verified Bank)"]
        SF["Stockfish 19 + python-chess\n(Legality & Solution Check)"]
        Render["Playwright + 7 Morphy Templates\n(1080x1350 sRGB JPEG)"]
        QA["10-Point Quality Gate\n(Colors, Logo, Chess, Copy, Dedup)"]
        Gen --> SF --> Render --> QA
    end

    QA -->|"Commit data/*.json + generated/*.jpg"| Repo["GitHub Repository\n(data/ + generated/)"]
    Repo -->|"Public HTTPS URL\n(raw.githubusercontent.com or Cloudinary)"| IG["Official Meta Instagram Graph API\n(Container Create -> Poll -> Publish)"]
    IG -->|"Media ID & Insights"| Repo
    Repo -->|"deploy-dashboard.yml"| Pages["GitHub Pages\nStatic React Dashboard"]
```

---

## Approved Morphy Chess Academy Brand & 15 Templates

Preserves the verified `morphychessacademy.com` identity and original `logo.png` across 15 modular `1080 × 1350` (4:5 sRGB JPEG) templates in `assets/templates/`:

| Code | Category | Template File | Layout & Verification Gate |
|---|---|---|---|
| `T01` | `whats_your_move` | `t01_whats_your_move.html` | Classic Puzzle Hero (`python-chess` + Stockfish 19 verified) |
| `T02` | `chess_quotes` | `t02_chess_quotes.html` | Full-height asymmetric quote + King photography + reflection |
| `T03` | `chess_tips` | `t03_chess_tips.html` | Child photography split + Quick Tips checklist + mini-board inset |
| `T04` | `chess_facts` | `t04_chess_facts.html` | Hero dark-navy fact banner + visual/board + 3 takeaways |
| `T05` | `chess_learning` | `t05_chess_learning.html` | Verified concept board + 3-step educational progression cards |
| `T06` | `chess_mistakes` | `t06_chess_mistakes.html` | Side-by-side 442px Avoid vs Better Stockfish-verified boards |
| `T07` | `student_achievements` | `t07_student_achievements.html` | Strictly gated on parent-authorized photo & milestone |
| `T08` | `opening_strategy` | `t08_opening_strategy.html` | Opening dossier + highlighted centre board + 3 principle pillars |
| `T09` | `tactical_puzzle` | `t09_tactical_puzzle.html` | Dramatic dark banner + 670px Stockfish-verified tactical board |
| `T10` | `myth_vs_fact` | `t10_myth_vs_fact.html` | High-contrast coral/navy Myth vs Reality split comparison |
| `T11` | `chess_vocabulary` | `t11_chess_vocabulary.html` | Chess dictionary card + verified motif board + spot checklist |
| `T12` | `endgame_masterclass` | `t12_endgame_masterclass.html` | Large endgame board + dark sidebar Golden Rule & winning plan |
| `T13` | `parent_education` | `t13_parent_education.html` | Top photographic banner + 2×2 life-skills cards + Free Trial CTA |
| `T14` | `chess_challenge` | `t14_chess_challenge.html` | Interactive A/B/C legal candidate-move quiz verified by Stockfish |
| `T15` | `learning_journey` | `t15_learning_journey.html` | 3-stage Beginner → Intermediate → Advanced academy roadmap |

---

## Persistent Data & Repository Layout

```text
insta_chess_automation/
├── .github/workflows/
│   ├── daily-content.yml          # Daily 18:00 IST cron + manual dispatch (test/publish)
│   ├── manual-publish.yml         # Publish/retry specific post_uid or sync Insights
│   └── deploy-dashboard.yml       # Build & deploy static React dashboard to GitHub Pages
├── assets/
│   ├── brand/logo.png             # Official untouched logo mirror
│   ├── fonts/                     # Local Plus Jakarta Sans & Inter woff2 fonts
│   ├── media_library/             # Studio chess pieces & child photography
│   └── templates/                 # All 7 HTML/CSS templates + base.css
├── backend/
│   ├── app/
│   │   ├── config.py
│   │   └── services/              # chess_engine, content_engine, caption_engine,
│   │                              # svg_board, image_renderer, quality_gate,
│   │                              # instagram_client, storage_service
│   ├── scripts/                   # generate_content.py, validate_content.py,
│   │                              # publish_content.py, export_dashboard_data.py
│   └── requirements.txt
├── dashboard/                     # React + TypeScript + Tailwind static GitHub Pages SPA
├── data/
│   ├── settings.json              # Non-secret automation & template config
│   ├── content_history.json       # All generated posts & 10-point QA reports
│   ├── post_history.json          # Idempotent Instagram publishing ledger
│   ├── publishing_state.json      # Last run status, token health & retry state
│   ├── analytics_history.json     # Real synced Instagram Insights metrics
│   └── logs.json                  # Recent workflow execution & error logs
├── generated/posts/               # Committed 1080x1350 sRGB JPEG outputs
└── tests/                         # Pytest verification suite
```

---

## External Services, Free Tiers & Fallback Behavior

| Component | Service | Why Required | Free Tier & Limits | Credit Card? | If Quota Exhausted |
|---|---|---|---|---|---|
| Automation & Cron | GitHub Actions | Runs Python, Stockfish, Playwright & publishing in the cloud | **2,000 min/month** on private repos; **unlimited** on public repos | No | Public repo is unlimited; private repo waits until monthly reset |
| Static Dashboard | GitHub Pages | Hosts the read-only React dashboard | Free on **public** repos (100 GB/month soft bandwidth) | No | Workflow commits still persist in git |
| AI Copy Polishing | Gemini API (`gemini-2.5-flash`) | Generates fresh educational hooks, messages & questions | Google AI Studio free tier (rate-limited RPM/RPD, subject to change) | No | Automatically falls back to the built-in Verified Curriculum Bank with zero failure |
| Chess Engine | Stockfish 19 + `python-chess` | Verifies FEN legality, puzzle solutions & mistake refutations | 100% open source (`apt-get install stockfish`) | No | N/A |
| Image Renderer | Playwright Chromium | Renders 1080×1350 templates & exports sRGB JPEG | 100% open source | No | N/A |
| Instagram API | Meta Graph API `v22.0` | Official 2-step container publishing & Insights sync | Free (100 API-published posts / 24h) | No | Skips safely & logs status without losing generated content |
| Public Image Hosting | `raw.githubusercontent.com` *(Public Repo)* **or** Cloudinary *(Private Repo)* | Meta's crawler fetches `image_url` over public HTTPS | GitHub Raw: Free on public repos. Cloudinary Free: 25 monthly credits | No | Pre-publish reachability check blocks partial publish & preserves post in queue |

---

## Step-by-Step Setup Guide

### 1. GitHub Repository Setup
1. Create a GitHub repository (recommended: **Public** so `raw.githubusercontent.com` image URLs, unlimited Actions minutes, and Free GitHub Pages work at ₹0 with zero third-party image host).
2. Push this codebase to `main`:
   ```bash
   git init
   git add .
   git commit -m "feat: Morphy Chess Academy GitHub-only Instagram automation"
   git branch -M main
   git remote add origin https://github.com/<your-username>/insta_chess_automation.git
   git push -u origin main
   ```
3. In **Settings → Actions → General → Workflow permissions**, select **Read and write permissions** so workflows can commit `data/` and `generated/` updates back to `main`.

### 2. GitHub Pages Setup
1. Go to **Settings → Pages**.
2. Under **Build and deployment → Source**, select **GitHub Actions**.
3. Run **Actions → Deploy Static Dashboard to GitHub Pages → Run workflow** (or push to `main`). Your dashboard will publish at `https://<your-username>.github.io/insta_chess_automation/`.

### 3. Gemini API Free Tier Setup
1. Visit [Google AI Studio](https://aistudio.google.com/) and create a free API key.
2. Add it as a GitHub Repository Secret (`Settings → Secrets and variables → Actions → New repository secret`):
   - `GEMINI_API_KEY` = your Google AI Studio key.
*(If omitted, the platform still generates 100% verified content from the built-in curriculum bank.)*

### 4. Instagram Professional Account & Meta API Setup
1. Convert the target Instagram account (`@morphychessacademy` or `@premierchess` test account) to an **Instagram Professional** account (**Business** or **Creator**).
2. In [Meta for Developers](https://developers.facebook.com/), create an App and add **Instagram** (**Instagram API with Instagram Login**, recommended — no Facebook Page required) or Facebook Login.
3. Grant scopes:
   - `instagram_business_basic`
   - `instagram_business_content_publish`
   - `instagram_business_manage_insights`
4. Generate a long-lived access token (60-day validity) and obtain your `IG_USER_ID`.
5. Add GitHub Secrets (`Settings → Secrets and variables → Actions → Secrets`):
   - `IG_USER_ID`
   - `IG_ACCESS_TOKEN`
   - *(Only if your repository is **Private**)* `CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY`, `CLOUDINARY_API_SECRET`
6. Add GitHub Variables (`Settings → Secrets and variables → Actions → Variables`):
   - `AUTO_PUBLISH_ENABLED` = `false` initially (`true` only after testing!)
   - `IG_API_MODE` = `instagram_login` (or `facebook_login`)
   - `IMAGE_HOST_MODE` = `auto`

### 5. How to Test Manually (Without Posting to Instagram)
1. Open **Actions → Daily Morphy Chess Content & Publish → Run workflow**.
2. Choose a category (e.g., `whats_your_move` or `auto`), keep **`publish_mode = false`**, and check **`force_generate = true`**.
3. Wait ~60–90s. The workflow installs Stockfish & Playwright, generates & validates the 1080×1350 JPEG, commits `data/` and `generated/`, and updates the GitHub Pages dashboard.

### 6. How Daily Publishing Works
- Every day at **12:30 UTC (6:00 PM IST)**, `daily-content.yml` runs automatically (note: GitHub Actions cron can experience 5–15 minute queue jitter at peak hours).
- It generates one fresh, non-duplicate post, verifies chess accuracy with Stockfish 19, passes the 10-point QA gate, and commits the JPEG + JSON state.
- If `AUTO_PUBLISH_ENABLED == "true"` (and `IG_USER_ID`/`IG_ACCESS_TOKEN` are set), it verifies the public HTTPS JPEG URL (`HTTP 200`), creates the Meta media container, polls until `FINISHED`, publishes, and records the `ig_media_id` in `data/post_history.json` (idempotent: retries never double-post).
- To publish or retry any pending post manually, trigger **Actions → Manual Publish / Retry Post** with `dry_run = false`.

---

## Local Verification (Optional Developer Check)

```bash
python -m venv backend/.venv
backend/.venv/Scripts/python.exe -m pip install -r backend/requirements.txt
backend/.venv/Scripts/python.exe -m pytest -v tests/
```

---

## Realistic Limitations of a GitHub-Only Static Architecture
1. **Static UI cannot mutate state directly:** Because GitHub Pages serves static HTML/JS/JSON without a server, triggering runs, flipping `AUTO_PUBLISH_ENABLED`, or approving posts happens through GitHub Actions `workflow_dispatch` inputs or editing `data/settings.json`, never directly from browser buttons.
2. **Private repo raw URLs are inaccessible to Meta:** Instagram's servers cannot crawl `raw.githubusercontent.com` on private repositories; either make the repository public or configure Cloudinary Free Tier secrets.
3. **GitHub Actions Cron Jitter:** Scheduled workflows at `30 12 * * *` usually start within 5–15 minutes of 6:00 PM IST depending on GitHub shared runner load.
4. **60-Day Token Expiry:** Meta long-lived Instagram User Access Tokens expire every 60 days and must be refreshed/updated in GitHub Secrets before expiration (the dashboard highlights `token_status` if Meta returns an `OAuthException`).
