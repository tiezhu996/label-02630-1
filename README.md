# 学生成绩管理系统 (EduScore)

基于 Django 的学生成绩管理系统，提供学生信息管理、成绩录入与查询等功能。

## How to Run

### Docker 启动（推荐）

```bash
# 构建并启动
docker-compose up --build -d

# 查看状态
docker-compose ps

# 查看日志
docker-compose logs -f

# 停止服务
docker-compose down
```
启动后访问：http://localhost:8630

### 本地启动

```bash
cd Backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python init_data.py
# 本地开发需显式设置 DEBUG=True，否则会因未设置 SECRET_KEY 报错
# Linux / macOS：
DEBUG=True python manage.py runserver 8630

# Windows (PowerShell)：
$env:DEBUG="True"; python manage.py runserver 8630
```

启动后访问：http://localhost:8630

**环境变量说明**：未设置 `SECRET_KEY` 时仅当 `DEBUG=True` 才会使用默认开发密钥；默认从环境变量读取 `DEBUG` 为 `False`，直接运行 `python manage.py runserver 8630` 会抛出错误。生产环境必须设置 `SECRET_KEY`（强随机串）、`DEBUG=False`，以及 `ALLOWED_HOSTS` 为实际域名列表（如 `example.com,www.example.com`），勿使用默认通配符 `*`。前后端分离时可在 Frontend 入口页通过 `window.APP_DASHBOARD_URL` 指定后端地址。

## Services

| 服务 | 端口 | 说明 |
|------|------|------|
| Frontend | 8081 | Nginx 静态页面 |
| Backend | 8630 | Django 后端服务 |

## 测试账号

| 用户名 | 密码 |
|--------|------|
| admin | admin123 |
| test | test123 |

## 题目内容

学生成绩管理系统 
一、项目任务说明 
1. 创建Django 项目，添加应用，定义学生模型和成绩模型，迁移生成数据库和表。 
2. 编写模板，分别用于呈现后台首页、学生列表、成绩列表和查询、添加成绩、修改成绩和用户登录等页面。 
3. 编写视图函数，分别用于实现后台首页、学生列表、成绩列表和查询、添加成绩、删除成绩、修改成绩和用户登录等功能。 
二、项目实现内容 
1. 创建Django 项目 
（1）创建 Django 项目。 
（2）添加应用。 
2. 项目配置 
（1）打开 settings.py 文件，在 INSTALLED_APPS 配置项中注册要启用的应用。 
（2）在 TEMPLATES 配置项中，设置查找模板文件的目录列表。 
（3）添加 STATICFILES_DIRS 配置项，设置查找静态资源的目录列表。 
3. 定义模型，生成数据库和表 
（1）学生模型需包含学号、姓名字段，对应 scores.csv 中的学号和姓名信息。 
（2）成绩模型需关联学生模型，包含多门科目成绩字段（对应 scores.csv 中的三门成绩列）。 
4. 编写模板 
（1）学生列表模板。 
（2）成绩列表、成绩添加和成绩修改模板。 
5. 编写模型表单 
（1）编写学生信息相关的模型表单。 
（2）编写成绩录入、修改相关的模型表单。 
6. 编写视图 
（1）编写实现学生注册、登录、学生信息修改功能； 
（2）编写实现学生列表分页显示的视图函数。 
（3）编写实现成绩列表分页显示、成绩删除、成绩添加、成绩修改的视图函数。 
（4）编写成绩查询视图函数，支持按学号、姓名或科目成绩范围查询。 
7. 配置URL 
（1）配置项目主URL，关联应用URL。 
（2）配置应用内各功能对应的 URL，包括学生管理、成绩管理等。

## 功能特性

### 用户管理
- 用户注册/登录/登出
- 基于 Session 的身份认证
- 登录状态保护的路由

### 学生管理
- 学生信息的增删改查
- 按学号/姓名搜索
- 分页显示（每页10条）

### 成绩管理
- 成绩录入（语文、数学、英语）
- 成绩修改与删除
- 自动计算总分和平均分
- 多条件筛选查询（学号、姓名）
- 分页显示（每页10条）

### 系统特性
- 完整的日志记录（操作日志、错误日志）
- 数据库索引优化
- 响应式 UI 设计
- 本系统为同构前后端，无跨域 API，未使用 CORS 中间件


## API 文档

### 认证相关

| 方法 | 路径 | 说明 |
|------|------|------|
| GET/POST | `/register/` | 用户注册 |
| GET/POST | `/login/` | 用户登录 |
| GET | `/logout/` | 用户登出 |

### 学生管理（需登录）

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/students/` | 学生列表（支持 `?search=` 搜索，`?page=` 分页） |
| POST | `/students/add/` | 添加学生 |
| POST | `/students/<id>/edit/` | 修改学生 |
| POST | `/students/<id>/delete/` | 删除学生 |

### 成绩管理（需登录）

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/scores/` | 成绩列表（支持多条件筛选） |
| POST | `/scores/add/` | 添加成绩 |
| POST | `/scores/<id>/edit/` | 修改成绩 |
| POST | `/scores/<id>/delete/` | 删除成绩 |

#### 成绩查询参数

| 参数 | 类型 | 说明 |
|------|------|------|
| student_id | string | 按学号筛选 |
| name | string | 按姓名筛选 |
| subject | string | 科目（chinese/math/english） |
| min_score | number | 最低分（0-100） |
| max_score | number | 最高分（0-100） |
| page | number | 页码 |

## 数据模型

### Student（学生）

| 字段 | 类型 | 说明 |
|------|------|------|
| student_id | CharField(20) | 学号（唯一） |
| name | CharField(50) | 姓名 |
| created_at | DateTime | 创建时间 |
| updated_at | DateTime | 更新时间 |

### Score（成绩）

| 字段 | 类型 | 说明 |
|------|------|------|
| student | ForeignKey | 关联学生 |
| chinese | Decimal(5,2) | 语文成绩（0-100） |
| math | Decimal(5,2) | 数学成绩（0-100） |
| english | Decimal(5,2) | 英语成绩（0-100） |
| created_at | DateTime | 创建时间 |
| updated_at | DateTime | 更新时间 |

## 技术栈

- 后端：Django 4.2
- 前端：Bootstrap 5 + Bootstrap Icons
- 数据库：SQLite
- 部署：Docker + Nginx + Gunicorn

## 项目结构

```
├── Backend/
│   ├── scores/              # 主应用
│   │   ├── models.py        # 数据模型
│   │   ├── views/           # 视图函数（按功能拆分）
│   │   │   ├── auth.py      # 认证视图
│   │   │   ├── student.py   # 学生管理视图
│   │   │   ├── score.py     # 成绩管理视图
│   │   │   └── utils.py     # 工具函数
│   │   ├── forms.py         # 表单定义
│   │   └── urls.py          # URL配置
│   ├── student_system/      # 项目配置
│   │   └── settings.py      # 设置文件
│   ├── templates/           # 模板文件
│   └── requirements.txt     # 依赖列表
├── Frontend/
│   ├── index.html           # 前端入口
│   └── nginx.conf           # Nginx配置
└── docker-compose.yml       # Docker编排
```
