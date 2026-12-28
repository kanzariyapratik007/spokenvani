# SpokenVani (`spokenvani.com`) — Website & Institute ERP

Complete Django + DRF platform for **SpokenVani**, built with the **Forest Green (`#123C36`), Mint (`#B9F3DC`), and Blue (`#3778D6`)** design system (`Manrope` + `Inter` + `DM Sans`) and the **Vani Voice Wave** motif.

- **Client Helpline / WhatsApp:** `+91 76809 27772` (`7680927772`)

## Quick Start

```powershell
# 1. Activate virtual environment
.\.venv\Scripts\Activate.ps1

# 2. Run database migrations
python manage.py migrate

# 3. Seed demo data (clearly labelled)
python manage.py seed_spokenvani

# 4. Run development server
python manage.py runserver
```

## Demo Login Accounts (`/app/login/`)
All demo accounts use password `Password123!` (change before production):
- **Admin ERP:** `admin` → `/app/admin/`
- **Counsellor CRM:** `counsellor` → `/app/admin/crm/`
- **Trainer Workspace:** `trainer` → `/app/trainer/`
- **Student Portal:** `student` → `/app/student/`

## Implemented Surfaces
1. **Public Website:** `/`, `/courses/`, `/courses/<slug>/`, `/online-english-classes/`, `/about/`, `/trainers/`, `/blogs/`, `/blogs/<slug>/`, `/branches/`, `/branches/<slug>/`, `/contact/`, `/book-demo/`, `/search/`, `/privacy-policy/`, `/terms-and-conditions/`, `/robots.txt`, `/sitemap.xml`
2. **Admin ERP:** `/app/admin/`, `/app/admin/crm/`, `/app/admin/demos/`, `/app/admin/students/`, `/app/admin/courses/`, `/app/admin/batches/`, `/app/admin/attendance/`, `/app/admin/fees/`, `/app/admin/cms/`, `/app/admin/reports/`, `/app/admin/settings/`
3. **Trainer Dashboard:** `/app/trainer/`, `/app/trainer/batches/`, `/app/trainer/attendance/<session_id>/`, `/app/trainer/homework/`
4. **Student Portal:** `/app/student/`, `/app/student/schedule/`, `/app/student/attendance/`, `/app/student/fees/`, `/app/student/assignments/`
5. **REST API (`/api/v1/`):** `/api/v1/public/courses/`, `/api/v1/public/inquiries/`, `/api/v1/analytics/event/`, `/api/v1/attendance/mark/`

## Verification
Run tests with:
```powershell
python manage.py test apps.portal
```
