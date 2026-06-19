"""模板上下文处理器"""


def user_can_manage(request):
    """是否具备学生/成绩的增删改权限（仅 is_staff 管理员）"""
    return {
        'user_can_manage': request.user.is_staff if request.user.is_authenticated else False,
    }
