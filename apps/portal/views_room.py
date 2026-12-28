import json
import random
import uuid
from datetime import timedelta
from django.contrib import messages
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from apps.academics.models import Attendance, Batch, LiveRoom, RoomMessage, RoomParticipant, RoomSignal, RoomWhiteboardStroke, Session
from apps.core.permissions import get_user_role, log_audit, role_required
from apps.students.models import Enrollment


@role_required('trainer', 'super_admin', 'branch_admin')
def start_batch_room_view(request, batch_id):
    batch = get_object_or_404(Batch.objects.select_related('course'), id=batch_id)
    role = get_user_role(request.user)
    if role == 'trainer' and batch.trainer_id != request.user.id:
        messages.error(request, 'You can only start live rooms for your assigned batches.')
        return redirect('/app/trainer/')

    today = timezone.localdate()
    room = LiveRoom.objects.filter(batch=batch, is_live=True).first()
    if not room:
        code = f"SV-{batch.batch_code}-{uuid.uuid4().hex[:4].upper()}"
        room = LiveRoom.objects.create(
            room_code=code,
            batch=batch,
            title=f"{batch.batch_code} — {batch.course.title}",
            topic=request.POST.get('topic') or f"Live Speaking Session ({today:%d %b})",
            host=request.user,
            is_live=True,
            allow_guest=True,
        )
        batch.room_or_link = f"/app/room/{room.room_code}/"
        batch.save(update_fields=['room_or_link'])
        log_audit(request, f'Started SpokenVani Live Room {room.room_code}', 'LiveRoom', room.id)

    # Ensure today's Session exists for attendance
    session = Session.objects.filter(batch=batch, starts_at__date=today).first()
    if not session:
        now = timezone.now()
        Session.objects.create(
            batch=batch,
            starts_at=now,
            ends_at=now + timezone.timedelta(hours=1),
            topic=room.topic,
            room_or_meeting_reference=f"/app/room/{room.room_code}/",
            status='scheduled',
        )

    return redirect(f'/app/room/{room.room_code}/')


def classroom_room_view(request, room_code):
    room = get_object_or_404(LiveRoom.objects.select_related('batch', 'batch__course', 'host'), room_code=room_code)

    if not request.user.is_authenticated and not room.allow_guest:
        return redirect(f'/app/login/?next=/app/room/{room_code}/')

    role = get_user_role(request.user) if request.user.is_authenticated else 'guest'
    is_host = role in ('super_admin', 'branch_admin', 'trainer')
    today = timezone.localdate()
    session = Session.objects.filter(batch=room.batch, starts_at__date=today).first() if room.batch else None

    # Auto-mark attendance when an enrolled student joins the live room
    if request.user.is_authenticated and role == 'student' and room.batch and session:
        student = getattr(request.user, 'student_account', None)
        if student and Enrollment.objects.filter(student=student, batch=room.batch, status='active').exists():
            Attendance.objects.get_or_create(
                session=session,
                student=student,
                defaults={'status': 'present', 'marked_by': room.host or request.user},
            )

    # Handle inline trainer attendance save from inside classroom sidebar
    if request.method == 'POST' and is_host and session:
        enrollments = Enrollment.objects.filter(batch=room.batch, status='active').select_related('student')
        for enr in enrollments:
            st_status = request.POST.get(f'status_{enr.student.id}')
            if st_status in dict(Attendance.STATUS_CHOICES):
                Attendance.objects.update_or_create(
                    session=session,
                    student=enr.student,
                    defaults={'status': st_status, 'marked_by': request.user, 'marked_at': timezone.now()},
                )
        session.status = 'completed'
        session.save(update_fields=['status'])
        messages.success(request, 'Classroom attendance saved!')
        return redirect(f'/app/room/{room_code}/')

    roster = []
    lesson_plans = []
    if room.batch:
        lesson_plans = room.batch.lesson_plans.all()[:5]
        if is_host and session:
            existing = {a.student_id: a.status for a in Attendance.objects.filter(session=session)}
            for enr in Enrollment.objects.filter(batch=room.batch, status='active').select_related('student'):
                roster.append({
                    'student': enr.student,
                    'status': existing.get(enr.student.id, 'present'),
                })

    display_name = (
        request.user.get_full_name() or request.user.username
        if request.user.is_authenticated
        else 'SpokenVani Learner'
    )

    return render(request, 'room/classroom.html', {
        'room': room,
        'parent_room': room.parent_room,
        'is_host': is_host,
        'role': role,
        'display_name': display_name,
        'roster': roster,
        'lesson_plans': lesson_plans,
        'status_choices': Attendance.STATUS_CHOICES,
    })


@csrf_exempt
def room_api_join(request, room_code):
    if request.method != 'POST':
        return JsonResponse({'ok': False}, status=405)
    room = get_object_or_404(LiveRoom, room_code=room_code)
    data = json.loads(request.body or '{}')
    peer_id = (data.get('peer_id') or '').strip()[:64]
    display_name = (data.get('display_name') or 'Learner').strip()[:120]
    role = (data.get('role') or 'student').strip()[:30]
    if not peer_id:
        return JsonResponse({'ok': False, 'error': 'peer_id required'}, status=400)

    now = timezone.now()
    RoomParticipant.objects.filter(room=room, last_seen__lt=now - timedelta(seconds=18)).delete()
    RoomParticipant.objects.update_or_create(
        room=room,
        peer_id=peer_id,
        defaults={
            'display_name': display_name,
            'role': role,
            'mic_on': bool(data.get('mic_on', True)),
            'cam_on': bool(data.get('cam_on', True)),
            'hand_raised': False,
            'last_seen': now,
        },
    )
    peers = list(
        RoomParticipant.objects.filter(room=room)
        .exclude(peer_id=peer_id)
        .values('peer_id', 'display_name', 'role', 'mic_on', 'cam_on', 'hand_raised')
    )
    msgs = list(
        RoomMessage.objects.filter(room=room).order_by('-id')[:30]
        .values('id', 'sender_name', 'sender_role', 'text', 'created_at')
    )
    msgs.reverse()
    for m in msgs:
        m['created_at'] = m['created_at'].strftime('%H:%M')
    strokes = list(
        RoomWhiteboardStroke.objects.filter(room=room).values('id', 'stroke_type', 'color', 'size', 'points')
    )
    return JsonResponse({'ok': True, 'is_live': room.is_live, 'peers': peers, 'messages': msgs, 'strokes': strokes})


@csrf_exempt
def room_api_sync(request, room_code):
    if request.method != 'POST':
        return JsonResponse({'ok': False}, status=405)
    room = get_object_or_404(LiveRoom.objects.select_related('parent_room'), room_code=room_code)
    data = json.loads(request.body or '{}')
    peer_id = (data.get('peer_id') or '').strip()[:64]
    if not peer_id:
        return JsonResponse({'ok': False}, status=400)

    now = timezone.now()
    # Auto-expire breakout room when timer finishes
    if room.parent_room and room.is_live and room.breakout_ends_at and now >= room.breakout_ends_at:
        room.is_live = False
        room.ended_at = now
        room.save(update_fields=['is_live', 'ended_at'])

    RoomParticipant.objects.filter(room=room, last_seen__lt=now - timedelta(seconds=18)).delete()
    RoomParticipant.objects.filter(room=room, peer_id=peer_id).update(
        mic_on=bool(data.get('mic_on', True)),
        cam_on=bool(data.get('cam_on', True)),
        hand_raised=bool(data.get('hand_raised', False)),
        last_seen=now,
    )

    for sig in data.get('outgoing_signals', []):
        target = (sig.get('target_peer_id') or '')[:64]
        sig_type = (sig.get('signal_type') or '')[:20]
        if target and sig_type in ('offer', 'answer', 'ice'):
            RoomSignal.objects.create(
                room=room,
                sender_peer_id=peer_id,
                target_peer_id=target,
                signal_type=sig_type,
                payload=sig.get('payload') or {},
            )

    incoming_qs = RoomSignal.objects.filter(room=room, target_peer_id=peer_id).order_by('id')
    incoming = [
        {
            'sender_peer_id': s.sender_peer_id,
            'signal_type': s.signal_type,
            'payload': s.payload,
        }
        for s in incoming_qs
    ]
    incoming_qs.delete()

    peers = list(
        RoomParticipant.objects.filter(room=room)
        .values('peer_id', 'display_name', 'role', 'mic_on', 'cam_on', 'hand_raised')
    )
    last_msg_id = int(data.get('last_msg_id') or 0)
    new_msgs = list(
        RoomMessage.objects.filter(room=room, id__gt=last_msg_id)
        .values('id', 'sender_name', 'sender_role', 'text', 'created_at')
    )
    for m in new_msgs:
        m['created_at'] = m['created_at'].strftime('%H:%M')

    last_stroke_id = int(data.get('last_stroke_id') or 0)
    new_strokes = list(
        RoomWhiteboardStroke.objects.filter(room=room, id__gt=last_stroke_id)
        .values('id', 'stroke_type', 'color', 'size', 'points')
    )

    # Breakout routing & status
    assigned_breakout_url = None
    active_breakouts = []
    breakout_remaining_secs = None

    if room.parent_room:
        if room.breakout_ends_at:
            breakout_remaining_secs = max(0, int((room.breakout_ends_at - now).total_seconds()))
    else:
        me = RoomParticipant.objects.filter(room=room, peer_id=peer_id).first()
        if me and me.assigned_breakout_code:
            br = LiveRoom.objects.filter(room_code=me.assigned_breakout_code, is_live=True).first()
            if br and (not br.breakout_ends_at or now < br.breakout_ends_at):
                assigned_breakout_url = f"/app/room/{br.room_code}/"
            else:
                me.assigned_breakout_code = ''
                me.save(update_fields=['assigned_breakout_code'])

        for br in room.breakout_rooms.filter(is_live=True).order_by('id'):
            if br.breakout_ends_at and now >= br.breakout_ends_at:
                br.is_live = False
                br.ended_at = now
                br.save(update_fields=['is_live', 'ended_at'])
                continue
            rem = max(0, int((br.breakout_ends_at - now).total_seconds())) if br.breakout_ends_at else 0
            cnt = RoomParticipant.objects.filter(room=br, last_seen__gte=now - timedelta(seconds=18)).count()
            active_breakouts.append({
                'room_code': br.room_code,
                'title': br.title,
                'url': f"/app/room/{br.room_code}/",
                'count': cnt,
                'remaining_secs': rem,
            })

    return JsonResponse({
        'ok': True,
        'is_live': room.is_live,
        'peers': peers,
        'signals': incoming,
        'messages': new_msgs,
        'strokes': new_strokes,
        'assigned_breakout_url': assigned_breakout_url,
        'active_breakouts': active_breakouts,
        'breakout_remaining_secs': breakout_remaining_secs,
        'parent_room_url': f"/app/room/{room.parent_room.room_code}/" if room.parent_room else None,
    })


@role_required('trainer', 'super_admin', 'branch_admin')
def room_api_breakout_start(request, room_code):
    if request.method != 'POST':
        return JsonResponse({'ok': False}, status=405)
    main_room = get_object_or_404(LiveRoom, room_code=room_code, parent_room__isnull=True)
    data = json.loads(request.body or '{}')
    group_size = max(1, min(20, int(data.get('group_size') or 2)))
    duration_mins = max(1, min(120, int(data.get('duration_mins') or 5)))
    topic = (data.get('topic') or 'Pair / Group Speaking Practice').strip()[:200]

    now = timezone.now()
    ends_at = now + timedelta(minutes=duration_mins)

    # Close any existing breakouts first
    main_room.breakout_rooms.filter(is_live=True).update(is_live=False, ended_at=now)
    main_room.participants.update(assigned_breakout_code='')

    # Gather all active non-trainer participants
    students = list(
        RoomParticipant.objects.filter(room=main_room, last_seen__gte=now - timedelta(seconds=25))
        .exclude(role__in=['super_admin', 'branch_admin', 'trainer'])
    )
    if not students:
        return JsonResponse({'ok': False, 'error': 'No students currently in the main room to divide.'}, status=400)

    random.shuffle(students)
    chunks = [students[i:i + group_size] for i in range(0, len(students), group_size)]
    created_rooms = []
    for idx, chunk in enumerate(chunks, 1):
        br_code = f"{main_room.room_code}-BR{idx}-{uuid.uuid4().hex[:3].upper()}"
        br = LiveRoom.objects.create(
            room_code=br_code,
            batch=main_room.batch,
            parent_room=main_room,
            title=f"Breakout Room {idx}",
            topic=topic,
            host=request.user,
            is_live=True,
            allow_guest=main_room.allow_guest,
            breakout_ends_at=ends_at,
        )
        peer_ids = [p.peer_id for p in chunk]
        RoomParticipant.objects.filter(room=main_room, peer_id__in=peer_ids).update(assigned_breakout_code=br_code)
        created_rooms.append({'room_code': br_code, 'title': br.title, 'members': [p.display_name for p in chunk]})

    log_audit(request, f'Started {len(created_rooms)} breakout rooms (size {group_size}, {duration_mins}m)', 'LiveRoom', main_room.id)
    return JsonResponse({'ok': True, 'rooms': created_rooms})


@role_required('trainer', 'super_admin', 'branch_admin')
def room_api_breakout_close(request, room_code):
    if request.method != 'POST':
        return JsonResponse({'ok': False}, status=405)
    room = get_object_or_404(LiveRoom.objects.select_related('parent_room'), room_code=room_code)
    main_room = room.parent_room or room
    now = timezone.now()
    main_room.breakout_rooms.filter(is_live=True).update(is_live=False, ended_at=now)
    main_room.participants.update(assigned_breakout_code='')
    log_audit(request, 'Closed all breakout rooms', 'LiveRoom', main_room.id)
    return JsonResponse({'ok': True, 'parent_room_url': f"/app/room/{main_room.room_code}/"})


@csrf_exempt
def room_api_whiteboard(request, room_code):
    if request.method != 'POST':
        return JsonResponse({'ok': False}, status=405)
    room = get_object_or_404(LiveRoom, room_code=room_code)
    data = json.loads(request.body or '{}')
    stroke_type = data.get('stroke_type', 'draw')
    if stroke_type == 'clear':
        RoomWhiteboardStroke.objects.filter(room=room).delete()
        s = RoomWhiteboardStroke.objects.create(room=room, stroke_type='clear', points=[])
        return JsonResponse({'ok': True, 'id': s.id})

    points = data.get('points') or []
    if not points:
        return JsonResponse({'ok': False}, status=400)
    s = RoomWhiteboardStroke.objects.create(
        room=room,
        stroke_type='draw',
        color=(data.get('color') or '#182B28')[:20],
        size=min(max(int(data.get('size') or 3), 1), 40),
        points=points,
    )
    return JsonResponse({'ok': True, 'id': s.id})


@csrf_exempt
def room_api_chat(request, room_code):
    if request.method != 'POST':
        return JsonResponse({'ok': False}, status=405)
    room = get_object_or_404(LiveRoom, room_code=room_code)
    data = json.loads(request.body or '{}')
    text = (data.get('text') or '').strip()
    if not text:
        return JsonResponse({'ok': False}, status=400)
    msg = RoomMessage.objects.create(
        room=room,
        sender_name=(data.get('sender_name') or 'Learner')[:120],
        sender_role=(data.get('sender_role') or 'student')[:30],
        text=text[:1000],
    )
    return JsonResponse({
        'ok': True,
        'message': {
            'id': msg.id,
            'sender_name': msg.sender_name,
            'sender_role': msg.sender_role,
            'text': msg.text,
            'created_at': msg.created_at.strftime('%H:%M'),
        },
    })


@csrf_exempt
def room_api_leave(request, room_code):
    if request.method == 'POST':
        data = json.loads(request.body or '{}')
        peer_id = (data.get('peer_id') or '').strip()
        if peer_id:
            RoomParticipant.objects.filter(room__room_code=room_code, peer_id=peer_id).delete()
    return JsonResponse({'ok': True})


@role_required('trainer', 'super_admin', 'branch_admin')
def end_room_view(request, room_code):
    room = get_object_or_404(LiveRoom, room_code=room_code)
    if request.method == 'POST':
        room.is_live = False
        room.ended_at = timezone.now()
        room.save(update_fields=['is_live', 'ended_at'])
        log_audit(request, f'Ended SpokenVani Live Room {room.room_code}', 'LiveRoom', room.id)
        messages.success(request, f'Live class "{room.title}" ended.')
    role = get_user_role(request.user)
    return redirect('/app/trainer/' if role == 'trainer' else '/app/admin/batches/')
