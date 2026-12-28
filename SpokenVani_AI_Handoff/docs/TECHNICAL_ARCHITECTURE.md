# Technical Architecture & Implementation Guidance

## Recommended approach
For a maintainable product with a Django backend:
- Public website: React/Next.js or server-rendered framework for SEO; alternatively semantic HTML/CSS for a smaller first release.
- ERP and portals: React + TypeScript (or Vue 3 + TypeScript) with a reusable component system.
- Styling: custom CSS variables/design tokens; Tailwind or CSS Modules are both acceptable. Do not let a UI framework override the SpokenVani identity.
- Backend: Django + Django REST Framework.
- Database: PostgreSQL.
- Authentication: secure access/refresh token strategy or secure HttpOnly cookie session. Define CSRF/CORS policy deliberately.
- Media: S3-compatible object storage with signed upload/download URLs.
- Background jobs: Celery + Redis for reminders, email, reports and scheduled tasks.
- Realtime: WebSocket where genuinely required; managed video/WebRTC provider for live classes.
- Payments: reputable payment gateway with server-side order creation and signed webhook verification.
- Deployment: separate staging and production, HTTPS, monitoring, backups and CI/CD.

## Suggested app structure
`apps/marketing` — public website
`apps/erp` — authenticated Admin/Trainer workspaces
`apps/student` — student portal
`packages/ui` — shared design system/components
`packages/api` — typed API client, DTOs and error handling
`packages/config` — lint, TypeScript and shared config

Keep route groups/layouts separate even if deployed as one app.

## Suggested domains
- `spokenvani.com` — marketing website
- `app.spokenvani.com` — authenticated application
These are recommendations, not existing configured endpoints.

## Suggested route groups
Public: `/`, `/courses`, `/courses/:slug`, `/online-english-classes`, `/about`, `/trainers`, `/blogs`, `/blogs/:slug`, `/branches`, `/branches/:slug`, `/contact`, `/book-demo`.
ERP: `/app/login`, `/app/admin/*`, `/app/trainer/*`, `/app/accounting/*`.
Student: `/app/student/*`.

## API conventions
Use versioned REST endpoints under `/api/v1/`. Return consistent JSON, pagination metadata, validation errors and stable identifiers. Suggested resources:
- `/auth/login`, `/auth/refresh`, `/auth/logout`, `/auth/me`
- `/public/courses`, `/public/trainers`, `/public/branches`, `/public/blogs`, `/public/faqs`
- `/public/inquiries` (rate-limited, spam-protected)
- `/crm/leads`, `/crm/follow-ups`, `/crm/demos`
- `/students`, `/students/{id}`, `/students/{id}/enrollments`
- `/courses`, `/batches`, `/sessions`, `/attendance`
- `/invoices`, `/payments`, `/receipts`, `/refunds`
- `/trainers`, `/assignments`, `/feedback`
- `/cms/pages`, `/cms/blogs`, `/cms/testimonials`
- `/reports/*`, `/branches`, `/users`, `/roles`, `/audit-logs`

This is a proposed contract; agree exact schemas with backend implementation.

## Frontend engineering rules
- TypeScript strict mode.
- Reusable form, table, modal, badge, card, dropdown, toast, tabs, accordion and pagination components.
- Centralized API client with auth, timeout, cancellation, error mapping and refresh handling.
- Never store secrets in frontend bundles.
- Do not trust client-provided role, fee amount, payment status or attendance authorization.
- Validate forms on client for UX and server for correctness.
- Add unit tests for utilities and component behavior; integration tests for key flows; end-to-end tests for demo booking, login, lead conversion and fee payment.
- Use accessible labels and keyboard support.
- Provide `.env.example` only with placeholder values.
- Use migrations and seed data clearly labelled as demo data.

## Non-functional requirements
Performance: image optimization, lazy loading, code splitting, caching and sensible bundle sizes.
Security: HTTPS, CSRF/XSS protection, rate limiting, authorization, audit logs, secure file upload, webhook verification and backups.
SEO: server-rendered/indexable public pages, unique metadata, canonical URLs, sitemap, robots rules, structured data only where accurate.
Observability: structured logs, error monitoring, uptime monitoring and actionable alerts.
