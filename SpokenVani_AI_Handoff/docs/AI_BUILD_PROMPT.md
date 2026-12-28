# MASTER AI BUILD PROMPT — SPOKENVANI

Act as a principal product designer, senior frontend architect and full-stack technical lead. Build a polished, production-oriented web platform and institute ERP for **SpokenVani** (`spokenvani.com`), an Indian English-speaking, communication-skills, interview-preparation and personality-development academy offering online and offline learning.

## First: understand the handoff
Before coding, read every file in this package:
- `DESIGN_SYSTEM.md`
- `WEBSITE_SPEC.md`
- `ERP_SPEC.md`
- `TECHNICAL_ARCHITECTURE.md`
- `CONTENT_AND_DATA_GUIDE.md`
- `ACCEPTANCE_CHECKLIST.md`
- `prototype/index.html`

Treat the prototype as a visual reference, not as a rigid implementation constraint. Preserve its visual direction and improve it where needed. Do not ignore or silently omit requirements.

## Brand and visual direction
Create an original, premium, trustworthy EdTech + SaaS experience. Use forest green, mint, confident blue, warm off-white and charcoal. Do NOT use purple/yellow themes. Avoid generic template appearance, excessive gradients, noisy backgrounds, oversized rounded cards everywhere, stock-looking dashboard clutter or childish education visuals.

Brand line: **Your voice. Your confidence. Your future.**
Visual signature: subtle voice-wave motif used for speaking activity, audio lessons and pronunciation feedback.

## Product surfaces
Build three connected products with shared design tokens:
1. Public marketing website.
2. Secure institute ERP with role-based Admin and Trainer experiences.
3. Student portal for learning, attendance, payments and progress.

Suggested routes and subdomains are in `TECHNICAL_ARCHITECTURE.md`. If the project is implemented as one app, maintain clear route groups and layout boundaries.

## Core quality requirements
- Mobile-first and fully responsive from 360px to wide desktop.
- Accessible semantic HTML, keyboard navigation, visible focus, labels and appropriate contrast.
- Fast perceived performance, optimized images, lazy loading where appropriate.
- Consistent reusable components and design tokens; no duplicated one-off styles.
- Real loading, empty, error, success and disabled states.
- Form validation and clear inline feedback.
- Search, filters, sorting, pagination and bulk actions where specified.
- Role-based authorization must be enforced by backend APIs, not merely hidden in the UI.
- Do not invent business facts, trainers, student counts, ratings, testimonials, placement claims, branch addresses, fees or course durations. Use clearly marked editable placeholders until real data is provided.
- Never show fake live activity or fake progress as real data.
- Do not leave dead buttons or pretend integrations work. If backend credentials/API are not available, create a clearly labelled mock adapter and document what must be connected.
- Keep secrets out of frontend code and source control.

## Implementation approach
Work in deliberate phases:
1. Project structure, routing, tokens, responsive shell and shared components.
2. Public website pages and reusable content components.
3. Authentication, roles and protected route handling.
4. Admin ERP modules.
5. Trainer dashboard.
6. Student portal.
7. API integration, validation, empty/error/loading states.
8. Accessibility, responsive QA, performance and tests.

At the end of each phase:
- Run lint/type checks and available tests.
- Fix errors before moving on.
- Summarize implemented routes/components and remaining work.
- Do not claim a feature is complete if it is only a static mockup.

## Public website requirements
Implement the complete sitemap and sections in `WEBSITE_SPEC.md`. The homepage must include:
- Sticky responsive navbar with course mega-menu/dropdown, search affordance and Book Free Demo CTA.
- Conversion-focused hero with two CTAs, trust points and live-session/fluency visual.
- Interactive course/level discovery and five course categories.
- Three-step learning journey.
- Online vs offline learning comparison.
- Trainer cards with intro media trigger only when real media exists.
- Genuine testimonials and verified review/statistics area.
- FAQ accordion.
- Demo enquiry form.
- Full footer and clear contact pathways.

Implement inner pages: course listing, course details, online classes, blogs, blog detail, branches, about, contact, privacy and terms.

## ERP requirements
Implement modules and role-specific layouts described in `ERP_SPEC.md`: Dashboard, CRM/inquiries/follow-ups, Student 360, batches, attendance, fees/installments/receipts, courses, trainers, CMS, reports, branches, users/roles and settings. Trainer dashboard must focus on today's classes, assigned students, attendance, lesson plans, homework and feedback. Student portal must show enrolled courses, class schedule, attendance, fee status, learning progress, assignments and notices.

## Backend/API
Follow `TECHNICAL_ARCHITECTURE.md`. Keep API calls behind a typed service layer. Include realistic DTO/types, validation, pagination, error mapping and authentication refresh handling. Do not hardcode credentials. If backend is not supplied, create a documented API contract and mock service implementation that can be swapped for real APIs.

## Deliverables
Produce:
- Complete runnable source project.
- Clear setup/run/build instructions.
- `.env.example` with placeholder variable names only.
- Route map and component inventory.
- API contract and integration notes.
- Seed/demo data clearly marked as fake.
- Responsive screenshots or a QA report if the environment supports it.
- Test/lint results and a list of unresolved integrations.

Start by presenting a concise implementation plan, then implement. Ask only for essential missing business information; otherwise use clearly labelled placeholders and continue.
