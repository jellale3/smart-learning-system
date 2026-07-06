from django.urls import path
from . import views
from django.conf import settings
from django.conf.urls.static import static
urlpatterns = [
    path('register/student/', views.register_student, name='register_student'),
    path('register/teacher/', views.register_teacher, name='register_teacher'),
    path('', views.user_login, name='user_login'),
    path('logout/', views.user_logout, name='user_logout'),
    path('dashboard/admin/', views.admin_dashboard, name='admin_dashboard'),
    path('dashboard/student/', views.student_dashboard, name='student_dashboard'),
    path('dashboard/teacher/', views.teacher_dashboard, name='teacher_dashboard'),
    
    # Admin Management Portal
    path('portal/manage/students/', views.admin_manage_students, name='admin_manage_students'),
    path('portal/manage/teachers/', views.admin_manage_teachers, name='admin_manage_teachers'),
    path('portal/manage/courses/', views.admin_manage_courses, name='admin_manage_courses'),
    path('portal/manage/courses/add/', views.admin_add_course, name='admin_add_course'),
    path('portal/manage/courses/edit/<int:course_id>/', views.admin_edit_course, name='admin_edit_course'),
    path('portal/approve/teacher/<int:pk>/', views.admin_approve_teacher, name='admin_approve_teacher'),

    # Profile Management
    path('student/profile/', views.student_profile, name='student_profile'),
    path('teacher/profile/', views.teacher_profile, name='teacher_profile'),

    # Attendance
    path('attendance/mark/', views.student_mark_attendance, name='student_mark_attendance'),
    path('attendance/records/', views.teacher_view_attendance, name='teacher_view_attendance'),

    # Study Materials (Notes)
    path('notes/manage/', views.teacher_notes, name='teacher_notes'),
    path('notes/browse/', views.student_notes, name='student_notes'),
    path('notes/delete/<int:note_id>/', views.delete_note, name='delete_note'),
    
    # Assignments
    path('assignments/submit/', views.student_submit_assignment, name='student_submit_assignment'),
    path('assignments/my-submissions/', views.student_view_assignments, name='student_view_assignments'),
    path('assignments/view/', views.teacher_view_assignments, name='teacher_view_assignments'),
    path('assignments/grade/<int:assignment_id>/', views.grade_assignment, name='grade_assignment'),
    
    # MCQ Exams - Teacher
    path('exams/manage/', views.teacher_manage_exams, name='teacher_manage_exams'),
    path('exams/create/', views.teacher_create_exam, name='teacher_create_exam'),
    path('exams/add-question/<int:exam_id>/', views.teacher_add_question, name='teacher_add_question'),
    path('exams/publish/<int:exam_id>/', views.teacher_publish_exam, name='teacher_publish_exam'),
    path('exams/results/<int:exam_id>/', views.teacher_view_exam_results, name='teacher_view_exam_results'),
    
    # MCQ Exams - Student
    path('exams/list/', views.student_list_exams, name='student_list_exams'),
    path('exams/take/<int:exam_id>/', views.student_take_exam, name='student_take_exam'),
    path('exams/result-detail/<int:result_id>/', views.student_exam_detail, name='student_exam_detail'),
    path('exams/teacher/result-detail/<int:result_id>/', views.teacher_view_student_exam_detail, name='teacher_view_student_exam_detail'),

    # Homework
    path('homework/teacher/', views.teacher_homework, name='teacher_homework'),
    path('homework/teacher/submissions/<int:homework_id>/', views.teacher_view_homework_submissions, name='teacher_view_homework_submissions'),
    path('homework/teacher/grade/<int:submission_id>/', views.teacher_grade_homework, name='teacher_grade_homework'),
    path('homework/student/', views.student_homework, name='student_homework'),
    path('homework/student/submit/<int:homework_id>/', views.student_submit_homework, name='student_submit_homework'),

    # Published Assignments - Teacher
    path('task-assignments/teacher/', views.teacher_manage_assignments, name='teacher_manage_assignments'),
    path('task-assignments/teacher/submissions/<int:assignment_id>/', views.teacher_view_assignment_submissions, name='teacher_view_assignment_submissions'),
    path('task-assignments/teacher/grade/<int:submission_id>/', views.teacher_grade_assignment_submission, name='teacher_grade_assignment_submission'),

    # Published Assignments - Student
    path('task-assignments/student/', views.student_list_published_assignments, name='student_list_published_assignments'),
    path('task-assignments/student/submit/<int:assignment_id>/', views.student_submit_published_assignment, name='student_submit_published_assignment'),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
