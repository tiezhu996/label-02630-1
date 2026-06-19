#!/usr/bin/env python
"""初始化数据脚本"""
import os
import csv
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'student_system.settings')
django.setup()

from django.contrib.auth.models import User
from scores.models import Student, Score

CSV_FILE = os.path.join(os.path.dirname(__file__), 'scores.csv')


def load_from_csv(csv_path):
    """从CSV文件读取学生和成绩数据"""
    if not os.path.exists(csv_path):
        print(f'CSV文件不存在: {csv_path}')
        return []
    
    data = []
    with open(csv_path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            data.append({
                'student_id': row['学号'],
                'name': row['姓名'],
                'chinese': float(row['语文']),
                'math': float(row['数学']),
                'english': float(row['英语']),
            })
    return data


def init_data():
    # 创建测试用户
    if not User.objects.filter(username='admin').exists():
        User.objects.create_superuser('admin', 'admin@example.com', 'admin123')
        print('创建管理员用户: admin / admin123')
    
    if not User.objects.filter(username='test').exists():
        User.objects.create_user('test', 'test@example.com', 'test123')
        print('创建测试用户: test / test123')
    
    # 从CSV文件读取数据
    csv_data = load_from_csv(CSV_FILE)
    
    if not csv_data:
        print('未找到CSV数据，跳过学生和成绩初始化')
        return
    
    for item in csv_data:
        # 创建或获取学生
        student, created = Student.objects.get_or_create(
            student_id=item['student_id'],
            defaults={'name': item['name']}
        )
        if created:
            print(f'创建学生: {item["student_id"]} - {item["name"]}')
        
        # 创建成绩
        if not Score.objects.filter(student=student).exists():
            Score.objects.create(
                student=student,
                chinese=item['chinese'],
                math=item['math'],
                english=item['english']
            )
            print(f'创建成绩: {student.name}')
    
    print('数据初始化完成！')

if __name__ == '__main__':
    init_data()
