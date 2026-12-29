# CUCEK Campus Connect — Pulincunnu, CUSAT

A student-centric web application and installable PWA built for **Cochin University College of Engineering Kuttanad (CUCEK)**, Pulincunnu, Kerala.

## Project Structure
- `backend/` — Modular Django 4.2 + Django REST Framework API (`accounts`, `hostels`, `marketplace`, `events`, `maps`, `recommendations`, `community`, `moderation`, `tests`)
- `frontend/` — Dark green & black React 18 SPA + Progressive Web App (`src/api`, `src/context`, `src/components`, `src/pages`, `src/styles`, `public/sw.js`)

## Key Features Implemented
- **Authentication & Accounts**: Email/username login, **Google / Gmail sign-in** (`/api/auth/google/`), multi-role registration, CUSAT student verification, password recovery, 5-attempt login lockout, session revocation (`token_version`), data JSON export, and account deletion/anonymization.
- **Hostel Hub**: Filter/sort Pulincunnu hostels, compare up to 3 side-by-side, submit reviews (with duplicate & self-review guards + single owner reply), send/answer enquiries, temporary room holds with configurable deposit, roommate finder, and maintenance tickets.
- **Campus Deals**: Buy, rent, lend, and exchange student items; image uploads (<=5 MB, <=6 images); private enquiries without exposing contacts publicly; 60-day listing expiry & renewal; prohibited-items policy; approved CUCEK meetup spots.
- **Campus Map & Local Discovery**: Interactive Leaflet OpenStreetMap (`9.46081, 76.438`, 5 km discovery radius) + CUCEK Campus Blueprint toggle, place reviews, active student offers, static Pulincunnu bus/SWTD ferry schedules (explicitly tagged non-live), canteen menu, and privacy-preserving partner analytics.
- **Events, Notices & Clubs**: Event filtering & RSVP, digital notice board for circulars & academics, and CUCEK clubs directory.
- **Community & AI**: Student forum, direct messaging with block/report, Lost & Found (contact hidden until claim accepted), shared rides (no fares handled), unified search, saved items & searches, explainable AI/ML recommendations with opt-out & sentiment themes, admin moderation & audit logs, and grounded AI Campus Assistant.

## Quick Start
### Backend
```bash
cd backend
python manage.py migrate
python manage.py populate_sample_data
python manage.py test tests -v 2
python manage.py runserver 8000
```
*(Uses SQLite by default for local development; set `USE_POSTGRES=True` with `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT` in `.env` for PostgreSQL.)*

### Frontend
```bash
cd frontend
npm install
npm start
```
