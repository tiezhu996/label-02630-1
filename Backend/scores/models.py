from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator

class Student(models.Model):
    """学生模型"""
    student_id = models.CharField('学号', max_length=20, unique=True, db_index=True)
    name = models.CharField('姓名', max_length=50, db_index=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        verbose_name = '学生'
        verbose_name_plural = '学生'
        ordering = ['student_id']
        indexes = [
            models.Index(fields=['student_id', 'name']),
        ]

    def __str__(self):
        return f'{self.student_id} - {self.name}'


class Score(models.Model):
    """成绩模型"""
    student = models.ForeignKey(Student, on_delete=models.CASCADE, 
                                related_name='scores', verbose_name='学生')
    chinese = models.DecimalField('语文', max_digits=5, decimal_places=2, default=0, db_index=True,
                                   validators=[MinValueValidator(0), MaxValueValidator(100)])
    math = models.DecimalField('数学', max_digits=5, decimal_places=2, default=0, db_index=True,
                               validators=[MinValueValidator(0), MaxValueValidator(100)])
    english = models.DecimalField('英语', max_digits=5, decimal_places=2, default=0, db_index=True,
                                  validators=[MinValueValidator(0), MaxValueValidator(100)])
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        verbose_name = '成绩'
        verbose_name_plural = '成绩'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['student', 'created_at']),
        ]

    def __str__(self):
        return f'{self.student.name} - 语文:{self.chinese} 数学:{self.math} 英语:{self.english}'

    @property
    def total(self):
        return self.chinese + self.math + self.english

    @property
    def average(self):
        return round((self.chinese + self.math + self.english) / 3, 1)
