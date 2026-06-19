from django.urls import path
from . import views

urlpatterns = [
    path('', views.root_redirect),
    path('dashboard/', views.index, name='index'),
    path('register/', views.user_register, name='register'),
    path('login/', views.user_login, name='login'),
    path('logout/', views.user_logout, name='logout'),
    
    # 学生管理
    path('students/', views.student_list, name='student_list'),
    path('students/add/', views.student_add, name='student_add'),
    path('students/<int:pk>/edit/', views.student_edit, name='student_edit'),
    path('students/<int:pk>/delete/', views.student_delete, name='student_delete'),
    
    # 成绩管理
    path('scores/', views.score_list, name='score_list'),
    path('scores/add/', views.score_add, name='score_add'),
    path('scores/<int:pk>/edit/', views.score_edit, name='score_edit'),
    path('scores/<int:pk>/delete/', views.score_delete, name='score_delete'),
    path('scores/import/', views.score_import, name='score_import'),
    path('scores/import/template/', views.score_csv_template, name='score_csv_template'),
]
