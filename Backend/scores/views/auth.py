"""用户认证视图"""
from django.shortcuts import render, redirect
from django.contrib.auth import login, authenticate, logout
from django.contrib import messages
from django.db import DatabaseError, IntegrityError, OperationalError
import logging

from ..forms import UserRegisterForm, UserLoginForm

logger = logging.getLogger('scores')


def user_register(request):
    """用户注册"""
    if request.method == 'POST':
        form = UserRegisterForm(request.POST)
        if form.is_valid():
            try:
                user = form.save()
                login(request, user)
                logger.info(f'新用户注册成功: {user.username}')
                messages.success(request, '注册成功！')
                return redirect('index')
            except IntegrityError:
                logger.warning(f'注册失败 - 用户名已存在: {form.cleaned_data.get("username")}')
                messages.error(request, '用户名已被占用，请选择其他用户名')
            except DatabaseError as e:
                logger.error(f'注册时数据库错误: {e}')
                messages.error(request, '注册失败，请稍后重试')
            except Exception as e:
                logger.error(f'注册时未知错误: {e}')
                messages.error(request, '注册过程中发生错误')
    else:
        form = UserRegisterForm()
    return render(request, 'scores/register.html', {'form': form})


def user_login(request):
    """用户登录"""
    if request.user.is_authenticated:
        return redirect('index')
    if request.method == 'POST':
        form = UserLoginForm(request.POST)
        if form.is_valid():
            username = form.cleaned_data['username']
            password = form.cleaned_data['password']
            try:
                user = authenticate(request, username=username, password=password)
                if user:
                    if not user.is_active:
                        logger.warning(f'禁用账户尝试登录: {username}')
                        messages.error(request, '该账户已被禁用')
                    else:
                        login(request, user)
                        logger.info(f'用户登录成功: {username}')
                        messages.success(request, '登录成功！')
                        return redirect('index')
                else:
                    logger.warning(f'登录失败 - 凭证无效: {username}')
                    messages.error(request, '用户名或密码错误')
            except OperationalError as e:
                logger.critical(f'登录时数据库连接失败: {e}')
                messages.error(request, '系统暂时无法处理登录请求，请稍后重试')
            except Exception as e:
                logger.error(f'登录时未知错误: {e}')
                messages.error(request, '登录过程中发生错误')
    else:
        form = UserLoginForm()
    return render(request, 'scores/login.html', {'form': form})


def user_logout(request):
    """用户登出"""
    try:
        username = request.user.username if request.user.is_authenticated else 'anonymous'
        logout(request)
        logger.info(f'用户登出: {username}')
        messages.success(request, '已退出登录')
    except Exception as e:
        logger.error(f'登出时发生错误: {e}')
    return redirect('login')
