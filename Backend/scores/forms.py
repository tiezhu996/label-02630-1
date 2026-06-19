from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator, MaxValueValidator
from .models import Student, Score


class UserRegisterForm(UserCreationForm):
    """用户注册表单（新用户固定为普通用户，非管理员）"""
    email = forms.EmailField(required=False, label='邮箱')

    class Meta:
        model = User
        fields = ['username', 'email', 'password1', 'password2']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs['class'] = 'form-control'
            field.help_text = None

    def save(self, commit=True):
        user = super().save(commit=False)
        user.is_staff = False
        user.is_superuser = False
        if commit:
            user.save()
        return user


class UserLoginForm(forms.Form):
    """用户登录表单"""
    username = forms.CharField(max_length=150, label='用户名',
                               widget=forms.TextInput(attrs={'class': 'form-control'}))
    password = forms.CharField(label='密码',
                               widget=forms.PasswordInput(attrs={'class': 'form-control'}))


class StudentForm(forms.ModelForm):
    """学生信息表单"""
    class Meta:
        model = Student
        fields = ['student_id', 'name']
        widgets = {
            'student_id': forms.TextInput(attrs={'class': 'form-control'}),
            'name': forms.TextInput(attrs={'class': 'form-control'}),
        }

    def clean_student_id(self):
        student_id = self.cleaned_data.get('student_id')
        if not student_id:
            return student_id
        qs = Student.objects.filter(student_id=student_id.strip())
        if self.instance and self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise forms.ValidationError('具有学号的学生已存在。')
        return student_id.strip()


class ScoreForm(forms.ModelForm):
    """成绩表单"""
    class Meta:
        model = Score
        fields = ['student', 'chinese', 'math', 'english']
        widgets = {
            'student': forms.Select(attrs={'class': 'form-control'}),
            'chinese': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'math': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'english': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # 编辑时不限制学生选择，新增时只显示没有成绩的学生
        if not self.instance.pk:
            students_with_scores = Score.objects.values_list('student_id', flat=True)
            self.fields['student'].queryset = Student.objects.exclude(pk__in=students_with_scores)

    def clean_student(self):
        student = self.cleaned_data.get('student')
        # 新增时检查该学生是否已有成绩
        if not self.instance.pk and student:
            if Score.objects.filter(student=student).exists():
                raise forms.ValidationError('该学生已有成绩记录，不能重复添加')
        return student


class ScoreSearchForm(forms.Form):
    """成绩查询表单"""
    student_id = forms.CharField(max_length=20, required=False, label='学号',
                                 widget=forms.TextInput(attrs={'class': 'form-control'}))
    name = forms.CharField(max_length=50, required=False, label='姓名',
                           widget=forms.TextInput(attrs={'class': 'form-control'}))
    subject = forms.ChoiceField(choices=[('', '全部'), ('chinese', '语文'), 
                                         ('math', '数学'), ('english', '英语')],
                                required=False, label='科目',
                                widget=forms.Select(attrs={'class': 'form-control'}))
    min_score = forms.DecimalField(max_digits=5, decimal_places=2, required=False,
                                   validators=[MinValueValidator(0), MaxValueValidator(100)],
                                   label='最低分',
                                   widget=forms.NumberInput(attrs={'class': 'form-control'}))
    max_score = forms.DecimalField(max_digits=5, decimal_places=2, required=False,
                                   validators=[MinValueValidator(0), MaxValueValidator(100)],
                                   label='最高分',
                                   widget=forms.NumberInput(attrs={'class': 'form-control'}))
