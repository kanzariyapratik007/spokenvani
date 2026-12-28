import re
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from apps.academics.models import Course, Batch, Session, Attendance
from apps.core.models import Branch
from apps.core.permissions import get_user_role, log_audit
from apps.crm.models import Inquiry
from apps.cms.models import AnalyticsEvent, BlogPost, FAQ, TrainerProfile
from apps.students.models import Student


PHONE_RE = re.compile(r'^[+\d][\d\s\-()]{7,18}$')


@api_view(['GET'])
@permission_classes([AllowAny])
def api_public_courses(request):
    qs = Course.objects.filter(status='published').select_related('category')
    level = request.GET.get('level')
    mode = request.GET.get('mode')
    if level:
        qs = qs.filter(level=level)
    data = [
        {
            'id': c.id,
            'slug': c.slug,
            'title': c.title,
            'category': c.category.name if c.category else '',
            'summary': c.summary,
            'audience': c.audience,
            'level': c.get_level_display(),
            'delivery_modes': c.delivery_modes,
            'duration_label': c.duration_label,
            'fee_amount': str(c.fee_amount) if c.fee_amount else None,
        }
        for c in qs
        if not mode or any(mode.lower() in m.lower() for m in (c.delivery_modes or []))
    ]
    return Response({'count': len(data), 'results': data})


@api_view(['POST'])
@authentication_classes([])
@permission_classes([AllowAny])
def api_public_inquiry(request):
    name = (request.data.get('name') or '').strip()
    phone = (request.data.get('phone') or '').strip()
    whatsapp_number = (request.data.get('whatsapp_number') or '').strip()
    email = (request.data.get('email') or '').strip()
    city = (request.data.get('city') or '').strip()
    course_slug = (request.data.get('course') or '').strip()
    preferred_mode = (request.data.get('preferred_mode') or 'online').strip()
    preferred_time = (request.data.get('preferred_time') or '').strip()
    branch_slug = (request.data.get('branch') or '').strip()
    goal_question = (request.data.get('goal_question') or '').strip()
    consent = request.data.get('consent', True)

    errors = {}
    if len(name) < 2:
        errors['name'] = 'Please enter your full name.'
    if not PHONE_RE.match(phone):
        errors['phone'] = 'Please enter a valid mobile number.'
    if not consent:
        errors['consent'] = 'Please confirm consent so our counsellor can contact you.'
    if errors:
        return Response({'ok': False, 'errors': errors}, status=status.HTTP_400_BAD_REQUEST)

    course = Course.objects.filter(slug=course_slug).first() if course_slug else None
    branch = Branch.objects.filter(slug=branch_slug).first() if branch_slug else None

    # Duplicate phone check within active leads
    existing = Inquiry.objects.filter(phone=phone).exclude(status__in=['converted', 'lost']).first()
    if existing:
        existing.notes = (existing.notes + f"\n[{timezone.now():%d %b %H:%M}] Re-submitted demo request ({preferred_mode}).").strip()
        existing.save(update_fields=['notes', 'updated_at'])
        return Response({
            'ok': True,
            'duplicate_merged': True,
            'inquiry_id': existing.id,
            'message': 'Thank you! We already have your request and have updated your priority note.',
        }, status=status.HTTP_200_OK)

    extra_notes = []
    if city:
        extra_notes.append(f"City: {city}")
    if whatsapp_number:
        extra_notes.append(f"WhatsApp: {whatsapp_number}")
    if goal_question:
        extra_notes.append(f"Goal/Question: {goal_question}")

    inquiry = Inquiry.objects.create(
        name=name,
        phone=phone,
        email=email,
        course=course,
        preferred_mode=preferred_mode if preferred_mode in dict(Inquiry.MODE_CHOICES) else 'online',
        preferred_time=preferred_time,
        branch=branch,
        notes="\n".join(extra_notes),
        source=request.data.get('source', 'website_demo_form'),
        utm_source=request.data.get('utm_source', ''),
        utm_medium=request.data.get('utm_medium', ''),
        utm_campaign=request.data.get('utm_campaign', ''),
        landing_page=request.data.get('landing_page', ''),
    )
    return Response({
        'ok': True,
        'inquiry_id': inquiry.id,
        'message': 'Demo request received! Our SpokenVani counsellor will reach out shortly.',
    }, status=status.HTTP_201_CREATED)


@api_view(['POST'])
@authentication_classes([])
@permission_classes([AllowAny])
def api_analytics_event(request):
    event_name = (request.data.get('event_name') or '').strip()
    if not event_name:
        return Response({'ok': False}, status=status.HTTP_400_BAD_REQUEST)
    AnalyticsEvent.objects.create(
        event_name=event_name[:60],
        page_path=(request.data.get('page_path') or '')[:255],
        course_slug=(request.data.get('course_slug') or '')[:120],
        utm_source=(request.data.get('utm_source') or '')[:100],
        utm_medium=(request.data.get('utm_medium') or '')[:100],
        utm_campaign=(request.data.get('utm_campaign') or '')[:100],
    )
    return Response({'ok': True}, status=status.HTTP_201_CREATED)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def api_mark_attendance(request):
    role = get_user_role(request.user)
    if role not in ('super_admin', 'branch_admin', 'trainer'):
        return Response({'detail': 'Forbidden'}, status=status.HTTP_403_FORBIDDEN)

    session_id = request.data.get('session_id')
    records = request.data.get('records', [])
    session = Session.objects.filter(id=session_id).select_related('batch').first()
    if not session:
        return Response({'detail': 'Session not found'}, status=status.HTTP_404_NOT_FOUND)
    if role == 'trainer' and session.batch.trainer_id != request.user.id:
        return Response({'detail': 'You can only mark attendance for your assigned batches.'}, status=status.HTTP_403_FORBIDDEN)

    updated = 0
    for item in records:
        student = Student.objects.filter(id=item.get('student_id')).first()
        att_status = item.get('status', 'present')
        if student and att_status in dict(Attendance.STATUS_CHOICES):
            Attendance.objects.update_or_create(
                session=session,
                student=student,
                defaults={
                    'status': att_status,
                    'marked_by': request.user,
                    'marked_at': timezone.now(),
                    'correction_reason': item.get('reason', ''),
                },
            )
            updated += 1
    session.status = 'completed'
    session.save(update_fields=['status'])
    log_audit(request, f'Marked attendance ({updated} students)', 'Session', session.id)
    return Response({'ok': True, 'updated': updated})
