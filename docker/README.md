# Docker Local Infrastructure (Profile-Based)

Hệ thống chia container thành các **Docker Compose profiles** để tiết kiệm RAM máy cá nhân — chỉ bật đúng hạ tầng của Phase bạn đang code.

## Chuẩn bị lần đầu

1. Mở **Docker Desktop**.
2. Sao chép `.env.example` ở thư mục gốc thành `.env` (tùy chọn; mặc định đã khớp với cấu hình dev).

## Lệnh bật theo từng Phase (chạy từ thư mục gốc repo)

| Giai đoạn | Lệnh bật | Dịch vụ chạy |
|---|---|---|
| **Phase 0 – Phase 2** (Core + Email) | `docker compose -f docker/docker-compose.yml --profile core --profile mail up -d` | PostgreSQL `:5432`, Mailpit SMTP `:1025` / UI `http://localhost:8025` |
| **Phase 3A** (+ Redis) | `docker compose -f docker/docker-compose.yml --profile core --profile mail --profile cache up -d` | + Redis 7 `:6379` |
| **Phase 3B** (+ Kafka KRaft) | `docker compose -f docker/docker-compose.yml --profile core --profile mail --profile cache --profile messaging up -d` | + Kafka `:9092`, Kafka UI `http://localhost:8090` |
| **Phase 3C** (Đầy đủ) | `docker compose -f docker/docker-compose.yml --profile full up -d` | + MinIO `:9000` / Console `http://localhost:9001`, Jaeger `http://localhost:16686` |

## Dừng / Xóa dữ liệu

```powershell
# Dừng nhưng giữ lại dữ liệu volume
docker compose -f docker/docker-compose.yml --profile full down

# Dừng và xóa sạch dữ liệu volume để reset từ đầu
docker compose -f docker/docker-compose.yml --profile full down -v
```
