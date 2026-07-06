from django.contrib import admin
from .models import User, Attendance, Note, Course

@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ('email', 'fullname', 'role', 'subject', 'status', 'is_staff')
    list_filter = ('role', 'status', 'is_staff', 'subject')
    search_fields = ('email', 'fullname', 'subject')

@admin.register(Attendance)
class AttendanceAdmin(admin.ModelAdmin):
    list_display = ('student', 'teacher', 'date', 'marked_at')
    list_filter = ('date', 'teacher')
    search_fields = ('student__fullname', 'teacher__fullname')

@admin.register(Note)
class NoteAdmin(admin.ModelAdmin):
    list_display = ('title', 'subject', 'teacher', 'note_type', 'created_at')
    list_filter = ('subject', 'note_type', 'teacher')
    search_fields = ('title', 'description', 'subject')

@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ('name', 'created_at')
    search_fields = ('name',)
    filter_horizontal = ('teachers',)
