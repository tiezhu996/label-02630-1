"""成绩管理视图"""
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import DatabaseError, IntegrityError, OperationalError, transaction
from django.core.exceptions import ValidationError
from django.http import Http404
from decimal import Decimal, InvalidOperation
import csv
import io
import logging

from ..models import Student, Score
from ..forms import ScoreForm, ScoreSearchForm
from .utils import handle_db_error, safe_paginate, staff_required

logger = logging.getLogger('scores')

# CSV 导入限制
CSV_MAX_FILE_SIZE = 2 * 1024 * 1024  # 2MB
CSV_ALLOWED_EXTENSIONS = ('.csv',)
CSV_REQUIRED_HEADERS = ['学号', '姓名', '语文', '数学', '英语']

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

    # 预计算下拉框 selected 状态，避免在模板里使用 == 比较
    current_subject = (form['subject'].value() or '') if form.is_bound else ''
    subject_selected = {
        'chinese': 'selected' if current_subject == 'chinese' else '',
        'math': 'selected' if current_subject == 'math' else '',
        'english': 'selected' if current_subject == 'english' else '',
    }

    return render(request, 'scores/score_list.html', {
        'scores': scores, 
        'form': form, 
        'students': students_for_add,
        'all_students': all_students,
        'subject_selected': subject_selected,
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


def _parse_score_value(raw, subject_label, row_no):
    """解析并校验单科成绩，返回 Decimal 或抛出 ValidationError"""
    if raw is None or str(raw).strip() == '':
        raise ValidationError(f'第 {row_no} 行 {subject_label} 成绩不能为空')
    try:
        value = Decimal(str(raw).strip())
    except (InvalidOperation, ValueError):
        raise ValidationError(f'第 {row_no} 行 {subject_label} 成绩格式不正确')
    if value < 0 or value > 100:
        raise ValidationError(f'第 {row_no} 行 {subject_label} 成绩需在 0-100 之间')
    return value


@login_required
@staff_required
@handle_db_error
def score_import(request):
    """CSV 批量导入成绩

    CSV 表头要求：学号,姓名,语文,数学,英语
    - 校验文件类型与大小、表头、单元格数据
    - 学生不存在时按学号+姓名自动创建
    - 重复学号（已有成绩记录）跳过并收集提示
    - 整体使用事务，校验阶段任一行失败则全部回滚
    """
    if request.method != 'POST':
        return redirect('score_list')

    upload = request.FILES.get('csv_file')
    if not upload:
        messages.error(request, '请选择要导入的 CSV 文件')
        return redirect('score_list')

    filename = (upload.name or '').lower()
    if not filename.endswith(CSV_ALLOWED_EXTENSIONS):
        messages.error(request, '仅支持 .csv 格式的文件')
        return redirect('score_list')

    if upload.size > CSV_MAX_FILE_SIZE:
        messages.error(request, 'CSV 文件大小不能超过 2MB')
        return redirect('score_list')

    # 解码：优先 utf-8-sig 兼容 BOM，失败则尝试 GBK
    raw_bytes = upload.read()
    text = None
    for encoding in ('utf-8-sig', 'utf-8', 'gbk'):
        try:
            text = raw_bytes.decode(encoding)
            break
        except UnicodeDecodeError:
            continue
    if text is None:
        messages.error(request, 'CSV 文件编码无法识别，请使用 UTF-8 或 GBK 编码')
        return redirect('score_list')

    try:
        reader = csv.reader(io.StringIO(text))
        rows = list(reader)
    except csv.Error as e:
        logger.warning(f'CSV 解析失败: {e}')
        messages.error(request, 'CSV 文件解析失败，请检查文件格式')
        return redirect('score_list')

    if not rows:
        messages.error(request, 'CSV 文件内容为空')
        return redirect('score_list')

    headers = [h.strip() for h in rows[0]]
    if headers[:5] != CSV_REQUIRED_HEADERS:
        messages.error(
            request,
            f'CSV 表头格式错误，需依次为：{",".join(CSV_REQUIRED_HEADERS)}'
        )
        return redirect('score_list')

    data_rows = rows[1:]
    if not data_rows:
        messages.error(request, 'CSV 文件中没有可导入的数据')
        return redirect('score_list')

    # 收集结果
    duplicates = []          # 已有成绩、跳过的学号
    parsed_records = []      # 校验通过的行
    seen_in_file = {}        # 文件内重复检测：student_id -> 行号

    try:
        for idx, row in enumerate(data_rows, start=2):
            if not any((cell or '').strip() for cell in row):
                continue  # 跳过完全空白行
            if len(row) < 5:
                raise ValidationError(f'第 {idx} 行字段数量不足，应包含 5 列')

            student_id = (row[0] or '').strip()
            name = (row[1] or '').strip()
            if not student_id:
                raise ValidationError(f'第 {idx} 行学号不能为空')
            if len(student_id) > 20:
                raise ValidationError(f'第 {idx} 行学号长度不能超过 20')
            if not name:
                raise ValidationError(f'第 {idx} 行姓名不能为空')
            if len(name) > 50:
                raise ValidationError(f'第 {idx} 行姓名长度不能超过 50')

            chinese = _parse_score_value(row[2], '语文', idx)
            math = _parse_score_value(row[3], '数学', idx)
            english = _parse_score_value(row[4], '英语', idx)

            if student_id in seen_in_file:
                raise ValidationError(
                    f'第 {idx} 行学号 {student_id} 与第 {seen_in_file[student_id]} 行重复'
                )
            seen_in_file[student_id] = idx

            parsed_records.append({
                'row_no': idx,
                'student_id': student_id,
                'name': name,
                'chinese': chinese,
                'math': math,
                'english': english,
            })
    except ValidationError as e:
        msg = e.message if hasattr(e, 'message') else str(e)
        logger.warning(f'用户 {request.user.username} CSV 导入校验失败: {msg}')
        messages.error(request, f'导入失败：{msg}')
        return redirect('score_list')

    if not parsed_records:
        messages.error(request, 'CSV 文件中没有可导入的数据')
        return redirect('score_list')

    created_count = 0
    try:
        with transaction.atomic():
            existing_with_score = set(
                Score.objects.select_related('student')
                .values_list('student__student_id', flat=True)
            )
            existing_students = {
                s.student_id: s for s in Student.objects.filter(
                    student_id__in=[r['student_id'] for r in parsed_records]
                )
            }

            for record in parsed_records:
                sid = record['student_id']
                if sid in existing_with_score:
                    duplicates.append(sid)
                    continue

                student = existing_students.get(sid)
                if student is None:
                    student = Student.objects.create(
                        student_id=sid,
                        name=record['name'],
                    )
                    existing_students[sid] = student

                Score.objects.create(
                    student=student,
                    chinese=record['chinese'],
                    math=record['math'],
                    english=record['english'],
                )
                created_count += 1
    except IntegrityError as e:
        logger.error(f'CSV 导入数据完整性错误: {e}')
        messages.error(request, '导入失败：数据冲突，已回滚')
        return redirect('score_list')
    except DatabaseError as e:
        logger.error(f'CSV 导入数据库错误: {e}')
        messages.error(request, '导入失败：数据库异常，请稍后重试')
        return redirect('score_list')

    logger.info(
        f'用户 {request.user.username} 通过 CSV 导入成绩，成功 {created_count} 条，'
        f'跳过重复 {len(duplicates)} 条'
    )

    if created_count > 0:
        messages.success(request, f'导入成功，新增 {created_count} 条成绩记录')
    if duplicates:
        # 重复学号过多时截断展示
        preview = '、'.join(duplicates[:10])
        suffix = f' 等 {len(duplicates)} 个' if len(duplicates) > 10 else ''
        messages.warning(
            request,
            f'以下学号已存在成绩记录，已跳过：{preview}{suffix}'
        )
    if created_count == 0 and not duplicates:
        messages.warning(request, '本次未导入任何记录')

    return redirect('score_list')
