from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from apps.academics.models import Attendance, Batch, HomeworkAssignment, HomeworkSubmission, LessonPlan, Session
from apps.core.permissions import get_user_role, log_audit, role_required
from apps.students.models import Enrollment


@role_required('trainer', 'super_admin', 'branch_admin')
def trainer_dashboard_view(request):
    role = get_user_role(request.user)
    batches = Batch.objects.select_related('course', 'branch')
    if role == 'trainer':
        batches = batches.filter(trainer=request.user)

    today = timezone.localdate()
    today_sessions = Session.objects.filter(batch__in=batches, starts_at__date=today).select_related('batch', 'batch__course')
    upcoming_sessions = Session.objects.filter(batch__in=batches, starts_at__date__gt=today).select_related('batch', 'batch__course')[:8]
    pending_reviews = HomeworkSubmission.objects.filter(assignment__batch__in=batches, status='submitted').select_related('student', 'assignment')[:10]

    return render(request, 'erp/trainer/dashboard.html', {
        'active_nav': 'trainer_home',
        'batches': batches,
        'today_sessions': today_sessions,
        'upcoming_sessions': upcoming_sessions,
        'pending_reviews': pending_reviews,
    })


@role_required('trainer', 'super_admin', 'branch_admin')
def trainer_batches_view(request):
    role = get_user_role(request.user)
    batches = Batch.objects.select_related('course', 'branch')
    if role == 'trainer':
        batches = batches.filter(trainer=request.user)

    if request.method == 'POST':
        batch_id = request.POST.get('batch_id')
        batch = get_object_or_404(Batch, id=batch_id)
        LessonPlan.objects.create(
            batch=batch,
            session_number=int(request.POST.get('session_number') or 1),
            title=request.POST.get('title', '').strip(),
            objectives=request.POST.get('objectives', '').strip(),
            speaking_prompt=request.POST.get('speaking_prompt', '').strip(),
        )
        messages.success(request, 'Lesson plan added.')
        return redirect('/app/trainer/batches/')

    return render(request, 'erp/trainer/batches.html', {
        'active_nav': 'trainer_batches',
        'batches': batches.prefetch_related('lesson_plans', 'enrollments__student'),
    })


@role_required('trainer', 'super_admin', 'branch_admin')
def trainer_mark_today_view(request, batch_id):
    batch = get_object_or_404(Batch, id=batch_id)
    role = get_user_role(request.user)
    if role == 'trainer' and batch.trainer_id != request.user.id:
        messages.error(request, 'You can only mark attendance for your assigned batches.')
        return redirect('/app/trainer/')

    today = timezone.localdate()
    session = Session.objects.filter(batch=batch, starts_at__date=today).first()
    if not session:
        now = timezone.now()
        session = Session.objects.create(
            batch=batch,
            starts_at=now,
            ends_at=now + timezone.timedelta(hours=1),
            topic=f"Live Speaking Session ({today:%d %b})",
            room_or_meeting_reference=batch.room_or_link,
            status='scheduled',
        )
    return redirect(f'/app/trainer/attendance/{session.id}/')


@role_required('trainer', 'super_admin', 'branch_admin')
def trainer_attendance_view(request, session_id):
    session = get_object_or_404(Session.objects.select_related('batch', 'batch__course'), id=session_id)
    role = get_user_role(request.user)
    if role == 'trainer' and session.batch.trainer_id != request.user.id:
        messages.error(request, 'You can only mark attendance for your assigned batches.')
        return redirect('/app/trainer/')

    enrollments = Enrollment.objects.filter(batch=session.batch, status='active').select_related('student')
    existing = {a.student_id: a.status for a in Attendance.objects.filter(session=session)}

    if request.method == 'POST':
        for enr in enrollments:
            st_status = request.POST.get(f'status_{enr.student.id}', 'present')
            if st_status in dict(Attendance.STATUS_CHOICES):
                Attendance.objects.update_or_create(
                    session=session,
                    student=enr.student,
                    defaults={
                        'status': st_status,
                        'marked_by': request.user,
                        'marked_at': timezone.now(),
                    },
                )
        session.status = 'completed'
        session.save(update_fields=['status'])
        log_audit(request, f'Trainer marked attendance for session {session.id}', 'Session', session.id)
        messages.success(request, 'Attendance saved successfully.')
        return redirect('/app/trainer/')

    roster = [
        {'student': enr.student, 'status': existing.get(enr.student.id, 'present')}
        for enr in enrollments
    ]
    return render(request, 'erp/trainer/attendance_mark.html', {
        'active_nav': 'trainer_home',
        'session': session,
        'roster': roster,
        'status_choices': Attendance.STATUS_CHOICES,
    })


@role_required('trainer', 'super_admin', 'branch_admin')
def trainer_homework_view(request):
    role = get_user_role(request.user)
    batches = Batch.objects.all()
    if role == 'trainer':
        batches = batches.filter(trainer=request.user)

    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'create_assignment':
            batch = get_object_or_404(Batch, id=request.POST.get('batch_id'))
            HomeworkAssignment.objects.create(
                batch=batch,
                title=request.POST.get('title', '').strip(),
                instructions=request.POST.get('instructions', '').strip(),
                due_date=request.POST.get('due_date') or timezone.localdate(),
                created_by=request.user,
            )
            messages.success(request, 'Homework assignment created.')
        elif action == 'review_submission':
            sub = get_object_or_404(HomeworkSubmission, id=request.POST.get('submission_id'))
            sub.trainer_feedback = request.POST.get('trainer_feedback', '').strip()
            score = request.POST.get('fluency_score')
            if score:
                sub.fluency_score = int(score)
            sub.status = 'reviewed'
            sub.save()
            messages.success(request, 'Feedback saved for student.')
        return redirect('/app/trainer/homework/')

    assignments = HomeworkAssignment.objects.filter(batch__in=batches).select_related('batch').prefetch_related('submissions__student')
    return render(request, 'erp/trainer/homework.html', {
        'active_nav': 'trainer_homework',
        'batches': batches,
        'assignments': assignments,
    })
