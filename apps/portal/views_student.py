from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from apps.academics.models import HomeworkAssignment, HomeworkSubmission, LiveRoom, Session
from apps.core.permissions import role_required
from apps.students.models import Enrollment, Invoice, Student


def _get_student_for_user(user):
    if hasattr(user, 'student_account') and user.student_account:
        return user.student_account
    return Student.objects.first()


@role_required('student', 'super_admin')
def student_dashboard_view(request):
    student = _get_student_for_user(request.user)
    if not student:
        return render(request, 'portal_student/empty.html', {'active_nav': 'student_home'})

    enrollments = student.enrollments.filter(status='active').select_related('course', 'batch', 'batch__trainer')
    batch_ids = [e.batch_id for e in enrollments if e.batch_id]
    live_rooms = LiveRoom.objects.filter(batch_id__in=batch_ids, is_live=True).select_related('batch', 'batch__course')
    upcoming_sessions = Session.objects.filter(batch_id__in=batch_ids, starts_at__gte=timezone.now()).select_related('batch', 'batch__course')[:5]
    assignments = HomeworkAssignment.objects.filter(batch_id__in=batch_ids)[:5]
    invoices = student.invoices.prefetch_related('payments')
    total_due = sum(inv.balance_due for inv in invoices)

    return render(request, 'portal_student/dashboard.html', {
        'active_nav': 'student_home',
        'student': student,
        'enrollments': enrollments,
        'live_rooms': live_rooms,
        'upcoming_sessions': upcoming_sessions,
        'assignments': assignments,
        'total_due': total_due,
    })


@role_required('student', 'super_admin')
def student_schedule_view(request):
    student = _get_student_for_user(request.user)
    enrollments = student.enrollments.filter(status='active') if student else Enrollment.objects.none()
    batch_ids = [e.batch_id for e in enrollments if e.batch_id]
    sessions = Session.objects.filter(batch_id__in=batch_ids).select_related('batch', 'batch__course', 'batch__trainer')
    return render(request, 'portal_student/schedule.html', {
        'active_nav': 'student_schedule',
        'student': student,
        'sessions': sessions,
    })


@role_required('student', 'super_admin')
def student_attendance_view(request):
    student = _get_student_for_user(request.user)
    records = student.attendance_records.select_related('session', 'session__batch') if student else []
    return render(request, 'portal_student/attendance.html', {
        'active_nav': 'student_attendance',
        'student': student,
        'records': records,
    })


@role_required('student', 'super_admin')
def student_fees_view(request):
    student = _get_student_for_user(request.user)
    invoices = student.invoices.prefetch_related('payments') if student else []
    return render(request, 'portal_student/fees.html', {
        'active_nav': 'student_fees',
        'student': student,
        'invoices': invoices,
    })


@role_required('student', 'super_admin')
def student_assignments_view(request):
    student = _get_student_for_user(request.user)
    if request.method == 'POST' and student:
        assignment = get_object_or_404(HomeworkAssignment, id=request.POST.get('assignment_id'))
        response_text = request.POST.get('response_text', '').strip()
        if response_text:
            HomeworkSubmission.objects.update_or_create(
                assignment=assignment,
                student=student,
                defaults={'response_text': response_text, 'status': 'submitted'},
            )
            messages.success(request, 'Assignment submitted! Your trainer will review it soon.')
        return redirect('/app/student/assignments/')

    enrollments = student.enrollments.filter(status='active') if student else Enrollment.objects.none()
    batch_ids = [e.batch_id for e in enrollments if e.batch_id]
    assignments = HomeworkAssignment.objects.filter(batch_id__in=batch_ids).select_related('batch')
    submissions = {
        s.assignment_id: s
        for s in HomeworkSubmission.objects.filter(student=student)
    } if student else {}

    assignment_rows = [
        {'assignment': a, 'submission': submissions.get(a.id)}
        for a in assignments
    ]
    return render(request, 'portal_student/assignments.html', {
        'active_nav': 'student_assignments',
        'student': student,
        'assignment_rows': assignment_rows,
    })
