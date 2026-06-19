"""首页视图"""
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import OperationalError
import logging

from ..models import Student, Score
from .utils import handle_db_error

logger = logging.getLogger('scores')


def root_redirect(request):
    """根路径访问：已登录跳转 dashboard，未登录跳转 login"""
    if request.user.is_authenticated:
        return redirect('index')
    return redirect('login')


@login_required
@handle_db_error
def index(request):
    """后台首页概览"""
    try:
        student_count = Student.objects.count()
        score_count = Score.objects.count()
        recent_scores = Score.objects.select_related('student')[:5]
    except OperationalError as e:
        logger.critical(f'首页数据加载失败: {e}')
        student_count = score_count = 0
        recent_scores = []
        messages.warning(request, '部分数据加载失败')
    
    context = {
        'student_count': student_count,
        'score_count': score_count,
        'recent_scores': recent_scores,
    }
    return render(request, 'scores/index.html', context)
