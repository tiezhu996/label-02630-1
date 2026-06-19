"""成绩管理视图"""
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import DatabaseError, IntegrityError, OperationalError, transaction
from django.core.exceptions import ValidationError
from django.http import Http404, HttpResponseBadRequest
import csv
import io
import logging
from decimal import Decimal, InvalidOperation

from ..models import Student, Score
from ..forms import ScoreForm, ScoreSearchForm
from .utils import handle_db_error, safe_paginate, staff_required

logger = logging.getLogger('scores')

# 允许按分数筛选的科目白名单，避免非法字段传入
SCORE_SUBJECT_WHITELIST = {'chinese', 'math', 'english'}


@login_required
@handle_db_error
def score_list(request):
    """成绩列表（分页+查询）"""
    scores = Score.objects.select_related('student').all()
    form = ScoreSearchForm(request.GET)
    
    if not form.is_valid() and (request.GET.get('min_score') or request.GET.get('max_score')):
        messages.warning(request, '最低分和最高分需在 0-100 范围内')
    
    if form.is_valid():
        student_id = form.cleaned_data.get('student_id')
        name = form.cleaned_data.get('name')
        subject = (form.cleaned_data.get('subject') or '').strip()
        min_score = form.cleaned_data.get('min_score')
        max_score = form.cleaned_data.get('max_score')
        
        # 按分数范围查询时必须选择科目
        if (min_score is not None or max_score is not None) and not subject:
            messages.warning(request, '按分数范围查询请先选择科目')
        # 科目必须在白名单内才参与过滤
        if subject and subject not in SCORE_SUBJECT_WHITELIST:
            subject = ''
        
        if student_id:
            scores = scores.filter(student__student_id__icontains=student_id)
        if name:
            scores = scores.filter(student__name__icontains=name)
        if subject and min_score is not None:
            scores = scores.filter(**{f'{subject}__gte': min_score})
        if subject and max_score is not None:
            scores = scores.filter(**{f'{subject}__lte': max_score})
        
        if min_score is not None and max_score is not None and min_score > max_score:
            messages.warning(request, '最低分大于最高分，查询结果可能为空')
    
    page = request.GET.get('page', 1)
    scores = safe_paginate(scores, page, per_page=10)
    
    students_with_scores = Score.objects.values_list('student_id', flat=True)
    students_for_add = Student.objects.exclude(pk__in=students_with_scores)
    all_students = Student.objects.all()
    
    return render(request, 'scores/score_list.html', {
        'scores': scores, 
        'form': form, 
        'students': students_for_add,
        'all_students': all_students
    })


@login_required
@staff_required
@handle_db_error
def score_add(request):
    """添加成绩"""
    if request.method == 'POST':
        form = ScoreForm(request.POST)
        if form.is_valid():
            try:
                score = form.save()
                logger.info(f'用户 {request.user.username} 为学生 {score.student.name} 添加了成绩')
                messages.success(request, '成绩添加成功！')
                return redirect('score_list')
            except IntegrityError:
                logger.warning(f'添加成绩失败 - 该学生已有成绩记录')
                messages.error(request, '该学生已有成绩记录，请使用编辑功能')
            except ValidationError as e:
                messages.error(request, f'数据验证失败: {e}')
    else:
        form = ScoreForm()
    return render(request, 'scores/score_form.html', {'form': form, 'title': '添加成绩'})


@login_required
@staff_required
@handle_db_error
def score_edit(request, pk):
    """修改成绩"""
    try:
        score = get_object_or_404(Score, pk=pk)
    except Http404:
        logger.warning(f'用户 {request.user.username} 尝试编辑不存在的成绩: pk={pk}')
        messages.error(request, '成绩记录不存在或已被删除')
        return redirect('score_list')
    
    if request.method == 'POST':
        form = ScoreForm(request.POST, instance=score)
        if form.is_valid():
            try:
                form.save()
                logger.info(f'用户 {request.user.username} 修改了 {score.student.name} 的成绩')
                messages.success(request, '成绩修改成功！')
                return redirect('score_list')
            except ValidationError as e:
                messages.error(request, f'数据验证失败: {e}')
    else:
        form = ScoreForm(instance=score)
    return render(request, 'scores/score_form.html', {'form': form, 'title': '修改成绩'})


@login_required
@staff_required
@handle_db_error
def score_delete(request, pk):
    """删除成绩（仅接受 POST 请求，防止误触与 CSRF 攻击）"""
    if request.method != 'POST':
        messages.error(request, '删除操作需通过表单确认提交')
        return redirect('score_list')
    
    try:
        score = get_object_or_404(Score, pk=pk)
    except Http404:
        logger.warning(f'用户 {request.user.username} 尝试删除不存在的成绩: pk={pk}')
        messages.error(request, '成绩记录不存在或已被删除')
        return redirect('score_list')
    
    try:
        student_name = score.student.name
        score.delete()
        logger.info(f'用户 {request.user.username} 删除了 {student_name} 的成绩')
        messages.success(request, f'{student_name} 的成绩删除成功！')
    except IntegrityError as e:
        logger.error(f'删除成绩失败 - 数据完整性错误: {e}')
        messages.error(request, '删除失败，存在数据关联问题')
    except OperationalError as e:
        logger.critical(f'删除成绩失败 - 数据库操作错误: {e}')
        messages.error(request, '数据库操作失败，请稍后重试')
    except DatabaseError as e:
        logger.error(f'删除成绩失败: {e}')
        messages.error(request, '删除成绩失败，请稍后重试')
    
    return redirect('score_list')


@login_required
@staff_required
@handle_db_error
def score_import_csv(request):
    """CSV导入成绩"""
    if request.method != 'POST':
        messages.error(request, '请通过表单上传CSV文件')
        return redirect('score_list')
    
    csv_file = request.FILES.get('csv_file')
    if not csv_file:
        messages.error(request, '请选择要上传的CSV文件')
        return redirect('score_list')
    
    if not csv_file.name.endswith('.csv'):
        messages.error(request, '文件格式错误，请上传CSV文件')
        return redirect('score_list')
    
    try:
        decoded_file = csv_file.read().decode('utf-8-sig')
        io_string = io.StringIO(decoded_file)
        reader = csv.reader(io_string)
        header = next(reader, None)
        
        if not header:
            messages.error(request, 'CSV文件为空')
            return redirect('score_list')
        
        expected_header = ['学号', '姓名', '语文', '数学', '英语']
        header_clean = [h.strip() for h in header]
        if header_clean != expected_header:
            messages.error(request, f'CSV格式错误，表头应为：{",".join(expected_header)}')
            return redirect('score_list')
        
        success_count = 0
        skip_count = 0
        error_details = []
        csv_student_ids = set()
        valid_rows = []
        
        existing_students = {s.student_id: s for s in Student.objects.all()}
        existing_score_student_ids = set(
            Score.objects.values_list('student__student_id', flat=True)
        )
        
        for row_num, row in enumerate(reader, start=2):
            if not row or all(not cell.strip() for cell in row):
                continue
            
            if len(row) < 5:
                error_details.append(f'第{row_num}行：数据列数不足')
                skip_count += 1
                continue
            
            student_id = row[0].strip()
            name = row[1].strip()
            chinese_str = row[2].strip()
            math_str = row[3].strip()
            english_str = row[4].strip()
            
            if not student_id:
                error_details.append(f'第{row_num}行：学号不能为空')
                skip_count += 1
                continue
            
            if student_id in csv_student_ids:
                error_details.append(f'第{row_num}行：学号 {student_id} 在CSV中重复，已跳过')
                skip_count += 1
                continue
            csv_student_ids.add(student_id)
            
            if student_id in existing_score_student_ids:
                error_details.append(f'第{row_num}行：学号 {student_id} 已有成绩记录，已跳过')
                skip_count += 1
                continue
            
            try:
                chinese = Decimal(chinese_str)
                math = Decimal(math_str)
                english = Decimal(english_str)
            except (InvalidOperation, ValueError):
                error_details.append(f'第{row_num}行：成绩必须为有效数字')
                skip_count += 1
                continue
            
            valid = True
            for score_val, subject_name in [(chinese, '语文'), (math, '数学'), (english, '英语')]:
                if score_val < 0 or score_val > 100:
                    error_details.append(f'第{row_num}行：{subject_name}成绩必须在0-100之间')
                    skip_count += 1
                    valid = False
                    break
            
            if valid:
                valid_rows.append({
                    'student_id': student_id,
                    'name': name,
                    'chinese': chinese,
                    'math': math,
                    'english': english
                })
                success_count += 1
        
        with transaction.atomic():
            students_to_create = []
            students_to_update = []
            new_student_ids = set()
            
            for row_data in valid_rows:
                student = existing_students.get(row_data['student_id'])
                if not student:
                    student = Student(student_id=row_data['student_id'], name=row_data['name'])
                    students_to_create.append(student)
                    new_student_ids.add(row_data['student_id'])
                else:
                    if student.name != row_data['name']:
                        student.name = row_data['name']
                        students_to_update.append(student)
            
            if students_to_create:
                Student.objects.bulk_create(students_to_create)
            
            if students_to_update:
                Student.objects.bulk_update(students_to_update, ['name'])
            
            if new_student_ids:
                created_students = {s.student_id: s for s in Student.objects.filter(student_id__in=new_student_ids)}
                existing_students.update(created_students)
            
            scores_to_create = []
            for row_data in valid_rows:
                student = existing_students[row_data['student_id']]
                scores_to_create.append(Score(
                    student=student,
                    chinese=row_data['chinese'],
                    math=row_data['math'],
                    english=row_data['english']
                ))
            
            if scores_to_create:
                Score.objects.bulk_create(scores_to_create)
        
        logger.info(f'用户 {request.user.username} CSV导入完成：成功{success_count}条，跳过{skip_count}条')
        
        if success_count > 0:
            messages.success(request, f'导入成功！成功录入 {success_count} 条成绩')
        
        if skip_count > 0:
            messages.warning(request, f'跳过 {skip_count} 条记录：' + '；'.join(error_details[:5]) + ('...' if len(error_details) > 5 else ''))
        
        if success_count == 0 and skip_count > 0:
            messages.error(request, '没有成功导入任何记录')
        
    except UnicodeDecodeError:
        messages.error(request, '文件编码错误，请使用UTF-8编码的CSV文件')
    except csv.Error as e:
        logger.error(f'CSV解析错误: {e}')
        messages.error(request, f'CSV解析错误：{e}')
    except Exception as e:
        logger.error(f'CSV导入失败: {e}')
        messages.error(request, f'导入失败：{str(e)}')
    
    return redirect('score_list')
