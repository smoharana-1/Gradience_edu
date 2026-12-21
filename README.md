# Gradience Edu – Odisha to Italy Student Admission & CRM Platform

**Gradience Edu** is a centralized CRM and student admission platform helping students from **Odisha, India** apply to public and partner universities in **Italy** across three role-based dashboards: **Admin**, **Counsellor**, and **Student**.

## Tech Stack
- **Frontend & API Backend**: Next.js (App Router + Node.js API Routes), TypeScript, Tailwind CSS
- **Database**: MySQL 8.0 (`mysql2/promise`)
- **Authentication & Security**: `jose` JWT + `httpOnly` cookie & Bearer auth, `bcryptjs` password hashing, rate limiting, role-based access, Student & Counsellor approval gate, validated document uploads
- **Analytics**: Chart.js (`chart.js` / `react-chartjs-2`)

## Quick Start (Single Terminal Setup)

### 1. Configure MySQL in `frontend/.env.local`
Open `frontend/.env.local` and set your local MySQL 8.0 `MYSQL_PASSWORD` (and `MYSQL_USER` if not `root`).

### 2. Initialize MySQL Schema & Seed Odisha → Italy Demo Data
```powershell
cd frontend
npm run db:init
```

### 3. Start the Application
```powershell
npm run dev
```
Open **http://localhost:3000** in your browser.

### Demo Accounts (`npm run db:init`)
- **Admin**: `admin@gradienceedu.com` / `Admin@123`
- **Approved Counsellor**: `counsellor@gradienceedu.com` / `Counsellor@123`
- **Pending Counsellor** (to test Admin approval): `counsellor.pending@gradienceedu.com` / `Counsellor@123`
- **Approved Student**: `student@gradienceedu.com` / `Student@123`
- **Pending Student** (to test Admin approval): `student.pending@gradienceedu.com` / `Student@123`
