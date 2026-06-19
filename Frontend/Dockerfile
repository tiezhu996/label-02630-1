# 使用跨平台 Nginx 基础镜像 (支持 ARM 和 X86)
FROM --platform=$BUILDPLATFORM nginx:alpine AS builder

# 运行阶段
FROM nginx:alpine

# 复制静态文件
COPY index.html /usr/share/nginx/html/
COPY nginx.conf /etc/nginx/conf.d/default.conf

# 暴露端口
EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]
