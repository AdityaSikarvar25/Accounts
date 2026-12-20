# Dharamshala Accounts

A simple web application for managing Dharamshala financial accounts and transactions.

Track **Credit** and **Debit** entries across multiple independent accounts. Each account shows Total Credit, Total Debit, and Balance (Credit − Debit) — calculated live from transactions, never stored separately.

---

## Tech Stack

- **Backend:** Python, Flask, SQLAlchemy, Gunicorn
- **Database:** Supabase PostgreSQL
- **Frontend:** HTML, CSS, Vanilla JavaScript (no frameworks)
- **Deployment:** Render (backend + frontend on one service — simplest option)

---

## Local Setup

### Step 1: Set up Supabase (free)

1. Go to [supabase.com](https://supabase.com) and create a free account.
2. Click **New Project** — choose a name and set a database password.
3. Once the project is ready, go to **Project Settings → Database**.
4. Scroll to **Connection string → URI**.
5. Copy the connection string. It looks like:
   ```
   postgresql://postgres:[YOUR-PASSWORD]@db.[YOUR-REF].supabase.co:5432/postgres
   ```
   Replace `[YOUR-PASSWORD]` with your actual database password.

### Step 2: Configure environment variables

```bash
cp .env.example .env
```

Edit `.env` and fill in:

```
DATABASE_URL=postgresql://postgres:YOUR_PASS@db.YOUR_REF.supabase.co:5432/postgres
SECRET_KEY=some-long-random-string-here
ADMIN_PASSWORD=your-chosen-login-password
```

### Step 3: Install dependencies

```bash
python -m venv venv

# Windows:
venv\Scripts\activate

# Mac / Linux:
source venv/bin/activate

pip install -r requirements.txt
```

### Step 4: Create database tables

Start the server:

```bash
python app.py
```

Then in a browser (or with curl), visit:

```
http://localhost:5000/api/init-db
```

You should see: `{"message": "Database initialized successfully"}`

This creates the `accounts` and `transactions` tables in your Supabase database. You only need to do this **once**.

### Step 5: Use the app

Visit `http://localhost:5000` — you'll be redirected to the login page.

---

## Environment Variables

| Variable         | Required | Description                                            |
|-----------------|----------|--------------------------------------------------------|
| `DATABASE_URL`  | Yes      | Supabase PostgreSQL connection string                  |
| `SECRET_KEY`    | Yes      | Flask session secret — use a long random string        |
| `ADMIN_PASSWORD`| Yes      | The login password for the application                |
| `FLASK_ENV`     | No       | Set to `production` on Render for secure session cookies |
| `ALLOWED_ORIGIN`| No       | Only needed for Netlify + Render split deployment      |

---

## Deployment on Render (recommended — everything in one place)

1. Push your project to GitHub (make sure `.env` is in `.gitignore`).

2. Go to [render.com](https://render.com) and create a free account.

3. Click **New → Web Service** and connect your GitHub repository.

4. Configure the service:
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `gunicorn app:app`
   - **Environment:** Python 3

5. Under **Environment Variables**, add:
   - `DATABASE_URL` — your Supabase connection string
   - `SECRET_KEY` — a long random string
   - `ADMIN_PASSWORD` — your chosen password
   - `FLASK_ENV` — `production`

6. Click **Deploy**.

7. Once deployed, visit `https://your-app.onrender.com/api/init-db` **once** to create the database tables.

8. Visit `https://your-app.onrender.com` — done!

> **Note:** On Render's free tier, the service sleeps after 15 minutes of inactivity. The first request after sleeping takes ~30–60 seconds to wake up. This is normal.

---

## Troubleshooting

**Can't connect to database:**
- Check `DATABASE_URL` in your environment variables.
- Make sure you replaced `[YOUR-PASSWORD]` in the Supabase connection string.
- Supabase free tier may pause a project after inactivity — check your Supabase dashboard.

**"Server not configured" error on login:**
- Make sure `ADMIN_PASSWORD` is set in your environment variables.

**Tables don't exist error:**
- Visit `/api/init-db` on your deployed URL to create the tables.

**Session not persisting (keeps logging out):**
- Make sure `SECRET_KEY` is set and consistent between restarts.
- On Render, ensure `FLASK_ENV=production` is set.

---

## Automatic Supabase keepalive

The repository includes a GitHub Actions workflow that uses the Supabase Data API to perform a read-only query against the existing `accounts` table. The workflow runs three times per day and requests only the `id` column with `limit=1`. It does not insert, update, or delete application data.

Supabase documents that Free Plan projects are considered inactive if they receive too few user database queries over a 7-day period and says that typically a few user requests to the database each day are enough. A Data API `GET` to `accounts` is a legitimate database query and is more appropriate than a direct `SELECT 1` check for this policy. The exact internal inactivity algorithm is not public, and Supabase may change it. A paid plan is the only explicit guarantee against inactivity pausing.

### Configure GitHub Actions

1. Confirm the project is hosted in a GitHub repository. If it is not, create a private repository on GitHub and push this project. Do not commit `.env` or credentials.
2. Open the GitHub repository.
3. Select **Settings**.
4. Under **Security**, expand **Secrets and variables**, then select **Actions**.
5. Select **New repository secret**.
6. Name the first secret `SUPABASE_URL`.
7. In Supabase, open **Project Settings → Data API** and copy the project API URL.
8. Paste `https://YOUR_PROJECT_REF.supabase.co` as the secret value.
9. Add a second secret named `SUPABASE_PUBLISHABLE_KEY`.
10. In Supabase, open **Project Settings → API Keys** and copy the publishable key. Do not use the legacy secret/service-role key unless this read-only setup explicitly requires it.
11. For the publishable-key request to succeed, the `accounts` table must allow Data API `SELECT` access for the `anon` role. If RLS is enabled, it must also have an appropriate read policy.
12. Do not add an RLS policy or broad anon grant merely to make the job run. If the table is private, leave the workflow failing and use the Supabase paid plan or a separately secured read-only role/view.
13. Open **Actions** in the GitHub repository. If GitHub asks you to enable workflows for a fork or new repository, enable workflows.
14. Select **Supabase database keepalive** in the workflow list.
15. Select **Run workflow**, confirm the default branch, and select **Run workflow** again.

The workflow must complete in the GitHub Actions run log with `Database keepalive succeeded.` It never prints the project URL or API key. The request is HTTP `GET` only and returns at most one account ID.

### Verify automatic operation

- Scheduled runs appear under **Actions → Supabase database keepalive**.
- The workflow is scheduled for `00:00`, `08:00`, and `16:00` UTC each day.
- GitHub can delay scheduled workflows during periods of heavy load. Three runs per day and a 7-day pause window provide a useful margin, but the exact execution pattern is not guaranteed.
- GitHub Actions scheduled workflows do not run reliably if the repository has been disabled or archived, and public GitHub Actions availability may differ from private-repository usage limits. Keep the repository active.

### Troubleshooting

- `SUPABASE_URL is not configured` or `SUPABASE_PUBLISHABLE_KEY is not configured`: the corresponding repository secret is missing or has a different name.
- HTTP `401` or `403`: confirm the key is the project publishable key and that the `accounts` table grants `SELECT` to `anon`; if RLS is enabled, confirm a read policy permits the request.
- HTTP `404`: confirm the table name is `accounts` and the Supabase project URL is correct.
- HTTP `429`, `408`, or `5xx`: the workflow retries twice with short exponential backoff.
- Connection or timeout failure: confirm network/DNS connectivity and that the project is active. The request has a 20-second timeout and three attempts.
- If the project is paused, restore it from the Supabase dashboard, wait until it is active, rerun the workflow manually, and confirm a successful result.
- Open **Actions**, select the failed run, and inspect the **Query the Supabase database** step. The workflow hides the URL and key and prints only the HTTP or network failure category.

**Changes not showing after add/delete:**
- The page updates automatically without refresh. If it doesn't, check the browser console for JavaScript errors.

---

## Project Structure

```
dharamshala-accounts/
├── app.py              ← Flask backend: all models, routes, auth
├── requirements.txt
├── Procfile            ← For Render deployment
├── .env.example        ← Copy to .env and fill in your values
├── .gitignore
├── templates/
│   ├── login.html      ← Login page
│   ├── index.html      ← Accounts dashboard
│   └── account.html    ← Account detail with transactions
└── static/
    ├── css/
    │   └── style.css   ← All styles
    └── js/
        ├── config.js   ← API_BASE_URL (only file to change for split deployment)
        ├── auth.js     ← Shared: apiFetch, guardAuth, formatINR, formatDate
        ├── dashboard.js← Dashboard logic
        └── account.js  ← Account detail logic
```
