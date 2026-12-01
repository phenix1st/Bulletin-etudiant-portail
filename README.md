# Portail Académique Étudiant (Bulletin Étudiant)

A production-oriented Student Academic Portal built with **Next.js (App Router)**, **FastAPI**, **Firebase Realtime Database**, and **Playwright**.

## Architecture

- **Frontend**: Next.js, TypeScript, Tailwind CSS, React Hook Form, Zod (hosted on **Vercel**)
- **Backend**: Python FastAPI, Argon2id (`argon2-cffi`), HTTP-only cookie sessions, `pandas` / `openpyxl` / `xlrd`, Playwright Chromium PDF generation (hosted on **Render**)
- **Database**: **Firebase Realtime Database** accessed exclusively by the FastAPI backend via `firebase-admin` (direct client reads/writes denied in `database.rules.json`)

## Local Setup

### 1. Backend (`backend/`)
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\playwright.exe install chromium
```

Copy `.env.example` to `.env` and configure:
- `FIREBASE_DATABASE_URL`
- `FIREBASE_SERVICE_ACCOUNT_JSON` (path to your Firebase service account JSON)
- `SECRET_KEY`

Seed the initial administrator and start the API:
```powershell
.\.venv\Scripts\python.exe -m app.seed_admin
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

### 2. Frontend (`frontend/`)
```powershell
cd frontend
npm install
```

Copy `.env.example` to `.env.local` and start the dev server:
```powershell
npm run dev
```

## Testing

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest
```
