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
    """CSV批量导入成绩"""
    if request.method != 'POST':
        return HttpResponseBadRequest('仅支持POST请求')
    
    csv_file = request.FILES.get('csv_file')
    if not csv_file:
        messages.error(request, '请选择要上传的CSV文件')
        return redirect('score_list')
    
    if not csv_file.name.endswith('.csv'):
        messages.error(request, '请上传CSV格式的文件')
        return redirect('score_list')
    
    try:
        file_data = csv_file.read().decode('utf-8-sig')
    except UnicodeDecodeError:
        try:
            file_data = csv_file.read().decode('gbk')
        except Exception:
            messages.error(request, '文件编码不支持，请使用UTF-8或GBK编码')
            return redirect('score_list')
    
    io_string = io.StringIO(file_data)
    reader = csv.reader(io_string)
    
    try:
        header = next(reader)
    except StopIteration:
        messages.error(request, 'CSV文件为空')
        return redirect('score_list')
    
    expected_headers = ['学号', '姓名', '语文', '数学', '英语']
    header_normalized = [h.strip() for h in header]
    if header_normalized[:5] != expected_headers:
        messages.error(request, f'CSV格式不正确，表头应为：{",".join(expected_headers)}')
        return redirect('score_list')
    
    success_count = 0
    skip_count = 0
    error_details = []
    skipped_students = []
    
    with transaction.atomic():
        for row_num, row in enumerate(reader, start=2):
            if not row or all(cell.strip() == '' for cell in row):
                continue
            
            if len(row) < 5:
                error_details.append(f'第{row_num}行：数据列数不足')
                continue
            
            student_id = row[0].strip()
            name = row[1].strip()
            chinese_str = row[2].strip()
            math_str = row[3].strip()
            english_str = row[4].strip()
            
            if not student_id:
                error_details.append(f'第{row_num}行：学号不能为空')
                continue
            if not name:
                error_details.append(f'第{row_num}行：姓名不能为空')
                continue
            
            try:
                chinese = Decimal(chinese_str)
                math = Decimal(math_str)
                english = Decimal(english_str)
            except (InvalidOperation, ValueError):
                error_details.append(f'第{row_num}行：成绩必须为有效数字')
                continue
            
            for score_val, subject_name in [(chinese, '语文'), (math, '数学'), (english, '英语')]:
                if score_val < 0 or score_val > 100:
                    error_details.append(f'第{row_num}行：{subject_name}成绩必须在0-100之间')
                    break
            else:
                existing_score = Score.objects.filter(student__student_id=student_id).first()
                if existing_score:
                    skip_count += 1
                    skipped_students.append(f'{student_id}({name})')
                    continue
                
                student, created = Student.objects.get_or_create(
                    student_id=student_id,
                    defaults={'name': name}
                )
                if not created and student.name != name:
                    student.name = name
                    student.save()
                
                Score.objects.create(
                    student=student,
                    chinese=chinese,
                    math=math,
                    english=english
                )
                success_count += 1
    
    logger.info(f'用户 {request.user.username} 导入成绩：成功{success_count}条，跳过{skip_count}条，错误{len(error_details)}条')
    
    if success_count > 0:
        messages.success(request, f'成功导入 {success_count} 条成绩记录')
    if skip_count > 0:
        messages.warning(request, f'跳过 {skip_count} 条已存在学号的记录：{"、".join(skipped_students[:5])}{"..." if len(skipped_students) > 5 else ""}')
    if error_details:
        error_preview = "；".join(error_details[:5])
        messages.error(request, f'{len(error_details)} 条记录格式有误：{error_preview}{"..." if len(error_details) > 5 else ""}')
    if success_count == 0 and skip_count == 0 and not error_details:
        messages.warning(request, '未导入任何数据，请检查CSV文件内容')
    
    return redirect('score_list')
