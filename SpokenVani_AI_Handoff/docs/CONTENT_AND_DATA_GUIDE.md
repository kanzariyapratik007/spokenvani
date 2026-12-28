# Content, Data and Placeholder Guide

## Content rules
Do not invent:
- Trainer names, photographs, qualifications or experience.
- Student testimonials, ratings, placement claims or success percentages.
- Number of learners, branches, batches or years in operation.
- Fees, discounts, course duration, schedules or certificates.
- Phone numbers, email addresses, WhatsApp links or branch addresses.

Use visible CMS placeholders such as `[Add verified trainer name]` during development. Remove placeholder copy before public launch.

## Suggested core entities
### Course
`id, slug, title, summary, audience, level, delivery_modes[], duration_label, fee_plan_id, syllabus_modules[], outcomes[], prerequisites[], status, seo_title, seo_description`

### Trainer
`id, name, photo_url, qualifications, verified_experience, specializations[], bio, intro_media_url, branch_ids[], availability, status`

### Branch
`id, slug, name, address, city, state, postal_code, geo_coordinates, phone, email, opening_hours, facilities[], course_ids[], status`

### Inquiry / Lead
`id, name, phone, email, course_id, preferred_mode, branch_id, source, utm_source, utm_medium, utm_campaign, status, owner_id, last_contact_at, next_follow_up_at, notes, consent_at, created_at`

### Student
`id, student_code, name, contact_details, guardian_details, branch_id, status, created_at`

### Enrollment
`id, student_id, course_id, batch_id, agreed_fee, discount, start_date, end_date, status, terms_snapshot`

### Batch / Session
`id, batch_code, course_id, trainer_id, branch_id, mode, capacity, schedule, start_date, end_date, status`
Session: `id, batch_id, starts_at, ends_at, topic, room_or_meeting_reference, status`

### Attendance
`id, session_id, student_id, status, marked_by, marked_at, correction_reason`

### Invoice / Payment
Invoice: `id, student_id, enrollment_id, invoice_number, total, due_date, status`
Payment: `id, invoice_id, amount, method, gateway_reference, status, paid_at, receipt_url`
Never persist raw card number/CVV.

### Testimonial
`id, student_display_name, course_id, quote, media_url, consent_reference, source_url, verified, published_at`

## Demo form requirements
Required: name, mobile number, course interest, consent. Optional: email, preferred mode, preferred time, branch. Validate Indian mobile numbers appropriately but do not reject legitimate international formats if international learners are supported. Protect public endpoint with rate limiting and spam controls. Return a clear success state and create a CRM lead.

## Analytics events
`page_view`, `course_view`, `course_cta_click`, `demo_form_start`, `demo_form_submit`, `phone_click`, `whatsapp_click`. Include UTM fields where consent and policy allow.
