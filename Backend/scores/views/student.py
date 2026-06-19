"""学生管理视图"""
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q
from django.db import DatabaseError, IntegrityError, OperationalError
from django.http import Http404
import logging

from ..models import Student
from ..forms import StudentForm
from .utils import handle_db_error, safe_paginate, staff_required

logger = logging.getLogger('scores')


@login_required
@handle_db_error
def student_list(request):
    """学生列表（分页）"""
    students = Student.objects.all()
    search = request.GET.get('search', '').strip()
    
    if search:
        if len(search) > 50:
            messages.warning(request, '搜索关键词过长，已截断')
            search = search[:50]
        students = students.filter(
            Q(student_id__icontains=search) | Q(name__icontains=search)
        )
    
    page = request.GET.get('page', 1)
    students = safe_paginate(students, page, per_page=10)
    
    return render(request, 'scores/student_list.html', {
        'students': students, 'search': search
    })


@login_required
@staff_required
@handle_db_error
def student_add(request):
    """添加学生。学号重复时只做提示，不跳转页面（在列表页弹窗中显示错误）。"""
    if request.method == 'POST':
        form = StudentForm(request.POST)
        if form.is_valid():
            try:
                student = form.save()
                logger.info(f'用户 {request.user.username} 添加了学生: {student.name} ({student.student_id})')
                messages.success(request, '学生添加成功！')
                return redirect('student_list')
            except IntegrityError:
                logger.warning(f'添加学生失败 - 学号重复: {form.cleaned_data.get("student_id")}')
                form.add_error('student_id', '该学号已存在，请使用其他学号')
        # 校验未通过或学号重复：留在列表页，通过弹窗显示错误，不跳转
        if not form.is_valid() or form.errors:
            students = Student.objects.all()
            search = (request.POST.get('search') or request.GET.get('search') or '').strip()
            if search:
                if len(search) > 50:
                    search = search[:50]
                students = students.filter(
                    Q(student_id__icontains=search) | Q(name__icontains=search)
                )
            page = request.POST.get('page') or request.GET.get('page') or 1
            students = safe_paginate(students, page, per_page=10)
            return render(request, 'scores/student_list.html', {
                'students': students,
                'search': search,
                'add_form': form,
            })
    else:
        form = StudentForm()
    return render(request, 'scores/student_form.html', {'form': form, 'title': '添加学生'})


@login_required
@staff_required
@handle_db_error
def student_edit(request, pk):
    """修改学生信息。学号重复时只做提示，不跳转页面（在列表页弹窗中显示错误）。"""
    try:
        student = get_object_or_404(Student, pk=pk)
    except Http404:
        logger.warning(f'用户 {request.user.username} 尝试编辑不存在的学生: pk={pk}')
        messages.error(request, '学生不存在或已被删除')
        return redirect('student_list')
    
    if request.method == 'POST':
        form = StudentForm(request.POST, instance=student)
        if form.is_valid():
            try:
                form.save()
                logger.info(f'用户 {request.user.username} 修改了学生信息: {student.name}')
                messages.success(request, '学生信息修改成功！')
                return redirect('student_list')
            except IntegrityError:
                form.add_error('student_id', '具有学号的学生已存在。')
        # 校验未通过或学号重复：留在列表页，通过弹窗显示错误，不跳转
        if not form.is_valid() or form.errors:
            students = Student.objects.all()
            search = (request.POST.get('search') or request.GET.get('search') or '').strip()
            if search:
                students = students.filter(
                    Q(student_id__icontains=search) | Q(name__icontains=search)
                )
            page = request.POST.get('page') or request.GET.get('page') or 1
            students = safe_paginate(students, page, per_page=10)
            return render(request, 'scores/student_list.html', {
                'students': students,
                'search': search,
                'edit_form': form,
                'edit_pk': pk,
            })
    else:
        form = StudentForm(instance=student)
    return render(request, 'scores/student_form.html', {'form': form, 'title': '修改学生'})


@login_required
@staff_required
@handle_db_error
def student_delete(request, pk):
    """删除学生（仅接受 POST 请求，防止误触与 CSRF 攻击）"""
    if request.method != 'POST':
        messages.error(request, '删除操作需通过表单确认提交')
        return redirect('student_list')
    
    try:
        student = get_object_or_404(Student, pk=pk)
    except Http404:
        logger.warning(f'用户 {request.user.username} 尝试删除不存在的学生: pk={pk}')
        messages.error(request, '学生不存在或已被删除')
        return redirect('student_list')
    
    try:
        student_name = student.name
        student_id = student.student_id
        
        score_count = student.scores.count()
        if score_count > 0:
            logger.info(f'删除学生 {student_name} 时同时删除 {score_count} 条成绩记录')
        
        student.delete()
        logger.info(f'用户 {request.user.username} 删除了学生: {student_name} ({student_id})')
        messages.success(request, f'学生 {student_name} 删除成功！')
    except IntegrityError as e:
        logger.error(f'删除学生失败 - 数据完整性错误: {e}')
        messages.error(request, '删除失败，该学生存在关联数据')
    except OperationalError as e:
        logger.critical(f'删除学生失败 - 数据库操作错误: {e}')
        messages.error(request, '数据库操作失败，请稍后重试')
    except DatabaseError as e:
        logger.error(f'删除学生失败: {e}')
        messages.error(request, '删除学生失败，请稍后重试')
    
    return redirect('student_list')
