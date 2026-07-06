from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth import authenticate, login as auth_login, logout
from django.contrib.auth.hashers import make_password
from django.contrib.auth.decorators import user_passes_test, login_required
from .models import User, Attendance, Note, Assignment, MCQExam, MCQQuestion, MCQResult, MCQAnswer, Homework, HomeworkSubmission, Course, PublishedAssignment, PublishedAssignmentSubmission
from django.utils import timezone

def superuser_required(view_func):
    return user_passes_test(lambda u: u.is_superuser)(view_func)

# Create your views here.

def register_student(request):
    courses = Course.objects.all()
    if request.method == 'POST':
        fullname = request.POST.get('fullname')
        email = request.POST.get('email')
        phone = request.POST.get('phone')
        address = request.POST.get('address')
        password = request.POST.get('password')
        profile = request.FILES.get('profile')

        if User.objects.filter(email=email).exists():
            messages.error(request, "Email already exists")
            return redirect('register_student')

        user = User.objects.create(
            fullname=fullname,
            email=email,
            phone=phone,
            address=address,
            password=make_password(password),
            role='Student',
            status='Active',
            profile=profile
        )
        
        course_ids = request.POST.getlist('courses')
        if course_ids:
            # Add user to the selected courses
            selected_courses = Course.objects.filter(id__in=course_ids)
            for c in selected_courses:
                c.students.add(user)

        messages.success(request, "Student registration successful. Please login.")
        return redirect('user_login')
    return render(request, 'registration/register_student.html', {'courses': courses})

def register_teacher(request):
    if request.method == 'POST':
        fullname = request.POST.get('fullname')
        email = request.POST.get('email')
        phone = request.POST.get('phone')
        address = request.POST.get('address')
        subject = request.POST.get('subject')
        password = request.POST.get('password')
        profile = request.FILES.get('profile')

        if User.objects.filter(email=email).exists():
            messages.error(request, "Email already exists")
            return redirect('register_teacher')

        user = User.objects.create(
            fullname=fullname,
            email=email,
            phone=phone,
            address=address,
            subject=subject,
            password=make_password(password),
            role='Teacher',
            status='Pending', # Teachers might need approval
            profile=profile
        )
        messages.success(request, "Teacher registration successful. Wait for admin approval.")
        return redirect('user_login')
    return render(request, 'registration/register_teacher.html')

def user_login(request):
    if request.method == 'POST':
        email = request.POST.get('email')
        password = request.POST.get('password')
        user = authenticate(request, email=email, password=password)
        if user is not None:
            auth_login(request, user)
            if user.is_superuser:
                return redirect('admin_dashboard')
            elif user.role == 'Student':
                return redirect('student_dashboard')
            elif user.role == 'Teacher':
                if user.status == 'Active':
                    return redirect('teacher_dashboard')
                else:
                    messages.warning(request, "Your account is pending approval.")
                    return redirect('user_login')
            else:
                messages.error(request, "Invalid role.")
                return redirect('user_login')
        else:
            messages.error(request, "Invalid email or password.")
            return redirect('user_login')
    return render(request, 'registration/login.html')

def user_logout(request):
    logout(request)
    return redirect('user_login')

@superuser_required
def admin_dashboard(request):
    total_users = User.objects.count()
    students_count = User.objects.filter(role='Student').count()
    teachers_active_count = User.objects.filter(role='Teacher', status='Active').count()
    teachers_pending_count = User.objects.filter(role='Teacher', status='Pending').count()
    
    recent_users = User.objects.all().exclude(is_superuser=True).order_by('-date_joined')[:5]
    
    context = {
        'total_users': total_users,
        'students_count': students_count,
        'teachers_active_count': teachers_active_count,
        'teachers_pending_count': teachers_pending_count,
        'recent_users': recent_users,
    }
    return render(request, 'dashboards/admin_dashboard.html', context)

def student_dashboard(request):
    enrolled_courses = request.user.enrolled_courses.all() if request.user.is_authenticated else []
    enrolled_count = request.user.enrolled_courses.count() if request.user.is_authenticated else 0
    attendance_count = Attendance.objects.filter(student=request.user).count() if request.user.is_authenticated else 0
    return render(request, 'dashboards/student_dashboard.html', {
        'enrolled_courses': enrolled_courses,
        'enrolled_count': enrolled_count,
        'attendance_count': attendance_count,
    })

def teacher_dashboard(request):
    my_courses = Course.objects.filter(teachers=request.user) if request.user.is_authenticated else []
    courses_count = Course.objects.filter(teachers=request.user).count() if request.user.is_authenticated else 0
    # Count distinct students across courses this teacher is assigned to
    from django.db.models import Count
    total_students = User.objects.filter(enrolled_courses__teachers=request.user).distinct().count() if request.user.is_authenticated else 0
    return render(request, 'dashboards/teacher_dashboard.html', {
        'my_courses': my_courses,
        'courses_count': courses_count,
        'total_students': total_students,
    })

@superuser_required
def admin_manage_students(request):
    students = User.objects.filter(role='Student').order_by('-id')
    return render(request, 'dashboards/manage_students.html', {'students': students})

@superuser_required
def admin_manage_teachers(request):
    teachers = User.objects.filter(role='Teacher').order_by('-id')
    return render(request, 'dashboards/manage_teachers.html', {'teachers': teachers})

@superuser_required
def admin_approve_teacher(request, pk):
    teacher = User.objects.get(pk=pk, role='Teacher')
    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'approve':
            teacher.status = 'Active'
            messages.success(request, f"Teacher {teacher.fullname} approved.")
        elif action == 'reject':
            teacher.status = 'Rejected'
            messages.warning(request, f"Teacher {teacher.fullname} rejected.")
        teacher.save()
        return redirect('admin_manage_teachers')
    return redirect('admin_manage_teachers')

@superuser_required
def admin_manage_courses(request):
    courses = Course.objects.all().order_by('-created_at')
    return render(request, 'dashboards/manage_courses.html', {'courses': courses})

@superuser_required
def admin_add_course(request):
    if request.method == 'POST':
        name = request.POST.get('name')
        description = request.POST.get('description')
        duration = request.POST.get('duration')
        teacher_ids = request.POST.getlist('teachers')
        
        course = Course.objects.create(name=name, duration=duration, description=description)
        if teacher_ids:
            teachers = User.objects.filter(id__in=teacher_ids, role='Teacher')
            course.teachers.set(teachers)
            
        messages.success(request, "Course added successfully!")
        return redirect('admin_manage_courses')
    
    teachers = User.objects.filter(role='Teacher', status='Active')
    return render(request, 'dashboards/add_course.html', {'teachers': teachers})

@superuser_required
def admin_edit_course(request, course_id):
    course = get_object_or_404(Course, id=course_id)
    
    if request.method == 'POST':
        name = request.POST.get('name')
        description = request.POST.get('description')
        duration = request.POST.get('duration')
        teacher_ids = request.POST.getlist('teachers')
        
        course.name = name
        course.description = description
        course.duration = duration
        course.save()
        
        if teacher_ids:
            teachers = User.objects.filter(id__in=teacher_ids, role='Teacher')
            course.teachers.set(teachers)
        else:
            course.teachers.clear()
            
        messages.success(request, "Course updated successfully!")
        return redirect('admin_manage_courses')
    
    teachers = User.objects.filter(role='Teacher', status='Active')
    selected_teacher_ids = course.teachers.values_list('id', flat=True)
    return render(request, 'dashboards/edit_course.html', {
        'course': course, 
        'teachers': teachers,
        'selected_teacher_ids': selected_teacher_ids
    })


@login_required
def student_profile(request):
    if request.user.role != 'Student':
        return redirect('user_login')
    
    if request.method == 'POST':
        request.user.fullname = request.POST.get('fullname')
        request.user.phone = request.POST.get('phone')
        request.user.address = request.POST.get('address')
        if request.FILES.get('profile'):
            request.user.profile = request.FILES.get('profile')
        request.user.save()
        messages.success(request, "Profile updated successfully!")
        return redirect('student_profile')
        
    return render(request, 'dashboards/student_profile.html')

@login_required
def teacher_profile(request):
    if request.user.role != 'Teacher':
        return redirect('user_login')
        
    if request.method == 'POST':
        request.user.fullname = request.POST.get('fullname')
        request.user.phone = request.POST.get('phone')
        request.user.address = request.POST.get('address')
        request.user.subject = request.POST.get('subject')
        if request.FILES.get('profile'):
            request.user.profile = request.FILES.get('profile')
        request.user.save()
        messages.success(request, "Profile updated successfully!")
        return redirect('teacher_profile')
        
    return render(request, 'dashboards/teacher_profile.html')

@login_required
def student_mark_attendance(request):
    if request.user.role != 'Student':
        return redirect('user_login')
        
    teachers = User.objects.filter(role='Teacher', status='Active')
    today = timezone.now().date()
    
    # Get attendance marked by this student today
    marked_today = Attendance.objects.filter(student=request.user, date=today).values_list('teacher_id', flat=True)
    
    if request.method == 'POST':
        teacher_id = request.POST.get('teacher_id')
        teacher = User.objects.get(id=teacher_id, role='Teacher')
        
        if teacher_id in marked_today:
            messages.warning(request, f"Attendance already marked for {teacher.fullname} today.")
        else:
            Attendance.objects.create(student=request.user, teacher=teacher, date=today)
            messages.success(request, f"Attendance marked for {teacher.fullname} successfully.")
        return redirect('student_mark_attendance')
        
    # Get attendance history
    attendance_history = Attendance.objects.filter(student=request.user).select_related('teacher').order_by('-date', 'teacher__fullname')
    
    history_by_date = {}
    for record in attendance_history:
        date_str = record.date.strftime('%b %d, %Y')
        if date_str not in history_by_date:
            history_by_date[date_str] = []
        history_by_date[date_str].append(record)
        
    return render(request, 'dashboards/mark_attendance.html', {
        'teachers': teachers,
        'marked_today': marked_today,
        'history_by_date': history_by_date
    })

@login_required
def teacher_view_attendance(request):
    if request.user.role != 'Teacher':
        return redirect('user_login')
        
    attendance_records = Attendance.objects.filter(teacher=request.user).order_by('-date', '-marked_at')
    
    # Group by date for easier display
    records_by_date = {}
    for record in attendance_records:
        date_str = record.date.strftime('%Y-%m-%d')
        if date_str not in records_by_date:
            records_by_date[date_str] = []
        records_by_date[date_str].append(record)
        
    return render(request, 'dashboards/view_attendance.html', {
        'records_by_date': records_by_date
    })

@login_required
def teacher_notes(request):
    if request.user.role != 'Teacher':
        return redirect('user_login')
        
    notes = Note.objects.filter(teacher=request.user).order_by('-created_at')
    
    if request.method == 'POST':
        title = request.POST.get('title')
        description = request.POST.get('description')
        file = request.FILES.get('file')
        
        # Determine note type from file extension
        if file:
            ext = file.name.split('.')[-1].lower()
            if ext in ['pdf']:
                note_type = 'PDF'
            elif ext in ['jpg', 'jpeg', 'png', 'gif']:
                note_type = 'Image'
            elif ext in ['mp4', 'mov', 'avi', 'mkv']:
                note_type = 'Video'
            else:
                messages.error(request, "Unsupported file format.")
                return redirect('teacher_notes')
                
            Note.objects.create(
                teacher=request.user,
                subject=request.user.subject or "General",
                title=title,
                description=description,
                file=file,
                note_type=note_type
            )
            messages.success(request, "Note uploaded successfully!")
            return redirect('teacher_notes')
            
    return render(request, 'dashboards/teacher_notes.html', {'notes': notes})

@login_required
def student_notes(request):
    if request.user.role != 'Student':
        return redirect('user_login')
        
    subjects = Note.objects.values_list('subject', flat=True).distinct()
    selected_subject = request.GET.get('subject')
    
    if selected_subject:
        notes = Note.objects.filter(subject=selected_subject).order_by('-created_at')
    else:
        notes = Note.objects.all().order_by('-created_at')
        
    return render(request, 'dashboards/student_notes.html', {
        'notes': notes,
        'subjects': subjects,
        'selected_subject': selected_subject
    })

@login_required
def student_submit_assignment(request):
    if request.user.role != 'Student':
        return redirect('user_login')
        
    teachers = User.objects.filter(role='Teacher', status='Active')
    
    if request.method == 'POST':
        teacher_id = request.POST.get('teacher_id')
        title = request.POST.get('title')
        description = request.POST.get('description')
        file = request.FILES.get('file')
        
        teacher = User.objects.get(id=teacher_id, role='Teacher')
        
        Assignment.objects.create(
            student=request.user,
            teacher=teacher,
            title=title,
            description=description,
            file=file
        )
        messages.success(request, f"Assignment '{title}' submitted to {teacher.fullname} successfully!")
        return redirect('student_dashboard')
        
    return render(request, 'dashboards/student_submit_assignment.html', {'teachers': teachers})

@login_required
def student_view_assignments(request):
    if request.user.role != 'Student':
        return redirect('user_login')
        
    assignments = Assignment.objects.filter(student=request.user).order_by('-submitted_at')
    return render(request, 'dashboards/student_view_assignments.html', {'assignments': assignments})

@login_required
def teacher_view_assignments(request):
    if request.user.role != 'Teacher':
        return redirect('user_login')
        
    assignments = Assignment.objects.filter(teacher=request.user).order_by('-submitted_at')
    return render(request, 'dashboards/teacher_view_assignments.html', {'assignments': assignments})

@login_required
def grade_assignment(request, assignment_id):
    if request.user.role != 'Teacher':
        return redirect('user_login')
        
    assignment = get_object_or_404(Assignment, id=assignment_id, teacher=request.user)
    
    if request.method == 'POST':
        marks = request.POST.get('marks')
        status = request.POST.get('status')
        
        assignment.marks = marks
        assignment.status = status
        assignment.save()
        
        messages.success(request, f"Assignment graded and status updated to {status}!")
        return redirect('teacher_view_assignments')
    
    return redirect('teacher_view_assignments')

@login_required
def delete_note(request, note_id):
    if request.user.role != 'Teacher':
        messages.error(request, "Access denied.")
        return redirect('teacher_notes')
    note = get_object_or_404(Note, id=note_id, teacher=request.user)
    note.delete()
    messages.success(request, "Note deleted successfully.")
    return redirect('teacher_notes')

# MCQ Exam Views - Teacher Side
@login_required
def teacher_manage_exams(request):
    if request.user.role != 'Teacher':
        return redirect('user_login')
    exams = MCQExam.objects.filter(teacher=request.user).order_by('-created_at')
    return render(request, 'dashboards/teacher_manage_exams.html', {'exams': exams})

@login_required
def teacher_create_exam(request):
    if request.user.role != 'Teacher':
        return redirect('user_login')
    if request.method == 'POST':
        title = request.POST.get('title')
        description = request.POST.get('description')
        MCQExam.objects.create(teacher=request.user, title=title, description=description)
        messages.success(request, "Exam created successfully! Now add some questions.")
        return redirect('teacher_manage_exams')
    return render(request, 'dashboards/teacher_create_exam.html')

@login_required
def teacher_add_question(request, exam_id):
    if request.user.role != 'Teacher':
        return redirect('user_login')
    exam = get_object_or_404(MCQExam, id=exam_id, teacher=request.user)
    if exam.is_published:
        messages.warning(request, "Cannot edit questions of a published exam. Unpublish it first.")
        return redirect('teacher_manage_exams')
    
    if request.method == 'POST':
        question_text = request.POST.get('question_text')
        option1 = request.POST.get('option1')
        option2 = request.POST.get('option2')
        option3 = request.POST.get('option3')
        option4 = request.POST.get('option4')
        correct_option = request.POST.get('correct_option')
        
        MCQQuestion.objects.create(
            exam=exam,
            question_text=question_text,
            option1=option1,
            option2=option2,
            option3=option3,
            option4=option4,
            correct_option=correct_option
        )
        messages.success(request, "Question added successfully!")
        if 'add_another' in request.POST:
            return redirect('teacher_add_question', exam_id=exam.id)
        return redirect('teacher_manage_exams')
    
    questions = exam.questions.all()
    return render(request, 'dashboards/teacher_add_question.html', {'exam': exam, 'questions': questions})

@login_required
def teacher_publish_exam(request, exam_id):
    if request.user.role != 'Teacher':
        return redirect('user_login')
    exam = get_object_or_404(MCQExam, id=exam_id, teacher=request.user)
    
    if not exam.questions.exists():
        messages.error(request, "Cannot publish an exam without questions.")
        return redirect('teacher_manage_exams')
        
    exam.is_published = not exam.is_published
    exam.save()
    status = "published" if exam.is_published else "unpublished"
    messages.success(request, f"Exam {status} successfully!")
    return redirect('teacher_manage_exams')

@login_required
def teacher_view_exam_results(request, exam_id):
    if request.user.role != 'Teacher':
        return redirect('user_login')
    exam = get_object_or_404(MCQExam, id=exam_id, teacher=request.user)
    results = MCQResult.objects.filter(exam=exam).select_related('student').order_by('-marks')
    return render(request, 'dashboards/teacher_view_exam_results.html', {'exam': exam, 'results': results})

# MCQ Exam Views - Student Side
@login_required
def student_list_exams(request):
    if request.user.role != 'Student':
        return redirect('user_login')
    # Show exams the student hasn't taken yet
    taken_exam_ids = MCQResult.objects.filter(student=request.user).values_list('exam_id', flat=True)
    exams = MCQExam.objects.filter(is_published=True).exclude(id__in=taken_exam_ids).order_by('-created_at')
    results = MCQResult.objects.filter(student=request.user).order_by('-submitted_at')
    return render(request, 'dashboards/student_list_exams.html', {'exams': exams, 'results': results})

@login_required
def student_take_exam(request, exam_id):
    if request.user.role != 'Student':
        return redirect('user_login')
    exam = get_object_or_404(MCQExam, id=exam_id, is_published=True)
    
    if MCQResult.objects.filter(student=request.user, exam=exam).exists():
        messages.warning(request, "You have already taken this exam.")
        return redirect('student_list_exams')
        
    questions = exam.questions.all()
    if not questions.exists():
        messages.error(request, "This exam has no questions.")
        return redirect('student_list_exams')

    if request.method == 'POST':
        score = 0
        total_questions = questions.count()
        for question in questions:
            selected_option = request.POST.get(f'question_{question.id}')
            if selected_option and int(selected_option) == question.correct_option:
                score += 1
        
        final_marks = (score / total_questions) * 100
        score = 0 # Reset score for the second loop
        # Create result object first
        result = MCQResult.objects.create(student=request.user, exam=exam, marks=0) 
        for question in questions:
            selected_option_str = request.POST.get(f'question_{question.id}')
            selected_option = int(selected_option_str) if selected_option_str else 0
            is_correct = (selected_option == question.correct_option)
            if is_correct:
                score += 1
            MCQAnswer.objects.create(
                result=result,
                question=question,
                selected_option=selected_option,
                is_correct=is_correct
            )
        final_marks = (score / total_questions) * 100
        result.marks = final_marks
        result.save()

        messages.success(request, f"Exam submitted! Your score: {final_marks:.2f}%")
        return redirect('student_list_exams')
        
    return render(request, 'dashboards/student_take_exam.html', {'exam': exam, 'questions': questions})

@login_required
def student_exam_detail(request, result_id):
    if request.user.role != 'Student':
        return redirect('user_login')
    result = get_object_or_404(MCQResult, id=result_id, student=request.user)
    answers = MCQAnswer.objects.filter(result=result).select_related('question')
    return render(request, 'dashboards/student_exam_detail.html', {
        'result': result,
        'answers': answers
    })

@login_required
def teacher_view_student_exam_detail(request, result_id):
    if request.user.role != 'Teacher':
        return redirect('user_login')
    result = get_object_or_404(MCQResult, id=result_id, exam__teacher=request.user)
    answers = MCQAnswer.objects.filter(result=result).select_related('question')
    return render(request, 'dashboards/student_exam_detail.html', {
        'result': result,
        'answers': answers,
        'is_teacher': True
    })

# Homework Views - Teacher
@login_required
def teacher_homework(request):
    if request.user.role != 'Teacher':
        return redirect('user_login')
    
    homework_list = Homework.objects.filter(teacher=request.user).order_by('-created_at')
    
    if request.method == 'POST':
        title = request.POST.get('title')
        subject = request.POST.get('subject')
        description = request.POST.get('description')
        file = request.FILES.get('file')
        
        Homework.objects.create(
            teacher=request.user,
            title=title,
            subject=subject,
            description=description,
            file=file
        )
        messages.success(request, "Homework assigned successfully!")
        return redirect('teacher_homework')
        
    return render(request, 'dashboards/teacher_homework.html', {'homework_list': homework_list})

@login_required
def teacher_view_homework_submissions(request, homework_id):
    if request.user.role != 'Teacher':
        return redirect('user_login')
    
    homework = get_object_or_404(Homework, id=homework_id, teacher=request.user)
    submissions = homework.submissions.all().select_related('student').order_by('-submitted_at')
    
    return render(request, 'dashboards/view_homework_submissions.html', {
        'homework': homework,
        'submissions': submissions
    })

@login_required
def teacher_grade_homework(request, submission_id):
    if request.user.role != 'Teacher':
        return redirect('user_login')
    
    submission = get_object_or_404(HomeworkSubmission, id=submission_id, homework__teacher=request.user)
    
    if request.method == 'POST':
        marks = request.POST.get('marks')
        feedback = request.POST.get('feedback')
        
        submission.marks = marks
        submission.feedback = feedback
        submission.status = 'Graded'
        submission.save()
        
        messages.success(request, f"Submission for {submission.student.fullname} graded!")
        return redirect('teacher_view_homework_submissions', homework_id=submission.homework.id)
        
    return redirect('teacher_view_homework_submissions', homework_id=submission.homework.id)

# Homework Views - Student
@login_required
def student_homework(request):
    if request.user.role != 'Student':
        return redirect('user_login')
    
    # Show all homework, and include student's submission status
    homework_list = Homework.objects.all().order_by('-created_at')
    
    # Map submissions to homework IDs for the current student
    student_submissions = HomeworkSubmission.objects.filter(student=request.user).values_list('homework_id', flat=True)
    
    return render(request, 'dashboards/student_homework.html', {
        'homework_list': homework_list,
        'student_submissions': student_submissions
    })

@login_required
def student_submit_homework(request, homework_id):
    if request.user.role != 'Student':
        return redirect('user_login')
    
    homework = get_object_or_404(Homework, id=homework_id)
    
    # Check if already submitted
    existing_submission = HomeworkSubmission.objects.filter(student=request.user, homework=homework).first()
    
    if request.method == 'POST':
        file = request.FILES.get('file')
        if not file:
            messages.error(request, "Please select a file to upload.")
            return redirect('student_submit_homework', homework_id=homework_id)
            
        if existing_submission:
            # Update existing
            existing_submission.file = file
            existing_submission.submitted_at = timezone.now()
            existing_submission.status = 'Pending' # Reset to pending if re-submitted
            existing_submission.save()
            messages.success(request, "Homework resubmitted successfully!")
        else:
            # Create new
            HomeworkSubmission.objects.create(
                homework=homework,
                student=request.user,
                file=file
            )
            messages.success(request, "Homework submitted successfully!")
        return redirect('student_homework')
        
    return render(request, 'dashboards/submit_homework.html', {
        'homework': homework,
        'submission': existing_submission
    })


# ── Published Assignments – Teacher ────────────────────────────────────────────

@login_required
def teacher_manage_assignments(request):
    if request.user.role != 'Teacher':
        return redirect('user_login')

    assignments = PublishedAssignment.objects.filter(teacher=request.user).order_by('-created_at')

    if request.method == 'POST':
        title = request.POST.get('title', '').strip()
        description = request.POST.get('description', '').strip()
        due_date = request.POST.get('due_date') or None
        file = request.FILES.get('file')
        if title:
            PublishedAssignment.objects.create(
                teacher=request.user,
                title=title,
                description=description,
                due_date=due_date,
                file=file
            )
            messages.success(request, 'Assignment published successfully.')
            return redirect('teacher_manage_assignments')

    return render(request, 'dashboards/teacher_manage_assignments.html', {
        'assignments': assignments
    })


@login_required
def teacher_view_assignment_submissions(request, assignment_id):
    if request.user.role != 'Teacher':
        return redirect('user_login')
    assignment = get_object_or_404(PublishedAssignment, id=assignment_id, teacher=request.user)
    submissions = PublishedAssignmentSubmission.objects.filter(assignment=assignment).select_related('student').order_by('-submitted_at')
    return render(request, 'dashboards/teacher_assignment_submissions.html', {
        'assignment': assignment,
        'submissions': submissions
    })


@login_required
def teacher_grade_assignment_submission(request, submission_id):
    if request.user.role != 'Teacher':
        return redirect('user_login')
    submission = get_object_or_404(PublishedAssignmentSubmission, id=submission_id, assignment__teacher=request.user)
    if request.method == 'POST':
        marks = request.POST.get('marks')
        feedback = request.POST.get('feedback', '').strip()
        submission.marks = marks if marks else None
        submission.feedback = feedback
        submission.status = 'Graded'
        submission.save()
        messages.success(request, 'Submission graded successfully.')
        return redirect('teacher_view_assignment_submissions', assignment_id=submission.assignment.id)
    return render(request, 'dashboards/grade_assignment_submission.html', {'submission': submission})


# ── Published Assignments – Student ────────────────────────────────────────────

@login_required
def student_list_published_assignments(request):
    if request.user.role != 'Student':
        return redirect('user_login')
    assignments = PublishedAssignment.objects.all().order_by('-created_at')
    
    # Get all submissions for this student and map them to assignment IDs
    submissions = PublishedAssignmentSubmission.objects.filter(student=request.user)
    submission_map = {s.assignment_id: s for s in submissions}
    
    # Attach submission to each assignment object for easy access in template
    for a in assignments:
        a.user_submission = submission_map.get(a.id)
        
    return render(request, 'dashboards/student_assignments.html', {
        'assignments': assignments,
    })


@login_required
def student_submit_published_assignment(request, assignment_id):
    if request.user.role != 'Student':
        return redirect('user_login')
    assignment = get_object_or_404(PublishedAssignment, id=assignment_id)
    existing = PublishedAssignmentSubmission.objects.filter(assignment=assignment, student=request.user).first()

    if request.method == 'POST' and not existing:
        file = request.FILES.get('file')
        if file:
            PublishedAssignmentSubmission.objects.create(
                assignment=assignment,
                student=request.user,
                file=file
            )
            messages.success(request, 'Assignment submitted successfully.')
            return redirect('student_list_published_assignments')
        else:
            messages.error(request, 'Please upload a file.')

    return render(request, 'dashboards/student_submit_assignment.html', {
        'assignment': assignment,
        'existing': existing
    })
