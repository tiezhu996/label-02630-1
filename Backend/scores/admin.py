from django.contrib import admin
from .models import Student, Score

@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ['student_id', 'name', 'created_at']
    search_fields = ['student_id', 'name']

@admin.register(Score)
class ScoreAdmin(admin.ModelAdmin):
    list_display = ['student', 'chinese', 'math', 'english', 'created_at']
    search_fields = ['student__student_id', 'student__name']
    list_filter = ['created_at']
