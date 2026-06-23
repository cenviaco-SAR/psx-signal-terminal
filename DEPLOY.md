# Deploy to Render — get a public URL

This gives you a real link like `https://psx-signal-terminal.onrender.com`.
Everything needed is already in the repo (`render.yaml`). Total time: ~5 minutes.

---

## What you need
- A free [GitHub](https://github.com) account
- A free [Render](https://render.com) account (sign up with GitHub — one click)

---

## Step 1 — Put this project on GitHub

If you've never used git, the no-terminal way:
1. Go to https://github.com/new, name the repo `psx-signal-terminal`, click **Create repository**.
2. On the next page click **uploading an existing file**.
3. Drag in **all the files from this project** (the whole `psx_screener/` folder,
   `render.yaml`, `requirements.txt`, `runtime.txt`, `Dockerfile`, `sample_data/`, etc.).
4. Click **Commit changes**.

> Git users: `git init && git add . && git commit -m "psx terminal" && git push`
> to a new GitHub repo, on the `main` branch.

---

## Step 2 — Deploy on Render (the one click)

1. Go to **https://dashboard.render.com** and log in.
2. Click **New +** → **Blueprint**.
3. Connect your GitHub and pick the `psx-signal-terminal` repo.
4. Render detects `render.yaml` and shows the service **psx-signal-terminal**.
5. Click **Apply** / **Create**.

That's it. Render builds it (2–4 min) and gives you a public URL at the top of
the service page. Open it — the dashboard loads with demo data immediately.

---

## Step 3 (optional) — Switch to LIVE PSX data

The blueprint starts in **demo mode** (`PSX_SOURCE=csv`) so the site is instant
and never fails on first deploy. To pull real PSX data:

1. In Render, open the **psx-signal-terminal** service → **Environment**.
2. Change `PSX_SOURCE` from `csv` to `live`.
3. (Free plan) keep `PSX_LIMIT=150` so the scan finishes within memory/time limits.
   On a paid plan you can delete `PSX_LIMIT` to scan the full ~460-symbol universe.
4. Click **Save** — Render redeploys automatically.

Open your URL, click **Refresh**, watch the live scan populate.

---

## Free-tier facts (so nothing surprises you)
- **Sleeps after 15 min idle.** The first visit after sleep takes ~30–50 s to wake.
  (Fine for personal use. Upgrade to **Starter $7/mo** for always-on.)
- **512 MB RAM.** A full live scan of all PSX symbols can exceed this, which is
  why the default `PSX_LIMIT=150`. Raise it gradually, or upgrade the plan.
- The persistent **1 GB disk** caches the PSX EOD feed so repeat scans are fast.

---

## Switching host later?
The same repo deploys on **Railway** with zero changes: New Project → Deploy from
GitHub → it auto-detects Python and runs `uvicorn ...` from the Procfile-equivalent
start command. Set the same env vars in Railway's Variables tab. Render's
`render.yaml` is ignored there but does no harm.

---

## Compliance reminder
PSX market data is licensed; the portal prohibits commercial/redistributive use
without a license (marketdatarequest@psx.com.pk). A public deployment that serves
PSX data to others may need a license — keep it personal-research unless you have one.
This tool is not investment advice.
