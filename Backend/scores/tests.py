"""
学生成绩管理系统单元测试
覆盖模型、表单、视图的核心功能
"""
from decimal import Decimal
from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth.models import User
from .models import Student, Score
from .forms import (
    UserRegisterForm, UserLoginForm, StudentForm, 
    ScoreForm, ScoreSearchForm
)


class StudentModelTest(TestCase):
    """学生模型测试"""
    
    def setUp(self):
        self.student = Student.objects.create(
            student_id='2024001',
            name='张三'
        )
    
    def test_student_creation(self):
        """测试学生创建"""
        self.assertEqual(self.student.student_id, '2024001')
        self.assertEqual(self.student.name, '张三')
    
    def test_student_str(self):
        """测试学生字符串表示"""
        self.assertEqual(str(self.student), '2024001 - 张三')
    
    def test_student_id_unique(self):
        """测试学号唯一性"""
        with self.assertRaises(Exception):
            Student.objects.create(student_id='2024001', name='李四')


class ScoreModelTest(TestCase):
    """成绩模型测试"""
    
    def setUp(self):
        self.student = Student.objects.create(
            student_id='2024001',
            name='张三'
        )
        self.score = Score.objects.create(
            student=self.student,
            chinese=Decimal('90.50'),
            math=Decimal('85.00'),
            english=Decimal('92.00')
        )
    
    def test_score_creation(self):
        """测试成绩创建"""
        self.assertEqual(self.score.chinese, Decimal('90.50'))
        self.assertEqual(self.score.math, Decimal('85.00'))
        self.assertEqual(self.score.english, Decimal('92.00'))

    def test_score_total(self):
        """测试总分计算"""
        expected_total = Decimal('90.50') + Decimal('85.00') + Decimal('92.00')
        self.assertEqual(self.score.total, expected_total)
    
    def test_score_average(self):
        """测试平均分计算"""
        expected_avg = round((Decimal('90.50') + Decimal('85.00') + Decimal('92.00')) / 3, 2)
        self.assertEqual(self.score.average, expected_avg)
    
    def test_score_str(self):
        """测试成绩字符串表示"""
        expected = '张三 - 语文:90.50 数学:85.00 英语:92.00'
        self.assertEqual(str(self.score), expected)
    
    def test_score_cascade_delete(self):
        """测试级联删除"""
        student_id = self.student.id
        self.student.delete()
        self.assertFalse(Score.objects.filter(student_id=student_id).exists())


class UserRegisterFormTest(TestCase):
    """用户注册表单测试"""
    
    def test_valid_form(self):
        """测试有效表单"""
        data = {
            'username': 'testuser',
            'email': 'test@example.com',
            'password1': 'TestPass123!',
            'password2': 'TestPass123!'
        }
        form = UserRegisterForm(data=data)
        self.assertTrue(form.is_valid())
    
    def test_password_mismatch(self):
        """测试密码不匹配"""
        data = {
            'username': 'testuser',
            'password1': 'TestPass123!',
            'password2': 'DifferentPass!'
        }
        form = UserRegisterForm(data=data)
        self.assertFalse(form.is_valid())
        self.assertIn('password2', form.errors)


class UserLoginFormTest(TestCase):
    """用户登录表单测试"""
    
    def test_valid_form(self):
        """测试有效表单"""
        data = {'username': 'testuser', 'password': 'testpass'}
        form = UserLoginForm(data=data)
        self.assertTrue(form.is_valid())
    
    def test_empty_username(self):
        """测试空用户名"""
        data = {'username': '', 'password': 'testpass'}
        form = UserLoginForm(data=data)
        self.assertFalse(form.is_valid())


class StudentFormTest(TestCase):
    """学生表单测试"""
    
    def test_valid_form(self):
        """测试有效表单"""
        data = {'student_id': '2024001', 'name': '张三'}
        form = StudentForm(data=data)
        self.assertTrue(form.is_valid())
    
    def test_empty_student_id(self):
        """测试空学号"""
        data = {'student_id': '', 'name': '张三'}
        form = StudentForm(data=data)
        self.assertFalse(form.is_valid())
    
    def test_empty_name(self):
        """测试空姓名"""
        data = {'student_id': '2024001', 'name': ''}
        form = StudentForm(data=data)
        self.assertFalse(form.is_valid())


class ScoreFormTest(TestCase):
    """成绩表单测试"""
    
    def setUp(self):
        self.student = Student.objects.create(
            student_id='2024001',
            name='张三'
        )
    
    def test_valid_form(self):
        """测试有效表单"""
        data = {
            'student': self.student.id,
            'chinese': '90.00',
            'math': '85.00',
            'english': '92.00'
        }
        form = ScoreForm(data=data)
        self.assertTrue(form.is_valid())
    
    def test_duplicate_score(self):
        """测试重复添加成绩"""
        Score.objects.create(
            student=self.student,
            chinese=Decimal('80.00'),
            math=Decimal('80.00'),
            english=Decimal('80.00')
        )
        data = {
            'student': self.student.id,
            'chinese': '90.00',
            'math': '85.00',
            'english': '92.00'
        }
        form = ScoreForm(data=data)
        self.assertFalse(form.is_valid())
        self.assertIn('student', form.errors)


class ScoreSearchFormTest(TestCase):
    """成绩查询表单测试"""
    
    def test_empty_form_valid(self):
        """测试空表单有效"""
        form = ScoreSearchForm(data={})
        self.assertTrue(form.is_valid())
    
    def test_partial_form_valid(self):
        """测试部分填写有效"""
        data = {'student_id': '2024001'}
        form = ScoreSearchForm(data=data)
        self.assertTrue(form.is_valid())

    def test_score_range_validators(self):
        """测试分数范围 0-100 校验"""
        # 超出范围应无效
        form = ScoreSearchForm(data={'subject': 'chinese', 'min_score': '-1'})
        self.assertFalse(form.is_valid())
        form = ScoreSearchForm(data={'subject': 'chinese', 'max_score': '101'})
        self.assertFalse(form.is_valid())
        # 范围内应有效
        form = ScoreSearchForm(data={'subject': 'chinese', 'min_score': '60', 'max_score': '90'})
        self.assertTrue(form.is_valid())


class AuthViewTest(TestCase):
    """认证视图测试"""
    
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            username='testuser',
            password='testpass123'
        )
    
    def test_register_get(self):
        """测试注册页面GET"""
        response = self.client.get(reverse('register'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'scores/register.html')
    
    def test_register_post_success(self):
        """测试注册成功"""
        data = {
            'username': 'newuser',
            'password1': 'NewPass123!',
            'password2': 'NewPass123!'
        }
        response = self.client.post(reverse('register'), data)
        self.assertEqual(response.status_code, 302)
        self.assertTrue(User.objects.filter(username='newuser').exists())
    
    def test_login_get(self):
        """测试登录页面GET"""
        response = self.client.get(reverse('login'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'scores/login.html')
    
    def test_login_post_success(self):
        """测试登录成功"""
        data = {'username': 'testuser', 'password': 'testpass123'}
        response = self.client.post(reverse('login'), data)
        self.assertEqual(response.status_code, 302)
    
    def test_login_post_fail(self):
        """测试登录失败"""
        data = {'username': 'testuser', 'password': 'wrongpass'}
        response = self.client.post(reverse('login'), data)
        self.assertEqual(response.status_code, 200)
    
    def test_logout(self):
        """测试登出"""
        self.client.login(username='testuser', password='testpass123')
        response = self.client.get(reverse('logout'))
        self.assertEqual(response.status_code, 302)


class IndexViewTest(TestCase):
    """首页视图测试"""
    
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            username='testuser',
            password='testpass123'
        )
    
    def test_index_requires_login(self):
        """测试首页需要登录"""
        response = self.client.get(reverse('index'))
        self.assertEqual(response.status_code, 302)
    
    def test_index_authenticated(self):
        """测试已登录访问首页"""
        self.client.login(username='testuser', password='testpass123')
        response = self.client.get(reverse('index'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'scores/index.html')


class StudentViewTest(TestCase):
    """学生管理视图测试"""
    
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            username='testuser',
            password='testpass123',
            is_staff=True
        )
        self.client.login(username='testuser', password='testpass123')
        self.student = Student.objects.create(
            student_id='2024001',
            name='张三'
        )
    
    def test_student_list(self):
        """测试学生列表"""
        response = self.client.get(reverse('student_list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '张三')
    
    def test_student_list_search(self):
        """测试学生搜索"""
        response = self.client.get(reverse('student_list'), {'search': '张三'})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '张三')
    
    def test_student_add_get(self):
        """测试添加学生页面"""
        response = self.client.get(reverse('student_add'))
        self.assertEqual(response.status_code, 200)
    
    def test_student_add_post(self):
        """测试添加学生"""
        data = {'student_id': '2024002', 'name': '李四'}
        response = self.client.post(reverse('student_add'), data)
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Student.objects.filter(student_id='2024002').exists())
    
    def test_student_edit_get(self):
        """测试编辑学生页面"""
        response = self.client.get(
            reverse('student_edit', kwargs={'pk': self.student.pk})
        )
        self.assertEqual(response.status_code, 200)
    
    def test_student_edit_post(self):
        """测试编辑学生"""
        data = {'student_id': '2024001', 'name': '张三改'}
        response = self.client.post(
            reverse('student_edit', kwargs={'pk': self.student.pk}),
            data
        )
        self.assertEqual(response.status_code, 302)
        self.student.refresh_from_db()
        self.assertEqual(self.student.name, '张三改')
    
    def test_student_delete(self):
        """测试删除学生（POST 请求）"""
        response = self.client.post(
            reverse('student_delete', kwargs={'pk': self.student.pk})
        )
        self.assertEqual(response.status_code, 302)
        self.assertFalse(Student.objects.filter(pk=self.student.pk).exists())

    def test_student_delete_get_rejected(self):
        """测试 GET 请求删除被拒绝"""
        pk = self.student.pk
        response = self.client.get(
            reverse('student_delete', kwargs={'pk': pk})
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Student.objects.filter(pk=pk).exists())
    
    def test_student_not_found(self):
        """测试学生不存在"""
        response = self.client.get(
            reverse('student_edit', kwargs={'pk': 9999})
        )
        self.assertEqual(response.status_code, 302)  # 重定向到列表页


class ScoreViewTest(TestCase):
    """成绩管理视图测试"""
    
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            username='testuser',
            password='testpass123',
            is_staff=True
        )
        self.client.login(username='testuser', password='testpass123')
        self.student = Student.objects.create(
            student_id='2024001',
            name='张三'
        )
        self.score = Score.objects.create(
            student=self.student,
            chinese=Decimal('90.00'),
            math=Decimal('85.00'),
            english=Decimal('92.00')
        )
    
    def test_score_list(self):
        """测试成绩列表"""
        response = self.client.get(reverse('score_list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '张三')
    
    def test_score_list_filter_by_student_id(self):
        """测试按学号筛选"""
        response = self.client.get(
            reverse('score_list'),
            {'student_id': '2024001'}
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '张三')
    
    def test_score_list_filter_by_name(self):
        """测试按姓名筛选"""
        response = self.client.get(
            reverse('score_list'),
            {'name': '张三'}
        )
        self.assertEqual(response.status_code, 200)
    
    def test_score_list_filter_by_score_range(self):
        """测试按分数范围筛选"""
        response = self.client.get(
            reverse('score_list'),
            {'subject': 'chinese', 'min_score': '80', 'max_score': '100'}
        )
        self.assertEqual(response.status_code, 200)

    def test_score_list_score_range_without_subject_shows_warning(self):
        """测试仅填分数未选科目时提示选择科目"""
        response = self.client.get(
            reverse('score_list'),
            {'min_score': '60', 'max_score': '90'}
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '按分数范围查询请先选择科目')

    def test_score_list_only_min_score_without_subject_shows_warning(self):
        """测试只填最低分未选科目时提示选择科目"""
        response = self.client.get(
            reverse('score_list'),
            {'min_score': '60'}
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '按分数范围查询请先选择科目')

    def test_score_list_filter_by_subject_only_no_warning(self):
        """测试仅选科目不填分数不报错、无多余提示"""
        response = self.client.get(
            reverse('score_list'),
            {'subject': 'chinese'}
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '张三')

    def test_score_add_get(self):
        """测试添加成绩页面"""
        response = self.client.get(reverse('score_add'))
        self.assertEqual(response.status_code, 200)
    
    def test_score_add_post(self):
        """测试添加成绩"""
        new_student = Student.objects.create(
            student_id='2024002',
            name='李四'
        )
        data = {
            'student': new_student.id,
            'chinese': '88.00',
            'math': '90.00',
            'english': '85.00'
        }
        response = self.client.post(reverse('score_add'), data)
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Score.objects.filter(student=new_student).exists())
    
    def test_score_edit_get(self):
        """测试编辑成绩页面"""
        response = self.client.get(
            reverse('score_edit', kwargs={'pk': self.score.pk})
        )
        self.assertEqual(response.status_code, 200)
    
    def test_score_edit_post(self):
        """测试编辑成绩"""
        data = {
            'student': self.student.id,
            'chinese': '95.00',
            'math': '90.00',
            'english': '88.00'
        }
        response = self.client.post(
            reverse('score_edit', kwargs={'pk': self.score.pk}),
            data
        )
        self.assertEqual(response.status_code, 302)
        self.score.refresh_from_db()
        self.assertEqual(self.score.chinese, Decimal('95.00'))
    
    def test_score_delete(self):
        """测试删除成绩（POST 请求）"""
        response = self.client.post(
            reverse('score_delete', kwargs={'pk': self.score.pk})
        )
        self.assertEqual(response.status_code, 302)
        self.assertFalse(Score.objects.filter(pk=self.score.pk).exists())

    def test_score_delete_get_rejected(self):
        """测试 GET 请求删除被拒绝"""
        pk = self.score.pk
        response = self.client.get(
            reverse('score_delete', kwargs={'pk': pk})
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Score.objects.filter(pk=pk).exists())
    
    def test_score_not_found(self):
        """测试成绩不存在"""
        response = self.client.get(
            reverse('score_edit', kwargs={'pk': 9999})
        )
        self.assertEqual(response.status_code, 302)  # 重定向到列表页


class LoginRequiredTest(TestCase):
    """登录保护测试"""
    
    def setUp(self):
        self.client = Client()
    
    def test_protected_views_redirect(self):
        """测试受保护视图重定向到登录"""
        protected_urls = [
            reverse('index'),
            reverse('student_list'),
            reverse('student_add'),
            reverse('score_list'),
            reverse('score_add'),
        ]
        for url in protected_urls:
            response = self.client.get(url)
            self.assertEqual(response.status_code, 302)
            self.assertIn('login', response.url)


class ErrorHandlingTest(TestCase):
    """错误处理测试"""
    
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            username='testuser',
            password='testpass123',
            is_staff=True
        )
        self.client.login(username='testuser', password='testpass123')
    
    def test_student_edit_not_found(self):
        """测试编辑不存在的学生"""
        response = self.client.get(reverse('student_edit', kwargs={'pk': 99999}))
        self.assertEqual(response.status_code, 302)
    
    def test_student_delete_not_found(self):
        """测试删除不存在的学生"""
        response = self.client.post(reverse('student_delete', kwargs={'pk': 99999}))
        self.assertEqual(response.status_code, 302)
    
    def test_score_edit_not_found(self):
        """测试编辑不存在的成绩"""
        response = self.client.get(reverse('score_edit', kwargs={'pk': 99999}))
        self.assertEqual(response.status_code, 302)
    
    def test_score_delete_not_found(self):
        """测试删除不存在的成绩"""
        response = self.client.post(reverse('score_delete', kwargs={'pk': 99999}))
        self.assertEqual(response.status_code, 302)
    
    def test_search_keyword_too_long(self):
        """测试搜索关键词过长"""
        long_search = 'a' * 100
        response = self.client.get(reverse('student_list'), {'search': long_search})
        self.assertEqual(response.status_code, 200)
    
    def test_invalid_page_number(self):
        """测试无效页码"""
        response = self.client.get(reverse('student_list'), {'page': 'invalid'})
        self.assertEqual(response.status_code, 200)
    
    def test_negative_page_number(self):
        """测试负数页码"""
        response = self.client.get(reverse('student_list'), {'page': '-1'})
        self.assertEqual(response.status_code, 200)
    
    def test_score_filter_invalid_range(self):
        """测试成绩筛选无效范围"""
        response = self.client.get(
            reverse('score_list'),
            {'subject': 'chinese', 'min_score': '100', 'max_score': '50'}
        )
        self.assertEqual(response.status_code, 200)
    
    def test_duplicate_student_id(self):
        """测试重复学号"""
        Student.objects.create(student_id='2024001', name='张三')
        data = {'student_id': '2024001', 'name': '李四'}
        response = self.client.post(reverse('student_add'), data)
        self.assertEqual(response.status_code, 200)  # 返回表单页面显示错误


class SafePaginateTest(TestCase):
    """安全分页测试"""
    
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            username='testuser',
            password='testpass123'
        )
        self.client.login(username='testuser', password='testpass123')
        # 创建多个学生用于分页测试
        for i in range(25):
            Student.objects.create(
                student_id=f'2024{i:03d}',
                name=f'学生{i}'
            )
    
    def test_page_out_of_range(self):
        """测试页码超出范围"""
        response = self.client.get(reverse('student_list'), {'page': '999'})
        self.assertEqual(response.status_code, 200)
    
    def test_page_zero(self):
        """测试页码为0"""
        response = self.client.get(reverse('student_list'), {'page': '0'})
        self.assertEqual(response.status_code, 200)
