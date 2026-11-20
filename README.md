# ☕ Java Fresher Job Tracker

An automated personal job discovery and aggregation platform that continuously finds **Java fresher and entry-level software engineering jobs in India**, persists them in **Supabase PostgreSQL**, sends **Gmail alert digests** for new discoveries, and displays them on a fast, private, static dashboard.

---

## 🏗️ Architecture Overview

```text
┌─────────────────────────────────────────────────────────────────┐
│                       Render Cron Job                           │
│        (Runs every 3 minutes: python -m scraper.main)          │
└───────────────┬─────────────────────────────────────────────────┘
                │
                ▼
┌─────────────────────────────────────────────────────────────────┐
│                       Job Sources Pipeline                      │
│   Greenhouse · Lever · Ashby · Company Careers · Hiring Cafe    │
│            Wellfound · LinkedIn · Indeed · Naukri               │
└───────────────┬─────────────────────────────────────────────────┘
                │
                ▼
┌─────────────────────────────────────────────────────────────────┐
│                    Filtering & Scoring Engine                   │
│   • Java ecosystem in description (Core Java, Spring Boot, etc.)│
│   • India location detection (Bengaluru, Pune, Hyd, Remote)     │
│   • Fresher eligibility (0–2 years, trainees, graduates)        │
│   • Senior role rejection (Sr., Lead, Principal, >2 yrs)        │
│   • Match score (0–100%)                                        │
└───────────────┬─────────────────────────────────────────────────┘
                │
        ┌───────┴───────────────────────┐
        ▼                               ▼
┌───────────────────────────┐   ┌───────────────────────────┐
│    Supabase PostgreSQL    │   │        Gmail SMTP         │
│  • jobs table (deduped)   │   │  • Consolidated digest    │
│  • email_logs             │   │  • Skipped if 0 new jobs  │
│  • scraper_logs           │   │  • Direct Apply Links     │
│  • Row Level Security     │   └───────────────────────────┘
└───────────┬───────────────┘
            │  (Direct CDN SDK connection with anon key)
            ▼
┌─────────────────────────────────────────────────────────────────┐
│               Frontend Dashboard (Render Static Site)           │
│   • HTML5, CSS3, Vanilla JavaScript (No React / No Node build)  │
│   • Supabase Auth (Private login)                               │
│   • Realtime Search, Multi-Filter, Sorting & Pagination         │
└─────────────────────────────────────────────────────────────────┘
```

---

## 📁 Repository Structure

```text
java-job-tracker/
│
├── frontend/
│   ├── index.html         # Responsive personal dashboard
│   ├── style.css          # Modern dark/slate dashboard styling
│   ├── script.js          # Supabase queries, auth, search, filter, pagination
│   └── config.js          # Supabase public URL and publishable anon key
│
├── scraper/
│   ├── __init__.py
│   ├── main.py            # Complete execution pipeline (cron entry point)
│   ├── config.py          # Environment settings and validator
│   ├── database.py        # Supabase PostgreSQL client, deduplication & logs
│   ├── filters.py         # Java, India location, and fresher filtering rules
│   ├── normalizer.py      # Standardizes raw jobs into unified schema
│   ├── email_service.py   # Gmail HTML digest alert service
│   │
│   └── sources/           # Independent job connectors
│       ├── __init__.py
│       ├── greenhouse.py      # Greenhouse ATS public boards
│       ├── lever.py           # Lever ATS public postings
│       ├── ashby.py           # Ashby ATS public job boards
│       ├── company_careers.py # SmartRecruiters & Indian tech career feeds
│       ├── hiringcafe.py      # Hiring Cafe public search API
│       ├── wellfound.py       # Wellfound (AngelList) startup search
│       ├── linkedin.py        # LinkedIn public guest search
│       ├── indeed.py          # Indeed India RSS feeds
│       └── naukri.py          # Naukri public search API
│
├── database/
│   └── schema.sql         # SQL schema with RLS policies and indexes
│
├── requirements.txt       # Python dependencies
├── render.yaml            # Render Blueprint for static site + cron job
├── .env.example           # Example local environment configuration
├── .gitignore
└── README.md
```

---

## 🛠️ Step-by-Step Setup Guide

Follow these 4 simple steps to set up your Supabase project, Gmail credentials, and Render deployment.

---

### Step 1: Supabase Setup (Database & Auth)

1. **Create a Free Account & Project**:
   - Go to [supabase.com](https://supabase.com) and create a new project (e.g. `java-job-tracker`).
   - Choose a region close to India (such as **Singapore** or **Mumbai**).

2. **Execute Database Schema**:
   - Open your Supabase Dashboard.
   - In the left sidebar, click on **SQL Editor** -> **New Query**.
   - Copy the entire contents of [`database/schema.sql`](database/schema.sql) and paste it into the editor.
   - Click **Run** (green button).
   - This creates `public.jobs`, `public.email_logs`, and `public.scraper_logs` tables with all indexes and Row Level Security (RLS) rules.

3. **Get API Keys**:
   - In Supabase, go to **Project Settings** (gear icon) -> **API**.
   - You need 3 values:
     - **Project URL**: e.g., `https://abcdefghijkl.supabase.co`
     - **anon / public key**: This is your `SUPABASE_PUBLISHABLE_KEY` (used by the frontend).
     - **service_role (secret) key**: This is your `SUPABASE_SECRET_KEY` (used ONLY by the Python scraper).

4. **Create Dashboard Login User**:
   - In Supabase, go to **Authentication** -> **Users**.
   - Click **Add User** -> **Create User**.
   - Enter your email and a password. This is the login you will use to view your dashboard.

5. **Configure Frontend**:
   - Open [`frontend/config.js`](frontend/config.js) and paste your Project URL and anon public key:
     ```javascript
     const SUPABASE_URL = "https://your-project.supabase.co";
     const SUPABASE_PUBLISHABLE_KEY = "your-anon-publishable-key";
     ```

---

### Step 2: Gmail Setup (App Password)

Gmail requires a 16-character **App Password** for SMTP automation:

1. Go to your [Google Account](https://myaccount.google.com/).
2. Select **Security** from the left navigation.
3. Under "How you sign in to Google", ensure **2-Step Verification** is turned **ON**.
4. In the search bar at the top of your Google Account page, type **App Passwords** and click on it (or navigate to [myaccount.google.com/apppasswords](https://myaccount.google.com/apppasswords)).
5. In the App name field, type `Java Job Bot` and click **Create**.
6. Google will display a 16-character password (e.g., `abcd efgh ijkl mnop`).
7. Copy this password (without spaces: `abcdefghijklmnop`).

---

### Step 3: Local Testing (Optional but Recommended)

You can verify the scraper and dashboard locally before deploying to Render:

1. **Install Python dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Create your local `.env`**:
   ```bash
   cp .env.example .env
   ```
   Fill in your credentials:
   ```ini
   SUPABASE_URL=https://your-project-id.supabase.co
   SUPABASE_SECRET_KEY=your-supabase-service-role-secret-key
   SENDER_EMAIL=your-gmail@gmail.com
   SENDER_APP_PASSWORD=abcdefghijklmnop
   RECEIVER_EMAIL=your-destination-email@gmail.com
   ```

3. **Run the pipeline manually**:
   ```bash
   python -m scraper.main
   ```
   - Watch the console logs scan through all sources.
   - Check your Supabase Table Editor: qualifying jobs will appear in the `jobs` table!
   - If new jobs were found, an email alert digest will arrive in your inbox.
   - If no new jobs were found in that run, it prints:
     `ℹ️ No new jobs discovered in this execution cycle. Skipping email notification.`

4. **Test the frontend dashboard**:
   - Double-click [`frontend/index.html`](frontend/index.html) or run a local server:
     ```bash
     python -m http.server 8000 --directory frontend
     ```
   - Open `http://localhost:8000` in your browser.
   - Sign in with the user account you created in Supabase Authentication.
   - Test search, sorting, filtering by location/source/experience, and clicking **Apply Now ↗**.

---

### Step 4: Deploying to Render

Deploy both the static website and the scheduled cron job with a single click using Render Blueprints:

1. **Push your code to GitHub**:
   ```bash
   git init
   git add .
   git commit -m "Initial commit: Java Fresher Job Tracker"
   git branch -M main
   git remote add origin https://github.com/your-username/java-job-tracker.git
   git push -u origin main
   ```

2. **Connect to Render**:
   - Go to [render.com](https://render.com) and log in.
   - Click **New +** -> **Blueprint**.
   - Select your GitHub repository.
   - Render reads [`render.yaml`](render.yaml) and automatically creates:
     1. **`java-job-dashboard`**: Render Static Site (serving `./frontend`).
     2. **`java-job-fetcher`**: Python Cron Job (running every 3 minutes with `python -m scraper.main`).

3. **Set Environment Variables on Render**:
   - In Render, click on the **`java-job-fetcher`** cron job service -> **Environment**.
   - Add the following keys:
     - `SUPABASE_URL`: Your Supabase Project URL
     - `SUPABASE_SECRET_KEY`: Your Supabase `service_role` secret key
     - `SENDER_EMAIL`: Your sender Gmail address
     - `SENDER_APP_PASSWORD`: Your 16-character Gmail App Password
     - `RECEIVER_EMAIL`: Where you want to receive alerts
     - `DASHBOARD_URL`: The URL of your deployed static dashboard (e.g. `https://java-job-dashboard.onrender.com`)

4. **Trigger Initial Run**:
   - In your Render Cron Job dashboard, click **Trigger Run** to run the scraper immediately.
   - Inspect the logs to verify all sources fetch and jobs persist to Supabase.

---

## 🎯 Filtering & Relevance Rules

| Filter | Rule & Criteria |
| :--- | :--- |
| **Java Ecosystem** | Must match `\bjava\b` (excluding JavaScript), or frameworks: Spring Boot, Spring MVC, Hibernate, JPA, JDBC, Microservices, J2EE, REST APIs. |
| **Location** | India cities (Bengaluru, Pune, Hyderabad, Gurugram, Noida, Delhi NCR, Chennai, Mumbai, etc.) or explicitly Remote India. Foreign locations are rejected. |
| **Fresher Friendly** | Roles requiring 0–2 years experience, Graduate, Trainee, Junior, Associate, SDE-1, Internships (configurable). |
| **Senior Rejection** | Rejects titles with Senior, Sr., Lead, Principal, Architect, Staff, Manager, or roles requiring 3+ years experience. |
| **Relevance Score** | 0 to 100 calculated from: Title (+25), Java in title (+20), Core frameworks (+20), Fresher in description (+20), Prime tech hub (+10), APIs & SQL (+10). |

---

## ➕ Adding More Job Sources

To integrate a new portal or company career site:

1. Create a new file in `scraper/sources/your_source.py`:
   ```python
   from typing import List, Dict, Any
   
   class CustomSource:
       name = "Custom Portal"
       
       def fetch_jobs(self) -> List[Dict[str, Any]]:
           # Implement fetch logic
           # Return dict with: source, source_job_id, job_title, company, location,
           # description, job_url, experience, employment_type, posted_at
           return []
   ```
2. Import and register your class in [`scraper/sources/__init__.py`](scraper/sources/__init__.py).
3. Add an instance to the `sources` list in [`scraper/main.py`](scraper/main.py).
4. Add the source name to the `<select id="sourceFilter">` in [`frontend/index.html`](frontend/index.html).

---

## 🛡️ Security & Privacy

- **Row Level Security (RLS)** is enforced on Supabase.
- The browser uses the **public anon key** and can only execute `SELECT` on jobs after user authentication.
- Browser users cannot view `email_logs` or `scraper_logs`.
- The Python scraper backend uses the private `service_role` secret key, stored securely in Render environment variables.
- Secrets are never exposed in frontend code or Git.

---

## 📄 License

MIT License. Designed for personal career tracking and educational use.

