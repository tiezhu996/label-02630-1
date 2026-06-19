"""
测试专用配置
移除生产环境依赖（如 whitenoise）以便在本地运行测试
"""
from .settings import *

# 移除 whitenoise 中间件
MIDDLEWARE = [m for m in MIDDLEWARE if 'whitenoise' not in m]

# 使用内存数据库加速测试
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': ':memory:',
    }
}

# 禁用密码验证器以简化测试
AUTH_PASSWORD_VALIDATORS = []

# 禁用日志输出
LOGGING = {
    'version': 1,
    'disable_existing_loggers': True,
    'handlers': {
        'null': {
            'class': 'logging.NullHandler',
        },
    },
    'root': {
        'handlers': ['null'],
        'level': 'DEBUG',
    },
}
