FROM node:22-alpine AS builder
WORKDIR /app
COPY preview-ui/package*.json ./preview-ui/
RUN cd preview-ui && npm ci
COPY bcb-rc-16-28-11-2025/ ./bcb-rc-16-28-11-2025/
COPY bcb-rc-17-28-11-2025/ ./bcb-rc-17-28-11-2025/
COPY normative/catalogs/rc17-normative-catalog.yaml ./normative/catalogs/rc17-normative-catalog.yaml
COPY semantic/catalogs/rc17-sbvr.yaml ./semantic/catalogs/rc17-sbvr.yaml
COPY reviews/rc17-art6/receipts/ ./reviews/rc17-art6/receipts/
COPY preview-ui/ ./preview-ui/
RUN cd preview-ui && npm run build

FROM nginx:alpine
COPY --from=builder /app/preview-ui/out /usr/share/nginx/html
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
