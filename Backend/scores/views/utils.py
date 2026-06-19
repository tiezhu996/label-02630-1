"""视图工具函数和装饰器"""
from functools import wraps
from django.shortcuts import redirect
from django.contrib import messages
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
from django.db import DatabaseError, IntegrityError, OperationalError
from django.core.exceptions import ValidationError
import logging

logger = logging.getLogger('scores')


class ServiceError(Exception):
    """业务逻辑异常基类"""
    pass


class DuplicateEntryError(ServiceError):
    """重复数据异常"""
    pass


def handle_db_error(func):
    """数据库操作异常处理装饰器"""
    def wrapper(request, *args, **kwargs):
        try:
            return func(request, *args, **kwargs)
        except IntegrityError as e:
            logger.error(f'数据完整性错误 [{func.__name__}]: {e}')
            messages.error(request, '数据冲突，可能存在重复记录')
            return redirect(request.META.get('HTTP_REFERER', 'index'))
        except OperationalError as e:
            logger.critical(f'数据库操作错误 [{func.__name__}]: {e}')
            messages.error(request, '数据库连接异常，请稍后重试')
            return redirect('index')
        except DatabaseError as e:
            logger.error(f'数据库错误 [{func.__name__}]: {e}')
            messages.error(request, '数据库操作失败，请稍后重试')
            return redirect(request.META.get('HTTP_REFERER', 'index'))
        except ValidationError as e:
            logger.warning(f'数据验证失败 [{func.__name__}]: {e}')
            messages.error(request, f'数据验证失败: {e.message}')
            return redirect(request.META.get('HTTP_REFERER', 'index'))
    wrapper.__name__ = func.__name__
    return wrapper


def staff_required(view_func):
    """仅允许 is_staff 用户（管理员）访问，否则重定向并提示"""
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('login')
        if not request.user.is_staff:
            messages.error(request, '需要管理员权限才能执行此操作')
            return redirect(request.META.get('HTTP_REFERER', 'index'))
        return view_func(request, *args, **kwargs)
    return wrapper


def safe_paginate(queryset, page, per_page=10):
    """安全分页处理"""
    paginator = Paginator(queryset, per_page)
    try:
        page_num = int(page)
        if page_num < 1:
            page_num = 1
        return paginator.page(page_num)
    except (PageNotAnInteger, ValueError):
        return paginator.page(1)
    except EmptyPage:
        return paginator.page(paginator.num_pages)
