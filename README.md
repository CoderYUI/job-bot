# ☕ Java Fresher Job Tracker (100% Free Deployment)

An automated personal job discovery and aggregation platform that continuously finds **Java fresher and entry-level software engineering jobs in India**, persists them in **Supabase PostgreSQL**, sends **Gmail alert digests** for new discoveries, and displays them on a fast, private, static dashboard.

---

## 💡 100% FREE Architecture (No Credit Card / No Payment Info)

Render charges a fee and requires credit cards for their scheduled Cron feature (`type: cron`). To keep everything **100% completely free with zero payment details**:

1. **Frontend Dashboard**:
   - Hosted on **Render Static Site** or **GitHub Pages** (100% Free, NEVER asks for payment info).
2. **Automated Scheduled Scraper**:
   - Runs in the cloud via **GitHub Actions** ([`.github/workflows/job_fetcher.yml`](.github/workflows/job_fetcher.yml)).
   - GitHub Actions provides generous free runner minutes every month with **zero credit card required**.
   - Runs automatically on a scheduled cron and can also be triggered manually with 1 click from GitHub.
3. **Database**:
   - **Supabase PostgreSQL** (Free tier, zero payment info).
4. **Email Alerts**:
   - **Gmail SMTP** (Free).

---

## 🛠️ Complete 100% Free Setup & Deployment

### Step 1: Push Project to GitHub

1. Push this repository to your GitHub account:
   ```bash
   git init
   git add .
   git commit -m "Java Fresher Job Tracker"
   git branch -M main
   git remote add origin https://github.com/your-username/java-job-tracker.git
   git push -u origin main
   ```

---

### Step 2: Add Secrets to GitHub Actions (For Cloud Automated Scraper)

1. Open your GitHub repository in your browser.
2. Go to **Settings** -> **Secrets and variables** -> **Actions**.
3. Click **New repository secret** and add your 5 credentials:
   - `SUPABASE_URL`: `https://rskjhoinlolyehajyljs.supabase.co`
   - `SUPABASE_SECRET_KEY`: `sb_secret_ntlP0uyEYWMhpedNEf_LSg_xH5mMK5w`
   - `SENDER_EMAIL`: `itsbhaskarbot@gmail.com`
   - `SENDER_APP_PASSWORD`: `dtsrjjdpleeylout`
   - `RECEIVER_EMAIL`: `bhaskarojha2426@gmail.com`
4. Go to the **Actions** tab in GitHub -> Click **Automated Java Job Fetcher** -> Click **Run workflow**.
   - GitHub Actions will run the scraper in the cloud for free, find jobs, insert them into Supabase, and send your Gmail digest!
   - From then on, GitHub Actions will automatically run on schedule.

---

### Step 3: Deploy the Frontend on Render (100% Free — No Card Needed)

1. In [render.com](https://render.com), click **New +** -> **Static Site** (DO NOT select Blueprint).
2. Connect your GitHub repository.
3. In the settings:
   - **Name**: `java-job-dashboard`
   - **Branch**: `main`
   - **Build Command**: *(leave blank)*
   - **Publish Directory**: `frontend`
4. Click **Create Static Site**.
5. Render will deploy it instantly for **$0 and without ever asking for payment info**!

---

### Step 4 (Alternative): Run Continuous 3-Minute Worker Locally

If you prefer to run the scraper every 3 minutes right on your laptop:
```bash
python -m scraper.worker
```
This runs a continuous background worker that executes the scraping pipeline every 3 minutes silently.

---

## 🛡️ Security

- Database write operations are strictly restricted to the `service_role` key.
- The browser uses the public `anon` publishable key.
- All secrets remain in `.env` and GitHub Secrets — never committed to public Git.
