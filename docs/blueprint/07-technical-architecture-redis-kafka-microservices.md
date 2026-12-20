# 07 — Thiết Kế Kỹ Thuật (Modular Monolith → Microservices, Kafka, Redis, 5 Bài Toán Khó) & Phi Chức Năng

> Cẩm nang triển khai kiến trúc kỹ thuật từ **Phase 0 → Phase 4**, trả lời rõ cấu trúc package, ranh giới module, thứ tự tách Microservices, bản đồ Kafka/Redis, giải pháp 5 bài toán khó nhất của bán lẻ siêu thị và 6 trụ cột Phi chức năng.

---

## 5. Thiết kế kỹ thuật

### 5.1 Cấu trúc Modular Monolith & 5 Quy tắc ranh giới

```text
backend/src/main/java/com/example/e_commerce_java/
├── ECommerceJavaApplication.java
├── common/
│   ├── api/            # ApiResponse<T>, PageResponse<T>, KeysetPageResponse<T>, ApiError
│   ├── domain/         # BaseAuditEntity, UuidV7Generator, CodeGenerator
│   ├── exception/      # BusinessException, ResourceNotFoundException, ConflictException, ErrorCode, GlobalExceptionHandler
│   ├── storage/        # FileStorageService, LocalFileStorageService (Phase 1), MinioFileStorageService (Phase 3)
│   └── outbox/         # OutboxEvent, OutboxService, OutboxPublisherJob, ProcessedEvent (Phase 3)
├── config/             # SecurityConfig (RS256 + JWKS), ClockConfig, OpenApiConfig, JpaAuditingConfig, RedisConfig, KafkaConfig
└── modules/
    └── <domain>/       # identity, store, catalog, promotion, cart, ordering, payment, inventory, procurement, fulfillment, aftersales, support, einvoice, reporting, notification
        ├── api/            # *Controller, dto/ (Java record Request/Response)
        ├── application/    # *Service (@Transactional), *Facade (PUBLIC API), *EventListener, *Job
        ├── domain/         # entity/ (JPA), enums/, event/ (record), service/ (pure domain logic)
        └── infrastructure/ # repository/ (Spring Data JPA), client/ (VnPayAdapter, MockEInvoiceAdapter, SmtpSender)
```

**5 Quy tắc ranh giới cứng (khóa bằng test `ArchUnit` tự chạy trong CI):**
1. **Không truy cập chéo bảng/chéo schema:** Repository của `modules.A` chỉ được query schema `A`; cấm SQL `JOIN` xuyên schema.
2. **Không `@ManyToOne` / `@OneToMany` xuyên module:** Chỉ lưu `UUID` tham chiếu.
3. **Không inject `*Repository` hoặc rò `@Entity` của module khác:** Mọi gọi đồng bộ xuyên module phải đi qua `*Facade` với input/output là Java `record`.
4. **Hạn chế sync chain dài:** Chỉ gọi `*Facade` đồng bộ cho bước cần phản hồi tức thì lúc Checkout; toàn bộ side-effect đi qua Domain Event (`ApplicationEventPublisher` ở Phase 1–2 → `OutboxService` + Kafka ở Phase 3).
5. **Single Owner Write:** Mỗi bảng chỉ có đúng 1 module được phép ghi (`INSERT`/`UPDATE`/`DELETE`).

### 5.2 Thứ tự tách Microservices (*Strangler Fig Pattern*) & Lý do

Chỉ bắt đầu Phase 4 khi Monolith chạy ổn hết Phase 1–3, `ArchUnit` 0 vi phạm, bộ Testcontainers xanh và OpenTelemetry TraceId xuyên suốt.

| Đợt | Service tách ra | Vì sao tách trước? | Kiến thức học được | Tách DB |
|---|---|---|---|---|
| **Đợt 1** | `notification-service` | Consumer Kafka thuần túy, không ai gọi đồng bộ vào nó, lỗi không cản bán hàng → rủi ro thấp nhất. | Multi-container Docker network, consumer độc lập, deploy riêng. | `pg_dump --schema=notification` |
| **Đợt 2** | `reporting-service` | Tách hẳn tải đọc báo cáo nặng khỏi OLTP; nhận 100% dữ liệu qua Kafka (*CQRS Read Model*). | CQRS thực chiến, eventual consistency, materialized facts. | `pg_dump --schema=reporting` |
| **Đợt 3** | `catalog-service` + **Spring Cloud Gateway** | 95% traffic là đọc/tìm sản phẩm, cần scale ngang riêng & Redis cache riêng. Đưa API Gateway vào định tuyến `/api/v1/products/**`, `/categories/**`. | API Gateway routing, sync `RestClient` + Resilience4j Timeout/Retry/Circuit Breaker thay `CatalogFacade`. | `pg_dump --schema=catalog` + Redis riêng |
| **Đợt 4** | `inventory-service` | Điểm nghẽn tranh chấp ghi cao nhất (FEFO, Flash Sale, đa kho). Tách ra học giao dịch phân tán với `ordering`. | **Orchestration Saga** + Compensating Transactions, idempotent reserve theo `orderId`, Distributed Tracing. | `pg_dump --schema=inventory` |
| **Đợt 5** *(tùy chọn)* | `payment-service` & `einvoice-service` | Cách ly bảo mật webhook HMAC, khóa bí mật cổng thanh toán và chữ ký số HĐĐT. | Security perimeter isolation, webhook ingress độc lập. | `pg_dump --schema=payment` & `--schema=einvoice` |
| **Đợt 6** *(tùy chọn)* | `auth-service` | Cấp phát JWT RS256 + `/.well-known/jwks.json`; Gateway & mọi service tự verify stateless. | Stateless auth via JWKS, revocation via Redis. | `pg_dump --schema=identity` |

*(Giữ các module còn lại như `store`, `cart`, `ordering`, `promotion`, `fulfillment`, `aftersales`, `procurement`, `support` trong `commerce-core` — không tách vụn 15 service cho 1 người.)*

### 5.3 Kafka KRaft — Danh sách 15 Event chính (Event Catalog)

**Envelope JSON chuẩn:**
```json
{
  "eventId": "0193c110-7e20-7c4a-9b11-123456789abc",
  "eventType": "OrderDelivered",
  "eventVersion": 1,
  "occurredAt": "2026-12-20T10:45:00Z",
  "producer": "ordering",
  "correlationId": "4bf92f3577b34da6a3ce929d0e0e4736",
  "aggregateId": "0193c100-1111-7000-8000-abcdef012345",
  "payload": {}
}
```
*Quy tắc Partition Key:* Luôn dùng `aggregateId` (vd `orderId`, `storeId`, `productId`) để Kafka đảm bảo thứ tự mọi sự kiện trên cùng một thực thể.

| # | Topic | `eventType` | Producer | Consumer Group(s) | Payload tóm tắt |
|---|---|---|---|---|---|
| 1 | `sm.order.placed.v1` | `OrderPlaced` | `ordering` | `fulfillment-cg`, `notification-cg`, `reporting-cg` | `orderId`, `orderCode`, `storeId`, `paymentMethod`, `items[]`, `finalAmount` |
| 2 | `sm.order.confirmed.v1` | `OrderConfirmed` | `ordering` | `fulfillment-cg`, `notification-cg` | `orderId`, `storeId`, `fulfillmentType`, `slotSnapshot`, `items[]` |
| 3 | `sm.order.packed.v1` | `OrderPacked` | `ordering` | `notification-cg`, `payment-cg` | `orderId`, `actualFinalAmount`, `shortPickedItems[]`, `refundDiffAmount` |
| 4 | `sm.order.delivered.v1` | `OrderDelivered` | `ordering` | `einvoice-cg`, `notification-cg`, `reporting-cg` | `orderId`, `storeId`, `deliveredAt`, `buyerTaxInfo`, `itemsWithVatAndCogs[]` |
| 5 | `sm.order.completed.v1` | `OrderCompleted` | `ordering` | `promotion-cg`, `catalog-cg`, `reporting-cg` | `orderId`, `userId`, `netGoodsAmount`, `items[{productId, pickedQty}]` |
| 6 | `sm.order.cancelled.v1` | `OrderCancelled` | `ordering` | `fulfillment-cg`, `notification-cg`, `reporting-cg` | `orderId`, `storeId`, `cancelReason`, `wasPaid` |
| 7 | `sm.payment.succeeded.v1` | `PaymentSucceeded` | `payment` | `ordering-cg`, `reporting-cg` | `paymentId`, `orderId`, `provider`, `providerTxnId`, `amount`, `paidAt` |
| 8 | `sm.payment.failed.v1` | `PaymentFailed` | `payment` | `ordering-cg`, `notification-cg` | `paymentId`, `orderId`, `failureCode` |
| 9 | `sm.refund.created.v1` | `RefundCreated` | `payment` | `notification-cg`, `reporting-cg` | `refundId`, `orderId`, `amount`, `reasonCode`, `provider` |
| 10 | `sm.return.approved.v1` | `ReturnApproved` | `aftersales` | `payment-cg`, `einvoice-cg`, `promotion-cg`, `reporting-cg` | `returnId`, `orderId`, `resolution`, `refundAmount`, `returnItems[]` |
| 11 | `sm.inventory.low-stock.v1` | `InventoryLowStock` | `inventory` | `procurement-cg`, `notification-cg` | `storeId`, `productId`, `availableBaseQty`, `reorderPoint` |
| 12 | `sm.inventory.near-expiry.v1` | `InventoryNearExpiry` | `inventory` | `promotion-cg`, `notification-cg`, `reporting-cg` | `storeId`, `productId`, `batchId`, `expDate`, `qtyOnHand`, `daysLeft` |
| 13 | `sm.inventory.written-off.v1` | `InventoryWrittenOff` | `inventory` | `einvoice-cg`, `reporting-cg` | `storeId`, `batchId`, `reason`, `qtyBase`, `totalCostValue` |
| 14 | `sm.procurement.grn-posted.v1` | `GrnPosted` | `procurement` | `inventory-cg`, `reporting-cg` | `grnId`, `poId`, `storeId`, `supplierId`, `acceptedBatches[]` |
| 15 | `sm.procurement.rtv-shipped.v1` | `RtvShipped` | `procurement` | `inventory-cg`, `einvoice-cg` | `rtvId`, `supplierId`, `storeId`, `items[{batchId, qtyBase, unitCost}]` |

### 5.4 Redis 7 — 6 Ứng dụng thực tế

| # | Use Case | Key Pattern | Data Type | TTL & Chiến lược |
|---|---|---|---|---|
| 1 | **Giỏ hàng khách vãng lai** | `sm:cart:guest:{guestToken}` | `HASH` | TTL trượt **7 ngày**; merge xong vào Postgres thì `DEL`. Fallback DB nếu Redis gián đoạn. |
| 2 | **Cache Catalog & Giá chi nhánh** | `sm:cat:tree:v{ver}`, `sm:prod:{slug}:{storeId}`, `sm:price:{storeId}:{skuId}` | `STRING` (JSON) | TTL `10–60p` + jitter `0–120s` chống *stampede*; sentinel `"__NULL__"` 60s chống *penetration*; evict qua event `AFTER_COMMIT` hoặc `INCR sm:cat:ver` (**cấm `KEYS *`**). |
| 3 | **Giữ suất Flash Sale / Voucher hot** | `sm:fs:quota:{promoId}:{skuId}`, `sm:fs:user:{promoId}:{userId}` | `STRING` + Lua | Pre-warm trước giờ G; Lua script kiểm tra `userLimit` + `DECRBY` nguyên tử trong 1 round-trip. |
| 4 | **Rate Limiting** | `sm:rl:{bucket}:{ipOrUser}` | `ZSET` / Lua | Login `10/phút/IP`, Forgot pass `3/15p`, Flash sale/Voucher `10/phút/user`, Catalog `120/phút/IP` → vượt trả `429 Retry-After`. |
| 5 | **Session & Token Blacklist** | `sm:auth:bl:{jti}` | `STRING` (`"1"`) | TTL = `jwt.exp - now` (≤ 15p) để vô hiệu hóa Access Token tức thì khi Logout / Đổi mật khẩu / Khóa user. |
| 6 | **Idempotency Fast-Path** | `sm:idem:{userId}:{idemKey}` | `STRING` | TTL 24h chặn spam double-click trước khi chạm DB (`ordering.idempotency_keys` vẫn là bản lưu bền vững). |

### 5.5 Năm bài toán khó & Giải pháp thực chiến

1. **Race Condition tồn kho & Deadlock:** Gom SKU theo `product_id` → **sort tăng dần theo `(store_id, product_id)`** → `SELECT ... FROM inventory.store_stock_balances FOR UPDATE` → kiểm tra `sellable_on_hand - reserved_qty >= needed` → cộng `reserved_qty` + ràng buộc DB `CHECK (reserved_qty <= sellable_on_hand)`.
2. **Idempotency đặt hàng & thanh toán:**
   - Checkout: Header `Idempotency-Key` + `SHA-256(body)` lưu vào `ordering.idempotency_keys`.
   - Payment IPN: `payment_webhook_logs` + HMAC constant-time + lock `payments FOR UPDATE` + `UNIQUE(provider_txn_id)` + xử lý **Late Payment Auto-Refund**.
3. **Transactional Outbox + Idempotent Consumer + DLT:**
   - Bảng `shared.outbox_events` & `shared.processed_events`:
     ```sql
     CREATE TABLE shared.outbox_events (
         id             UUID PRIMARY KEY,
         aggregate_type VARCHAR(50)  NOT NULL,
         aggregate_id   UUID         NOT NULL,
         topic          VARCHAR(100) NOT NULL,
         event_type     VARCHAR(80)  NOT NULL,
         event_version  SMALLINT     NOT NULL DEFAULT 1,
         payload_json   JSONB        NOT NULL,
         correlation_id VARCHAR(64)  NULL,
         status         VARCHAR(20)  NOT NULL DEFAULT 'PENDING',
         retry_count    INT          NOT NULL DEFAULT 0,
         next_retry_at  TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
         last_error     TEXT         NULL,
         created_at     TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
         published_at   TIMESTAMPTZ  NULL
     );
     CREATE INDEX idx_outbox_pending ON shared.outbox_events(next_retry_at, created_at) WHERE status = 'PENDING';

     CREATE TABLE shared.processed_events (
         event_id       UUID        NOT NULL,
         consumer_group VARCHAR(80) NOT NULL,
         processed_at   TIMESTAMPTZ NOT NULL DEFAULT NOW(),
         PRIMARY KEY (event_id, consumer_group)
     );
     ```
   - `OutboxPublisherJob` poll mỗi 1 giây bằng `FOR UPDATE SKIP LOCKED` (chạy nhiều instance không gửi trùng); Consumer dùng `INSERT INTO shared.processed_events ... ON CONFLICT DO NOTHING` + `@RetryableTopic(attempts="4", backoff=@Backoff(delay=5000, multiplier=4), dltTopicSuffix=".dlt")`.
4. **Orchestration Saga cho Checkout khi tách Microservices (Phase 4):**
   | Bước | Forward Action | Compensating Action khi bước sau lỗi |
   |---|---|---|
   | 1 | `ordering`: tạo đơn `PENDING_RESERVATION` | Đổi trạng thái `CANCELLED` |
   | 2 | `store`: giữ `delivery_slot` | Nhả `delivery_slot` (`booked_orders - 1`) |
   | 3 | `inventory`: giữ tồn theo `orderId` (idempotent) | Gọi/bắn `releaseReservation(orderId)` |
   | 4 | `promotion`: claim voucher + burn điểm | Nhả voucher + `REFUND_BURN` điểm |
   | 5 | `payment`: tạo link thanh toán / COD → `PENDING_PAYMENT` / `PLACED` | Hủy link thanh toán / Hoàn tiền nếu đã thu |
5. **Flash Sale chịu tải cao (Lua Gatekeeper mẫu):**
   ```lua
   -- KEYS[1] = sm:fs:quota:{promoId}:{skuId}, KEYS[2] = sm:fs:user:{promoId}:{userId}
   -- ARGV[1] = qty, ARGV[2] = maxPerUser, ARGV[3] = userKeyTtlSec
   local quota = tonumber(redis.call('GET', KEYS[1]) or '-1')
   if quota < tonumber(ARGV[1]) then return -1 end -- HET SUAT
   local bought = tonumber(redis.call('GET', KEYS[2]) or '0')
   if bought + tonumber(ARGV[1]) > tonumber(ARGV[2]) then return -2 end -- VUOT GIOI HAN USER
   redis.call('DECRBY', KEYS[1], ARGV[1])
   redis.call('INCRBY', KEYS[2], ARGV[1])
   redis.call('EXPIRE', KEYS[2], ARGV[3])
   return 1 -- DUOC PHEP TAO DON
   ```
   *(1.900 request dư bị chặn trong `< 2ms` tại Redis, chỉ 100 request thắng cuộc mới được đi vào queue/PostgreSQL tạo đơn!)*

### 5.6 Hạ tầng Docker Compose theo `profiles`, MinIO & Search tiếng Việt

```yaml
# docker/docker-compose.yml (khung tham chieu)
services:
  postgres:
    image: postgres:16-alpine
    profiles: ["core", "full"]
    ports: ["5432:5432"]
  mailpit:
    image: axllent/mailpit:latest
    profiles: ["mail", "full"]
    ports: ["1025:1025", "8025:8025"]
  redis:
    image: redis:7-alpine
    profiles: ["cache", "full"]
    ports: ["6379:6379"]
  kafka:
    image: apache/kafka:3.9.0 # KRaft mode - khong can Zookeeper
    profiles: ["messaging", "full"]
    ports: ["9092:9092"]
  kafka-ui:
    image: provectuslabs/kafka-ui:latest
    profiles: ["messaging", "full"]
    ports: ["8090:8080"]
  minio:
    image: minio/minio:latest
    profiles: ["storage", "full"]
    ports: ["9000:9000", "9001:9001"]
  jaeger:
    image: jaegertracing/all-in-one:latest
    profiles: ["observability", "full"]
    ports: ["16686:16686", "4318:4318"]
```
- **Tìm kiếm tiếng Việt không dấu (PostgreSQL `unaccent` + `pg_trgm`):**
  ```sql
  CREATE EXTENSION IF NOT EXISTS unaccent;
  CREATE EXTENSION IF NOT EXISTS pg_trgm;
  CREATE OR REPLACE FUNCTION catalog.immutable_unaccent(text) RETURNS text AS $$
    SELECT public.unaccent('public.unaccent', $1);
  $$ LANGUAGE sql IMMUTABLE PARALLEL SAFE STRICT;
  CREATE INDEX idx_prod_name_trgm ON catalog.products
    USING gin (lower(catalog.immutable_unaccent(name)) gin_trgm_ops);
  ```

### 5.7 Danh mục nhóm API Endpoints theo 14 Module (Prefix `/api/v1`)

| Module | Nhóm Endpoint chính |
|---|---|
| `identity` & `admin` | `/.well-known/jwks.json`, `/auth/{register,login,refresh,logout,forgot-password,reset-password}`, `/me/{profile,addresses/**,consents}`, `/admin/{staff/**,roles/**,audit-logs,settings/**}` |
| `store` | `/stores`, `/stores/resolve`, `/stores/{id}/delivery-slots`, `/admin/stores/**`, `/manager/stores/{id}/delivery-slots/**` |
| `catalog` | `/categories/tree`, `/brands`, `/products`, `/products/{slug}`, `/products/by-barcode/{barcode}`, `/admin/{categories,products,skus}/**`, `/manager/stores/{id}/prices/**` |
| `promotion` | `/promotions/active`, `/vouchers/available`, `/me/loyalty/**`, `/admin/{promotions,vouchers}/**` |
| `cart` | `/cart`, `/cart/items/**`, `/cart/store`, `/cart/merge`, `/cart/preview-checkout` |
| `ordering` | `/orders` (`POST` kèm `Idempotency-Key`, `GET`), `/orders/{code}/{cancel,amend,confirm-received}`, `/manager/stores/{id}/orders/**` |
| `payment` | `/payments/{initiate,mock-gateway/**}`, `/payments/webhooks/{mock,vnpay,momo}/ipn`, `/accountant/{refunds/**,reconciliations/**}` |
| `inventory` | `/warehouse/stores/{id}/{balances,batches,movements}`, `/warehouse/{stock-takes,transfers,write-offs}/**` |
| `procurement` | `/procurement/{suppliers,requisitions,purchase-orders,rtvs}/**`, `/warehouse/goods-receipts/**`, `/accountant/{supplier-invoices,supplier-payments}/**` |
| `fulfillment` | `/picker/{pick-lists,routes}/**`, `/shipper/{shipments,cod-remittances}/**`, `/accountant/cod-remittances/**`, `/orders/{code}/tracking` |
| `aftersales` | `/orders/{code}/returns`, `/me/returns`, `/manager/returns/**`, `/warehouse/returns/{id}/receive` |
| `support` | `/me/tickets/**`, `/support/tickets/**` |
| `einvoice` | `/orders/{code}/einvoice`, `/accountant/{einvoices,journals}/**` |
| `reporting` | `/reports/{sales,inventory,expiry-aging,fulfillment-kpi,returns-analysis}` |
| `notification` | `/me/notifications/**`, `/admin/{notification-templates,notification-logs}/**` |

---

## 6. Yêu Cầu Phi Chức Năng (Non-Functional Requirements)

| Trụ cột | Chuẩn thiết kế & Công cụ thực hiện |
|---|---|
| **Bảo mật (Security)** | HTTPS TLS 1.3; JWT **RS256 + JWKS** (Access 15p trong memory Next.js + Refresh 14d `HttpOnly; Secure; SameSite=Lax` cookie rotate + reuse detection); BCrypt cost 12; phân quyền 2 lớp (RBAC + `store_id` isolation); HMAC webhook verify bằng `MessageDigest.isEqual`; kiểm tra magic bytes khi upload ảnh; che giấu PII trong log & hỗ trợ ẩn danh hóa theo **Luật 91/2025/QH15**; quản lý secret qua `.env`/Vault. |
| **Hiệu năng (Performance)** | API đọc SP p95 `< 150ms` (có Redis `< 30ms`); Checkout p95 `< 500ms`; HikariCP sizing hợp lý (`~2 * CPU_cores + disk_spindles`); DTO Projection / `@EntityGraph` triệt tiêu N+1 query; Keyset pagination cho bảng lịch sử lớn; tách báo cáo sang `reporting.*`. |
| **Observability** | Structured JSON log (Logback MDC gắn `traceId`, `spanId`, `userId`, `storeId`, `orderCode`); Actuator + Micrometer + Prometheus + Grafana (RED metrics + `outbox_pending_lag`, `checkout_failures_total`, `inventory_stockout_total`); OpenTelemetry OTLP → Jaeger truyền `traceparent` xuyên HTTP & Kafka. |
| **Chiến lược Test** | **Unit (60%):** Pure domain (`OrderStateMachine`, `PricingEngine`, `ProRataAllocator`, `FefoSelector`, `ThreeWayMatcher`). **Slice (20%):** `@WebMvcTest` kiểm tra DTO validation & `401/403`. **Integration & Concurrency (15%):** **Testcontainers** (PostgreSQL 16, Redis 7, Kafka) kiểm tra 20 thread oversell, deadlock sort, idempotency, late payment, Outbox DLT. **Arch & Load (5%):** `ArchUnit` khóa ranh giới module + `k6` tải Flash Sale. |
| **CI/CD** | GitHub Actions mỗi PR/push `main`: `./mvnw.cmd verify` (Unit + ArchUnit + Testcontainers) + Frontend `npm run lint && npm run build` + Docker multi-stage image (JRE 25) + Flyway tuân thủ *Expand-and-Contract* (không drop/rename cột đang chạy đột ngột). |
| **Backup & Lưu trữ** | PostgreSQL `pg_dump` tự động hằng ngày (mã hóa lưu object storage riêng) + WAL Archiving (PITR: **RPO ≤ 15 phút, RTO ≤ 1 giờ**), kiểm thử restore định kỳ. Lưu trữ chứng từ HĐĐT & sổ kế toán tối thiểu **10 năm** theo **Luật Kế toán 88/2015/QH13** & **Nghị định 123/2020/NĐ-CP**. |
