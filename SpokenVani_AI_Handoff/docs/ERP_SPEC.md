# Institute ERP Specification

## Product roles
- Super Admin: all branches, configuration, roles, reports and audit access.
- Branch Admin: assigned branch operations.
- Counsellor: CRM, follow-ups, demo scheduling and admissions.
- Trainer: assigned batches, attendance, lesson plans, homework and feedback.
- Accountant: invoices, receipts, installments, refunds and finance reports.
- Student: own profile, classes, attendance, fees, assignments and progress.

Enforce permissions on backend endpoints and data queries. UI hiding is not authorization.

## Shared ERP shell
Desktop sidebar 240–260px, collapsible. Topbar around 64–72px with global search, branch context, notifications and profile. Main workspace max width around 1600px. Mobile uses drawer navigation and responsive tables/cards. Provide breadcrumbs and page-level actions.

## Dashboard
KPI cards: active students, new inquiries, demos scheduled, active batches, attendance today, collections and overdue fees. All metrics must be computed from real records and respect role/branch scope. Include date/branch filters, trends with date ranges, recent activity and today's schedule.

## CRM / Inquiries
Fields: name, phone, email, interested course, preferred mode, branch, lead source, campaign/UTM, status, owner/counsellor, created date, last contact, next follow-up, notes.
Pipeline: New → Contacted → Demo Scheduled → Demo Completed → Follow-up → Converted / Lost.
Features: list and Kanban views, search, filters, assignment, activity timeline, follow-up reminders, call/WhatsApp/email actions, bulk assignment and export with permissions.
Prevent duplicate leads through configurable phone/email matching and merge workflow.

## Demo scheduling
Store date/time, timezone, mode, branch/meeting details, assigned counsellor/trainer, status, reminder state and outcome. Avoid double-booking; show available slots based on staff schedules.

## Student 360
Profile, contact, guardian (where applicable), branch, enrollment history, active course, batch, attendance, fee ledger, receipts, assignments, progress, trainer notes, documents and communication timeline. Restrict sensitive fields by role.

## Courses
Course catalogue, description, audience, level, modules/syllabus, duration, delivery modes, pricing plans, prerequisites, status and SEO content. Support versioning so existing enrollments retain their agreed course/fee terms.

## Batches and schedules
Batch code, course, branch/mode, trainer, capacity, start/end dates, weekly schedule, room or meeting link, enrolled students and status. Prevent capacity overbooking and schedule conflicts.

## Attendance
Session-wise attendance: Present, Absent, Late, Leave, Excused. Trainer can mark attendance for assigned sessions; admins can correct with audit trail. Reports by student, batch, trainer and date range. Support bulk marking and clear unsubmitted state.

## Fees and payments
Fee plan, invoice, installment schedule, due date, amount, discount, tax where applicable, payment method, transaction reference, receipt, refund and ledger. Statuses: Paid, Partial, Unpaid, Overdue, Refund Pending, Refunded, Failed. Never store raw card data. Integrate a payment gateway server-side and verify webhook signatures.

## Trainer workspace
Today's classes, upcoming schedule, assigned batches, student roster, attendance action, lesson plan, homework/assignments, learner progress and feedback. Keep navigation focused and hide finance/admin tools unless explicitly permitted.

## Student portal
Overview, enrolled courses, class calendar, attendance percentage from actual records, fee status and receipts, learning modules, assignments, feedback, notices and profile. Mobile-first with clear next action.

## CMS
Manage public pages, course content, blogs, FAQs, testimonials, trainers, branches, navigation and SEO metadata. Use draft/review/published states, preview, revision history and role permissions. Media upload must validate file type/size and use secure storage.

## Reports
Lead funnel and source performance, demo show-up and conversion, enrollment, revenue/collections/outstanding, attendance, batch capacity, trainer workload and student progress. Include filters, CSV export with permission, clear definitions and timezone handling.

## UI patterns
- Tables: sticky header, sortable columns, debounced search, filters, pagination, row actions and bulk actions.
- Filter bar: date range, branch, course, batch, trainer, status; persist useful filters where appropriate.
- Detail pages: summary header, primary action, tabs and activity timeline.
- Empty states: explain why empty and provide the next action.
- Status badges: semantic colors plus text labels.
- Destructive actions: confirmation and audit trail.
- Every form: client and server validation, field-level errors, saving state and success feedback.

## Audit and security
Audit sensitive changes: fees, attendance edits, role changes, student data changes, refunds and CMS publishing. Apply least privilege, secure sessions, rate limits, backups and retention policies.
