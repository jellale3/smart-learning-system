from django.db import models
from django.contrib.auth.models import AbstractUser, BaseUserManager

# Create your models here.

class CustomUserManager(BaseUserManager):
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError("The Email field must be set")
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)

        if extra_fields.get("is_staff") is not True:
            raise ValueError("Superuser must have is_staff=True.")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Superuser must have is_superuser=True.")

        return self.create_user(email, password, **extra_fields)


# Custom user model
class User(AbstractUser):
    email = models.EmailField(unique=True)  
    phone = models.CharField(max_length=15, null=True, blank=True)
    fullname = models.CharField(max_length=100, null=True, blank=True)
    address = models.TextField()
    profile = models.ImageField(upload_to="profile/")
    role = models.CharField(max_length=100, null=True, blank=True)
    status = models.CharField(max_length=100, null=True, blank=True)
    subject = models.CharField(max_length=150, null=True, blank=True)
    username = None

    objects = CustomUserManager()

    class Meta:
        db_table = 'user'

    def __str__(self):
        return self.fullname

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

class Attendance(models.Model):
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='attendances_marked')
    teacher = models.ForeignKey(User, on_delete=models.CASCADE, related_name='student_attendances')
    date = models.DateField()
    status = models.CharField(max_length=20, default='Present')
    marked_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('student', 'teacher', 'date')
        db_table = 'attendance'

    def __str__(self):
        return f"{self.student.fullname} - {self.teacher.fullname} ({self.date})"

class Note(models.Model):
    NOTE_TYPES = (
        ('PDF', 'PDF Document'),
        ('Image', 'Image'),
        ('Video', 'Video'),
    )
    
    teacher = models.ForeignKey(User, on_delete=models.CASCADE, related_name='uploaded_notes')
    subject = models.CharField(max_length=150)
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True, null=True)
    file = models.FileField(upload_to='notes/')
    note_type = models.CharField(max_length=10, choices=NOTE_TYPES)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.title} ({self.subject})"

class Assignment(models.Model):
    STATUS_CHOICES = (
        ('Pending', 'Pending'),
        ('Graded', 'Graded'),
        ('Published', 'Published'),
    )
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='submitted_assignments')
    teacher = models.ForeignKey(User, on_delete=models.CASCADE, related_name='received_assignments')
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True, null=True)
    file = models.FileField(upload_to='assignments/')
    marks = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Pending')
    submitted_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.title} - {self.student.fullname}"

class MCQExam(models.Model):
    teacher = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_exams')
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True, null=True)
    is_published = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title

class MCQQuestion(models.Model):
    exam = models.ForeignKey(MCQExam, on_delete=models.CASCADE, related_name='questions')
    question_text = models.TextField()
    option1 = models.CharField(max_length=255)
    option2 = models.CharField(max_length=255)
    option3 = models.CharField(max_length=255)
    option4 = models.CharField(max_length=255)
    correct_option = models.IntegerField(help_text="Enter 1, 2, 3, or 4")

    def __str__(self):
        return f"Q: {self.question_text[:50]}"

class MCQResult(models.Model):
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='exam_results')
    exam = models.ForeignKey(MCQExam, on_delete=models.CASCADE)
    marks = models.DecimalField(max_digits=5, decimal_places=2)
    submitted_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.student.fullname} - {self.exam.title}: {self.marks}"

class MCQAnswer(models.Model):
    result = models.ForeignKey(MCQResult, on_delete=models.CASCADE, related_name='answers')
    question = models.ForeignKey(MCQQuestion, on_delete=models.CASCADE)
    selected_option = models.IntegerField()
    is_correct = models.BooleanField()

    def __str__(self):
        return f"{self.result.student.fullname} - {self.question.id}: {self.is_correct}"

class Homework(models.Model):
    teacher = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_homework')
    subject = models.CharField(max_length=150)
    title = models.CharField(max_length=255)
    description = models.TextField()
    file = models.FileField(upload_to='homework/assignments/', null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.title} ({self.subject})"

class HomeworkSubmission(models.Model):
    homework = models.ForeignKey(Homework, on_delete=models.CASCADE, related_name='submissions')
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='homework_submissions')
    file = models.FileField(upload_to='homework/submissions/')
    marks = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    feedback = models.TextField(null=True, blank=True)
    status = models.CharField(max_length=20, default='Pending') # Pending, Graded
    submitted_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.student.fullname} - {self.homework.title}"

class Course(models.Model):
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True, null=True)
    duration = models.CharField(max_length=100, blank=True, null=True)
    teachers = models.ManyToManyField(User, limit_choices_to={'role': 'Teacher'}, related_name='courses', blank=True)
    students = models.ManyToManyField(User, limit_choices_to={'role': 'Student'}, related_name='enrolled_courses', blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class PublishedAssignment(models.Model):
    teacher = models.ForeignKey(User, on_delete=models.CASCADE, related_name='published_assignments')
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True, null=True)
    file = models.FileField(upload_to='published_assignments/', null=True, blank=True)
    due_date = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.title} by {self.teacher.fullname}"


class PublishedAssignmentSubmission(models.Model):
    STATUS_CHOICES = (
        ('Pending', 'Pending'),
        ('Graded', 'Graded'),
    )
    assignment = models.ForeignKey(PublishedAssignment, on_delete=models.CASCADE, related_name='submissions')
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='assignment_submissions')
    file = models.FileField(upload_to='assignment_submissions/')
    marks = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    feedback = models.TextField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Pending')
    submitted_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.student.fullname} -> {self.assignment.title}"

