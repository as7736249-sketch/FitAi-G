# FitForge AI - Free Mode Guide

This project is configured to run without paid services.

## Free Features Included

- Local Python backend
- SQLite database
- Demo login/signup
- Admin panel
- Workout and diet generator
- Rule-based chatbot
- Photo Coach prototype
- YouTube video embeds
- Local media preview
- PWA cache
- Web Worker fallback
- Local JSON backup export

## No Paid Services Required

The project does not require:

- Paid AI API
- Paid hosting
- Paid database
- Paid cloud storage
- Paid authentication
- Paid payment gateway

## Run Free Local Mode

```bash
python run_free_server.py
```

Open:

```text
http://localhost:8000
```

## Backup Your Data

From website:

```text
More Features > Download Backup
```

Or terminal:

```bash
python tools/backup.py
```

Backups are saved in:

```text
fitai/backups/
```

## Important Production Note

The demo login is not production-secure. For a real public app, use hashed passwords and secure authentication.
