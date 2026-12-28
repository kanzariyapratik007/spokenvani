from datetime import timedelta
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone
from apps.academics.models import (
    Attendance, Batch, Course, CourseCategory,
    HomeworkAssignment, HomeworkSubmission, LessonPlan, Session,
)
from apps.cms.models import BlogPost, DynamicPage, FAQ, Testimonial, TrainerProfile
from apps.core.models import Branch, Notification, SiteSettings, UserProfile
from apps.crm.models import DemoBooking, FollowUp, Inquiry
from apps.students.models import Enrollment, Invoice, Payment, Student, StudentNote

User = get_user_model()


class Command(BaseCommand):
    help = 'Seeds SpokenVani with clearly labelled demo data and role accounts.'

    def handle(self, *args, **options):
        self.stdout.write('Seeding SpokenVani database...')

        # 1. Site Settings
        SiteSettings.objects.update_or_create(
            id=1,
            defaults={
                'brand_name': 'SpokenVani',
                'domain': 'spokenvani.com',
                'tagline': 'Your voice. Your confidence. Your future.',
                'primary_phone': '+91 76809 27772',
                'whatsapp_number': '917680927772',
                'primary_email': 'hello@spokenvani.com',
            },
        )

        # 2. Branches
        online_hq, _ = Branch.objects.update_or_create(
            slug='online-live-academy',
            defaults={
                'name': 'SpokenVani Live Online Academy',
                'city': 'Pan-India (Live Online)',
                'state': 'Online',
                'address': 'Live interactive Zoom / Google Meet classrooms accessible across India & globally.',
                'phone': '+91 76809 27772',
                'email': 'hello@spokenvani.com',
                'opening_hours': 'Mon–Sat · 7:00 AM – 10:00 PM IST',
                'facilities': ['Small 12-learner cohorts', '1-on-1 Pronunciation Labs', 'Session Recordings & Notes', 'Weekly Speaking Clubs'],
                'status': 'active',
                'is_primary': True,
            },
        )
        ahmedabad_branch, _ = Branch.objects.update_or_create(
            slug='ahmedabad-center',
            defaults={
                'name': 'SpokenVani Ahmedabad Center',
                'city': 'Ahmedabad',
                'state': 'Gujarat',
                'address': 'Navrangpura, Ahmedabad, Gujarat',
                'postal_code': '380009',
                'phone': '+91 76809 27772',
                'email': 'hello@spokenvani.com',
                'opening_hours': 'Mon–Sat · 8:00 AM – 8:00 PM',
                'facilities': ['Smart Speaking Studio', 'Group Discussion Lounge', 'Library & Audio Booths'],
                'status': 'active',
                'is_primary': False,
            },
        )

        # 3. Users & Roles
        def ensure_user(username, first_name, last_name, email, role, branch=None, password='Password123!'):
            user, created = User.objects.get_or_create(
                username=username,
                defaults={'first_name': first_name, 'last_name': last_name, 'email': email},
            )
            if created:
                user.set_password(password)
                if role == 'super_admin':
                    user.is_superuser = True
                    user.is_staff = True
                user.save()
            UserProfile.objects.update_or_create(
                user=user,
                defaults={'role': role, 'branch': branch, 'phone': '+91 76809 27772'},
            )
            return user

        admin_user = ensure_user('admin', 'Admin', 'SpokenVani', 'admin@spokenvani.com', 'super_admin', online_hq)
        counsellor_user = ensure_user('counsellor', 'Riya', 'Patel', 'counsellor@spokenvani.com', 'counsellor', online_hq)
        trainer_1 = ensure_user('trainer', 'Meera', 'Kulkarni', 'trainer@spokenvani.com', 'trainer', online_hq)
        trainer_2 = ensure_user('trainer2', 'Arjun', 'Shah', 'trainer2@spokenvani.com', 'trainer', ahmedabad_branch)
        student_user = ensure_user('student', 'Aarav', 'Patel', 'student@spokenvani.com', 'student', online_hq)

        # 4. Trainer Profiles (CMS)
        TrainerProfile.objects.update_or_create(
            display_name='Meera Kulkarni',
            defaults={
                'user': trainer_1,
                'specializations': 'Spoken English · Pronunciation & Fluency',
                'verified_experience': '7+ years',
                'bio': 'Specializes in helping hesitant speakers transition into natural, everyday English conversation through structured speaking drills.',
                'branch': online_hq,
                'avatar_color': '#315c4d',
                'display_order': 1,
                'status': 'published',
            },
        )
        TrainerProfile.objects.update_or_create(
            display_name='Arjun Shah',
            defaults={
                'user': trainer_2,
                'specializations': 'Business English · Executive Communication',
                'verified_experience': '9+ years',
                'bio': 'Coaches working professionals on boardroom presentations, client calls, persuasive emails, and leadership communication.',
                'branch': ahmedabad_branch,
                'avatar_color': '#41628c',
                'display_order': 2,
                'status': 'published',
            },
        )
        TrainerProfile.objects.update_or_create(
            display_name='Kavya Mehta',
            defaults={
                'specializations': 'Interview Skills · IELTS & Personality',
                'verified_experience': '6+ years',
                'bio': 'Focuses on mock interviews, structured storytelling (STAR method), body language, and IELTS speaking band improvement.',
                'branch': online_hq,
                'avatar_color': '#765c48',
                'display_order': 3,
                'status': 'published',
            },
        )

        # 5. Course Categories & 5 Core Courses
        cats = {
            'spoken': CourseCategory.objects.get_or_create(slug='spoken-english', defaults={'name': 'Spoken English', 'order': 1})[0],
            'professional': CourseCategory.objects.get_or_create(slug='professional', defaults={'name': 'Business & Corporate', 'order': 2})[0],
            'career': CourseCategory.objects.get_or_create(slug='career', defaults={'name': 'Interview & Career', 'order': 3})[0],
            'international': CourseCategory.objects.get_or_create(slug='international', defaults={'name': 'IELTS / PTE', 'order': 4})[0],
            'kids': CourseCategory.objects.get_or_create(slug='kids', defaults={'name': 'Kids Fluency', 'order': 5})[0],
        }

        course_specs = [
            {
                'slug': 'spoken-english',
                'category': cats['spoken'],
                'title': 'Spoken English Fluency',
                'summary': 'Build everyday fluency, practical vocabulary, and the confidence to speak naturally in daily life without translating in your head.',
                'audience': 'Beginners, Homemakers, College Students & Job Seekers',
                'level': 'beginner',
                'delivery_modes': ['Live Online', 'Offline Classroom', '1-on-1 Coaching'],
                'duration_label': '8 Weeks · 32 Live Sessions',
                'fee_amount': 8500,
                'card_theme': 'green',
                'display_order': 1,
                'outcomes': [
                    'Speak in complete, natural sentences without hesitation',
                    'Master everyday grammar in context (no rote memorization)',
                    'Improve pronunciation, clarity, and listening comprehension',
                    'Participate confidently in social and workplace conversations',
                ],
                'syllabus_modules': [
                    {'title': 'Module 1: Foundation & Thinking in English', 'topics': ['Breaking translation habits', 'Daily routine & storytelling', 'Core sentence patterns']},
                    {'title': 'Module 2: Practical Grammar in Action', 'topics': ['Tenses for real conversations', 'Questions & polite requests', 'Common Indian English fixes']},
                    {'title': 'Module 3: Fluency & Pronunciation Lab', 'topics': ['Voice modulation & stress', 'Listening drills', 'Roleplays: travel, shopping, dining']},
                    {'title': 'Module 4: Real-World Confidence', 'topics': ['Group discussions', 'Extempore speaking', 'Final fluency assessment']},
                ],
            },
            {
                'slug': 'business-communication',
                'category': cats['professional'],
                'title': 'Business Communication',
                'summary': 'Communicate clearly and persuasively in meetings, client presentations, emails, and leadership discussions.',
                'audience': 'Working Professionals, Managers & Entrepreneurs',
                'level': 'intermediate',
                'delivery_modes': ['Live Online', '1-on-1 Coaching'],
                'duration_label': '6 Weeks · 24 Live Sessions',
                'fee_amount': 12500,
                'card_theme': 'mint',
                'display_order': 2,
                'outcomes': [
                    'Lead meetings and client calls with executive presence',
                    'Write crisp, high-impact business emails and proposals',
                    'Handle difficult conversations and negotiations calmly',
                ],
                'syllabus_modules': [
                    {'title': 'Module 1: Executive Speaking & Meetings', 'topics': ['Structuring thoughts (PREP framework)', 'Active listening & interrupting politely']},
                    {'title': 'Module 2: Presentations & Storytelling', 'topics': ['Opening hooks', 'Explaining data clearly', 'Handling Q&A under pressure']},
                    {'title': 'Module 3: Workplace Writing & Etiquette', 'topics': ['Crisp email frameworks', 'Cross-cultural communication']},
                ],
            },
            {
                'slug': 'interview-preparation',
                'category': cats['career'],
                'title': 'Interview Preparation',
                'summary': 'Practice high-impact answers, body language, and mock interviews that move your career forward.',
                'audience': 'Final-Year Students, Freshers & Experienced Switchers',
                'level': 'intermediate',
                'delivery_modes': ['Live Online', 'Offline Classroom', '1-on-1 Coaching'],
                'duration_label': '4 Weeks · 16 Intensive Sessions',
                'fee_amount': 6500,
                'card_theme': 'blue',
                'display_order': 3,
                'outcomes': [
                    'Deliver a memorable "Tell me about yourself" pitch',
                    'Answer behavioral questions using the STAR framework',
                    'Overcome nervousness with 4+ recorded mock interviews',
                ],
                'syllabus_modules': [
                    {'title': 'Module 1: Personal Pitch & Resume Story', 'topics': ['60-second intro', 'Explaining career gaps & projects']},
                    {'title': 'Module 2: HR & Behavioral Mastery', 'topics': ['STAR method drills', 'Salary negotiation & smart questions']},
                    {'title': 'Module 3: Live Mock Interviews', 'topics': ['1-on-1 mock panels', 'Detailed feedback & body language']},
                ],
            },
            {
                'slug': 'ielts-pte',
                'category': cats['international'],
                'title': 'IELTS / PTE Mastery',
                'summary': 'Develop strong language fundamentals and structured exam strategies for Speaking, Writing, Reading, and Listening.',
                'audience': 'Study Abroad & PR Aspirants',
                'level': 'advanced',
                'delivery_modes': ['Live Online', 'Offline Classroom'],
                'duration_label': '8 Weeks · 40 Sessions + Mock Tests',
                'fee_amount': 14000,
                'card_theme': 'white',
                'display_order': 4,
                'outcomes': [
                    'Master Cue Card speaking & Part 3 abstract discussions',
                    'Write high-scoring Task 1 & Task 2 essays',
                    'Build time-management strategies with full-length mock tests',
                ],
                'syllabus_modules': [
                    {'title': 'Module 1: Listening & Reading Precision', 'topics': ['Skimming & scanning', 'Trap avoidance']},
                    {'title': 'Module 2: Academic & General Writing', 'topics': ['Cohesion & lexical resource', 'Essay structures']},
                    {'title': 'Module 3: Speaking Band Booster', 'topics': ['1-on-1 cue card drills', 'Fluency & coherence feedback']},
                ],
            },
            {
                'slug': 'kids-english-fluency',
                'category': cats['kids'],
                'title': 'Kids English Fluency',
                'summary': 'Encourage young learners (ages 7–14) to express themselves naturally through storytelling, phonics, and fun speaking activities.',
                'audience': 'School Students (Ages 7–14)',
                'level': 'beginner',
                'delivery_modes': ['Live Online', 'Offline Classroom'],
                'duration_label': '10 Weeks · 30 Interactive Sessions',
                'fee_amount': 7500,
                'card_theme': 'white',
                'display_order': 5,
                'outcomes': [
                    'Build reading habits and strong vocabulary',
                    'Speak confidently in school assemblies and group tasks',
                    'Improve pronunciation and creative storytelling',
                ],
                'syllabus_modules': [
                    {'title': 'Module 1: Phonics & Reading Joy', 'topics': ['Sound clarity', 'Expressive reading']},
                    {'title': 'Module 2: Storytelling & Show-and-Tell', 'topics': ['Picture narration', 'Everyday conversation games']},
                ],
            },
        ]

        courses_map = {}
        for spec in course_specs:
            c, _ = Course.objects.update_or_create(slug=spec['slug'], defaults=spec)
            courses_map[spec['slug']] = c

        # 6. Batches, Sessions, Students, Enrollments, Attendance, Invoices & Payments
        today = timezone.localdate()
        batch_1, _ = Batch.objects.update_or_create(
            batch_code='SV-SPK-EVE-01',
            defaults={
                'course': courses_map['spoken-english'],
                'branch': online_hq,
                'trainer': trainer_1,
                'mode': 'online',
                'capacity': 12,
                'schedule_summary': 'Mon–Fri · 7:30 PM – 8:30 PM IST',
                'start_date': today - timedelta(days=14),
                'end_date': today + timedelta(days=42),
                'room_or_link': 'https://meet.google.com/demo-spokenvani-room',
                'status': 'active',
            },
        )
        batch_2, _ = Batch.objects.update_or_create(
            batch_code='SV-BIZ-MORN-02',
            defaults={
                'course': courses_map['business-communication'],
                'branch': ahmedabad_branch,
                'trainer': trainer_2,
                'mode': 'offline',
                'capacity': 10,
                'schedule_summary': 'Tue, Thu, Sat · 8:00 AM – 9:30 AM',
                'start_date': today - timedelta(days=7),
                'end_date': today + timedelta(days=35),
                'room_or_link': 'Room 204, Navrangpura Center',
                'status': 'active',
            },
        )

        # Sessions (Today + Upcoming + Past)
        now = timezone.now()
        s_today, _ = Session.objects.get_or_create(
            batch=batch_1,
            topic='Everyday Conversation: Expressing Opinions Clearly',
            defaults={
                'starts_at': now.replace(hour=19, minute=30, second=0, microsecond=0),
                'ends_at': now.replace(hour=20, minute=30, second=0, microsecond=0),
                'room_or_meeting_reference': 'https://meet.google.com/demo-spokenvani-room',
                'status': 'scheduled',
            },
        )
        s_past, _ = Session.objects.get_or_create(
            batch=batch_1,
            topic='Breaking Translation Habits & Sentence Flow',
            defaults={
                'starts_at': (now - timedelta(days=2)).replace(hour=19, minute=30, second=0, microsecond=0),
                'ends_at': (now - timedelta(days=2)).replace(hour=20, minute=30, second=0, microsecond=0),
                'room_or_meeting_reference': 'https://meet.google.com/demo-spokenvani-room',
                'status': 'completed',
            },
        )
        Session.objects.get_or_create(
            batch=batch_1,
            topic='Workplace & Phone Call Roleplay Lab',
            defaults={
                'starts_at': (now + timedelta(days=2)).replace(hour=19, minute=30, second=0, microsecond=0),
                'ends_at': (now + timedelta(days=2)).replace(hour=20, minute=30, second=0, microsecond=0),
                'room_or_meeting_reference': 'https://meet.google.com/demo-spokenvani-room',
                'status': 'scheduled',
            },
        )

        # Student linked to 'student' login
        st1, _ = Student.objects.update_or_create(
            student_code='SV-2612-001',
            defaults={
                'user': student_user,
                'full_name': 'Aarav Patel',
                'phone': '+91 98765 00001',
                'email': 'student@spokenvani.com',
                'branch': online_hq,
                'current_level': 'Intermediate (B1)',
                'fluency_score': 78,
                'status': 'active',
            },
        )
        st2, _ = Student.objects.update_or_create(
            student_code='SV-2612-002',
            defaults={
                'full_name': 'Priya Sharma',
                'phone': '+91 98765 00002',
                'email': 'priya.sharma@spokenvani.com',
                'branch': online_hq,
                'current_level': 'Beginner (A2)',
                'fluency_score': 64,
                'status': 'active',
            },
        )

        enr1, _ = Enrollment.objects.get_or_create(
            student=st1,
            course=courses_map['spoken-english'],
            batch=batch_1,
            defaults={'agreed_fee': 8500, 'discount': 500, 'status': 'active'},
        )
        Enrollment.objects.get_or_create(
            student=st2,
            course=courses_map['spoken-english'],
            batch=batch_1,
            defaults={'agreed_fee': 8500, 'discount': 0, 'status': 'active'},
        )

        Attendance.objects.get_or_create(
            session=s_past,
            student=st1,
            defaults={'status': 'present', 'marked_by': trainer_1},
        )
        Attendance.objects.get_or_create(
            session=s_past,
            student=st2,
            defaults={'status': 'present', 'marked_by': trainer_1},
        )

        inv1, _ = Invoice.objects.get_or_create(
            invoice_number='INV-SV-1001',
            defaults={
                'student': st1,
                'enrollment': enr1,
                'total_amount': 8000,
                'due_date': today + timedelta(days=5),
                'status': 'partial',
            },
        )
        if not inv1.payments.exists():
            Payment.objects.create(
                invoice=inv1,
                amount=5000,
                method='upi',
                gateway_reference='UPI-DEMO-88421',
                receipt_number='SV-RCPT-DEMO01',
                recorded_by=admin_user,
            )

        # Lesson Plan & Homework
        LessonPlan.objects.get_or_create(
            batch=batch_1,
            session_number=1,
            defaults={
                'title': 'Think Directly in English',
                'objectives': 'Replace mental translation with 5 core sentence starters.',
                'speaking_prompt': 'Describe your morning routine in 60 seconds without pausing.',
                'planned_date': today,
            },
        )
        hw1, _ = HomeworkAssignment.objects.get_or_create(
            batch=batch_1,
            title='60-Second Self Introduction Script & Practice',
            defaults={
                'instructions': 'Write a crisp 6-sentence introduction about your work/studies and goals, and practice reading it aloud 5 times.',
                'due_date': today + timedelta(days=3),
                'created_by': trainer_1,
            },
        )
        HomeworkSubmission.objects.get_or_create(
            assignment=hw1,
            student=st1,
            defaults={
                'response_text': 'Hello! I am Aarav, a software graduate from Ahmedabad. I am sharpening my spoken English for client presentations and interviews.',
                'trainer_feedback': 'Great structure and clear goal! Work slightly on pacing between sentences.',
                'fluency_score': 82,
                'status': 'reviewed',
            },
        )

        # 7. CRM Inquiries & Demo Bookings
        inq1, _ = Inquiry.objects.get_or_create(
            phone='+91 98250 11101',
            defaults={
                'name': 'Rohan Mehta',
                'email': 'rohan.mehta@example.com',
                'course': courses_map['business-communication'],
                'preferred_mode': 'online',
                'preferred_time': 'Evening (7 PM – 9 PM)',
                'branch': online_hq,
                'status': 'demo_scheduled',
                'owner': counsellor_user,
                'notes': 'Looking to improve client presentation fluency.',
            },
        )
        Inquiry.objects.get_or_create(
            phone='+91 98250 11102',
            defaults={
                'name': 'Neha Joshi',
                'course': courses_map['interview-preparation'],
                'preferred_mode': 'offline',
                'preferred_time': 'Morning (9 AM – 11 AM)',
                'branch': ahmedabad_branch,
                'status': 'new',
                'owner': counsellor_user,
            },
        )
        DemoBooking.objects.get_or_create(
            inquiry=inq1,
            defaults={
                'trainer': trainer_1,
                'branch': online_hq,
                'mode': 'online',
                'scheduled_at': now + timedelta(days=1, hours=2),
                'meeting_or_room': 'https://meet.google.com/demo-trial-1',
                'status': 'scheduled',
            },
        )
        FollowUp.objects.get_or_create(
            inquiry=inq1,
            defaults={
                'author': counsellor_user,
                'channel': 'call',
                'outcome': 'Spoke with Rohan; prefers evening live online trial.',
            },
        )

        # 8. FAQs, Testimonials, Blogs, Legal Pages
        faqs = [
            ('Do you offer both online and offline classes?', 'Yes! SpokenVani supports Live Online classes across India and In-Person Classroom batches at active centers. You can choose the mode that fits your schedule.'),
            ('Can complete beginners join Spoken English classes?', 'Absolutely. Every learner begins with a friendly level discovery call so you start in a supportive, comfortable group at your pace.'),
            ('How can I choose the right course for my goals?', 'Use our quick level finder or book a free 20-minute demo session. Our counsellor will recommend the best path based on your goals and schedule.'),
            ('What happens in the free demo class?', 'You experience a live mini-session, get a friendly speaking assessment, and receive a personalized roadmap with batch timing options.'),
            ('Do you provide a course completion certificate?', 'Yes, learners who complete their enrolled program and assessments receive a SpokenVani completion certificate.'),
        ]
        for idx, (q, a) in enumerate(faqs, 1):
            FAQ.objects.get_or_create(question=q, defaults={'answer': a, 'order': idx, 'is_published': True})

        Testimonial.objects.get_or_create(
            student_display_name='Riya Desai',
            defaults={
                'course': courses_map['spoken-english'],
                'quote': 'I used to hesitate before speaking in meetings. Within 6 weeks of daily speaking practice at SpokenVani, I now speak naturally and confidently.',
                'source_label': 'Spoken English Fluency',
                'rating': 5,
                'verified': True,
                'is_published': True,
            },
        )
        Testimonial.objects.get_or_create(
            student_display_name='Ankit Verma',
            defaults={
                'course': courses_map['business-communication'],
                'quote': 'The small-group sessions and trainer feedback helped me clear my job interview and lead client calls without nervousness.',
                'source_label': 'Business Communication',
                'rating': 5,
                'verified': True,
                'is_published': True,
            },
        )

        blogs = [
            ('online-english-speaking-classes-in-india-guide', 'Online English Speaking Classes in India: Complete Guide to Fluency, Batches & Practice', 'Fluency Tips', 6, True,
             'Everything you need to know about joining live Online English Speaking Classes in India — small cohorts, breakout speaking practice, and daily fluency habits.'),
            ('best-online-spoken-english-classes-in-india-for-beginners', 'Best Online Spoken English Classes in India for Beginners (2026 Guide)', 'Fluency Tips', 6, False,
             'Starting from zero? Learn how SpokenVani Online Spoken English Classes in India help beginners speak natural sentences without fear or grammar overload.'),
            ('online-spoken-english-classes-in-india-for-working-professionals', 'Online Spoken English Classes in India for Working Professionals & Managers', 'Business English', 5, False,
             'Flexible morning and evening Online Spoken English Classes in India designed to improve meeting fluency, client calls, and presentations.'),
            ('how-breakout-rooms-improve-online-spoken-english-in-india', 'How Pair Breakout Rooms Make Online Spoken English Classes in India 3x Faster', 'Fluency Tips', 5, False,
             'Why passive video lectures fail and how SpokenVani breakout speaking rooms give every learner 20+ minutes of real conversation practice daily.'),
            ('online-spoken-english-classes-in-india-fees-and-batch-timings', 'Online Spoken English Classes in India: Fees, Batch Timings & Syllabus Breakdown', 'Fluency Tips', 5, False,
             'Compare SpokenVani Online Spoken English Classes in India fees, morning/evening IST batch schedules, and week-by-week speaking modules.'),
            ('online-spoken-english-classes-in-gujarat-and-india', 'Online Spoken English Classes in Gujarat & Across India: Learn Live from Home', 'Fluency Tips', 5, False,
             'From Ahmedabad, Surat, Vadodara, and Rajkot to Mumbai and Delhi — join live Online Spoken English Classes in India with expert trainers.'),
            ('online-spoken-english-classes-in-india-for-job-interviews', 'How Online Spoken English Classes in India Help You Crack Job Interviews', 'Interview Prep', 6, False,
             'Build confident HR and technical interview answers with live mock sessions inside SpokenVani Online Spoken English Classes in India.'),
            ('how-to-stop-translating-in-your-head', 'How to Stop Translating in Your Head When Speaking English', 'Fluency Tips', 5, False,
             'Practical daily micro-habits to start thinking directly in English without pausing to translate word-for-word.'),
            ('5-frameworks-for-confident-job-interviews', '5 Simple Frameworks for Confident Job Interviews in English', 'Interview Prep', 6, False,
             'Structure your answers clearly using PREP and STAR so interviewers remember your clarity and confidence.'),
            ('business-english-phrases-for-meetings', '12 Polite & Confident Phrases for Client Meetings', 'Business English', 4, False,
             'Upgrade everyday meeting phrases to sound calm, professional, and collaborative on global calls.'),
            ('30-day-daily-english-speaking-routine', 'A Practical 20-Minute Daily English Speaking Routine at Home', 'Fluency Tips', 5, False,
             'Build unstoppable speaking momentum with a simple 20-minute mirror, audio, and shadowing routine.'),
            ('tell-me-about-yourself-perfect-answer', 'How to Answer "Tell Me About Yourself" Without Sounding Rehearsed', 'Interview Prep', 5, False,
             'Craft a crisp 60-second career story that connects your background, strengths, and role fit naturally.'),
            ('common-indian-english-grammar-mistakes', '10 Common Everyday English Mistakes & How to Fix Them Naturally', 'Grammar & Pronunciation', 6, False,
             'Fix subtle habits like "revert back", "myself Rahul", and tense slips with easy everyday replacements.'),
            ('ielts-speaking-part-2-cue-card-strategy', 'IELTS Speaking Part 2: How to Speak Smoothly for 2 Full Minutes', 'IELTS & PTE', 7, False,
             'Never run out of ideas on your IELTS cue card using the 4-corner storytelling structure.'),
            ('how-to-write-crisp-workplace-emails', 'How to Write Clear, Polite Business Emails in Under 5 Minutes', 'Business English', 5, False,
             'Stop overthinking email openings and sign-offs with proven templates for updates, requests, and follow-ups.'),
            ('overcoming-fear-of-speaking-in-public', 'How to Overcome the Fear of Making Mistakes When Speaking English', 'Fluency Tips', 5, False,
             'Why perfectionism blocks fluency and how small supportive group practice rewires your confidence.'),
            ('pronunciation-clarity-for-indian-speakers', '5 Pronunciation Habits That Instantly Make Your English Clearer', 'Grammar & Pronunciation', 6, False,
             'Master word stress, V vs W sounds, and natural pacing so global listeners understand you effortlessly.'),
            ('star-method-behavioral-interview-guide', 'Mastering Behavioral Interviews Using the STAR Method', 'Interview Prep', 6, False,
             'Turn past college or workplace projects into compelling Situation-Task-Action-Result interview answers.'),
            ('small-talk-starters-for-networking', 'Easy Small Talk Starters for Office & Networking Events', 'Business English', 4, False,
             'Start natural conversations with colleagues, clients, and managers without awkward silences.'),
            ('helping-kids-love-english-reading', 'How Parents Can Help Kids Build Natural English Fluency at Home', 'Kids Fluency', 5, False,
             'Fun, screen-light storytelling and read-aloud games that make children excited to speak English.'),
            ('pte-speaking-read-aloud-tips', 'PTE Speaking: Improving Fluency & Oral Pronunciation Scores', 'IELTS & PTE', 6, False,
             'Learn how rhythm, natural phrasing, and steady breath control boost your PTE speaking accuracy.'),
            ('polite-ways-to-disagree-in-meetings', 'How to Disagree Politely and Professionally in English', 'Business English', 4, False,
             'Share an alternate viewpoint in team discussions while keeping collaboration warm and respectful.'),
            ('active-listening-for-better-speaking', 'Why Better Listening Is the Secret Shortcut to Fluent Speaking', 'Fluency Tips', 5, False,
             'Train your ear with 10-minute podcast shadowing to absorb natural sentence rhythm and intonation.'),
            ('salary-negotiation-english-scripts', 'Confident English Phrases for Salary & Offer Discussions', 'Interview Prep', 5, False,
             'Discuss compensation calmly and professionally using clear, value-focused language.'),
            ('prepositions-made-simple-in-on-at', 'In, On, or At? Master Everyday Prepositions Without Rules', 'Grammar & Pronunciation', 4, False,
             'A visual, memory-friendly guide to using time and place prepositions accurately in speech.'),
            ('kids-phonics-and-storytelling-benefits', 'Why Storytelling Builds Faster English Confidence in Ages 7–14', 'Kids Fluency', 5, False,
             'How guided show-and-tell activities help school students overcome stage fright early.'),
            ('ielts-writing-task-2-structure', 'IELTS Writing Task 2: A Clean 4-Paragraph Blueprint', 'IELTS & PTE', 7, False,
             'Organize your opinion and discussion essays with clear topic sentences and cohesive linking.'),
            ('phone-and-video-call-english-etiquette', 'Sounding Clear and Confident on Client Phone & Zoom Calls', 'Business English', 5, False,
             'Handle poor audio, ask for clarification politely, and wrap up online meetings with clear action items.'),
            ('phrasal-verbs-for-daily-conversations', '15 Essential Phrasal Verbs Used in Everyday English', 'Fluency Tips', 5, False,
             'Use natural expressions like "figure out", "follow up", and "catch up" smoothly in daily speech.'),
            ('group-discussion-tips-for-campus-placements', 'How to Stand Out in Campus Placement Group Discussions', 'Interview Prep', 6, False,
             'Open strong, summarize key points, and invite quieter teammates to score high in GD rounds.'),
            ('modal-verbs-polite-requests-english', 'Could, Would, or Might? Sounding Polite in Everyday Requests', 'Grammar & Pronunciation', 4, False,
             'Small shifts in modal verbs that make your requests sound warm, polished, and respectful.'),
            ('building-vocabulary-without-flashcards', 'How to Remember New English Words and Actually Use Them', 'Fluency Tips', 5, False,
             'Stop memorizing word lists — learn the 3-sentence context rule to make new vocabulary stick.'),
        ]
        themes = ['forest', 'mint', 'blue', 'sage']
        for idx, (slug, title, cat, mins, feat, excerpt) in enumerate(blogs):
            BlogPost.objects.update_or_create(
                slug=slug,
                defaults={
                    'title': title,
                    'category': cat,
                    'banner_theme': themes[idx % len(themes)],
                    'excerpt': excerpt,
                    'content': (
                        f"{excerpt}\n\n"
                        "1. Focus on clarity before complexity.\n"
                        "Many learners pause mid-sentence because they search for rare words. Start with clear, natural 7–10 word sentences that express your exact thought.\n\n"
                        "2. Practice aloud every single day.\n"
                        "Silent reading improves recognition, but speaking aloud trains your pronunciation, breath control, and real-time recall.\n\n"
                        "3. Apply it in a live conversation.\n"
                        "At SpokenVani, every concept is practiced immediately in guided roleplays and small-group speaking rooms so confidence becomes automatic."
                    ),
                    'reading_time_mins': mins,
                    'is_featured': feat,
                    'status': 'published',
                },
            )

        DynamicPage.objects.get_or_create(
            slug='privacy-policy',
            defaults={
                'title': 'Privacy Policy',
                'body': 'SpokenVani respects your privacy. Contact details submitted through our demo booking or enquiry forms are used solely to schedule your trial session and share course information. We never sell learner data.',
            },
        )
        DynamicPage.objects.get_or_create(
            slug='terms-and-conditions',
            defaults={
                'title': 'Terms & Conditions',
                'body': 'Enrollment in SpokenVani online or offline batches is subject to batch availability and agreed fee schedules. Please contact +91 76809 27772 for support or schedule changes.',
            },
        )

        Notification.objects.get_or_create(
            user=admin_user,
            title='SpokenVani Platform Ready',
            defaults={'message': 'Demo seed data loaded. Replace placeholder trainer profiles and testimonials before launch.'},
        )

        self.stdout.write(self.style.SUCCESS('SpokenVani seeded successfully!'))
