from django.urls import path
from apps.portal import views_admin, views_auth, views_room, views_student, views_trainer

urlpatterns = [
    path('login/', views_auth.login_view, name='app_login'),
    path('logout/', views_auth.logout_view, name='app_logout'),
    path('redirect/', views_auth.role_redirect_view, name='app_redirect'),

    # Admin ERP
    path('admin/', views_admin.admin_dashboard_view, name='admin_dashboard'),
    path('admin/crm/', views_admin.crm_list_view, name='admin_crm'),
    path('admin/crm/<int:pk>/', views_admin.crm_detail_view, name='admin_crm_detail'),
    path('admin/demos/', views_admin.demos_list_view, name='admin_demos'),
    path('admin/students/', views_admin.students_list_view, name='admin_students'),
    path('admin/students/<int:pk>/', views_admin.student_360_view, name='admin_student_360'),
    path('admin/courses/', views_admin.courses_erp_view, name='admin_courses'),
    path('admin/batches/', views_admin.batches_erp_view, name='admin_batches'),
    path('admin/attendance/', views_admin.attendance_erp_view, name='admin_attendance'),
    path('admin/fees/', views_admin.fees_erp_view, name='admin_fees'),
    path('admin/fees/receipt/<int:pk>/', views_admin.receipt_view, name='admin_receipt'),
    path('admin/cms/', views_admin.cms_erp_view, name='admin_cms'),
    path('admin/reports/', views_admin.reports_erp_view, name='admin_reports'),
    path('admin/settings/', views_admin.settings_erp_view, name='admin_settings'),
    path('admin/delete/<str:model_key>/<int:pk>/', views_admin.admin_delete_view, name='admin_delete'),

    # Trainer Dashboard
    path('trainer/', views_trainer.trainer_dashboard_view, name='trainer_dashboard'),
    path('trainer/batches/', views_trainer.trainer_batches_view, name='trainer_batches'),
    path('trainer/batch/<int:batch_id>/mark-today/', views_trainer.trainer_mark_today_view, name='trainer_mark_today'),
    path('trainer/batch/<int:batch_id>/start-room/', views_room.start_batch_room_view, name='start_batch_room'),
    path('trainer/attendance/<int:session_id>/', views_trainer.trainer_attendance_view, name='trainer_attendance'),
    path('trainer/homework/', views_trainer.trainer_homework_view, name='trainer_homework'),

    # SpokenVani Native WebRTC Meet
    path('room/<str:room_code>/', views_room.classroom_room_view, name='classroom_room'),
    path('room/<str:room_code>/end/', views_room.end_room_view, name='end_room'),
    path('room/<str:room_code>/api/join/', views_room.room_api_join, name='room_api_join'),
    path('room/<str:room_code>/api/sync/', views_room.room_api_sync, name='room_api_sync'),
    path('room/<str:room_code>/api/chat/', views_room.room_api_chat, name='room_api_chat'),
    path('room/<str:room_code>/api/whiteboard/', views_room.room_api_whiteboard, name='room_api_whiteboard'),
    path('room/<str:room_code>/api/breakout/start/', views_room.room_api_breakout_start, name='room_api_breakout_start'),
    path('room/<str:room_code>/api/breakout/close/', views_room.room_api_breakout_close, name='room_api_breakout_close'),
    path('room/<str:room_code>/api/leave/', views_room.room_api_leave, name='room_api_leave'),

    # Student Portal
    path('student/', views_student.student_dashboard_view, name='student_dashboard'),
    path('student/schedule/', views_student.student_schedule_view, name='student_schedule'),
    path('student/attendance/', views_student.student_attendance_view, name='student_attendance'),
    path('student/fees/', views_student.student_fees_view, name='student_fees'),
    path('student/assignments/', views_student.student_assignments_view, name='student_assignments'),
]
