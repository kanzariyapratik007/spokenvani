import csv
import uuid
from datetime import timedelta
from django.contrib import messages
from django.contrib.auth import get_user_model, update_session_auth_hash
from django.core.paginator import Paginator
from django.db.models import Q, Sum
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from apps.academics.models import Attendance, Batch, Course, CourseCategory, Session
from apps.cms.models import BlogPost, ContactMessage, FAQ, Testimonial, TrainerProfile
from apps.core.models import AuditLog, Branch, SiteSettings, UserProfile
from apps.core.permissions import get_user_role, log_audit, role_required
from apps.crm.models import DemoBooking, FollowUp, Inquiry
from apps.students.models import Enrollment, Invoice, Payment, Student, StudentNote

User = get_user_model()


def _scoped_branch(request):
    role = get_user_role(request.user)
    if role == 'branch_admin' and hasattr(request.user, 'profile') and request.user.profile.branch:
        return request.user.profile.branch
    branch_id = request.GET.get('branch')
    if branch_id:
        return Branch.objects.filter(id=branch_id).first()
    return None


@role_required('super_admin', 'branch_admin', 'counsellor', 'accountant')
def admin_dashboard_view(request):
    branch = _scoped_branch(request)
    today = timezone.localdate()

    students_qs = Student.objects.filter(status='active')
    inquiries_qs = Inquiry.objects.all()
    demos_qs = DemoBooking.objects.filter(status='scheduled', scheduled_at__date__gte=today)
    batches_qs = Batch.objects.filter(status='active')
    invoices_qs = Invoice.objects.all()
    payments_qs = Payment.objects.filter(status='paid')
    sessions_today = Session.objects.filter(starts_at__date=today).select_related('batch', 'batch__course', 'batch__trainer')

    if branch:
        students_qs = students_qs.filter(branch=branch)
        inquiries_qs = inquiries_qs.filter(branch=branch)
        demos_qs = demos_qs.filter(branch=branch)
        batches_qs = batches_qs.filter(branch=branch)
        invoices_qs = invoices_qs.filter(student__branch=branch)
        payments_qs = payments_qs.filter(invoice__student__branch=branch)
        sessions_today = sessions_today.filter(batch__branch=branch)

    total_collections = payments_qs.aggregate(total=Sum('amount'))['total'] or 0
    overdue_invoices = invoices_qs.filter(status__in=['overdue', 'unpaid', 'partial'])
    overdue_amount = sum(inv.balance_due for inv in overdue_invoices)

    att_today = Attendance.objects.filter(session__starts_at__date=today)
    att_total = att_today.count()
    att_present = att_today.filter(status__in=['present', 'late']).count()
    att_pct = round((att_present / att_total) * 100) if att_total else 0

    pipeline_counts = [
        {'key': key, 'label': label, 'count': inquiries_qs.filter(status=key).count()}
        for key, label in Inquiry.STATUS_CHOICES
    ]

    return render(request, 'erp/admin/dashboard.html', {
        'active_nav': 'dashboard',
        'selected_branch': branch,
        'branches': Branch.objects.filter(status='active'),
        'kpi': {
            'active_students': students_qs.count(),
            'new_inquiries': inquiries_qs.filter(status='new').count(),
            'total_inquiries': inquiries_qs.count(),
            'demos_scheduled': demos_qs.count(),
            'active_batches': batches_qs.count(),
            'attendance_pct': att_pct,
            'collections': total_collections,
            'overdue_amount': overdue_amount,
        },
        'pipeline_counts': pipeline_counts,
        'recent_inquiries': inquiries_qs.select_related('course', 'branch')[:6],
        'sessions_today': sessions_today[:6],
        'recent_audits': AuditLog.objects.select_related('actor')[:6],
    })


@role_required('super_admin', 'branch_admin', 'counsellor')
def crm_list_view(request):
    qs = Inquiry.objects.select_related('course', 'branch', 'owner')
    branch = _scoped_branch(request)
    if branch:
        qs = qs.filter(branch=branch)

    q = request.GET.get('q', '').strip()
    status_filter = request.GET.get('status', '').strip()
    view_mode = request.GET.get('view', 'list')

    if q:
        qs = qs.filter(Q(name__icontains=q) | Q(phone__icontains=q) | Q(email__icontains=q))
    if status_filter:
        qs = qs.filter(status=status_filter)

    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'create_lead':
            name = request.POST.get('name', '').strip()
            phone = request.POST.get('phone', '').strip()
            course_id = request.POST.get('course')
            branch_id = request.POST.get('branch')
            mode = request.POST.get('preferred_mode', 'online')
            if name and phone:
                Inquiry.objects.create(
                    name=name,
                    phone=phone,
                    email=request.POST.get('email', '').strip(),
                    course_id=course_id or None,
                    branch_id=branch_id or None,
                    preferred_mode=mode,
                    source='erp_manual',
                    owner=request.user,
                )
                log_audit(request, f'Created lead {name}', 'Inquiry')
                messages.success(request, f'Lead "{name}" added to CRM.')
            return redirect('/app/admin/crm/')

    kanban_columns = []
    if view_mode == 'kanban':
        for key, label in Inquiry.STATUS_CHOICES:
            kanban_columns.append({
                'key': key,
                'label': label,
                'items': qs.filter(status=key)[:15],
            })

    paginator = Paginator(qs, 15)
    page_obj = paginator.get_page(request.GET.get('page'))

    return render(request, 'erp/admin/crm_list.html', {
        'active_nav': 'crm',
        'page_obj': page_obj,
        'view_mode': view_mode,
        'kanban_columns': kanban_columns,
        'q': q,
        'status_filter': status_filter,
        'status_choices': Inquiry.STATUS_CHOICES,
        'courses': Course.objects.filter(status='published'),
        'branches': Branch.objects.filter(status='active'),
    })


@role_required('super_admin', 'branch_admin', 'counsellor')
def crm_detail_view(request, pk):
    inquiry = get_object_or_404(Inquiry.objects.select_related('course', 'branch', 'owner'), pk=pk)
    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'update_status':
            new_status = request.POST.get('status')
            if new_status in dict(Inquiry.STATUS_CHOICES):
                inquiry.status = new_status
                inquiry.notes = request.POST.get('notes', inquiry.notes)
                inquiry.save()
                log_audit(request, f'Updated lead status to {new_status}', 'Inquiry', inquiry.id)
                messages.success(request, 'Lead status updated.')
        elif action == 'add_followup':
            outcome = request.POST.get('outcome', '').strip()
            channel = request.POST.get('channel', 'call')
            if outcome:
                FollowUp.objects.create(
                    inquiry=inquiry,
                    author=request.user,
                    channel=channel,
                    outcome=outcome,
                )
                inquiry.last_contact_at = timezone.now()
                inquiry.save(update_fields=['last_contact_at'])
                messages.success(request, 'Follow-up logged.')
        elif action == 'schedule_demo':
            dt_str = request.POST.get('scheduled_at')
            trainer_id = request.POST.get('trainer')
            mode = request.POST.get('mode', inquiry.preferred_mode)
            if dt_str:
                scheduled_dt = timezone.datetime.fromisoformat(dt_str)
                if timezone.is_naive(scheduled_dt):
                    scheduled_dt = timezone.make_aware(scheduled_dt)
                # Double-booking guard within 45 mins
                conflict = DemoBooking.objects.filter(
                    trainer_id=trainer_id,
                    status='scheduled',
                    scheduled_at__range=(scheduled_dt - timedelta(minutes=44), scheduled_dt + timedelta(minutes=44)),
                ).exists() if trainer_id else False
                if conflict:
                    messages.error(request, 'Trainer already has a demo scheduled within 45 minutes of this slot.')
                else:
                    DemoBooking.objects.create(
                        inquiry=inquiry,
                        trainer_id=trainer_id or None,
                        branch=inquiry.branch,
                        mode=mode,
                        scheduled_at=scheduled_dt,
                        meeting_or_room=request.POST.get('meeting_or_room', 'Google Meet / Classroom'),
                    )
                    inquiry.status = 'demo_scheduled'
                    inquiry.save(update_fields=['status'])
                    log_audit(request, 'Scheduled demo session', 'DemoBooking', inquiry.id)
                    messages.success(request, 'Demo session scheduled.')
        elif action == 'convert_student':
            course_id = request.POST.get('course') or (inquiry.course_id)
            batch_id = request.POST.get('batch')
            agreed_fee = request.POST.get('agreed_fee') or '12000'
            if course_id:
                code = f"SV-{timezone.now():%y%m}-{uuid.uuid4().hex[:4].upper()}"
                username = code.lower().replace('-', '')
                st_user = User.objects.create_user(
                    username=username,
                    password='Password123!',
                    first_name=inquiry.name.split()[0][:30],
                    last_name=' '.join(inquiry.name.split()[1:])[:30],
                    email=inquiry.email,
                )
                UserProfile.objects.create(user=st_user, role='student', branch=inquiry.branch, phone=inquiry.phone)
                student = Student.objects.create(
                    user=st_user,
                    student_code=code,
                    full_name=inquiry.name,
                    phone=inquiry.phone,
                    email=inquiry.email,
                    branch=inquiry.branch,
                    status='active',
                )
                enrollment = Enrollment.objects.create(
                    student=student,
                    course_id=course_id,
                    batch_id=batch_id or None,
                    agreed_fee=agreed_fee,
                    status='active',
                )
                Invoice.objects.create(
                    student=student,
                    enrollment=enrollment,
                    invoice_number=f"INV-{uuid.uuid4().hex[:6].upper()}",
                    total_amount=agreed_fee,
                    due_date=timezone.localdate() + timedelta(days=7),
                    status='unpaid',
                )
                inquiry.status = 'converted'
                inquiry.save(update_fields=['status'])
                log_audit(request, f'Converted inquiry to student {code} (login: {username})', 'Student', student.id)
                messages.success(request, f'Converted to Student {code}! Student Login: "{username}" / Password: "Password123!"')
                return redirect(f'/app/admin/students/{student.id}/')
        return redirect(f'/app/admin/crm/{pk}/')

    trainers = User.objects.filter(profile__role='trainer')
    return render(request, 'erp/admin/crm_detail.html', {
        'active_nav': 'crm',
        'inquiry': inquiry,
        'follow_ups': inquiry.follow_ups.select_related('author'),
        'demos': inquiry.demos.select_related('trainer'),
        'status_choices': Inquiry.STATUS_CHOICES,
        'courses': Course.objects.filter(status='published'),
        'batches': Batch.objects.filter(status__in=['active', 'upcoming']),
        'trainers': trainers,
    })


@role_required('super_admin', 'branch_admin', 'counsellor')
def demos_list_view(request):
    demos = DemoBooking.objects.select_related('inquiry', 'trainer', 'branch').order_by('-scheduled_at')
    if request.method == 'POST':
        demo_id = request.POST.get('demo_id')
        new_status = request.POST.get('status')
        demo = get_object_or_404(DemoBooking, id=demo_id)
        if new_status in dict(DemoBooking.STATUS_CHOICES):
            demo.status = new_status
            demo.outcome_notes = request.POST.get('outcome_notes', demo.outcome_notes)
            demo.save()
            if new_status == 'completed':
                demo.inquiry.status = 'demo_completed'
                demo.inquiry.save(update_fields=['status'])
            messages.success(request, 'Demo status updated.')
        return redirect('/app/admin/demos/')
    return render(request, 'erp/admin/demos_list.html', {
        'active_nav': 'demos',
        'demos': demos,
        'status_choices': DemoBooking.STATUS_CHOICES,
    })


@role_required('super_admin', 'branch_admin', 'counsellor', 'accountant')
def students_list_view(request):
    qs = Student.objects.select_related('branch').prefetch_related(
        'enrollments__course',
        'enrollments__batch',
        'enrollments__batch__trainer',
        'invoices__payments',
    )
    q = request.GET.get('q', '').strip()
    trainer_id = request.GET.get('trainer', '').strip()
    batch_id = request.GET.get('batch', '').strip()
    fee_filter = request.GET.get('fee_status', '').strip()

    if q:
        qs = qs.filter(Q(full_name__icontains=q) | Q(student_code__icontains=q) | Q(phone__icontains=q))
    if trainer_id:
        qs = qs.filter(enrollments__batch__trainer_id=trainer_id, enrollments__status='active').distinct()
    if batch_id:
        qs = qs.filter(enrollments__batch_id=batch_id, enrollments__status='active').distinct()

    student_rows = []
    total_paid_all = 0
    total_due_all = 0
    due_students_count = 0

    for s in qs:
        active_enr = next((e for e in s.enrollments.all() if e.status == 'active'), None)
        invoices = list(s.invoices.all())
        paid_total = sum(inv.paid_amount for inv in invoices)
        due_total = sum(inv.balance_due for inv in invoices)

        all_payments = []
        for inv in invoices:
            all_payments.extend([p for p in inv.payments.all() if p.status == 'paid'])
        all_payments.sort(key=lambda p: p.paid_at, reverse=True)
        last_payment = all_payments[0] if all_payments else None

        unpaid_invs = [inv for inv in invoices if inv.balance_due > 0]
        unpaid_invs.sort(key=lambda inv: inv.due_date)
        next_due_inv = unpaid_invs[0] if unpaid_invs else None

        if due_total <= 0 and invoices:
            f_status = 'paid'
        elif next_due_inv and next_due_inv.due_date < timezone.localdate():
            f_status = 'overdue'
        elif due_total > 0:
            f_status = 'due'
        else:
            f_status = 'none'

        if fee_filter and f_status != fee_filter:
            continue

        total_paid_all += paid_total
        total_due_all += due_total
        if due_total > 0:
            due_students_count += 1

        student_rows.append({
            'student': s,
            'enrollment': active_enr,
            'batch': active_enr.batch if active_enr else None,
            'trainer': active_enr.batch.trainer if (active_enr and active_enr.batch) else None,
            'paid_total': paid_total,
            'last_payment': last_payment,
            'due_total': due_total,
            'next_due_date': next_due_inv.due_date if next_due_inv else None,
            'fee_status': f_status,
        })

    paginator = Paginator(student_rows, 20)
    page_obj = paginator.get_page(request.GET.get('page'))
    return render(request, 'erp/admin/students_list.html', {
        'active_nav': 'students',
        'page_obj': page_obj,
        'q': q,
        'selected_trainer': trainer_id,
        'selected_batch': batch_id,
        'selected_fee': fee_filter,
        'trainers': User.objects.filter(profile__role='trainer'),
        'batches': Batch.objects.filter(status__in=['active', 'upcoming']),
        'summary': {
            'total_enrolled': len(student_rows),
            'total_paid': total_paid_all,
            'total_due': total_due_all,
            'due_count': due_students_count,
        },
    })


@role_required('super_admin', 'branch_admin', 'counsellor', 'accountant')
def student_360_view(request, pk):
    student = get_object_or_404(Student.objects.select_related('branch', 'user'), pk=pk)
    if request.method == 'POST':
        action = request.POST.get('action', 'add_note')
        if action == 'create_login':
            username = request.POST.get('username', '').strip() or student.student_code.lower().replace('-', '')
            password = request.POST.get('password', 'Password123!').strip()
            if student.user:
                student.user.set_password(password)
                student.user.save()
                messages.success(request, f'Password updated for student login "{student.user.username}".')
            elif User.objects.filter(username=username).exists():
                messages.error(request, f'Username "{username}" already exists.')
            else:
                st_user = User.objects.create_user(
                    username=username,
                    password=password,
                    first_name=student.full_name.split()[0][:30],
                    last_name=' '.join(student.full_name.split()[1:])[:30],
                    email=student.email,
                )
                UserProfile.objects.create(user=st_user, role='student', branch=student.branch, phone=student.phone)
                student.user = st_user
                student.save(update_fields=['user'])
                log_audit(request, f'Created student login {username}', 'Student', student.id)
                messages.success(request, f'Student login created: Username "{username}" / Password "{password}".')
            return redirect(f'/app/admin/students/{pk}/')

        note = request.POST.get('note', '').strip()
        if note:
            StudentNote.objects.create(student=student, author=request.user, note=note)
            messages.success(request, 'Student note added.')
        return redirect(f'/app/admin/students/{pk}/')

    return render(request, 'erp/admin/student_360.html', {
        'active_nav': 'students',
        'student': student,
        'enrollments': student.enrollments.select_related('course', 'batch'),
        'invoices': student.invoices.prefetch_related('payments'),
        'attendance_records': student.attendance_records.select_related('session', 'session__batch')[:15],
        'notes': student.notes.select_related('author'),
    })


@role_required('super_admin', 'branch_admin')
def courses_erp_view(request):
    if request.method == 'POST':
        title = request.POST.get('title', '').strip()
        slug = request.POST.get('slug', '').strip()
        summary = request.POST.get('summary', '').strip()
        audience = request.POST.get('audience', '').strip()
        level = request.POST.get('level', 'all')
        duration_label = request.POST.get('duration_label', '').strip()
        fee_amount = request.POST.get('fee_amount') or None
        if title and slug:
            Course.objects.create(
                title=title,
                slug=slug,
                summary=summary or title,
                audience=audience or 'All English learners',
                level=level,
                duration_label=duration_label,
                fee_amount=fee_amount,
                delivery_modes=['Live Online', 'Offline Classroom'],
                status='published',
            )
            log_audit(request, f'Created course {title}', 'Course')
            messages.success(request, f'Course "{title}" created.')
        return redirect('/app/admin/courses/')

    return render(request, 'erp/admin/courses_list.html', {
        'active_nav': 'courses',
        'courses': Course.objects.select_related('category').all(),
        'categories': CourseCategory.objects.all(),
    })


@role_required('super_admin', 'branch_admin')
def batches_erp_view(request):
    if request.method == 'POST':
        batch_code = request.POST.get('batch_code', '').strip()
        course_id = request.POST.get('course')
        branch_id = request.POST.get('branch')
        trainer_id = request.POST.get('trainer')
        mode = request.POST.get('mode', 'online')
        capacity = int(request.POST.get('capacity') or 15)
        schedule_summary = request.POST.get('schedule_summary', '').strip()
        start_date = request.POST.get('start_date') or timezone.localdate().isoformat()
        if batch_code and course_id:
            Batch.objects.create(
                batch_code=batch_code,
                course_id=course_id,
                branch_id=branch_id or None,
                trainer_id=trainer_id or None,
                mode=mode,
                capacity=capacity,
                schedule_summary=schedule_summary or 'Mon–Fri · 7:00 PM – 8:00 PM',
                start_date=start_date,
                status='active',
            )
            log_audit(request, f'Created batch {batch_code}', 'Batch')
            messages.success(request, f'Batch {batch_code} created.')
        return redirect('/app/admin/batches/')

    return render(request, 'erp/admin/batches_list.html', {
        'active_nav': 'batches',
        'batches': Batch.objects.select_related('course', 'branch', 'trainer').prefetch_related('enrollments__student'),
        'courses': Course.objects.filter(status='published'),
        'branches': Branch.objects.filter(status='active'),
        'trainers': User.objects.filter(profile__role='trainer'),
    })


@role_required('super_admin', 'branch_admin')
def attendance_erp_view(request):
    sessions = Session.objects.select_related('batch', 'batch__course', 'batch__trainer').order_by('-starts_at')[:30]
    return render(request, 'erp/admin/attendance.html', {
        'active_nav': 'attendance',
        'sessions': sessions,
    })


@role_required('super_admin', 'branch_admin', 'accountant')
def fees_erp_view(request):
    if request.method == 'POST':
        invoice_id = request.POST.get('invoice_id')
        amount = request.POST.get('amount')
        method = request.POST.get('method', 'upi')
        ref = request.POST.get('gateway_reference', '').strip()
        paid_date_str = request.POST.get('paid_date', '').strip()
        next_due_str = request.POST.get('next_due_date', '').strip()
        invoice = get_object_or_404(Invoice, id=invoice_id)
        if amount:
            paid_dt = timezone.now()
            if paid_date_str:
                try:
                    d = timezone.datetime.fromisoformat(paid_date_str).date()
                    paid_dt = timezone.make_aware(timezone.datetime.combine(d, timezone.localtime().time()))
                except ValueError:
                    pass
            if next_due_str:
                try:
                    invoice.due_date = timezone.datetime.fromisoformat(next_due_str).date()
                    invoice.save(update_fields=['due_date'])
                except ValueError:
                    pass
            payment = Payment.objects.create(
                invoice=invoice,
                amount=amount,
                method=method,
                gateway_reference=ref,
                paid_at=paid_dt,
                recorded_by=request.user,
            )
            log_audit(request, f'Recorded payment ₹{amount} ({payment.receipt_number})', 'Payment', payment.id)
            messages.success(request, f'Payment recorded. Receipt: {payment.receipt_number}')
        return redirect('/app/admin/fees/')

    q = request.GET.get('q', '').strip()
    status_filter = request.GET.get('status', '').strip()
    invoices = Invoice.objects.select_related('student', 'enrollment', 'enrollment__course').prefetch_related('payments')
    if q:
        invoices = invoices.filter(Q(student__full_name__icontains=q) | Q(invoice_number__icontains=q))
    if status_filter == 'due':
        invoices = invoices.filter(status__in=['unpaid', 'partial', 'overdue'])
    elif status_filter:
        invoices = invoices.filter(status=status_filter)

    all_invoices = Invoice.objects.prefetch_related('payments')
    total_collected = Payment.objects.filter(status='paid').aggregate(total=Sum('amount'))['total'] or 0
    total_due = sum(inv.balance_due for inv in all_invoices)

    payments = Payment.objects.select_related('invoice', 'invoice__student')[:20]
    return render(request, 'erp/admin/fees_list.html', {
        'active_nav': 'fees',
        'invoices': invoices,
        'payments': payments,
        'q': q,
        'status_filter': status_filter,
        'today_iso': timezone.localdate().isoformat(),
        'summary': {
            'total_collected': total_collected,
            'total_due': total_due,
            'unpaid_count': all_invoices.filter(status='unpaid').count(),
            'partial_count': all_invoices.filter(status='partial').count(),
            'paid_count': all_invoices.filter(status='paid').count(),
            'overdue_count': all_invoices.filter(status='overdue').count(),
        },
    })


@role_required('super_admin', 'branch_admin', 'accountant', 'student')
def receipt_view(request, pk):
    payment = get_object_or_404(Payment.objects.select_related('invoice', 'invoice__student', 'invoice__enrollment__course'), pk=pk)
    role = get_user_role(request.user)
    if role == 'student' and payment.invoice.student.user_id != request.user.id:
        return redirect('/app/student/')
    return render(request, 'erp/admin/receipt.html', {'payment': payment})


@role_required('super_admin', 'branch_admin')
def cms_erp_view(request):
    if request.method == 'POST':
        entity = request.POST.get('entity')
        if entity == 'faq':
            FAQ.objects.create(
                question=request.POST.get('question', '').strip(),
                answer=request.POST.get('answer', '').strip(),
                category=request.POST.get('category', 'General'),
            )
            messages.success(request, 'FAQ published.')
        elif entity == 'blog':
            title = request.POST.get('title', '').strip()
            slug = request.POST.get('slug', '').strip()
            if title and slug:
                BlogPost.objects.create(
                    title=title,
                    slug=slug,
                    category=request.POST.get('category', 'Fluency Tips'),
                    banner_image=request.FILES.get('banner_image'),
                    banner_theme=request.POST.get('banner_theme', 'forest'),
                    excerpt=request.POST.get('excerpt', '').strip(),
                    content=request.POST.get('content', '').strip(),
                )
                messages.success(request, 'Blog post published.')
        elif entity == 'trainer_photo':
            trainer = get_object_or_404(TrainerProfile, id=request.POST.get('trainer_id'))
            if request.FILES.get('photo'):
                trainer.photo = request.FILES['photo']
                trainer.save(update_fields=['photo'])
                messages.success(request, f'Photo updated for {trainer.display_name}.')
        elif entity == 'testimonial':
            student_name = request.POST.get('student_display_name', '').strip()
            quote = request.POST.get('quote', '').strip()
            course_id = request.POST.get('course_id') or None
            video_url = request.POST.get('video_url', '').strip()
            video_file = request.FILES.get('video_file')
            if student_name and quote:
                Testimonial.objects.create(
                    student_display_name=student_name,
                    course_id=course_id,
                    quote=quote,
                    video_url=video_url,
                    video_file=video_file,
                    source_label=request.POST.get('source_label', 'Verified Learner · With permission'),
                    verified=True,
                    is_published=True,
                )
                messages.success(request, f'Testimonial for "{student_name}" published.')
        elif entity == 'delete_testimonial':
            t = get_object_or_404(Testimonial, id=request.POST.get('testimonial_id'))
            name = t.student_display_name
            t.delete()
            log_audit(request, f'Deleted testimonial for {name}', 'Testimonial')
            messages.success(request, f'Review for "{name}" deleted.')
        return redirect('/app/admin/cms/')

    return render(request, 'erp/admin/cms.html', {
        'active_nav': 'cms',
        'blogs': BlogPost.objects.all(),
        'faqs': FAQ.objects.all(),
        'testimonials': Testimonial.objects.all(),
        'courses': Course.objects.filter(status='published'),
        'trainers': TrainerProfile.objects.all(),
        'contacts': ContactMessage.objects.all()[:15],
    })


@role_required('super_admin', 'branch_admin', 'accountant')
def reports_erp_view(request):
    if request.GET.get('export') == 'inquiries_csv':
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="spokenvani_inquiries.csv"'
        writer = csv.writer(response)
        writer.writerow(['ID', 'Name', 'Phone', 'Email', 'Course', 'Mode', 'Status', 'Source', 'Created'])
        for inq in Inquiry.objects.select_related('course'):
            writer.writerow([inq.id, inq.name, inq.phone, inq.email, inq.course.title if inq.course else '', inq.preferred_mode, inq.status, inq.source, inq.created_at.strftime('%Y-%m-%d')])
        return response

    total_leads = Inquiry.objects.count()
    converted_leads = Inquiry.objects.filter(status='converted').count()
    conversion_rate = round((converted_leads / total_leads) * 100, 1) if total_leads else 0
    total_revenue = Payment.objects.filter(status='paid').aggregate(total=Sum('amount'))['total'] or 0

    return render(request, 'erp/admin/reports.html', {
        'active_nav': 'reports',
        'total_leads': total_leads,
        'converted_leads': converted_leads,
        'conversion_rate': conversion_rate,
        'total_revenue': total_revenue,
        'branches': Branch.objects.filter(status='active'),
    })


@role_required('super_admin', 'branch_admin')
def settings_erp_view(request):
    site = SiteSettings.objects.first() or SiteSettings.objects.create()
    if request.method == 'POST':
        action = request.POST.get('action', 'save_settings')
        if action == 'change_password':
            current_pw = request.POST.get('current_password', '')
            new_pw = request.POST.get('new_password', '').strip()
            confirm_pw = request.POST.get('confirm_password', '').strip()
            if not request.user.check_password(current_pw):
                messages.error(request, 'Current password is incorrect.')
            elif len(new_pw) < 6:
                messages.error(request, 'New password must be at least 6 characters.')
            elif new_pw != confirm_pw:
                messages.error(request, 'New password and confirm password do not match.')
            else:
                request.user.set_password(new_pw)
                request.user.save()
                update_session_auth_hash(request, request.user)
                log_audit(request, 'Changed account password', 'User', request.user.id)
                messages.success(request, 'Your password has been updated successfully!')
            return redirect('/app/admin/settings/')

        if action == 'create_trainer':
            username = request.POST.get('username', '').strip()
            password = request.POST.get('password', 'Password123!').strip()
            first_name = request.POST.get('first_name', '').strip()
            last_name = request.POST.get('last_name', '').strip()
            email = request.POST.get('email', '').strip()
            phone = request.POST.get('phone', '').strip()
            branch_id = request.POST.get('branch') or None
            specializations = request.POST.get('specializations', 'Spoken English · Fluency').strip()
            experience = request.POST.get('verified_experience', '2+ years').strip()
            bio = request.POST.get('bio', '').strip()

            if username and first_name:
                if User.objects.filter(username=username).exists():
                    messages.error(request, f'Username "{username}" already exists.')
                else:
                    user = User.objects.create_user(
                        username=username,
                        password=password,
                        first_name=first_name,
                        last_name=last_name,
                        email=email,
                    )
                    UserProfile.objects.create(
                        user=user,
                        role='trainer',
                        branch_id=branch_id,
                        phone=phone,
                    )
                    TrainerProfile.objects.create(
                        user=user,
                        display_name=f"{first_name} {last_name}".strip(),
                        photo=request.FILES.get('photo'),
                        specializations=specializations,
                        verified_experience=experience,
                        bio=bio or f"{first_name} coaches learners at SpokenVani.",
                        branch_id=branch_id,
                        status='published',
                    )
                    log_audit(request, f'Created trainer {username}', 'TrainerProfile', user.id)
                    messages.success(request, f'Trainer "{first_name} {last_name}" created! They can now log in as "{username}".')
            else:
                messages.error(request, 'Username and First Name are required.')
            return redirect('/app/admin/settings/')

        site.brand_name = request.POST.get('brand_name', site.brand_name)
        site.primary_phone = request.POST.get('primary_phone', site.primary_phone)
        site.whatsapp_number = request.POST.get('whatsapp_number', site.whatsapp_number)
        site.primary_email = request.POST.get('primary_email', site.primary_email)
        site.tagline = request.POST.get('tagline', site.tagline)
        site.save()
        log_audit(request, 'Updated site settings', 'SiteSettings', site.id)
        messages.success(request, 'Platform settings saved.')
        return redirect('/app/admin/settings/')

    return render(request, 'erp/admin/settings.html', {
        'active_nav': 'settings',
        'site_obj': site,
        'branches': Branch.objects.all(),
        'staff': UserProfile.objects.select_related('user', 'branch').exclude(role='student'),
        'audits': AuditLog.objects.select_related('actor')[:30],
    })


@role_required('super_admin', 'branch_admin')
def admin_delete_view(request, model_key, pk):
    if request.method != 'POST':
        return redirect('/app/admin/')

    model_map = {
        'inquiry': (Inquiry, '/app/admin/crm/'),
        'demo': (DemoBooking, '/app/admin/demos/'),
        'student': (Student, '/app/admin/students/'),
        'course': (Course, '/app/admin/courses/'),
        'batch': (Batch, '/app/admin/batches/'),
        'session': (Session, '/app/admin/attendance/'),
        'invoice': (Invoice, '/app/admin/fees/'),
        'payment': (Payment, '/app/admin/fees/'),
        'blog': (BlogPost, '/app/admin/cms/'),
        'faq': (FAQ, '/app/admin/cms/'),
        'contact': (ContactMessage, '/app/admin/cms/'),
        'testimonial': (Testimonial, '/app/admin/cms/'),
        'trainer': (TrainerProfile, '/app/admin/settings/'),
        'branch': (Branch, '/app/admin/settings/'),
    }
    entry = model_map.get(model_key)
    if not entry:
        messages.error(request, 'Invalid delete target.')
        return redirect('/app/admin/')

    model_cls, default_redirect = entry
    obj = get_object_or_404(model_cls, pk=pk)
    label = str(obj)
    if model_key == 'trainer' and getattr(obj, 'user', None):
        user_obj = obj.user
        obj.delete()
        user_obj.delete()
    else:
        obj.delete()

    log_audit(request, f'Deleted {model_key}: {label}', model_cls.__name__, pk)
    messages.success(request, f'Deleted "{label}" successfully.')
    next_url = request.POST.get('next') or default_redirect
    return redirect(next_url if next_url.startswith('/') else default_redirect)
