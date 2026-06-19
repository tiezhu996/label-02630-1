# 视图模块
from .base import index, root_redirect
from .auth import user_register, user_login, user_logout
from .student import student_list, student_add, student_edit, student_delete
from .score import score_list, score_add, score_edit, score_delete, score_import, score_csv_template

__all__ = [
    'index', 'root_redirect',
    'user_register', 'user_login', 'user_logout',
    'student_list', 'student_add', 'student_edit', 'student_delete',
    'score_list', 'score_add', 'score_edit', 'score_delete',
    'score_import', 'score_csv_template',
]
