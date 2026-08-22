# FitForge AI - Python-Powered Fitness Coach App

The PHP code has been removed and replaced with Python. The project now uses the best languages for each job:

- **HTML** for website structure
- **CSS** for modern responsive dark UI
- **JavaScript** for interactive frontend features
- **Web Worker JavaScript** for faster client-side calculations without freezing the UI
- **Python** for backend APIs, AI-style recommendation engine and SQLite storage
- **SQLite** for local database storage
- **PWA Service Worker** for offline caching and better loading performance
- **JSON/Web Manifest** for installable app support

No PHP is used now.

---

## Files

```text
fitai/
├── index.html
├── fitness-worker.js
├── service-worker.js
├── manifest.webmanifest
├── README.md
├── backend_python/
│   └── server.py
└── data/
    └── fitforge.sqlite3
```

---

## Recommended Run Method: Python Backend

Open terminal in the `fitai` folder:

```bash
python backend_python/server.py
```

If needed:

```bash
python3 backend_python/server.py
```

Open:

```text
http://localhost:8000
```

This runs the full Python backend with:

```text
/api/health
/api/plan
/api/chat
/api/progress
```

---


## Performance Enhancements Added

### 1. Python Backend Engine

Plan generation and chatbot requests can run through Python instead of only browser JavaScript.

### 2. Web Worker Fallback

If the Python backend is offline, the app uses:

```text
fitness-worker.js
```

This runs calculations in a background browser thread, so the UI stays smooth.

### 3. PWA Cache

The service worker caches key files:

```text
index.html
manifest.webmanifest
fitness-worker.js
```

This improves repeat loading and gives offline-style behavior.

### 4. Lazy Media Loading

Uploaded photos use lazy loading and videos use metadata preload to improve performance.

---

## Voice Commands

Use Chrome or Edge on localhost.

Commands:

- generate plan
- show diet
- show workout
- show progress
- open gallery
- open chat
- water reminder

---

## Best Development Setup in VS Code

```bash
cd fitai
python backend_python/server.py
```

Then open:

```text
http://localhost:8000
```

---

## YouTube Exercise Video Integration

The website now supports YouTube exercise videos.

Features added:

- Stores a YouTube URL for each exercise category
- Embeds the video beside the exercise instructions with an iframe
- Adds an **Open Full Video on YouTube** button
- Allows changing the YouTube URL from the UI
- Saves changed URLs in browser localStorage
- If the Python backend is running, saves changed URLs in SQLite using:

```text
GET  /api/videos
POST /api/videos
```

### How to Change an Exercise Video

1. Open the website.
2. Generate a fitness plan.
3. Go to the **Workout** tab.
4. Click **Change URL** beside any exercise video.
5. Paste a YouTube video link.
6. The app will save it and embed the new video.

### Important Preview Note

YouTube iframe videos need internet access. They may not load inside restricted previews, but they will work in a normal browser when the computer has internet access.

---

## Training Duration Chart

A new **Training Chart** tab has been added.

It shows recommended plan duration for:

- Freshers / beginners
- Bulking
- Cutting
- Weight loss
- Weight gain
- Body recomposition
- Strength building
- Endurance training
- Athletic performance
- General fitness
- Home workout transformation

The chart displays duration in:

- Weeks
- Months
- Years / long-term roadmap view

It also includes:

- Phase-by-phase roadmap
- Week-by-week calendar
- Deload/review weeks every 4 weeks
- Monthly check-in guidance
- Long-term yearly cycle suggestion

Voice/chat commands supported:

```text
show training chart
show timeline
how long is bulking
training duration
```

---

## Added Feature Hub

A new **More Features** tab has been added with:

- Food library
- Meal builder
- Diet tracker totals
- Workout logger
- Body measurements tracker
- Recovery tracker
- Water button
- XP and levels
- Streaks
- Achievement badges
- Weekly AI report
- Download plan export
- Browser reminders
- Theme/accent color selector
- Supplement guide
- Community challenge UI
- Premium/Admin placeholder UI

Extra backend-ready API routes were also prepared:

```text
GET  /api/foods
POST /api/meals
POST /api/workout-log
POST /api/measurements
POST /api/report
```

---

## Individual Exercise Videos

The Workout tab now shows a YouTube video for **each individual exercise**, not only one video per workout day.

For every exercise card, users can:

- Watch the embedded YouTube iframe
- Open the full video on YouTube
- Change/update the YouTube URL
- Save custom video URLs locally and through the Python backend when running

The app automatically extracts exercises from the generated workout and maps them to video keys such as:

- bench
- squat
- deadlift
- lat_pulldown
- biceps_curl
- leg_press
- plank
- burpee
- pushup
- pullup
- and more

---

## Login, User Account, Admin Account and Photo Coach Added

New features added:

### Authentication UI

- Login modal
- Create account modal
- User account role
- Admin account role
- Logout button
- User badge in navbar

Demo accounts:

```text
Admin: admin@fitforge.ai / admin123
User:  user@fitforge.ai / user123
```

### Backend Auth APIs

```text
POST /api/signup
POST /api/login
GET  /api/users
```

### Admin Panel

A new **Admin Panel** tab appears after admin login.

Admin features include:

- User overview
- User role display
- Workout log count
- Media upload count
- Food count
- Content management shortcuts
- Video/media review shortcuts
- Report overview

### Photo Coach

A new **Photo Coach** tab has been added.

Users can:

- Upload a body/progress photo
- Preview the uploaded photo
- Add an optional note
- Get food and exercise recommendations

Backend route:

```text
POST /api/photo-coach
```

Important: this is currently an AI-style recommendation feature based on user profile, goal, macros and uploaded photo preview. It does not perform real body-composition diagnosis from the image. For production, connect a real vision AI API.

### Production Security Note

The current login is for demo/local development. Passwords are stored simply for prototype testing. For production, use hashed passwords, authentication tokens, protected admin routes and HTTPS.

---

## Premium Graphics and Design Upgrade Added

The website UI has been visually improved with:

- Animated premium loading screen
- Animated particle background canvas
- Aurora gradient glow effects
- Scroll reveal animations
- Improved card hover effects
- Gradient border highlights
- Button shine animations
- Improved navbar underline interaction
- Back-to-top floating button
- Custom scrollbar styling
- More polished premium SaaS-like interface

These changes are inside `index.html` and do not require extra libraries.

---

## Free Mode / No-Money Setup

The project has been adjusted to work in **free local/demo mode**.

Added:

- FREE MODE badge in navbar
- `/api/backup` backend route
- Download Backup button
- System Check button
- `run_free_server.py`
- `tools/backup.py`
- `FREE_MODE_GUIDE.md`

Run free mode:

```bash
python run_free_server.py
```

Create backup from terminal:

```bash
python tools/backup.py
```

No paid AI API, hosting, database, storage, or authentication service is required for local/demo use.

---

## Stability Fixes Added

To avoid future mistakes/issues, the project now includes:

- No-cache headers for active development files
- Password hashing for Python backend signup/login
- Backward compatibility for old demo passwords
- `start_windows.bat`
- `start_mac_linux.sh`
- `MAINTENANCE_CHECKLIST.md`

Recommended run command:

```bash
python run_free_server.py
```

Windows users can double-click:

```text
start_windows.bat
```

Mac/Linux users can run:

```bash
./start_mac_linux.sh
```

---

## Latest UI/Feature Update

The project has been updated with the latest professional UI features:

- Premium FitForge AI SVG logo and app icon
- Animated loading screen
- Animated particle/aurora background
- Scroll reveal animations
- Improved dashboard tabs with full labels
- AI Coach Avatar daily mission card
- Animated circular progress rings
- Fitness Calendar tab
- Attractive food cards
- Before/After photo comparison slider
- Floating quick actions menu
- Dark, Light and Neon theme modes
- Transformation Stories section
- Improved chatbot response for questions like “what is my plan for today?”

The service worker cache has been updated to `fitforge-ai-v5` so the latest files load more reliably.
