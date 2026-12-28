from django.conf import settings
from django.db import models
from django.utils import timezone
from apps.core.models import Branch


class CourseCategory(models.Model):
    slug = models.SlugField(unique=True)
    name = models.CharField(max_length=120)
    description = models.TextField(blank=True)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['order', 'name']
        verbose_name_plural = 'Course Categories'

    def __str__(self):
        return self.name


class Course(models.Model):
    LEVEL_CHOICES = [
        ('beginner', 'Beginner (A1–A2)'),
        ('intermediate', 'Intermediate (B1–B2)'),
        ('advanced', 'Advanced (C1–C2)'),
        ('all', 'All Levels'),
    ]
    STATUS_CHOICES = [
        ('published', 'Published'),
        ('draft', 'Draft'),
        ('archived', 'Archived'),
    ]
    THEME_CHOICES = [
        ('green', 'Forest Green'),
        ('mint', 'Mint Light'),
        ('blue', 'Blue Light'),
        ('white', 'Clean White'),
    ]
    category = models.ForeignKey(CourseCategory, on_delete=models.SET_NULL, null=True, related_name='courses')
    slug = models.SlugField(unique=True)
    title = models.CharField(max_length=160)
    summary = models.TextField()
    audience = models.CharField(max_length=200)
    level = models.CharField(max_length=20, choices=LEVEL_CHOICES, default='all')
    delivery_modes = models.JSONField(default=list, help_text='e.g. ["Live Online", "Offline Classroom", "1-on-1 Coaching"]')
    duration_label = models.CharField(max_length=80, blank=True, help_text='e.g. 8 Weeks · 32 Live Sessions')
    fee_amount = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    syllabus_modules = models.JSONField(default=list, blank=True, help_text='List of {title, topics[]}')
    outcomes = models.JSONField(default=list, blank=True)
    prerequisites = models.JSONField(default=list, blank=True)
    card_theme = models.CharField(max_length=20, choices=THEME_CHOICES, default='white')
    display_order = models.PositiveIntegerField(default=1)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='published')
    seo_title = models.CharField(max_length=160, blank=True)
    seo_description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['display_order', 'title']

    def __str__(self):
        return self.title


class Batch(models.Model):
    MODE_CHOICES = [
        ('online', 'Live Online'),
        ('offline', 'Offline Classroom'),
        ('hybrid', 'Hybrid'),
    ]
    STATUS_CHOICES = [
        ('upcoming', 'Upcoming'),
        ('active', 'Active'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ]
    batch_code = models.CharField(max_length=40, unique=True)
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='batches')
    branch = models.ForeignKey(Branch, on_delete=models.SET_NULL, null=True, blank=True, related_name='batches')
    trainer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='assigned_batches')
    mode = models.CharField(max_length=20, choices=MODE_CHOICES, default='online')
    capacity = models.PositiveIntegerField(default=15)
    schedule_summary = models.CharField(max_length=150, default='Mon–Fri · 7:00 PM – 8:00 PM')
    start_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)
    room_or_link = models.CharField(max_length=255, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-start_date', 'batch_code']
        verbose_name_plural = 'Batches'

    def __str__(self):
        return f"{self.batch_code} — {self.course.title}"

    @property
    def enrolled_count(self):
        return self.enrollments.filter(status='active').count()


class Session(models.Model):
    STATUS_CHOICES = [
        ('scheduled', 'Scheduled'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ]
    batch = models.ForeignKey(Batch, on_delete=models.CASCADE, related_name='sessions')
    starts_at = models.DateTimeField()
    ends_at = models.DateTimeField()
    topic = models.CharField(max_length=200)
    room_or_meeting_reference = models.CharField(max_length=255, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='scheduled')

    class Meta:
        ordering = ['starts_at']

    def __str__(self):
        return f"{self.batch.batch_code}: {self.topic} ({self.starts_at:%d %b %H:%M})"


class Attendance(models.Model):
    STATUS_CHOICES = [
        ('present', 'Present'),
        ('absent', 'Absent'),
        ('late', 'Late'),
        ('leave', 'Leave'),
        ('excused', 'Excused'),
    ]
    session = models.ForeignKey(Session, on_delete=models.CASCADE, related_name='attendance_records')
    student = models.ForeignKey('students.Student', on_delete=models.CASCADE, related_name='attendance_records')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='present')
    marked_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    marked_at = models.DateTimeField(default=timezone.now)
    correction_reason = models.CharField(max_length=255, blank=True)

    class Meta:
        unique_together = ('session', 'student')
        ordering = ['-session__starts_at']

    def __str__(self):
        return f"{self.student.student_code} - {self.session.topic} ({self.status})"


class LessonPlan(models.Model):
    batch = models.ForeignKey(Batch, on_delete=models.CASCADE, related_name='lesson_plans')
    session_number = models.PositiveIntegerField(default=1)
    title = models.CharField(max_length=180)
    objectives = models.TextField()
    speaking_prompt = models.TextField(blank=True)
    planned_date = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ['session_number']

    def __str__(self):
        return f"{self.batch.batch_code} · Day {self.session_number}: {self.title}"


class HomeworkAssignment(models.Model):
    batch = models.ForeignKey(Batch, on_delete=models.CASCADE, related_name='assignments')
    title = models.CharField(max_length=180)
    instructions = models.TextField()
    due_date = models.DateField()
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-due_date']

    def __str__(self):
        return f"{self.batch.batch_code} — {self.title}"


class HomeworkSubmission(models.Model):
    STATUS_CHOICES = [
        ('submitted', 'Submitted'),
        ('reviewed', 'Reviewed'),
    ]
    assignment = models.ForeignKey(HomeworkAssignment, on_delete=models.CASCADE, related_name='submissions')
    student = models.ForeignKey('students.Student', on_delete=models.CASCADE, related_name='homework_submissions')
    response_text = models.TextField()
    trainer_feedback = models.TextField(blank=True)
    fluency_score = models.PositiveIntegerField(null=True, blank=True, help_text='0-100 score')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='submitted')
    submitted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('assignment', 'student')
        ordering = ['-submitted_at']

    def __str__(self):
        return f"{self.student.student_code} -> {self.assignment.title}"


class LiveRoom(models.Model):
    room_code = models.CharField(max_length=64, unique=True)
    batch = models.ForeignKey(Batch, on_delete=models.CASCADE, null=True, blank=True, related_name='live_rooms')
    parent_room = models.ForeignKey('self', on_delete=models.CASCADE, null=True, blank=True, related_name='breakout_rooms')
    title = models.CharField(max_length=200)
    topic = models.CharField(max_length=255, blank=True)
    host = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='hosted_rooms')
    is_live = models.BooleanField(default=True)
    allow_guest = models.BooleanField(default=False)
    breakout_ends_at = models.DateTimeField(null=True, blank=True)
    started_at = models.DateTimeField(default=timezone.now)
    ended_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-started_at']

    def __str__(self):
        return f"{self.room_code} ({'LIVE' if self.is_live else 'Ended'})"


class RoomParticipant(models.Model):
    room = models.ForeignKey(LiveRoom, on_delete=models.CASCADE, related_name='participants')
    peer_id = models.CharField(max_length=64, db_index=True)
    display_name = models.CharField(max_length=120)
    role = models.CharField(max_length=30, default='student')
    mic_on = models.BooleanField(default=True)
    cam_on = models.BooleanField(default=True)
    hand_raised = models.BooleanField(default=False)
    assigned_breakout_code = models.CharField(max_length=64, blank=True)
    last_seen = models.DateTimeField(default=timezone.now)

    class Meta:
        unique_together = ('room', 'peer_id')


class RoomSignal(models.Model):
    room = models.ForeignKey(LiveRoom, on_delete=models.CASCADE, related_name='signals')
    sender_peer_id = models.CharField(max_length=64)
    target_peer_id = models.CharField(max_length=64, db_index=True)
    signal_type = models.CharField(max_length=20)
    payload = models.JSONField()
    created_at = models.DateTimeField(auto_now_add=True)


class RoomMessage(models.Model):
    room = models.ForeignKey(LiveRoom, on_delete=models.CASCADE, related_name='messages')
    sender_name = models.CharField(max_length=120)
    sender_role = models.CharField(max_length=30, default='student')
    text = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['id']


class RoomWhiteboardStroke(models.Model):
    room = models.ForeignKey(LiveRoom, on_delete=models.CASCADE, related_name='whiteboard_strokes')
    stroke_type = models.CharField(max_length=16, default='draw')  # draw | clear
    color = models.CharField(max_length=20, default='#182B28')
    size = models.PositiveIntegerField(default=3)
    points = models.JSONField(default=list)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['id']
