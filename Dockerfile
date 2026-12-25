# Serves public/ on 0.0.0.0:8080
FROM nginxinc/nginx-unprivileged:alpine
COPY public/ /usr/share/nginx/html/
