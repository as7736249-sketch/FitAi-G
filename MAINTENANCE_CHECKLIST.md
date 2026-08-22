# FitForge AI Maintenance Checklist

Use this checklist to avoid future coding, cache, and backup issues.

## Run Correctly

```bash
python run_free_server.py
```

Open:

```text
http://localhost:8000
```

Do not use Live Server when backend APIs are needed.

## After Frontend Changes

1. Save files.
2. Hard refresh browser: `Ctrl + Shift + R`.
3. If old design appears, clear site data from Chrome DevTools > Application > Storage.

## After Backend Changes

1. Stop server: `Ctrl + C`.
2. Restart: `python run_free_server.py`.
3. Check: `http://localhost:8000/api/health`.

## Backup Before Big Changes

From website:

```text
More Features > Download Backup
```

From terminal:

```bash
python tools/backup.py
```

## Free Mode Rules

- No paid AI APIs required.
- No paid hosting required.
- No paid database required.
- No paid cloud storage required.
- Data is stored locally in SQLite and browser localStorage.

## Security Notes

- Demo login is improved with password hashing in the Python backend.
- Local frontend fallback login is still for demo only.
- For public production use, add real auth, HTTPS, tokens, and protected routes.

## Files You Should Keep

- `index.html`
- `backend_python/server.py`
- `fitness-worker.js`
- `service-worker.js`
- `manifest.webmanifest`
- `run_free_server.py`
- `tools/backup.py`
- `data/fitforge.sqlite3`
- `README.md`
- `FREE_MODE_GUIDE.md`

## Common Problems

### Backend Offline
Run the Python server and open `http://localhost:8000`.

### Old Website Showing
Hard refresh and clear browser site data.

### YouTube Not Loading
Use Chrome/Edge with internet. Restricted previews may block YouTube.

### Data Loss Risk
Download backup before major changes.
