# Master Plan & Blueprint Kỹ Thuật: Hệ Thống Supermarket E-Commerce

> Tài liệu này là **bản thiết kế nghiệp vụ & kỹ thuật đầy đủ** bạn có thể đọc trực tiếp để kiểm tra toàn bộ luồng, sơ đồ, database, API, Redis, Kafka và lộ trình từng Sprint. Sau khi bạn bấm **Proceed**, mình sẽ tách chuẩn nội dung này (mở rộng thêm đầy đủ sample JSON request/response, seed data SQL, test case chi tiết) thành **9 file Markdown** trong `docs/blueprint/`, vẽ **8 sơ đồ PNG tiếng Việt**, biên dịch file Word **`docs/word/Supermarket-Ecommerce-Blueprint-v1.docx`** kèm script build tự động, và đồng bộ `docs/README.md` + `AGENTS.md` *(giữ nguyên toàn bộ source code trong `backend/` và `frontend/` để bạn tự code)*.

---

## Phần A — Tổng quan, Hiện trạng Repo & 11 ADR đã chốt

### A.1 Mục tiêu & phân định phạm vi (Chống quá tải)

Xây dựng hệ thống **siêu thị trực tuyến chuẩn thực tế** (mô hình WinMart / Bách Hóa Xanh / CoopOnline): một chuỗi có **nhiều chi nhánh/siêu thị**, bán từ đồ khô đến **thực phẩm tươi sống/mát/đông lạnh**, quản lý **đa đơn vị tính** (Lon / Lốc / Thùng quy đổi về đơn vị tồn kho gốc), **lô hàng & hạn sử dụng (FEFO)**, **khung giờ giao hàng**, **nhặt hàng tại kệ**, **xử lý hết hàng/cân lệch**, **khuyến mãi 4 tầng & tích điểm thành viên**, và **hoàn tiền tách riêng đồ tươi vs đồ khô**.

| Nhóm tính năng | `[V1-Bắt buộc]` (MVP chạy thật) | `[V1.5-Nâng cao]` (Bật thêm không cần đập DB) | Không làm ở dự án này |
|---|---|---|---|
| Cửa hàng & giao | Đa chi nhánh, chọn chi nhánh theo phường/xã, `delivery_slots` có giới hạn đơn & `cutoff_minutes`, giao tận nơi | Gợi ý chi nhánh theo GPS (Haversine), Click & Collect nhận tại quầy bằng OTP | Multi-tenant (nhiều chuỗi siêu thị khác nhau) |
| Sản phẩm & giá | Cây danh mục 2–3 cấp, Brand, `storage_type`, `sale_type`, `product_skus` đa đơn vị (EAN-13 + `conversion_factor`), giá chuẩn + `store_product_prices` override | Flash sale theo khung giờ, giá bậc số lượng (mua ≥ 3 giảm giá), combo mua X tặng Y | Đa ngôn ngữ, đa tiền tệ (chỉ dùng tiếng Việt & `VND`) |
| Tồn kho & FEFO | Nhập kho GRN, lô hàng có `mfg_date`/`exp_date`, giữ tồn **2 tầng**, gợi ý & xuất **FEFO**, `min_shelf_life_days`, `stock_movements` ledger, kiểm kho, job quét hết hạn | Tự động chuyển lô cận date sang chương trình *clearance markdown* giảm 30–50%, luân chuyển hàng giữa 2 chi nhánh | Đồng bộ máy POS quầy thu ngân vật lý realtime |
| Giỏ, KM & điểm | Giỏ hàng theo chi nhánh, guest cart + merge khi login, `substitution_policy`, voucher đơn hàng + voucher freeship, Loyalty earn/burn/clawback | Gợi ý sản phẩm thay thế tự động, đổi điểm lấy voucher riêng | Gợi ý cá nhân hóa AI/ML |
| Đơn, TT & giao | `Idempotency-Key`, snapshot giá/SKU, Order State Machine, `COD` + `Mock Online Gateway` (redirect + IPN HMAC), Pick List chia vùng nhiệt độ, Shipment + POD, partial refund khi short-pick | Cân lệch hàng tươi sống (`ordered_qty` vs `picked_qty`, dung sai `<= 5%`), tích hợp **VNPay Sandbox** (HMAC-SHA512), tự động phân tuyến shipper | App mobile iOS/Android riêng (chỉ web Next.js responsive) |

### A.2 Hiện trạng repo `d:\du an\e-commerce-java` & lỗi của bản nháp cũ

| Hạng mục | Nháp cũ trong `docs/` | Thực tế hiện tại trong repo |
|---|---|---|
| Spring Boot | `4.1.0` | `4.0.6` ([pom.xml](file:///d:/du%20an/e-commerce-java/backend/pom.xml#L5-L9)) |
| Java | `17+` | `25` ([pom.xml](file:///d:/du%20an/e-commerce-java/backend/pom.xml#L29-L31)) |
| Base package | `com.supermarket.app` | `com.example.e_commerce_java` |
| Backend code | Ghi đã có Catalog entities | **Mới khởi tạo sạch:** chỉ có [ECommerceJavaApplication.java](file:///d:/du%20an/e-commerce-java/backend/src/main/java/com/example/e_commerce_java/ECommerceJavaApplication.java) và [SecurityConfig.java](file:///d:/du%20an/e-commerce-java/backend/src/main/java/com/example/e_commerce_java/config/SecurityConfig.java) (`permitAll` + `formLogin`); 8 package `controller`, `dto`, `entity`, `exception`, `repository`, `security`, `service`, `util` đều đang trống |
| Runtime DB | PostgreSQL | Port `8082`, `jdbc:postgresql://localhost:5432/e-commerce`, `ddl-auto: update` ([application.yaml](file:///d:/du%20an/e-commerce-java/backend/src/main/resources/application.yaml#L1-L15)) — khi code Sprint 0 đổi sang biến môi trường `${DB_USERNAME:postgres}` & Flyway (`ddl-auto: validate`) |
| Test DB | Chưa nêu | H2 `MODE=PostgreSQL;DB_CLOSE_DELAY=-1`, `ddl-auto=none` ([application.properties](file:///d:/du%20an/e-commerce-java/backend/src/test/resources/application.properties#L1-L5)) |
| JWT library | Chưa nêu | `jjwt-{api,impl,jackson}:0.11.5` (kéo Jackson 2, dễ xung đột với **Jackson 3** mặc định trên Spring Boot 4 → chuyển sang `spring-boot-starter-oauth2-resource-server` Nimbus ở Sprint 1) |
| Frontend | Ghi chung Next.js | Template sạch **Next.js 16.3.4**, **React 19.2.8**, **Tailwind CSS v4**, TypeScript 5 ([package.json](file:///d:/du%20an/e-commerce-java/frontend/package.json#L1-L26)) |
| Công cụ dựng tài liệu | Chưa có | **Python 3.12**, **`python-docx 1.2.0`**, **`Pillow`**, **`matplotlib`**, Node.js, Docker đều đã cài sẵn |

> [!WARNING]
> **Hai lỗi thiết kế nghiêm trọng trong bản nháp cũ (`supermarket-ecommerce-development-plan (1).md`) đã được sửa:**
> 1. **Đảo thứ tự Inventory lên TRƯỚC Cart & Order:** Không thể làm giỏ hàng, checkout hay nhặt hàng đúng nghĩa nếu chưa có bảng tồn bán được và lô FEFO.
> 2. **Không trừ kho hoàn toàn async qua Kafka khi Checkout:** Bản nháp cũ ghi *"đơn tạo xong → publish `order.created` → consumer lo trừ kho async"*. Thực tế siêu thị bắt buộc **giữ tồn kho (`RESERVE`) đồng bộ ngay trong Checkout** để báo hết hàng tức thì cho khách (tránh báo "Đặt thành công!" rồi vài giây sau gửi mail xin lỗi hủy đơn). Kafka dùng cho side-effects & luồng phối hợp hậu checkout.

### A.3 11 Quyết định Kiến trúc đã chốt (ADR-01 → ADR-11)

| ADR | Hạng mục | Quyết định đã khóa qua `/grill-me` |
|---|---|---|
| **ADR-01** | Định dạng tài liệu | Xuất **cả hai**: 9 file Markdown dưới `docs/blueprint/` + 8 sơ đồ PNG tiếng Việt + script tái build + file Word `docs/word/Supermarket-Ecommerce-Blueprint-v1.docx`. |
| **ADR-02** | Kiến trúc backend | **Modular Monolith (Package-by-Feature):** `com.example.e_commerce_java.modules.<domain>.{api,application,domain,infrastructure}` + `common/` + `config/`. Cấm `@ManyToOne` và cấm inject `Repository` xuyên module. Đồng bộ [AGENTS.md](file:///d:/du%20an/e-commerce-java/AGENTS.md). |
| **ADR-03** | Độ sâu kỹ thuật | Đầy đủ bảng DB + SQL DDL cốt lõi + REST API/DTO validation + pseudo-code cho phần khó — không dump boilerplate Java để bạn tự code và nhớ sâu. |
| **ADR-04** | Khóa chính & Schema | **`UUIDv7` sinh phía app** (kèm mã nghiệp vụ thân thiện `ORD-`, `GRN-`, `SKU-`, `RET-`, `PL-`) + **13 PostgreSQL schema riêng theo module** trong cùng 1 DB `e-commerce` (dùng `ordering` thay vì `order` để tránh trùng từ khóa SQL). |
| **ADR-05** | Giá đa chi nhánh | Giá chuẩn toàn chuỗi trên `catalog.product_skus` + bảng ghi đè tùy chọn `catalog.store_product_prices` (`COALESCE(spp.sale_price, sku.base_price)`). |
| **ADR-06** | Giữ tồn kho 2 tầng & FEFO | **Tầng 1 (Checkout):** khóa `inventory.store_stock_balances` theo `(store_id, product_id)` sort tăng dần (`SELECT ... FOR UPDATE`) giữ tổng tồn bán được, TTL 15 phút cho online prepaid. **Tầng 2 (Picking):** Pick List gợi ý lô **FEFO**; Picker quét/xác nhận đúng lô thực tế trên kệ để trừ `inventory_batches` & ghi sổ cái `stock_movements`. |
| **ADR-07** | Short-pick & lệch cân | Không làm ví nội bộ ở V1. Thiếu món hoặc cân hụt (`[V1.5]`) trên đơn prepaid → hoàn tiền 1 phần qua `payment.refunds`. Cân thừa nhẹ (`<= 5%`): không thu thêm với prepaid; tính lại tiền thực thu với COD. |
| **ADR-08** | Cộng dồn KM 4 tầng | (1) Giảm giá SP / cận date `[V1.5]` → (2) Tối đa **1 voucher đơn hàng** → (3) Tối đa **1 voucher freeship** → (4) Trừ điểm **Loyalty** (trần 20% giá trị hàng sau voucher). Phân bổ *pro-rata* vào `ordering.order_items.allocated_discount_amount`. |
| **ADR-09** | Security & JWT | **`spring-boot-starter-oauth2-resource-server`** (Nimbus **RS256** + `/.well-known/jwks.json`). Access Token 15 phút (trả JSON, giữ trong memory client) + Refresh Token 14 ngày (cookie `HttpOnly; Secure; SameSite=Lax`, rotate mỗi lần refresh, lưu **SHA-256 hash** theo `family_id`, phát hiện reuse → thu hồi cả family). Guest dùng `X-Guest-Token` / `HttpOnly` cookie. |
| **ADR-10** | Thanh toán | V1: `COD` + `Mock Online Gateway` (redirect + IPN HMAC). V1.5: **VNPay Sandbox** (HMAC-SHA512 `vnp_SecureHash`, IPN chốt đơn, Return URL chỉ hiện UI). |
| **ADR-11** | Nhịp độ học 4 chặng | **Chặng 1:** Core Backend MVP (Sprint 0–6) → **Chặng 2:** Next.js 16 MVP (Sprint 7) → **Chặng 3:** Redis → Kafka + Outbox → MinIO / FTS / Testcontainers / CI / OTel (Sprint 8–10) → **Chặng 4:** Tách Microservices *Strangler Fig* (Sprint 11). |

### A.4 Sơ đồ 1 — Kiến trúc tổng thể (Modular Monolith → Hạ tầng Chặng 3)

```mermaid
flowchart TB
    CUST["Khach hang (Next.js Storefront)"] --> API
    STAFF["Nhan vien / Picker / Admin (Next.js Portal)"] --> API
    VNP["Mock Gateway / VNPay IPN"] -->|"HTTPS Webhook HMAC"| API

    subgraph API["Spring Boot 4.0.6 Modular Monolith - Java 25 - Port 8082"]
        direction TB
        SEC["OAuth2 Resource Server (RS256 + JWKS + RBAC)"]
        subgraph CORE["12 Business Modules (Package-by-Feature)"]
            ID["01. identity"]
            ST["02. store"]
            CA["03. catalog"]
            IN["04. inventory"]
            CR["05. cart"]
            PR["06. promotion"]
            OR["07. ordering"]
            PA["08. payment"]
            FU["09. fulfillment"]
            AF["10. aftersales"]
            RV["11. review"]
            NO["12. notification"]
        end
        SEC --> CORE
        OR -->|"Sync Facade"| CR
        OR -->|"Sync Facade"| ST
        OR -->|"Sync Facade: Reserve Slot/Stock"| IN
        OR -->|"Sync Facade: Price/Voucher"| PR
        OR -->|"Sync Facade"| PA
        PA -->|"Confirm/Fail Order"| OR
        FU -->|"Deduct FEFO Batch"| IN
        FU -->|"Short-pick Refund"| PA
        AF -->|"Restock Dry Goods"| IN
        AF -->|"Trigger Refund"| PA
        OR -.->|"Domain Event / Outbox"| FU
        OR -.->|"Domain Event / Outbox"| NO
        OR -.->|"Completed -> Earn Points"| PR
        IN -.->|"Low Stock / Near Expiry"| NO
        RV -.->|"Recalc Avg Rating"| CA
    end

    API -->|"Chặng 1: 13 schemas rieng"| PG[("PostgreSQL 16 (e-commerce)")]
    API -.->|"Chặng 1: Local SMTP"| MP["Mailpit (UI :8025)"]
    API -.->|"Chặng 3A: Cache, Cart, Lock, RateLimit"| RD[("Redis 7")]
    API -.->|"Chặng 3B: Outbox -> Async Events"| KF[["Kafka KRaft + Kafka UI"]]
    API -.->|"Chặng 3C: Product/POD/Claim Images"| S3[("MinIO S3")]
    API -.->|"Chặng 3C: Metrics & Traces"| OBS["Prometheus + Grafana + Jaeger"]
```

### A.5 Cấu trúc package backend (`com.example.e_commerce_java`)

```text
backend/src/main/java/com/example/e_commerce_java/
├── ECommerceJavaApplication.java
├── common/
│   ├── api/            # ApiResponse<T>, PageResponse<T>, ApiError, FieldViolation
│   ├── domain/         # BaseAuditEntity (createdAt, updatedAt, createdBy), UuidV7Generator, CodeGenerator
│   ├── exception/      # BusinessException, ResourceNotFoundException, ConflictException, ErrorCode (enum), GlobalExceptionHandler
│   ├── storage/        # FileStorageService (interface), LocalFileStorageService (V1), MinioFileStorageService (Chặng 3C)
│   └── outbox/         # OutboxEvent, OutboxEventRepository, OutboxService, OutboxPublisherJob, ProcessedEvent (Chặng 3B)
├── config/
│   ├── SecurityConfig.java         # Stateless filter chain, RS256 JwtDecoder/Encoder, CORS cho Next.js, public paths
│   ├── RsaKeyProperties.java       # Doc private/public PEM tu env hoac classpath dev key
│   ├── JpaAuditingConfig.java      # @EnableJpaAuditing + AuditorAware tu SecurityContext
│   ├── OpenApiConfig.java          # Swagger UI + Bearer JWT + X-Guest-Token + Idempotency-Key header
│   ├── ClockConfig.java            # Bean Clock (UTC) de unit test han su dung & TTL khong phu thuoc gio may
│   ├── RedisConfig.java            # Them o Sprint 8
│   └── KafkaConfig.java            # Them o Sprint 9
└── modules/
    └── <domain>/                   # identity, store, catalog, inventory, cart, promotion, ordering, payment, fulfillment, aftersales, review, notification
        ├── api/
        │   ├── *Controller.java    # Chi nhan DTO, validate, goi Service, tra ApiResponse<T>
        │   └── dto/                # Java record: *Request, *Response, *Filter
        ├── application/
        │   ├── *Service.java       # Transaction boundary (@Transactional) + business orchestration
        │   ├── *Facade.java        # PUBLIC contract cho module KHAC goi (chi truyen/tra DTO/record, KHONG tra Entity!)
        │   ├── *Job.java           # @Scheduled job (vd het han reservation, quet can date)
        │   └── *EventListener.java # Nhan event (Chặng 1: @TransactionalEventListener -> Chặng 3B: @KafkaListener)
        ├── domain/
        │   ├── entity/             # JPA @Entity (chi dung noi bo module)
        │   ├── enums/              # Trang thai, loai giao dich
        │   ├── event/              # Immutable domain event record
        │   └── service/            # Pure domain logic (vd OrderStateMachine, PricingCalculator, ProRataAllocator)
        └── infrastructure/
            ├── repository/         # Spring Data JPA Repository (khong cho module khac inject!)
            └── client/             # Adapter ben ngoai (vd VnPayGatewayAdapter, MockGatewayAdapter, SmtpEmailSender)
```

> [!IMPORTANT]
> **4 Quy tắc biên giới bắt buộc ngay từ Sprint 1 (để sau này tách Microservices không phải đập code):**
> 1. **Cấm `@ManyToOne` / `@OneToMany` xuyên module** — chỉ lưu cột `UUID` (vd `ordering.order_items.sku_id`, **không** viết FK SQL sang `catalog.product_skus`).
> 2. **Cấm inject `*Repository` của module khác** — muốn đọc giá SKU từ `ordering`, gọi `CatalogFacade.getEffectivePrices(storeId, skuIds)`.
> 3. **`*Facade` chỉ nhận & trả Java `record` DTO**, không bao giờ để rò JPA `@Entity` ra ngoài module (tránh `LazyInitializationException` & gắn chặt schema).
> 4. **Ghi dữ liệu cross-module theo Event** càng sớm càng tốt — Chặng 1 dùng Spring `ApplicationEventPublisher` + `@TransactionalEventListener(AFTER_COMMIT)`; đến Sprint 9 chỉ thay điểm publish sang `OutboxService.save(...)` → Kafka!

### A.6 Quy chuẩn kỹ thuật dùng chung (Cross-Cutting Conventions)

- **URL Prefix:** `/api/v1/...` (phân nhóm rõ: `/api/v1/auth/**`, `/api/v1/stores/**`, `/api/v1/products/**`, `/api/v1/cart/**`, `/api/v1/orders/**`, `/api/v1/picker/**`, `/api/v1/warehouse/**`, `/api/v1/admin/**`, `/api/v1/payments/webhooks/**`).
- **Response envelope thống nhất (`ApiResponse<T>`):**
  ```json
  {
    "success": true,
    "code": "OK",
    "message": "Thành công",
    "data": {},
    "traceId": "4bf92f3577b34da6a3ce929d0e0e4736",
    "timestamp": "2026-12-10T03:30:00Z"
  }
  ```
- **Error response (`GlobalExceptionHandler`):** mã lỗi phân theo module `<MOD>_<HTTP_HINT>_<REASON>`, ví dụ: `AUTH_INVALID_CREDENTIALS` (401), `AUTH_TOKEN_REUSED` (401), `STORE_SLOT_FULL` (409), `INV_INSUFFICIENT_STOCK` (409), `INV_BATCH_BELOW_SHELF_LIFE` (422), `CART_STORE_MISMATCH` (409), `PRO_VOUCHER_EXHAUSTED` (409), `ORD_INVALID_TRANSITION` (409), `ORD_IDEMPOTENCY_CONFLICT` (409), `PAY_INVALID_SIGNATURE` (400), `PAY_AMOUNT_MISMATCH` (422), `RET_WINDOW_EXPIRED` (422).
- **Kiểu dữ liệu PostgreSQL chuẩn:**
  - ID: `UUID PRIMARY KEY` (sinh **UUIDv7** bằng thư viện `com.fasterxml.uuid:java-uuid-generator` `Generators.timeBasedEpochGenerator().generate()`).
  - Tiền tệ (`VND`): `NUMERIC(12, 2)` (Java `BigDecimal`, `RoundingMode.HALF_UP`, đơn vị hiển thị làm tròn tới hàng đồng `scale(0)` khi tính thanh toán thực tế). **Tuyệt đối không dùng `float`/`double`.**
  - Cân nặng / hệ số quy đổi: `NUMERIC(10, 3)` (vd `0.500 kg`, `1.250 kg`, `24.000 lon`).
  - Thời gian: `TIMESTAMPTZ` (Java `Instant`), luôn lưu **UTC**, tầng hiển thị Frontend convert sang `Asia/Ho_Chi_Minh (UTC+7)`.
  - Ngày hạn sử dụng / ngày sản xuất: `DATE` (Java `LocalDate` theo múi giờ vận hành Việt Nam `Asia/Ho_Chi_Minh`).
- **Flyway Migration (`backend/src/main/resources/db/migration/`):**
  - `V1__init_schemas.sql` — chạy `CREATE SCHEMA IF NOT EXISTS shared; ...` cho đủ 13 schema.
  - Mỗi module 1+ file tăng dần: `V2__identity_tables.sql`, `V3__store_tables.sql`, `V4__catalog_tables.sql`, `V5__inventory_tables.sql`, ...
  - **Không sửa** file migration đã chạy; thay đổi schema luôn tạo file `V{n+1}__...sql`.
  - **Test database (H2 vs Testcontainers):** Trong `application.properties` của test, đặt `jdbc:h2:mem:testdb;MODE=PostgreSQL;DATABASE_TO_LOWER=TRUE;DEFAULT_NULL_ORDERING=HIGH` nếu chạy slice test nhẹ, **nhưng** các câu lệnh PostgreSQL đặc thù (`SELECT ... FOR UPDATE SKIP LOCKED`, `partial unique index WHERE ...`, `pg_trgm`, `unaccent`, `JSONB`) bắt buộc kiểm thử bằng **Testcontainers PostgreSQL 16** (đảm bảo 100% đúng môi trường thật).
- **Lưu ý Spring Boot 4.0.6:**
  - Jackson 3 dùng package `tools.jackson.databind.*` thay vì `com.fasterxml.jackson.databind.*` cho JSON mapper mặc định.
  - Gỡ 3 dependency `io.jsonwebtoken:jjwt-*:0.11.5` khi vào Sprint 1 và thay bằng `spring-boot-starter-oauth2-resource-server` để tránh lệch Jackson 2/3.
- **Ma trận 5 vai trò RBAC:**
  - `CUSTOMER`: duyệt catalog, quản lý giỏ/địa chỉ, đặt/hủy đơn của chính mình, thanh toán, gửi khiếu nại & review.
  - `PICKER`: xem & nhận Pick List thuộc `store_id` được gán, quét lô FEFO, đánh dấu short-pick / nhập cân nặng thực, bàn giao shipper / xác nhận giao tại quầy.
  - `WAREHOUSE_STAFF`: tạo & duyệt phiếu nhập kho (GRN), xem tồn theo lô, cảnh báo cận date, kiểm kho (`stock_take`), xuất hủy lô hết hạn.
  - `STORE_MANAGER`: toàn quyền `PICKER` + `WAREHOUSE_STAFF` trong phạm vi `store_id` của mình, chỉnh `store_product_prices`, mở/đóng `delivery_slots`, duyệt khiếu nại trả hàng tại chi nhánh.
  - `ADMIN`: toàn hệ thống — quản lý chi nhánh, phân quyền staff, CRUD master Catalog, tạo Promotion/Voucher toàn chuỗi, cấu hình Loyalty, xem báo cáo tổng.

---

## Phần B — Đặc tả Chi tiết 12 Module Nghiệp vụ Chuẩn Siêu Thị

### Sơ đồ 2 — Quan hệ tham chiếu ID liên module (Logical ERD — Không FK vật lý xuyên schema)

```mermaid
erDiagram
    IDENTITY_USERS ||--o{ IDENTITY_ADDRESSES : "so huu"
    STORE_STORES ||--o{ STORE_SLOTS : "co khung gio"
    CATALOG_PRODUCTS ||--o{ CATALOG_SKUS : "Lon_Loc_Thung"
    STORE_STORES ||--o{ CATALOG_STORE_PRICES : "ghi de gia"
    CATALOG_SKUS ||--o{ CATALOG_STORE_PRICES : "gia chuan"
    STORE_STORES ||--o{ INV_BALANCES : "ton ban duoc"
    CATALOG_PRODUCTS ||--o{ INV_BALANCES : "theo base_unit"
    STORE_STORES ||--o{ INV_BATCHES : "luu lo hang"
    CATALOG_PRODUCTS ||--o{ INV_BATCHES : "co HSD FEFO"
    IDENTITY_USERS ||--o{ CART_CARTS : "gio hang"
    STORE_STORES ||--o{ CART_CARTS : "gan chi nhanh"
    IDENTITY_USERS ||--o{ ORDERING_ORDERS : "dat don"
    STORE_STORES ||--o{ ORDERING_ORDERS : "xu ly tai"
    STORE_SLOTS ||--o{ ORDERING_ORDERS : "khung gio giao"
    ORDERING_ORDERS ||--o{ ORDERING_ORDER_ITEMS : "snapshot SKU"
    ORDERING_ORDERS ||--o{ INV_RESERVATIONS : "giu ton tang 1"
    ORDERING_ORDERS ||--o{ PROMO_VOUCHER_USAGES : "ap dung ma"
    ORDERING_ORDERS ||--o{ PAYMENT_PAYMENTS : "thanh toan"
    PAYMENT_PAYMENTS ||--o{ PAYMENT_REFUNDS : "hoan tien"
    ORDERING_ORDERS ||--o| FULFILL_PICK_LISTS : "lenh nhat hang"
    ORDERING_ORDERS ||--o{ FULFILL_SHIPMENTS : "van don"
    ORDERING_ORDERS ||--o{ AFTERSALES_RETURNS : "khieu nai tra"
    ORDERING_ORDER_ITEMS ||--o| REVIEW_REVIEWS : "danh gia verified"
```

---

### Module 01 — `identity` (Định danh, Bảo mật & Sổ địa chỉ)

- **Phạm vi:** `[V1]` Đăng ký, đăng nhập email/SĐT + mật khẩu (BCrypt cost 12), JWT RS256 + `/.well-known/jwks.json`, Refresh Token rotation + phát hiện reuse attack, đổi mật khẩu, quên/đặt lại mật khẩu (token hash + link gửi qua Mailpit), sổ địa chỉ khách hàng, gán `assigned_store_id` cho nhân viên siêu thị. `[V1.5]` Xác thực email/OTP SĐT khi đăng ký, OAuth2 Google Login.
- **Business Rules:**
  - `BR-ID-01`: `email` và `phone` là duy nhất (chuẩn hóa lowercase/trim email, định dạng E.164 `+84...` cho SĐT).
  - `BR-ID-02`: Access Token sống **15 phút**, chứa claim `sub` (userId), `jti` (UUIDv7 để revoke ở Redis Chặng 3A), `roles`, `storeId` (nullable với `CUSTOMER`).
  - `BR-ID-03`: Refresh Token sống **14 ngày**, gửi qua cookie `HttpOnly; Secure; SameSite=Lax; Path=/api/v1/auth`, chỉ lưu **SHA-256 hash** trong DB cùng `family_id`.
  - `BR-ID-04`: Mỗi lần gọi `/auth/refresh` phải **revoke token cũ** (`replaced_by_id`) và phát token mới cùng `family_id`. Nếu nhận được **token đã bị revoke/used trước đó** → nghi ngờ bị đánh cắp → **thu hồi toàn bộ `family_id` ngay lập tức**, trả `401 AUTH_TOKEN_REUSED`.
  - `BR-ID-05`: Nhân viên (`PICKER`, `WAREHOUSE_STAFF`, `STORE_MANAGER`) chỉ được thao tác dữ liệu thuộc đúng `assigned_store_id` trong JWT claim.
  - `BR-ID-06`: Mỗi user chỉ có **tối đa 1 địa chỉ mặc định** (`is_default = true`, ép bằng PostgreSQL partial unique index).

#### Sơ đồ 3 — Luồng Login & Refresh Token Rotation (Chống đánh cắp token)

```mermaid
sequenceDiagram
    actor U as Client (Next.js)
    participant A as AuthController / Service
    participant DB as identity.refresh_tokens

    U->>A: POST /api/v1/auth/login (email, password)
    A->>A: Verify BCrypt + sinh Access JWT (RS256, 15m) + rawRefreshToken
    A->>DB: INSERT (token_hash=SHA256, family_id=newUUID, expires_at=+14d)
    A-->>U: 200 JSON {accessToken, user} + Set-Cookie: refresh_token (HttpOnly, SameSite=Lax)

    Note over U,DB: Sau 15 phut, Access Token het han
    U->>A: POST /api/v1/auth/refresh (gui kem HttpOnly Cookie)
    A->>DB: Tim ban ghi theo SHA256(cookie)
    alt Token hop le & revoked_at IS NULL & chua het han
        A->>DB: UPDATE token cu (revoked_at=NOW, replaced_by_id=newId)
        A->>DB: INSERT token moi (cung family_id, expires_at=+14d)
        A-->>U: 200 JSON {accessToken moi} + Set-Cookie: refresh_token moi
    else Token DA bi revoke (Reuse Attack!)
        A->>DB: UPDATE tat ca token co cung family_id SET revoked_at=NOW, revoke_reason='REUSE_DETECTED'
        A-->>U: 401 AUTH_TOKEN_REUSED + xoa cookie (ep dang nhap lai)
    end
```

#### Schema SQL cốt lõi (`identity`)
```sql
CREATE TABLE identity.users (
    id                 UUID PRIMARY KEY,
    email              VARCHAR(255) NOT NULL UNIQUE,
    phone              VARCHAR(20)  NOT NULL UNIQUE,
    password_hash      VARCHAR(255) NOT NULL,
    full_name          VARCHAR(150) NOT NULL,
    status             VARCHAR(20)  NOT NULL DEFAULT 'ACTIVE', -- ACTIVE, LOCKED, DISABLED
    assigned_store_id  UUID NULL,                              -- ID-only -> store.stores
    last_login_at      TIMESTAMPTZ NULL,
    created_at         TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    updated_at         TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

CREATE TABLE identity.roles (
    id   SMALLSERIAL PRIMARY KEY,
    code VARCHAR(30) NOT NULL UNIQUE -- CUSTOMER, PICKER, WAREHOUSE_STAFF, STORE_MANAGER, ADMIN
);

CREATE TABLE identity.user_roles (
    user_id UUID     NOT NULL REFERENCES identity.users(id) ON DELETE CASCADE,
    role_id SMALLINT NOT NULL REFERENCES identity.roles(id),
    PRIMARY KEY (user_id, role_id)
);

CREATE TABLE identity.refresh_tokens (
    id             UUID PRIMARY KEY,
    user_id        UUID        NOT NULL REFERENCES identity.users(id) ON DELETE CASCADE,
    family_id      UUID        NOT NULL,
    token_hash     CHAR(64)    NOT NULL UNIQUE,
    user_agent     VARCHAR(300),
    ip_address     VARCHAR(45),
    expires_at     TIMESTAMPTZ NOT NULL,
    revoked_at     TIMESTAMPTZ NULL,
    revoke_reason  VARCHAR(50) NULL,
    replaced_by_id UUID        NULL,
    created_at     TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_refresh_tokens_family ON identity.refresh_tokens(family_id);

CREATE TABLE identity.password_reset_tokens (
    id         UUID PRIMARY KEY,
    user_id    UUID        NOT NULL REFERENCES identity.users(id) ON DELETE CASCADE,
    token_hash CHAR(64)    NOT NULL UNIQUE,
    expires_at TIMESTAMPTZ NOT NULL,
    used_at    TIMESTAMPTZ NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE identity.user_addresses (
    id             UUID PRIMARY KEY,
    user_id        UUID           NOT NULL REFERENCES identity.users(id) ON DELETE CASCADE,
    recipient_name VARCHAR(150)   NOT NULL,
    phone          VARCHAR(20)    NOT NULL,
    province_code  VARCHAR(20)    NOT NULL,
    district_code  VARCHAR(20)    NOT NULL,
    ward_code      VARCHAR(20)    NOT NULL,
    street_line    VARCHAR(255)   NOT NULL,
    note           VARCHAR(255),
    latitude       NUMERIC(9, 6)  NULL,
    longitude      NUMERIC(9, 6)  NULL,
    is_default     BOOLEAN        NOT NULL DEFAULT FALSE,
    created_at     TIMESTAMPTZ    NOT NULL DEFAULT NOW(),
    updated_at     TIMESTAMPTZ    NOT NULL DEFAULT NOW()
);
CREATE UNIQUE INDEX uq_user_default_address ON identity.user_addresses(user_id) WHERE is_default = TRUE;
```

#### REST API Contract (`identity`)
| Method | Endpoint | Role | Mô tả & Validation chính |
|---|---|---|---|
| `GET` | `/.well-known/jwks.json` | Public | Xuất RSA public key dạng JWK (phục vụ kiểm tra & tách Gateway sau này) |
| `POST` | `/api/v1/auth/register` | Public | `email`, `phone`, `password` (≥ 8 ký tự, chữ + số), `fullName` → gán role `CUSTOMER`, `201` |
| `POST` | `/api/v1/auth/login` | Public | Trả `accessToken` + `Set-Cookie: refresh_token` (nếu có `X-Guest-Token`, hướng dẫn FE gọi merge cart ngay sau đó) |
| `POST` | `/api/v1/auth/refresh` | Cookie | Xoay vòng refresh token, phát hiện reuse attack |
| `POST` | `/api/v1/auth/logout` | Auth | Revoke refresh token hiện tại, xóa cookie *(Chặng 3A: thêm `jti` vào Redis blacklist)* |
| `POST` | `/api/v1/auth/forgot-password` | Public | Luôn trả `200` (không lộ email có tồn tại hay không), tạo reset token TTL 15p |
| `POST` | `/api/v1/auth/reset-password` | Public | Kiểm tra token hash + hết hạn, đổi `password_hash`, revoke toàn bộ refresh tokens của user |
| `GET/POST/PUT/DELETE` | `/api/v1/me/addresses` | `CUSTOMER` | CRUD sổ địa chỉ, `PATCH /{id}/default` |
| `POST` | `/api/v1/admin/staff` | `ADMIN` | Tạo tài khoản nhân viên, gán `roles` và `assignedStoreId` |

- **Edge Cases:** Hai tab trình duyệt cùng gửi `/refresh` đồng thời với cùng 1 cookie cũ → tab 2 bị tưởng nhầm reuse attack. *Cách xử lý:* ở Next.js (Chặng 2) dùng **mutex promise** cho hàm refresh, và tùy chọn ở backend cho **grace window 5 giây** chỉ khi trùng IP/User-Agent và `replaced_by_id` mới tạo chưa dùng.

---

### Module 02 — `store` (Chi nhánh Siêu thị, Khu vực phục vụ & Khung giờ giao)

- **Phạm vi:** `[V1]` Danh sách siêu thị đang mở, map phường/xã (`ward_code`) → chi nhánh phục vụ kèm phí ship cơ bản & ngưỡng freeship, sinh và đặt chỗ `delivery_slots` theo ngày (vd `08:00-10:00`, `10:00-12:00`, `14:00-16:00`, `17:00-19:00`). `[V1.5]` Định tuyến theo khoảng cách GPS (`latitude`/`longitude`), khung giờ riêng cho `CLICK_AND_COLLECT`.
- **Business Rules:**
  - `BR-ST-01`: Mọi trải nghiệm xem giá, kiểm tồn, giỏ hàng và đặt đơn đều gắn với **đúng 1 `store_id`**.
  - `BR-ST-02`: Một khung giờ chỉ được mở đặt khi `status = 'OPEN'`, `booked_orders < max_orders`, và `NOW() <= slot_start_at - cutoff_minutes` (ví dụ muốn giao ca `10:00-12:00` phải đặt trước `09:30` để nhân viên kịp nhặt hàng).
  - `BR-ST-03`: Khi đơn bị `CANCELLED` trước lúc `OUT_FOR_DELIVERY`, phải **nhả lại 1 suất** (`booked_orders = booked_orders - 1`).

#### Sơ đồ 4 — Luồng chọn chi nhánh & giữ khung giờ giao hàng

```mermaid
flowchart LR
    A["Khach vao web / chon dia chi"] --> B{"Co ward_code?"}
    B -->|"Khong"| C["Chon thu cong sieu thi mac dinh gan trung tam"]
    B -->|"Co"| D["Tra store.store_service_areas uu tien priority ASC"]
    D --> E{"Tim thay chi nhanh ACTIVE?"}
    E -->|"Khong"| F["Thong bao ngoai vung giao hang + goi y Click and Collect"]
    E -->|"Co"| G["Luu storeId vao context Frontend"]
    G --> H["Luc Checkout: tai danh sach delivery_slots 3 ngay toi"]
    H --> I["Loc status=OPEN, booked < max, NOW <= start - cutoff"]
    I --> J["Atomic UPDATE booked_orders = booked_orders + 1"]
```

#### Schema SQL (`store`) & Atomic SQL chống quá tải slot
```sql
CREATE TABLE store.stores (
    id          UUID PRIMARY KEY,
    code        VARCHAR(30)   NOT NULL UNIQUE, -- VD: HCM-Q1-001
    name        VARCHAR(150)  NOT NULL,
    phone       VARCHAR(20)   NOT NULL,
    address     VARCHAR(255)  NOT NULL,
    ward_code   VARCHAR(20)   NOT NULL,
    latitude    NUMERIC(9, 6),
    longitude   NUMERIC(9, 6),
    open_time   TIME          NOT NULL DEFAULT '07:00',
    close_time  TIME          NOT NULL DEFAULT '22:00',
    status      VARCHAR(20)   NOT NULL DEFAULT 'ACTIVE', -- ACTIVE, TEMPORARILY_CLOSED, INACTIVE
    created_at  TIMESTAMPTZ   NOT NULL DEFAULT NOW(),
    updated_at  TIMESTAMPTZ   NOT NULL DEFAULT NOW()
);

CREATE TABLE store.store_service_areas (
    id                    UUID PRIMARY KEY,
    store_id              UUID           NOT NULL REFERENCES store.stores(id),
    ward_code             VARCHAR(20)    NOT NULL,
    priority              INT            NOT NULL DEFAULT 1,
    base_shipping_fee     NUMERIC(12, 2) NOT NULL DEFAULT 15000,
    cold_chain_surcharge  NUMERIC(12, 2) NOT NULL DEFAULT 0, -- Phu phi da kho/tui giu nhiet neu co
    free_shipping_min     NUMERIC(12, 2) NOT NULL DEFAULT 300000,
    estimated_minutes     INT            NOT NULL DEFAULT 120,
    UNIQUE (store_id, ward_code)
);

CREATE TABLE store.delivery_slots (
    id                UUID PRIMARY KEY,
    store_id          UUID           NOT NULL REFERENCES store.stores(id),
    fulfillment_type  VARCHAR(20)    NOT NULL DEFAULT 'HOME_DELIVERY', -- HOME_DELIVERY, CLICK_AND_COLLECT
    slot_date         DATE           NOT NULL,
    start_time        TIME           NOT NULL,
    end_time          TIME           NOT NULL,
    cutoff_at         TIMESTAMPTZ    NOT NULL,
    max_orders        INT            NOT NULL CHECK (max_orders > 0),
    booked_orders     INT            NOT NULL DEFAULT 0 CHECK (booked_orders >= 0 AND booked_orders <= max_orders),
    extra_fee         NUMERIC(12, 2) NOT NULL DEFAULT 0, -- Phu phi giao gio cao diem / giao nhanh 2h
    status            VARCHAR(20)    NOT NULL DEFAULT 'OPEN', -- OPEN, FULL, CLOSED
    UNIQUE (store_id, fulfillment_type, slot_date, start_time, end_time)
);
```
```sql
-- Atomic reserve slot (neu rowsAffected == 0 -> nem 409 STORE_SLOT_FULL)
UPDATE store.delivery_slots
SET booked_orders = booked_orders + 1,
    status = CASE WHEN booked_orders + 1 >= max_orders THEN 'FULL' ELSE status END
WHERE id = :slotId
  AND store_id = :storeId
  AND status = 'OPEN'
  AND cutoff_at > NOW()
  AND booked_orders < max_orders;
```

- **REST API:** `GET /api/v1/stores`, `GET /api/v1/stores/resolve?wardCode=...`, `GET /api/v1/stores/{storeId}/delivery-slots?from=...&to=...`, `POST /api/v1/admin/stores`, `POST /api/v1/admin/stores/{storeId}/service-areas`, `POST /api/v1/manager/stores/{storeId}/delivery-slots/generate` (sinh hàng loạt khung giờ cho 7–14 ngày).

---

### Module 03 — `catalog` (Danh mục, Sản phẩm, Đa đơn vị tính & Giá chi nhánh)

- **Phạm vi:** `[V1]` Cây danh mục 2–3 cấp (`parent_id` + `path` materialized path kiểu `/thuc-pham-tuoi/thit-heo/` để query cả nhánh con trong 1 lệnh `LIKE`), Brand, Product (chứa đặc tính siêu thị: `base_unit`, `storage_type`, `sale_type`, `min_shelf_life_days`, `is_perishable`, `aisle_location`), `product_skus` đa đơn vị tính (`Lon`, `Lốc 6 lon`, `Thùng 24 lon` với `conversion_factor`), `store_product_prices` ghi đè tùy chọn theo chi nhánh (**ADR-05**), `product_images` upload qua `FileStorageService` (local disk ở Chặng 1 → MinIO ở Chặng 3C), filter + pagination + sort.
- **Business Rules:**
  - `BR-CAT-01`: Tồn kho **luôn** quản lý theo `product_id` ở đơn vị gốc `base_unit` (vd `LON`, `GOI`, `KG`). Một `product` có 1 hoặc nhiều `product_skus` (vd SKU `Lon 330ml` có `conversion_factor = 1`, SKU `Lốc 6` = `6`, SKU `Thùng 24` = `24`). Khi mua 2 thùng, hệ thống giữ `2 * 24 = 48 LON` ở module `inventory`!
  - `BR-CAT-02`: Với hàng cân ký `sale_type = 'WEIGHT'` (`[V1.5]`), `base_unit = 'KG'`, SKU có `min_order_qty` (vd `0.300 kg`), `qty_step` (vd `0.100 kg`), `weight_tolerance_pct` (vd `5.00%`).
  - `BR-CAT-03`: **Giá hiệu lực tại chi nhánh** = `COALESCE(spp.sale_price, sku.base_price)` khi bản ghi `store_product_prices` có `is_available = true` và nằm trong `[effective_from, effective_to]`. Nếu `spp.is_available = false`, ẩn SKU đó ở riêng chi nhánh đó.
  - `BR-CAT-04`: `min_shelf_life_days` quy định hạn sử dụng tối thiểu còn lại khi bán online (vd rau lá: `1`, sữa tươi thanh trùng: `3`, mì gói: `30`).
  - `BR-CAT-05`: `avg_rating` và `review_count` được denormalize trên `catalog.products`, chỉ cập nhật thông qua `CatalogFacade` / event từ module `review`.
  - `BR-CAT-06`: Không xóa cứng `product`/`sku` đã từng phát sinh dữ liệu; đổi `status = 'DISCONTINUED'` hoặc `'INACTIVE'`.

#### Schema SQL cốt lõi (`catalog`)
```sql
CREATE TABLE catalog.categories (
    id          UUID PRIMARY KEY,
    parent_id   UUID NULL REFERENCES catalog.categories(id),
    name        VARCHAR(120) NOT NULL,
    slug        VARCHAR(140) NOT NULL UNIQUE,
    path        VARCHAR(500) NOT NULL, -- VD: /do-uong/sua-tuoi/
    image_url   VARCHAR(500),
    sort_order  INT          NOT NULL DEFAULT 0,
    is_active   BOOLEAN      NOT NULL DEFAULT TRUE
);

CREATE TABLE catalog.brands (
    id        UUID PRIMARY KEY,
    name      VARCHAR(120) NOT NULL UNIQUE,
    slug      VARCHAR(140) NOT NULL UNIQUE,
    logo_url  VARCHAR(500),
    is_active BOOLEAN      NOT NULL DEFAULT TRUE
);

CREATE TABLE catalog.products (
    id                  UUID PRIMARY KEY,
    category_id         UUID           NOT NULL REFERENCES catalog.categories(id),
    brand_id            UUID           NULL REFERENCES catalog.brands(id),
    name                VARCHAR(255)   NOT NULL,
    slug                VARCHAR(280)   NOT NULL UNIQUE,
    short_description   VARCHAR(500),
    description         TEXT,
    base_unit           VARCHAR(20)    NOT NULL, -- LON, CHAI, GOI, HOP, KG, CAI
    storage_type        VARCHAR(20)    NOT NULL, -- AMBIENT, CHILLED, FROZEN, FRESH
    sale_type           VARCHAR(20)    NOT NULL DEFAULT 'UNIT', -- UNIT, WEIGHT
    is_perishable       BOOLEAN        NOT NULL DEFAULT FALSE,
    min_shelf_life_days INT            NOT NULL DEFAULT 7 CHECK (min_shelf_life_days >= 0),
    origin_country      VARCHAR(80),
    default_aisle       VARCHAR(40),             -- VD: A03-K2 (goi y vi tri ke cho Picker)
    avg_rating          NUMERIC(3, 2)  NOT NULL DEFAULT 0.00,
    review_count        INT            NOT NULL DEFAULT 0,
    sold_count          BIGINT         NOT NULL DEFAULT 0,
    status              VARCHAR(20)    NOT NULL DEFAULT 'ACTIVE', -- DRAFT, ACTIVE, INACTIVE, DISCONTINUED
    created_at          TIMESTAMPTZ    NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ    NOT NULL DEFAULT NOW()
);

CREATE TABLE catalog.product_skus (
    id                   UUID PRIMARY KEY,
    product_id           UUID           NOT NULL REFERENCES catalog.products(id),
    sku_code             VARCHAR(60)    NOT NULL UNIQUE, -- VD: VNM-ST-180ML-L4
    barcode              VARCHAR(32)    UNIQUE,          -- EAN-13 de Picker quet
    unit_name            VARCHAR(50)    NOT NULL,        -- VD: Loc 4 hop 180ml
    conversion_factor    NUMERIC(10, 3) NOT NULL CHECK (conversion_factor > 0), -- VD: 4.000
    list_price           NUMERIC(12, 2) NOT NULL CHECK (list_price >= 0),       -- Gia niem yet
    base_price           NUMERIC(12, 2) NOT NULL CHECK (base_price >= 0),       -- Gia ban chuan toan chuoi
    min_order_qty        NUMERIC(10, 3) NOT NULL DEFAULT 1.000,
    qty_step             NUMERIC(10, 3) NOT NULL DEFAULT 1.000,
    weight_tolerance_pct NUMERIC(5, 2)  NOT NULL DEFAULT 0.00,
    is_default_sku       BOOLEAN        NOT NULL DEFAULT FALSE,
    is_active            BOOLEAN        NOT NULL DEFAULT TRUE
);

CREATE TABLE catalog.store_product_prices (
    id             UUID PRIMARY KEY,
    store_id       UUID           NOT NULL, -- ID-only -> store.stores
    sku_id         UUID           NOT NULL REFERENCES catalog.product_skus(id),
    sale_price     NUMERIC(12, 2) NULL CHECK (sale_price >= 0), -- NULL = dung base_price
    is_available   BOOLEAN        NOT NULL DEFAULT TRUE,
    effective_from TIMESTAMPTZ    NULL,
    effective_to   TIMESTAMPTZ    NULL,
    updated_at     TIMESTAMPTZ    NOT NULL DEFAULT NOW(),
    UNIQUE (store_id, sku_id)
);

CREATE TABLE catalog.product_images (
    id         UUID PRIMARY KEY,
    product_id UUID         NOT NULL REFERENCES catalog.products(id) ON DELETE CASCADE,
    sku_id     UUID         NULL REFERENCES catalog.product_skus(id),
    image_url  VARCHAR(500) NOT NULL,
    alt_text   VARCHAR(200),
    sort_order INT          NOT NULL DEFAULT 0,
    is_primary BOOLEAN      NOT NULL DEFAULT FALSE
);
```

- **Query giải giá hiệu lực tại chi nhánh:**
  ```sql
  SELECT s.id AS sku_id, s.sku_code, s.unit_name, s.conversion_factor,
         s.list_price,
         COALESCE(spp.sale_price, s.base_price) AS effective_price
  FROM catalog.product_skus s
  LEFT JOIN catalog.store_product_prices spp
    ON spp.sku_id = s.id
   AND spp.store_id = :storeId
   AND (spp.effective_from IS NULL OR spp.effective_from <= NOW())
   AND (spp.effective_to   IS NULL OR spp.effective_to   >= NOW())
  WHERE s.product_id = :productId
    AND s.is_active = TRUE
    AND COALESCE(spp.is_available, TRUE) = TRUE;
  ```
- **REST API:** `GET /api/v1/categories/tree`, `GET /api/v1/products?storeId=...&categorySlug=...&brandId=...&storageType=...&minPrice=...&maxPrice=...&q=...&sort=...&page=0&size=20`, `GET /api/v1/products/{slug}?storeId=...`, `POST/PUT /api/v1/admin/products`, `POST/PUT /api/v1/admin/products/{id}/skus`, `POST /api/v1/admin/products/{id}/images` (validate MIME `jpeg/png/webp`, max 5MB), `PUT /api/v1/manager/stores/{storeId}/prices/{skuId}`.

---

### Module 04 — `inventory` (Tồn kho 2 tầng, Nhập lô & Xuất FEFO)

- **Phạm vi:** `[V1]` Nhà cung cấp, phiếu nhập kho (`goods_receipts` `DRAFT → POSTED`), quản lý lô & HSD (`inventory_batches`), bảng cân bằng tồn bán được (`store_stock_balances`), **giữ tồn kho 2 tầng (`stock_reservations`) theo ADR-06**, gợi ý & xuất kho **FEFO**, sổ cái biến động bất biến (`stock_movements`), phiếu kiểm kho (`stock_takes`), xuất hủy hàng hết hạn/hư hỏng, job quét cận date & hết hạn lúc `00:05` (UTC+7) mỗi ngày (và mỗi giờ với hàng tươi). `[V1.5]` Đánh dấu lô `NEAR_EXPIRY` tự kích hoạt event giảm giá cận date.
- **Business Rules:**
  - `BR-INV-01`: **Bất biến tồn kho (Invariant):** Tại mọi thời điểm, `store_stock_balances.sellable_on_hand` **phải bằng** tổng `qty_on_hand` của mọi `inventory_batches` cùng `(store_id, product_id)` có `status IN ('ACTIVE', 'NEAR_EXPIRY')` và `exp_date >= CURRENT_DATE + min_shelf_life_days` (hoặc `exp_date IS NULL` với hàng phi thực phẩm như giấy ăn, nước rửa chén).
  - `BR-INV-02`: Tồn khách thấy & đặt được cho 1 SKU = `FLOOR((sellable_on_hand - reserved_qty) / sku.conversion_factor)` (nếu `UNIT`) hoặc `(sellable_on_hand - reserved_qty)` (nếu `WEIGHT`).
  - `BR-INV-03`: **Tầng 1 (Checkout):** Chỉ lock và cộng `reserved_qty` trên `store_stock_balances` (không khóa cứng `batch_id`). Với đơn online, reservation có `expires_at = NOW() + 15 minutes`; khi thanh toán thành công (hoặc COD ngay lúc tạo), đổi status sang `COMMITTED` (`expires_at = NULL`).
  - `BR-INV-04`: **Tầng 2 (Picking FEFO):** Pick List gợi ý lô sắp theo `exp_date ASC NULLS LAST, received_at ASC, id ASC`. Picker được phép chọn lô hợp lệ khác nếu lô gợi ý bị móp/rách (bắt buộc nhập `override_reason`).
  - `BR-INV-05`: **Mọi** thay đổi số lượng kho **phải** ghi kèm 1 dòng `stock_movements` (**append-only**, tuyệt đối không `UPDATE`/`DELETE`).
  - `BR-INV-06`: **Chống deadlock:** Trước khi `SELECT ... FOR UPDATE` nhiều dòng `store_stock_balances` trong 1 đơn hàng, **luôn sort** danh sách `(store_id, product_id)` theo thứ tự tăng dần!

#### Sơ đồ 5 — Cơ chế giữ tồn kho 2 tầng & Xuất lô FEFO

```mermaid
flowchart TD
    GRN["1. Nhap kho tu NCC (POST goods_receipts)"] --> B1["Tao lo moi trong inventory.inventory_batches (batch_code, exp_date, qty)"]
    B1 --> B2["Cong sellable_on_hand trong store_stock_balances"]
    B2 --> LED1["Ghi stock_movements: GOODS_RECEIPT (+)"]

    CHK["2. Khach Checkout (VD: mua 2 Thung = 48 Lon)"] --> SORT["Sort danh sach (store_id, product_id) tang dan chong deadlock"]
    SORT --> LOCK["SELECT ... FROM store_stock_balances FOR UPDATE"]
    LOCK --> AVAIL{"sellable_on_hand - reserved_qty >= 48?"}
    AVAIL -->|"Khong"| FAIL["Rollback + tra 409 INV_INSUFFICIENT_STOCK"]
    AVAIL -->|"Co"| RES["reserved_qty += 48 + tao stock_reservations (HELD, TTL=15p neu online)"]
    RES --> LED2["Ghi stock_movements: RESERVE"]

    EXP_RES["Het 15p chua thanh toan / Khach huy"] --> REL["reserved_qty -= 48 + status = RELEASED"]
    REL --> LED3["Ghi stock_movements: RELEASE"]

    PICK["3. Picker di nhat hang (sau khi don CONFIRMED)"] --> SUG["Goi y lo FEFO: exp_date >= today + min_shelf_life ORDER BY exp_date ASC"]
    SUG --> SCAN["Picker quet barcode lo thuc te tren ke (VD: Lo A 30 lon + Lo B 18 lon)"]
    SCAN --> DED["Lock batch A, B: batch.qty_on_hand -= qty; balance.sellable_on_hand -= 48; balance.reserved_qty -= 48"]
    DED --> LED4["Ghi stock_movements: DEDUCT_SALE (-) cho tung lo A va B"]

    JOB["4. Job quet han su dung hang ngay (00:05 UTC+7)"] --> CHECK_EXP{"So sanh exp_date vs today"}
    CHECK_EXP -->|"<= today"| E1["Doi lo -> EXPIRED, tru khoi sellable_on_hand"]
    CHECK_EXP -->|"< today + min_shelf_life"| E2["Doi lo -> BELOW_MIN_SHELF_LIFE, tru khoi sellable online (chuyen ban tai quay / xa hang)"]
    CHECK_EXP -->|"<= today + warn_days"| E3["Doi lo -> NEAR_EXPIRY + phat canh bao quan ly chi nhanh"]
```

#### Schema SQL cốt lõi (`inventory`)
```sql
CREATE TABLE inventory.suppliers (
    id           UUID PRIMARY KEY,
    code         VARCHAR(40)  NOT NULL UNIQUE,
    name         VARCHAR(200) NOT NULL,
    contact_name VARCHAR(120),
    phone        VARCHAR(20),
    email        VARCHAR(255),
    is_active    BOOLEAN      NOT NULL DEFAULT TRUE
);

CREATE TABLE inventory.goods_receipts (
    id             UUID PRIMARY KEY,
    receipt_code   VARCHAR(40)  NOT NULL UNIQUE, -- VD: GRN-20261210-0012
    store_id       UUID         NOT NULL,
    supplier_id    UUID         NOT NULL REFERENCES inventory.suppliers(id),
    status         VARCHAR(20)  NOT NULL DEFAULT 'DRAFT', -- DRAFT, POSTED, CANCELLED
    note           VARCHAR(500),
    received_by    UUID         NOT NULL,
    posted_at      TIMESTAMPTZ  NULL,
    created_at     TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

CREATE TABLE inventory.goods_receipt_items (
    id               UUID PRIMARY KEY,
    goods_receipt_id UUID           NOT NULL REFERENCES inventory.goods_receipts(id) ON DELETE CASCADE,
    product_id       UUID           NOT NULL,
    batch_code       VARCHAR(60)    NOT NULL,
    mfg_date         DATE           NULL,
    exp_date         DATE           NULL,
    quantity_base    NUMERIC(12, 3) NOT NULL CHECK (quantity_base > 0),
    unit_cost        NUMERIC(12, 2) NOT NULL CHECK (unit_cost >= 0)
);

CREATE TABLE inventory.inventory_batches (
    id                  UUID PRIMARY KEY,
    store_id            UUID           NOT NULL,
    product_id          UUID           NOT NULL,
    batch_code          VARCHAR(60)    NOT NULL,
    mfg_date            DATE           NULL,
    exp_date            DATE           NULL,
    qty_on_hand         NUMERIC(12, 3) NOT NULL CHECK (qty_on_hand >= 0),
    unit_cost           NUMERIC(12, 2) NOT NULL DEFAULT 0,
    is_counted_sellable BOOLEAN        NOT NULL DEFAULT TRUE, -- Danh dau lo da cong vao sellable_on_hand chua
    status              VARCHAR(30)    NOT NULL DEFAULT 'ACTIVE', -- ACTIVE, NEAR_EXPIRY, BELOW_MIN_SHELF_LIFE, EXPIRED, QUARANTINE, DEPLETED
    received_at         TIMESTAMPTZ    NOT NULL DEFAULT NOW(),
    version             BIGINT         NOT NULL DEFAULT 0,
    UNIQUE (store_id, product_id, batch_code)
);
CREATE INDEX idx_batches_fefo ON inventory.inventory_batches(store_id, product_id, exp_date ASC, received_at ASC)
    WHERE qty_on_hand > 0 AND status IN ('ACTIVE', 'NEAR_EXPIRY');

CREATE TABLE inventory.store_stock_balances (
    store_id         UUID           NOT NULL,
    product_id       UUID           NOT NULL,
    sellable_on_hand NUMERIC(12, 3) NOT NULL DEFAULT 0 CHECK (sellable_on_hand >= 0),
    reserved_qty     NUMERIC(12, 3) NOT NULL DEFAULT 0 CHECK (reserved_qty >= 0),
    reorder_point    NUMERIC(12, 3) NOT NULL DEFAULT 10,
    updated_at       TIMESTAMPTZ    NOT NULL DEFAULT NOW(),
    PRIMARY KEY (store_id, product_id),
    CHECK (reserved_qty <= sellable_on_hand)
);

CREATE TABLE inventory.stock_reservations (
    id            UUID PRIMARY KEY,
    order_id      UUID           NOT NULL,
    order_item_id UUID           NOT NULL UNIQUE,
    store_id      UUID           NOT NULL,
    product_id    UUID           NOT NULL,
    reserved_base NUMERIC(12, 3) NOT NULL CHECK (reserved_base > 0),
    status        VARCHAR(20)    NOT NULL, -- HELD, COMMITTED, CONSUMED, RELEASED, EXPIRED
    expires_at    TIMESTAMPTZ    NULL,
    created_at    TIMESTAMPTZ    NOT NULL DEFAULT NOW(),
    updated_at    TIMESTAMPTZ    NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_reservations_expiry ON inventory.stock_reservations(expires_at) WHERE status = 'HELD';

CREATE TABLE inventory.stock_movements (
    id              UUID PRIMARY KEY,
    store_id        UUID           NOT NULL,
    product_id      UUID           NOT NULL,
    batch_id        UUID           NULL REFERENCES inventory.inventory_batches(id),
    movement_type   VARCHAR(30)    NOT NULL, -- GOODS_RECEIPT, RESERVE, RELEASE, DEDUCT_SALE, RETURN_RESTOCK, WRITE_OFF_EXPIRED, STOCK_TAKE_ADJUST, SHELF_LIFE_HOLD
    quantity_delta  NUMERIC(12, 3) NOT NULL, -- Duong = tang, Am = giam
    reference_type  VARCHAR(30)    NOT NULL, -- GOODS_RECEIPT, ORDER, PICK_LIST, RETURN_REQUEST, STOCK_TAKE, EXPIRY_JOB
    reference_id    UUID           NOT NULL,
    reason          VARCHAR(300),
    created_by      UUID           NULL,
    created_at      TIMESTAMPTZ    NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_movements_ref ON inventory.stock_movements(reference_type, reference_id);
CREATE INDEX idx_movements_prod_time ON inventory.stock_movements(store_id, product_id, created_at DESC);
```
*(Bổ sung thêm `inventory.stock_takes` & `inventory.stock_take_items` cho luồng kiểm kho cuối tuần/tháng: so `system_qty` vs `counted_qty`, khi `APPROVE` tự ghi `STOCK_TAKE_ADJUST`.)*

#### Pseudo-code cốt lõi (`InventoryFacade.reserveForOrder` & `consumeBatchesOnPick`)
```text
FUNCTION reserveForOrder(orderId, storeId, items[], isOnlinePrepaid):
  // 1. Gom nhom theo productId (vi 1 don co the mua ca 1 Lon va 1 Loc cung 1 Product!)
  grouped = sum(item.qty * item.conversionFactor) grouped by item.productId
  sortedProductIds = sortAsc(grouped.keys())  // CHONG DEADLOCK

  // 2. Khoa bi quan tung dong balance theo thu tu co dinh
  balances = SELECT * FROM inventory.store_stock_balances
             WHERE store_id = :storeId AND product_id IN (:sortedProductIds)
             ORDER BY product_id ASC
             FOR UPDATE

  FOR each productId IN sortedProductIds:
    needed = grouped[productId]
    bal = balances[productId]
    IF bal IS NULL OR (bal.sellable_on_hand - bal.reserved_qty) < needed:
      THROW BusinessException(INV_INSUFFICIENT_STOCK, productId, available)

  FOR each productId IN sortedProductIds:
    bal.reserved_qty += grouped[productId]

  FOR each item IN items:
    INSERT stock_reservations(
      orderId, item.orderItemId, storeId, item.productId,
      reservedBase = item.qty * item.conversionFactor,
      status = isOnlinePrepaid ? HELD : COMMITTED,
      expiresAt = isOnlinePrepaid ? now + 15m : NULL
    )
    INSERT stock_movements(RESERVE, delta = -reservedBase, ref = ORDER/orderId)

FUNCTION consumeBatchesOnPick(orderItemId, storeId, productId, picks[{batchId, pickedBaseQty}]):
  res = lockReservationByOrderItemId(orderItemId) // assert status == COMMITTED
  totalPicked = sum(picks.pickedBaseQty)
  bal = lockBalance(storeId, productId)
  batches = lockBatchesSortedById(picks.batchIds)

  FOR each p IN picks:
    assert batches[p.batchId].is_counted_sellable == TRUE
    assert batches[p.batchId].qty_on_hand >= p.pickedBaseQty
    batches[p.batchId].qty_on_hand -= p.pickedBaseQty
    IF batches[p.batchId].qty_on_hand == 0: status = DEPLETED
    INSERT stock_movements(DEDUCT_SALE, batchId = p.batchId, delta = -p.pickedBaseQty, ref = ORDER/res.orderId)

  // Tru dung luong nhat khoi sellable_on_hand; nha TOAN BO reserved_base ban dau
  bal.sellable_on_hand -= totalPicked
  bal.reserved_qty     -= res.reserved_base
  res.status = (totalPicked == 0) ? RELEASED : CONSUMED
  IF bal.sellable_on_hand - bal.reserved_qty <= bal.reorder_point:
    publishEvent(InventoryLowStockEvent(storeId, productId, remaining))
```

- **REST API:** `POST /api/v1/warehouse/goods-receipts`, `POST /api/v1/warehouse/goods-receipts/{id}/post`, `GET /api/v1/warehouse/stores/{storeId}/batches?status=NEAR_EXPIRY`, `POST /api/v1/warehouse/batches/{id}/write-off`, `POST /api/v1/warehouse/stock-takes`, `POST /api/v1/manager/stock-takes/{id}/approve`, `GET /api/v1/warehouse/stores/{storeId}/movements?productId=...`.
- **Edge Case quan trọng:** Job quét `BELOW_MIN_SHELF_LIFE` trừ `sellable_on_hand` có thể chạm ràng buộc `reserved_qty <= sellable_on_hand` nếu tất cả hàng đã được đặt trước! *Xử lý:* Nếu `sellable_on_hand - batch.qty_on_hand < reserved_qty`, đánh dấu flag `needs_manager_attention = TRUE` + bắn cảnh báo cho `STORE_MANAGER` (không để job crash cả transaction toàn chi nhánh; xử lý từng `(store_id, product_id)` bằng `REQUIRES_NEW`).

---

### Module 05 — `cart` (Giỏ hàng theo chi nhánh, Thay thế món & Merge Guest Cart)

- **Phạm vi:** `[V1]` Giỏ hàng gắn chặt `store_id`, hỗ trợ cả user đã đăng nhập (`user_id`) lẫn khách vãng lai (`guest_token` — lưu PostgreSQL ở Chặng 1, chuyển sang **Redis Hash TTL 7 ngày** ở Chặng 3A), lưu `substitution_policy` mặc định của giỏ và override trên từng dòng (`CALL_ME`, `ALLOW_SIMILAR`, `REMOVE_ITEM`), đổi chi nhánh tự báo chênh lệch giá & món hết hàng, merge guest cart vào user cart khi login.
- **Business Rules:**
  - `BR-CART-01`: **Không** tin giá lưu trong giỏ hàng; `GET /api/v1/cart` và `Checkout` luôn gọi `CatalogFacade` + `InventoryFacade` tính giá hiệu lực & tồn khả dụng tại thời điểm đọc.
  - `BR-CART-02`: Nếu user đổi sang chi nhánh `B` khác với `cart.store_id = A`: trả về preview danh sách `priceChangedItems` và `outOfStockItems`; khi khách xác nhận đổi chi nhánh, cập nhật `cart.store_id = B` (cắt giảm hoặc gắn cờ `is_unavailable = true` cho món thiếu tồn thay vì xóa âm thầm).
  - `BR-CART-03`: Merge Guest Cart khi login: nếu trùng `store_id` và `sku_id` → **cộng dồn** số lượng (kẹp trần theo `max_available_sku_qty`); nếu khác `store_id` → mặc định giữ `store_id` của **guest cart vừa thao tác** (hoặc trả prompt cho FE hỏi khách chọn giữ giỏ nào).

#### Sơ đồ 6 — Luồng Đổi chi nhánh & Merge Guest Cart khi đăng nhập

```mermaid
flowchart TD
    L["Khach dang nhap (kem X-Guest-Token)"] --> G{"Co guest cart chua rong?"}
    G -->|"Khong"| U["Load user cart hien tai tu PostgreSQL"]
    G -->|"Co"| S{"guestCart.storeId == userCart.storeId?"}
    S -->|"Trung store"| M1["Voi moi skuId: newQty = min(guestQty + userQty, availableStock)"]
    M1 --> DEL["Xoa / danh dau MERGED guest cart"]
    S -->|"Khac store"| M2{"Chien luoc (mergeStrategy)"}
    M2 -->|"USE_GUEST (mac dinh)"| M3["Thay user cart bang guest cart + re-price"]
    M2 -->|"KEEP_USER"| M4["Giu user cart, xoa guest cart"]
    DEL --> RET["Tra gio hang da enrich gia moi nhat + canh bao ton kho"]
    M3 --> RET
    M4 --> RET
```

#### Schema SQL (`cart`)
```sql
CREATE TABLE cart.carts (
    id                          UUID PRIMARY KEY,
    user_id                     UUID        NULL,
    guest_token                 VARCHAR(80) NULL,
    store_id                    UUID        NOT NULL,
    default_substitution_policy VARCHAR(20) NOT NULL DEFAULT 'CALL_ME', -- CALL_ME, ALLOW_SIMILAR, REMOVE_ITEM
    status                      VARCHAR(20) NOT NULL DEFAULT 'ACTIVE',  -- ACTIVE, CHECKED_OUT, MERGED
    updated_at                  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CHECK ((user_id IS NOT NULL) <> (guest_token IS NOT NULL))
);
CREATE UNIQUE INDEX uq_active_user_cart  ON cart.carts(user_id)     WHERE status = 'ACTIVE' AND user_id IS NOT NULL;
CREATE UNIQUE INDEX uq_active_guest_cart ON cart.carts(guest_token) WHERE status = 'ACTIVE' AND guest_token IS NOT NULL;

CREATE TABLE cart.cart_items (
    id                  UUID PRIMARY KEY,
    cart_id             UUID           NOT NULL REFERENCES cart.carts(id) ON DELETE CASCADE,
    product_id          UUID           NOT NULL,
    sku_id              UUID           NOT NULL,
    quantity            NUMERIC(10, 3) NOT NULL CHECK (quantity > 0),
    substitution_policy VARCHAR(20)    NULL, -- NULL = ke thua default cua cart
    note                VARCHAR(200),        -- VD: "Chon thit it mo", "Chon chuoi hoi xanh"
    added_at            TIMESTAMPTZ    NOT NULL DEFAULT NOW(),
    UNIQUE (cart_id, sku_id)
);
```

- **REST API:** `GET /api/v1/cart`, `POST /api/v1/cart/items`, `PATCH /api/v1/cart/items/{itemId}`, `DELETE /api/v1/cart/items/{itemId}`, `PATCH /api/v1/cart/store` (`{storeId, confirmSwitch}`), `POST /api/v1/cart/merge` (`Auth` + `X-Guest-Token`), `POST /api/v1/cart/preview-pricing` (trả tạm tính sau áp voucher + điểm loyalty + phí ship trước khi bấm đặt).

---

### Module 06 — `promotion` (Pricing Engine 4 tầng, Voucher & Loyalty Points)

- **Phạm vi:** `[V1]` Pricing Engine **4 tầng cộng dồn có kiểm soát (ADR-08)**, Voucher loại `ORDER_PERCENT` (có trần `max_discount_amount`), `ORDER_FIXED`, `FREE_SHIPPING`, kiểm tra điều kiện `min_order_amount`, giới hạn tổng lượt toàn hệ thống & lượt/user, tài khoản điểm thành viên `loyalty_accounts` (`MEMBER`, `SILVER`, `GOLD`), Earn/Burn/Clawback ledger `loyalty_transactions`. `[V1.5]` Giảm giá lô cận date (*clearance markdown*), Flash Sale theo khung giờ, giá bậc số lượng / combo mua X tặng Y.
- **Business Rules:**
  - `BR-PRO-01`: Thứ tự tính giá **bắt buộc** theo đúng 4 tầng để không đội chiết khấu âm tiền (sàn thanh toán hàng = `0 VND`).
  - `BR-PRO-02`: Tối đa **1 voucher đơn hàng** (`ORDER_*`) và **1 voucher freeship** (`FREE_SHIPPING`) mỗi đơn.
  - `BR-PRO-03`: **Loyalty Earn:** Tích `1 điểm` cho mỗi `1.000 VND` tiền hàng thực trả (sau voucher & sau điểm đã tiêu, không tính phí ship) — hệ số hạng `MEMBER x1.0`, `SILVER x1.2`, `GOLD x1.5`. **Chỉ cộng điểm khi đơn chuyển sang `COMPLETED`** (tránh đặt xong cộng điểm rồi hủy).
  - `BR-PRO-04`: **Loyalty Burn:** `1 điểm = 10 VND` (hoặc cấu hình trong config), chỉ được trừ tối đa **20%** giá trị tiền hàng sau voucher (`afterOrderVoucher * 0.20`).
  - `BR-PRO-05`: **Clawback khi trả hàng/hủy:** Nếu đơn đã burn điểm bị `CANCELLED` → **hoàn trả điểm (`REFUND_BURN`)**. Nếu đơn đã `COMPLETED` bị `RETURNED` / `PARTIALLY_REFUNDED` → **thu hồi tương ứng số điểm đã earn (`CLAWBACK_EARN`)**.
  - `BR-PRO-06`: **Phân bổ giảm giá *pro-rata*:** Tổng `orderVoucherDiscount + loyaltyDiscountAmount` phải được phân bổ ngược về từng `order_item` theo tỷ lệ `lineSubtotal / totalSubtotal`, dồn phần dư làm tròn `VND` vào dòng cuối cùng để đảm bảo `SUM(allocated_discount_amount) == totalOrderDiscount`.

#### Sơ đồ 7 — Pipeline tính giá & cộng dồn khuyến mãi 4 tầng

```mermaid
flowchart LR
    T0["Gia hieu luc tung SKU tai chi nhanh (subtotal = sum qty * effectivePrice)"]
    --> T1["Tang 1: Giam gia SP / Can date clearance (V1.5) -> itemDiscount"]
    --> T2["Tang 2: Toi da 1 Voucher don hang (co min_order & max_discount) -> orderVoucherDiscount"]
    --> T3["Tang 3: Phi ship + phu phi lanh + slot extra - Toi da 1 Voucher freeship -> finalShippingFee"]
    --> T4["Tang 4: Tru diem Loyalty (tran <= 20% gia hang sau Tang 2) -> loyaltyDiscount"]
    --> PR["Phan bo Pro-Rata (Tang 2 + Tang 4) vao tung order_item.allocated_discount_amount"]
    --> FIN["finalAmount = max(0, subtotal - itemDiscount - orderVoucherDiscount - loyaltyDiscount) + finalShippingFee"]
```

#### Schema SQL cốt lõi (`promotion`) & Atomic Claim Voucher
```sql
CREATE TABLE promotion.promotions (
    id             UUID PRIMARY KEY,
    code           VARCHAR(50)    NOT NULL UNIQUE,
    name           VARCHAR(200)   NOT NULL,
    promo_type     VARCHAR(30)    NOT NULL, -- ITEM_DISCOUNT, NEAR_EXPIRY_CLEARANCE, FLASH_SALE, BUY_X_GET_Y
    discount_type  VARCHAR(20)    NOT NULL, -- PERCENT, FIXED_AMOUNT
    discount_value NUMERIC(12, 2) NOT NULL CHECK (discount_value > 0),
    max_discount   NUMERIC(12, 2) NULL,
    store_id       UUID           NULL,     -- NULL = ap dung toan chuoi
    priority       INT            NOT NULL DEFAULT 10,
    starts_at      TIMESTAMPTZ    NOT NULL,
    ends_at        TIMESTAMPTZ    NOT NULL,
    status         VARCHAR(20)    NOT NULL DEFAULT 'DRAFT' -- DRAFT, ACTIVE, PAUSED, EXPIRED
);

CREATE TABLE promotion.promotion_targets (
    id           UUID PRIMARY KEY,
    promotion_id UUID        NOT NULL REFERENCES promotion.promotions(id) ON DELETE CASCADE,
    target_type  VARCHAR(20) NOT NULL, -- CATEGORY, PRODUCT, SKU, BATCH
    target_id    UUID        NOT NULL
);

CREATE TABLE promotion.vouchers (
    id                  UUID PRIMARY KEY,
    code                VARCHAR(40)    NOT NULL UNIQUE, -- VD: SIEUTHI50K, FREESHIP20
    name                VARCHAR(200)   NOT NULL,
    scope               VARCHAR(20)    NOT NULL,        -- ORDER, SHIPPING
    discount_type       VARCHAR(20)    NOT NULL,        -- PERCENT, FIXED_AMOUNT
    discount_value      NUMERIC(12, 2) NOT NULL CHECK (discount_value > 0),
    max_discount_amount NUMERIC(12, 2) NULL,
    min_order_amount    NUMERIC(12, 2) NOT NULL DEFAULT 0,
    store_id            UUID           NULL,
    usage_limit_total   INT            NULL,
    usage_limit_per_user INT           NOT NULL DEFAULT 1,
    used_count          INT            NOT NULL DEFAULT 0 CHECK (used_count >= 0),
    starts_at           TIMESTAMPTZ    NOT NULL,
    ends_at             TIMESTAMPTZ    NOT NULL,
    is_active           BOOLEAN        NOT NULL DEFAULT TRUE
);

CREATE TABLE promotion.voucher_usages (
    id              UUID PRIMARY KEY,
    voucher_id      UUID           NOT NULL REFERENCES promotion.vouchers(id),
    user_id         UUID           NOT NULL,
    order_id        UUID           NOT NULL,
    discount_amount NUMERIC(12, 2) NOT NULL,
    status          VARCHAR(20)    NOT NULL, -- APPLIED, RELEASED
    used_at         TIMESTAMPTZ    NOT NULL DEFAULT NOW(),
    UNIQUE (voucher_id, order_id)
);

CREATE TABLE promotion.loyalty_accounts (
    user_id           UUID        PRIMARY KEY,
    tier              VARCHAR(20) NOT NULL DEFAULT 'MEMBER', -- MEMBER, SILVER, GOLD
    points_balance    BIGINT      NOT NULL DEFAULT 0 CHECK (points_balance >= 0),
    lifetime_points   BIGINT      NOT NULL DEFAULT 0 CHECK (lifetime_points >= 0),
    updated_at        TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    version           BIGINT      NOT NULL DEFAULT 0
);

CREATE TABLE promotion.loyalty_transactions (
    id             UUID PRIMARY KEY,
    user_id        UUID         NOT NULL REFERENCES promotion.loyalty_accounts(user_id),
    tx_type        VARCHAR(30)  NOT NULL, -- EARN_ORDER, BURN_ORDER, REFUND_BURN, CLAWBACK_EARN, EXPIRE, ADMIN_ADJUST
    points_delta   BIGINT       NOT NULL,
    balance_after  BIGINT       NOT NULL,
    reference_type VARCHAR(30)  NOT NULL,
    reference_id   UUID         NOT NULL,
    note           VARCHAR(255),
    created_at     TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);
```
```sql
-- Atomic claim voucher chong san ma vuot quota (rowsAffected == 0 -> 409 PRO_VOUCHER_EXHAUSTED)
UPDATE promotion.vouchers
SET used_count = used_count + 1
WHERE id = :voucherId
  AND is_active = TRUE
  AND starts_at <= NOW()
  AND ends_at >= NOW()
  AND (usage_limit_total IS NULL OR used_count < usage_limit_total);
```

#### Pseudo-code phân bổ giảm giá *Pro-Rata* (không lệch 1 đồng)
```text
FUNCTION allocateProRata(lines[], totalDiscountVnd):
  totalNet = sum(line.afterItemDiscount for line in lines)
  IF totalNet == 0 OR totalDiscountVnd == 0: return zeros
  allocatedSum = 0
  FOR i FROM 0 TO lines.length - 1:
    IF i < lines.length - 1:
      share = floor(totalDiscountVnd * lines[i].afterItemDiscount / totalNet)
      lines[i].allocatedDiscount = share
      allocatedSum += share
    ELSE:
      // Don toan bo phan du lam tron vao dong cuoi cung
      lines[i].allocatedDiscount = totalDiscountVnd - allocatedSum
```

- **REST API:** `GET /api/v1/vouchers/available?storeId=...&subtotal=...`, `GET /api/v1/me/loyalty`, `GET /api/v1/me/loyalty/transactions`, `POST/PUT /api/v1/admin/vouchers`, `POST/PUT /api/v1/admin/promotions`.

---

### Module 07 — `ordering` (Checkout, Snapshot & Vòng đời Đơn hàng)

- **Phạm vi:** `[V1]` Đặt hàng từ giỏ với header bắt buộc `Idempotency-Key` (UUID), snapshot toàn bộ thông tin SKU/đơn vị/barcode/`conversion_factor`/giá/giảm giá/địa chỉ/khung giờ giao, Order State Machine chặt chẽ + audit `order_status_history`, khách hủy đơn khi chưa nhặt, tự động hủy đơn `PENDING_PAYMENT` quá hạn 15 phút bằng `@Scheduled`, tất toán chênh lệch **short-pick**. `[V1.5]` Tất toán chênh lệch **cân nặng thực tế** hàng `WEIGHT`.
- **Business Rules:**
  - `BR-ORD-01`: Checkout **bắt buộc** có `Idempotency-Key`. Nếu cùng `(user_id, idempotency_key)` gửi lại với **cùng `request_hash`** → trả lại đúng response đã lưu (không tạo đơn thứ 2). Nếu **khác `request_hash`** → trả `409 ORD_IDEMPOTENCY_CONFLICT`.
  - `BR-ORD-02`: `orders` & `order_items` là **bản chụp bất biến (snapshot)** tại thời điểm đặt; Admin sửa tên sản phẩm hay tăng giá 5 phút sau tuyệt đối không làm đổi lịch sử đơn hàng.
  - `BR-ORD-03`: Mọi thay đổi trạng thái đơn phải đi qua class thuần `OrderStateMachine.assertCanTransition(from, to)` và ghi 1 dòng vào `ordering.order_status_history`.
  - `BR-ORD-04`: Quy tắc hủy đơn của khách: chỉ cho phép khi `status IN ('PENDING_PAYMENT', 'PLACED', 'CONFIRMED')` (trước khi `PICKING`). Hủy thành công sẽ nhả slot giao hàng, nhả reservation tồn kho, hoàn lượt voucher & điểm loyalty đã burn, và nếu `payment_status == 'PAID'` thì tạo `payment.refunds`.
  - `BR-ORD-05`: Đơn `DELIVERED` tự động chuyển `COMPLETED` sau **24 giờ** (nếu không có khiếu nại `RETURN_REQUESTED` đang mở), hoặc ngay khi khách bấm *"Đã nhận được hàng"* → bắn `OrderCompletedEvent` để `promotion` cộng điểm Loyalty.

#### Sơ đồ 8 — Sequence Diagram: Luồng Checkout End-to-End

```mermaid
sequenceDiagram
    actor C as Khach hang
    participant O as OrderService
    participant IDEM as ordering.idempotency_keys
    participant CR as CartFacade
    participant ST as StoreFacade
    participant CA as CatalogFacade
    participant PR as PromotionFacade
    participant IN as InventoryFacade
    participant PA as PaymentFacade

    C->>O: POST /api/v1/orders (Header: Idempotency-Key, body: slotId, addressId, vouchers, points, paymentMethod)
    O->>IDEM: INSERT (userId, key, requestHash, IN_PROGRESS)
    alt Key da ton tai
        IDEM-->>O: Conflict unique -> tra response_body cu (hoac 409 neu khac hash / dang xu ly)
    end
    O->>CR: Lay active cart theo userId + validate khong rong
    O->>CA: Lay snapshot SKU + gia hieu luc tai storeId
    O->>ST: Tinh phi ship + reserve delivery_slot (atomic UPDATE)
    O->>PR: Tinh gia 4 tang + phan bo pro-rata
    O->>IN: reserveForOrder(orderId, storeId, items, isOnline) [LOCK sort tang dan]
    alt Thieu ton kho / Het slot / Het voucher
        O-->>C: Rollback toan bo @Transactional + tra 409 kem chi tiet loi
    end
    O->>PR: claimVouchers + burnLoyaltyPoints (neu co)
    O->>O: Luu orders + order_items (snapshot) + order_status_history
    O->>CR: Danh dau cart = CHECKED_OUT
    O->>PA: createPayment(orderId, finalAmount, method)
    O->>IDEM: UPDATE status=COMPLETED, response_body=JSON
    alt COD
        O-->>O: Publish OrderPlacedEvent (AFTER_COMMIT -> tao PickList + gui email)
        O-->>C: 201 Created {orderCode, status: PLACED}
    else ONLINE (Mock / VNPay)
        O-->>C: 201 Created {orderCode, status: PENDING_PAYMENT, paymentUrl, expiresAt: +15m}
    end
```

#### Sơ đồ 9 — Order State Machine (Vòng đời đơn hàng siêu thị chuẩn)

```mermaid
stateDiagram-v2
    [*] --> PENDING_PAYMENT: Checkout online (Mock hoac VNPay)
    [*] --> PLACED: Checkout COD
    PENDING_PAYMENT --> CONFIRMED: Payment IPN thanh cong
    PENDING_PAYMENT --> CANCELLED: Het han 15 phut / Khach huy / Payment that bai
    PLACED --> CONFIRMED: Tu dong hoac Cua hang xac nhan
    PLACED --> CANCELLED: Khach huy / Cua hang huy
    CONFIRMED --> PICKING: Picker nhan Pick List
    CONFIRMED --> CANCELLED: Khach huy kip luc / Het hang toan bo
    PICKING --> PACKED: Quet xong lo FEFO va dong tui nhiet do
    PICKING --> CANCELLED: Het toan bo mon luc nhat
    PACKED --> READY_FOR_PICKUP: Don Click and Collect
    PACKED --> OUT_FOR_DELIVERY: Ban giao shipper theo khung gio
    READY_FOR_PICKUP --> DELIVERED: Khach nhan tai quay bang OTP
    OUT_FOR_DELIVERY --> DELIVERED: Giao thanh cong kem anh POD
    OUT_FOR_DELIVERY --> DELIVERY_FAILED: Khong lien lac duoc / Tu choi nhan
    DELIVERY_FAILED --> OUT_FOR_DELIVERY: Giao lai (toi da 1 lan voi do kho)
    DELIVERY_FAILED --> CANCELLED: Nhap lai do kho / Huy do tuoi hong
    DELIVERED --> COMPLETED: Khach xac nhan hoac sau 24h (cong diem)
    DELIVERED --> RETURN_REQUESTED: Mo yeu cau khieu nai / tra hang
    RETURN_REQUESTED --> PARTIALLY_REFUNDED: Duyet hoan 1 phan
    RETURN_REQUESTED --> RETURNED: Duyet tra toan bo va hoan tien
```

#### Ma trận chuyển trạng thái hợp lệ (rút gọn các nhánh trọng tâm)
| Từ | Sang | Role / Actor | Side-effect bắt buộc |
|---|---|---|---|
| `PENDING_PAYMENT` | `CONFIRMED` | System (IPN) | Đổi reservation `HELD → COMMITTED`, sinh `pick_list`, gửi mail xác nhận |
| `PENDING_PAYMENT` | `CANCELLED` | Customer / Expiry Job | Release reservation, release slot, release voucher, refund burned points |
| `CONFIRMED` | `PICKING` | `PICKER` | Ghi `assigned_picker_id`, khóa nút tự hủy của khách |
| `PICKING` | `PACKED` | `PICKER` | Trừ lô FEFO thực tế, tính lại `actual_final_amount`, nếu prepaid thừa tiền → tạo `partial refund` |
| `OUT_FOR_DELIVERY` | `DELIVERED` | `PICKER` / Shipper | Lưu `proof_of_delivery_url`; nếu COD đánh dấu payment `PAID` (`collected_amount`) |
| `DELIVERED` | `COMPLETED` | Customer / Auto Job 24h | Bắn `OrderCompletedEvent` → cộng điểm Loyalty & tăng `catalog.products.sold_count` |

#### Schema SQL cốt lõi (`ordering`)
```sql
CREATE TABLE ordering.orders (
    id                      UUID PRIMARY KEY,
    order_code              VARCHAR(32)    NOT NULL UNIQUE, -- VD: ORD-20261210-000142
    user_id                 UUID           NOT NULL,
    store_id                UUID           NOT NULL,
    delivery_slot_id        UUID           NOT NULL,
    fulfillment_type        VARCHAR(20)    NOT NULL,        -- HOME_DELIVERY, CLICK_AND_COLLECT
    status                  VARCHAR(30)    NOT NULL,
    payment_method          VARCHAR(20)    NOT NULL,        -- COD, MOCK_ONLINE, VNPAY
    payment_status          VARCHAR(25)    NOT NULL,        -- UNPAID, PENDING, PAID, PARTIALLY_REFUNDED, REFUNDED, FAILED
    substitution_policy     VARCHAR(20)    NOT NULL,
    -- Snapshot gia tien luc dat
    subtotal_amount         NUMERIC(12, 2) NOT NULL,
    item_discount_amount    NUMERIC(12, 2) NOT NULL DEFAULT 0,
    order_voucher_code      VARCHAR(40)    NULL,
    order_voucher_discount  NUMERIC(12, 2) NOT NULL DEFAULT 0,
    shipping_fee            NUMERIC(12, 2) NOT NULL DEFAULT 0,
    shipping_voucher_code   VARCHAR(40)    NULL,
    shipping_discount       NUMERIC(12, 2) NOT NULL DEFAULT 0,
    loyalty_points_used     BIGINT         NOT NULL DEFAULT 0,
    loyalty_discount_amount NUMERIC(12, 2) NOT NULL DEFAULT 0,
    final_amount            NUMERIC(12, 2) NOT NULL,        -- Tong du kien luc dat
    actual_final_amount     NUMERIC(12, 2) NULL,            -- Tong thuc te sau khi Picker dong goi
    -- Snapshot dia chi & khung gio (JSONB giup bat bien sau khi dat)
    shipping_address_json   JSONB          NOT NULL,
    slot_snapshot_json      JSONB          NOT NULL,
    customer_note           VARCHAR(500),
    cancel_reason           VARCHAR(300),
    payment_expires_at      TIMESTAMPTZ    NULL,
    delivered_at            TIMESTAMPTZ    NULL,
    completed_at            TIMESTAMPTZ    NULL,
    created_at              TIMESTAMPTZ    NOT NULL DEFAULT NOW(),
    updated_at              TIMESTAMPTZ    NOT NULL DEFAULT NOW()
);

CREATE TABLE ordering.order_items (
    id                        UUID PRIMARY KEY,
    order_id                  UUID           NOT NULL REFERENCES ordering.orders(id) ON DELETE CASCADE,
    product_id                UUID           NOT NULL,
    sku_id                    UUID           NOT NULL,
    sku_code_snapshot         VARCHAR(60)    NOT NULL,
    barcode_snapshot          VARCHAR(32)    NULL,
    product_name_snapshot     VARCHAR(255)   NOT NULL,
    unit_name_snapshot        VARCHAR(50)    NOT NULL,
    storage_type_snapshot     VARCHAR(20)    NOT NULL, -- AMBIENT, CHILLED, FROZEN, FRESH
    sale_type_snapshot        VARCHAR(20)    NOT NULL, -- UNIT, WEIGHT
    conversion_factor         NUMERIC(10, 3) NOT NULL,
    unit_price                NUMERIC(12, 2) NOT NULL,
    ordered_qty               NUMERIC(10, 3) NOT NULL,
    picked_qty                NUMERIC(10, 3) NULL,     -- Cap nhat khi PACKED
    item_discount_amount      NUMERIC(12, 2) NOT NULL DEFAULT 0,
    allocated_discount_amount NUMERIC(12, 2) NOT NULL DEFAULT 0, -- Pro-rata tu order voucher + loyalty
    line_final_amount         NUMERIC(12, 2) NOT NULL,
    actual_line_amount        NUMERIC(12, 2) NULL,
    substitution_policy       VARCHAR(20)    NOT NULL,
    substituted_sku_id        UUID           NULL,
    item_note                 VARCHAR(200)
);

CREATE TABLE ordering.order_status_history (
    id          UUID PRIMARY KEY,
    order_id    UUID         NOT NULL REFERENCES ordering.orders(id) ON DELETE CASCADE,
    from_status VARCHAR(30)  NULL,
    to_status   VARCHAR(30)  NOT NULL,
    actor_id    UUID         NULL,
    actor_role  VARCHAR(30)  NOT NULL,
    note        VARCHAR(300),
    created_at  TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

CREATE TABLE ordering.idempotency_keys (
    user_id       UUID        NOT NULL,
    idem_key      VARCHAR(80) NOT NULL,
    request_hash  CHAR(64)    NOT NULL,
    status        VARCHAR(20) NOT NULL, -- IN_PROGRESS, COMPLETED
    http_status   INT         NULL,
    response_body JSONB       NULL,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    expires_at    TIMESTAMPTZ NOT NULL,
    PRIMARY KEY (user_id, idem_key)
);
```

#### Pseudo-code tất toán khi hoàn tất đóng gói (ADR-07: Short-pick & Cân lệch)
```text
FUNCTION settlePackedOrder(order, items[]):
  actualGoodsTotal = 0
  FOR each it IN items:
    effectiveUnitNet = it.line_final_amount / it.ordered_qty
    it.actual_line_amount = roundVnd(effectiveUnitNet * it.picked_qty)
    actualGoodsTotal += it.actual_line_amount

  rawActualTotal = actualGoodsTotal + (order.shipping_fee - order.shipping_discount)
  IF order.payment_method != COD AND order.payment_status == PAID:
    IF rawActualTotal < order.final_amount:
      refundAmount = order.final_amount - rawActualTotal
      order.actual_final_amount = rawActualTotal
      PaymentFacade.createRefund(order.id, refundAmount, reason = "SHORT_PICK_OR_WEIGHT_DIFF")
    ELSE:
      // Can thua nhe trong dung sai <= 5%: sieu thi hap thu, KHONG thu them don prepaid
      order.actual_final_amount = order.final_amount
  ELSE: // COD
    order.actual_final_amount = rawActualTotal // Shipper thu dung so tien thuc te
```

- **REST API:** `POST /api/v1/orders`, `GET /api/v1/orders?status=...`, `GET /api/v1/orders/{orderCode}`, `POST /api/v1/orders/{orderCode}/cancel`, `POST /api/v1/orders/{orderCode}/confirm-received`, `GET /api/v1/manager/stores/{storeId}/orders`.

---

### Module 08 — `payment` (COD, Mock Gateway IPN, VNPay Sandbox & Hoàn tiền)

- **Phạm vi:** `[V1]` Strategy Pattern `PaymentGatewayAdapter` với 2 implementation: `CodPaymentAdapter` và `MockOnlinePaymentAdapter` (tạo trang/endpoint giả lập nút *"Thanh toán thành công / Thất bại / Hủy"* rồi gọi ngược webhook IPN có ký HMAC-SHA256). Bảng audit raw webhook `payment_webhook_logs` và bảng hoàn tiền `refunds`. `[V1.5]` Thêm `VnPayPaymentAdapter` tích hợp **VNPay Sandbox** (không phải sửa `OrderService`!).
- **Business Rules:**
  - `BR-PAY-01`: Tách biệt `ordering.orders.payment_status` với trạng thái từng giao dịch `payment.payments.status` (1 đơn có thể có nhiều lần thử thanh toán nếu lần đầu thất bại).
  - `BR-PAY-02`: **Return URL** (trình duyệt user redirect về Next.js) **chỉ để hiển thị giao diện**, tuyệt đối **không** dùng để chốt `PAID` (user có thể tắt tab hoặc giả query string). Chỉ **IPN Webhook server-to-server** mới là nguồn chân lý chốt thanh toán.
  - `BR-PAY-03`: Checklist xử lý IPN bắt buộc theo đúng 5 bước: (1) Lưu raw payload vào `payment_webhook_logs` → (2) Verify chữ ký HMAC (`constant-time compare`) → (3) Tìm `payment` theo `merchant_txn_ref` & lock `FOR UPDATE` → (4) Nếu đã xử lý `provider_txn_id` / đã `SUCCEEDED` thì trả `"00"` idempotent → (5) Kiểm tra `webhookAmount == payment.amount`!
  - `BR-PAY-04`: **Late Payment Race Condition:** Nếu IPN báo `SUCCEEDED` vào đúng giây thứ 901 sau khi job 15 phút vừa chuyển đơn sang `CANCELLED` và nhả kho → **vẫn ghi nhận `payment = SUCCEEDED`**, **không** ép mở lại đơn (vì hàng có thể đã bị người khác mua), mà tự động tạo `refunds` trạng thái `PENDING` lý do `LATE_PAYMENT_AFTER_EXPIRY` + cảnh báo khách & kế toán!

#### Sơ đồ 10 — Sequence Diagram: Thanh toán Online & IPN Webhook (Mock / VNPay)

```mermaid
sequenceDiagram
    actor C as Khach hang
    participant GW as Mock Gateway / VNPay
    participant P as PaymentWebhookController
    participant LOG as payment_webhook_logs
    participant O as OrderFacade

    C->>GW: Chuyen huong sang paymentUrl & xac nhan tra tien
    par Trinh duyet redirect
        GW-->>C: GET /checkout/result?vnp_TxnRef=... (chi hien UI dang cho/ket qua)
    and Server-to-server IPN
        GW->>P: GET/POST /api/v1/payments/webhooks/{provider}/ipn
        P->>LOG: Luu raw headers + query/body + signature
        P->>P: Verify HMAC-SHA512 (VNPay) / HMAC-SHA256 (Mock)
        P->>P: Lock payment FOR UPDATE + kiem tra idempotency + doi chieu so tien
        alt Thanh cong va don dang PENDING_PAYMENT
            P->>P: UPDATE payment = SUCCEEDED (luu provider_txn_id)
            P->>O: markOrderPaid(orderId) -> CONFIRMED + commit stock + sinh PickList
            P-->>GW: 200 {"RspCode": "00", "Message": "Confirm Success"}
        else Thanh cong nhung don da CANCELLED qua han (Late Payment)
            P->>P: UPDATE payment = SUCCEEDED + INSERT refund(LATE_PAYMENT_AFTER_EXPIRY)
            P-->>GW: 200 {"RspCode": "00", "Message": "Recorded for auto-refund"}
        else Thanh toan that bai (vd vnp_ResponseCode != 00)
            P->>P: UPDATE payment = FAILED + failure_code
            P->>O: markOrderPaymentFailed(orderId) -> CANCELLED + release stock/slot/voucher
            P-->>GW: 200 {"RspCode": "00", "Message": "Confirm Success"}
        end
    end
```

#### Schema SQL (`payment`) & Ghi chú tích hợp VNPay Sandbox `[V1.5]`
```sql
CREATE TABLE payment.payments (
    id               UUID PRIMARY KEY,
    order_id         UUID           NOT NULL,
    merchant_txn_ref VARCHAR(64)    NOT NULL UNIQUE, -- Gui sang VNPay qua vnp_TxnRef
    provider         VARCHAR(20)    NOT NULL,        -- COD, MOCK_ONLINE, VNPAY
    provider_txn_id  VARCHAR(100)   NULL UNIQUE,     -- vnp_TransactionNo
    amount           NUMERIC(12, 2) NOT NULL CHECK (amount >= 0),
    currency         CHAR(3)        NOT NULL DEFAULT 'VND',
    status           VARCHAR(20)    NOT NULL,        -- INITIATED, SUCCEEDED, FAILED, CANCELLED
    failure_code     VARCHAR(40)    NULL,
    paid_at          TIMESTAMPTZ    NULL,
    expires_at       TIMESTAMPTZ    NULL,
    created_at       TIMESTAMPTZ    NOT NULL DEFAULT NOW()
);

CREATE TABLE payment.payment_webhook_logs (
    id                 UUID PRIMARY KEY,
    provider           VARCHAR(20)  NOT NULL,
    merchant_txn_ref   VARCHAR(64)  NULL,
    provider_txn_id    VARCHAR(100) NULL,
    raw_payload        TEXT         NOT NULL,
    signature_header   VARCHAR(256) NULL,
    signature_valid    BOOLEAN      NOT NULL,
    processing_status  VARCHAR(25)  NOT NULL, -- RECEIVED, PROCESSED, IGNORED_DUPLICATE, REJECTED
    error_message      VARCHAR(400) NULL,
    received_at        TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

CREATE TABLE payment.refunds (
    id                  UUID PRIMARY KEY,
    refund_code         VARCHAR(40)    NOT NULL UNIQUE,
    payment_id          UUID           NOT NULL REFERENCES payment.payments(id),
    order_id            UUID           NOT NULL,
    amount              NUMERIC(12, 2) NOT NULL CHECK (amount > 0),
    reason_code         VARCHAR(40)    NOT NULL, -- ORDER_CANCELLED, SHORT_PICK_OR_WEIGHT_DIFF, RETURN_APPROVED, LATE_PAYMENT_AFTER_EXPIRY
    reason_note         VARCHAR(400),
    status              VARCHAR(20)    NOT NULL, -- PENDING, PROCESSING, SUCCEEDED, FAILED
    provider_refund_id  VARCHAR(100)   NULL,
    idempotency_ref     VARCHAR(100)   NOT NULL UNIQUE, -- Chong hoan tien 2 lan cho cung 1 su kien
    processed_at        TIMESTAMPTZ    NULL,
    created_at          TIMESTAMPTZ    NOT NULL DEFAULT NOW()
);
```
- **Lưu ý riêng VNPay Sandbox (`[V1.5]`):** `vnp_Amount` nhân `100` (vd `150.000 VND` gửi `15000000`), `vnp_CreateDate` / `vnp_ExpireDate` định dạng `yyyyMMddHHmmss` múi giờ `GMT+7`, sort tên tham số alphabet (`TreeMap`), URL-encode bằng `US_ASCII` trước khi ký **HMAC-SHA512** bằng `vnp_HashSecret`, xử lý mã phản hồi `00` (thành công), `24` (khách hủy), `51` (không đủ số dư), `07` (nghi ngờ gian lận), và kiểm tra `vnp_TransactionStatus == "00"`. Expose IPN local khi test bằng ngrok/Cloudflare Tunnel.

---

### Module 09 — `fulfillment` (Nhặt hàng FEFO, Đóng gói chuỗi lạnh & Giao hàng)

- **Phạm vi:** `[V1]` Tự động sinh `pick_lists` khi đơn `PLACED` (COD) hoặc `CONFIRMED` (online), sắp xếp danh sách nhặt theo **vùng nhiệt độ (`AMBIENT → CHILLED → FROZEN/FRESH` — luôn nhặt đồ đông lạnh sau cùng để khỏi tan đá!)** và vị trí kệ `aisle_location`, hiển thị gợi ý lô **FEFO**, ghi nhận lô Picker quét thực tế, xử lý thiếu hàng theo `substitution_policy`, phân túi theo vùng nhiệt độ (`bag_tags`), quản lý vận đơn `shipments`, ảnh bằng chứng giao hàng `proof_of_delivery_url`, thất bại giao hàng. `[V1.5]` Click & Collect bằng mã OTP 6 số hash (TTL theo khung giờ).

#### Sơ đồ 11 — Quy trình vận hành tại cửa hàng (Picking → Cold-Chain Packing → Delivery)

```mermaid
flowchart TD
    NEW["Don CONFIRMED / PLACED -> Sinh pick_list (OPEN)"] --> CLAIM["Picker bam Nhan don -> IN_PROGRESS (Order -> PICKING)"]
    CLAIM --> SORT["Hien thi mon theo thu tu: 1. AMBIENT (kho) -> 2. CHILLED (mat) -> 3. FRESH (tuoi) -> 4. FROZEN (dong lanh)"]
    SORT --> ITEM["Voi tung mon: xem ke + goi y lo FEFO (HSD gan nhat hop le)"]
    ITEM --> FOUND{"Con du hang dat chuan tren ke?"}
    FOUND -->|"Co"| SCAN["Quet barcode SKU + chon lo FEFO (+ nhap can nang thuc neu WEIGHT)"]
    FOUND -->|"Thieu / Het"| SUB{"Kiem tra substitution_policy"}
    SUB -->|"REMOVE_ITEM"| SP["Danh dau SHORT_PICKED (picked_qty = so thuc nhat hoac 0)"]
    SUB -->|"CALL_ME"| CALL["Goi khach: dong y bo mon hay thay SP tuong duong"]
    SUB -->|"ALLOW_SIMILAR"| REP["Chon SKU thay the cung nhom & gia <= gia goc"]
    CALL --> SP
    CALL --> REP
    SCAN --> DONE{"Da xu ly het tat ca dong?"}
    SP --> DONE
    REP --> DONE
    DONE -->|"Co it nhat 1 mon > 0"| PACK["Dong tui tach biet nhiet do (kho / mat / dong) -> PACKED; tru lo FEFO + tinh partial refund neu thieu"]
    DONE -->|"Tat ca = 0"| CANC["Huy don -> CANCELLED + full refund neu prepaid"]
    PACK --> TYPE{"fulfillment_type"}
    TYPE -->|"HOME_DELIVERY"| SHIP["Tao shipment -> Ban giao shipper -> OUT_FOR_DELIVERY -> Chup anh POD -> DELIVERED"]
    TYPE -->|"CLICK_AND_COLLECT"| CC["Luu tu mat/ke quay nhan -> READY_FOR_PICKUP -> Nhap OTP 6 so -> DELIVERED"]
```

- **Schema `fulfillment`:** `pick_lists` (`id`, `pick_code`, `order_id UNIQUE`, `store_id`, `assigned_picker_id`, `status`: `OPEN/IN_PROGRESS/COMPLETED/CANCELLED`, `ambient_bags`, `chilled_bags`, `frozen_bags`, `started_at`, `completed_at`), `pick_list_items` (`id`, `pick_list_id`, `order_item_id`, `product_id`, `sku_id`, `storage_type`, `aisle_location`, `ordered_qty`, `picked_qty`, `suggested_batches_json`, `picked_batches_json` — lưu `[{batchId, batchCode, expDate, qtyBase, overrideReason}]`, `status`: `PENDING/PICKED/SHORT_PICKED/SUBSTITUTED`), `shipments` (`id`, `shipment_code`, `order_id`, `store_id`, `carrier_type`: `IN_HOUSE/MOCK_3PL`, `driver_name`, `driver_phone`, `tracking_code`, `pickup_otp_hash`, `status`: `READY/ASSIGNED/IN_TRANSIT/DELIVERED/FAILED`, `attempt_count`, `proof_of_delivery_url`, `cod_amount_to_collect`, `cod_collected_amount`), `shipment_events` (timeline tracking).
- **REST API:** `GET /api/v1/picker/pick-lists?status=OPEN`, `POST /api/v1/picker/pick-lists/{id}/claim`, `PATCH /api/v1/picker/pick-lists/{id}/items/{itemId}` (xác nhận lô/số lượng/cân nặng/short-pick), `POST /api/v1/picker/pick-lists/{id}/complete`, `POST /api/v1/picker/shipments/{id}/dispatch`, `POST /api/v1/picker/shipments/{id}/deliver` (upload ảnh POD), `POST /api/v1/picker/shipments/{id}/fail`, `GET /api/v1/orders/{orderCode}/tracking`.

---

### Module 10, 11 & 12 — `aftersales`, `review` và `notification`

#### Sơ đồ 12 — Phân nhánh khiếu nại / trả hàng siêu thị (`aftersales`)

```mermaid
flowchart LR
    REQ["Khach gui khieu nai sau DELIVERED (chon mon, so luong, ly do, upload anh)"] --> WIN{"Phan loai storage_type_snapshot"}
    WIN -->|"FRESH / CHILLED / FROZEN"| F1{"Trong vong 24 gio & co anh bang chung?"}
    F1 -->|"Khong"| REJ["Tu choi 422 RET_WINDOW_EXPIRED / anh bat buoc"]
    F1 -->|"Co"| F2["Store Manager duyet -> resolution = REFUND_ONLY (KHONG nhap lai kho vi an toan thuc pham)"]
    WIN -->|"AMBIENT (do kho)"| D1{"Trong vong 7 ngay & nguyen seal?"}
    D1 -->|"Khong"| REJ
    D1 -->|"Co"| D2["Store Manager duyet -> resolution = RETURN_AND_RESTOCK -> Khi nhan lai hang: cong lo kho + ghi RETURN_RESTOCK"]
    F2 --> REF["Tao payment.refunds theo actual_line_amount ty le so luong tra"]
    D2 --> REF
    REF --> CLAW["Neu don da COMPLETED: thu hoi diem Loyalty tuong ung (CLAWBACK_EARN)"]
```

- **Module 10 (`aftersales`):**
  - Bảng: `aftersales.return_requests` (`id`, `return_code`, `order_id`, `user_id`, `store_id`, `status`: `REQUESTED/APPROVED/REJECTED/ITEMS_RETURNED/REFUNDED`, `resolution`: `REFUND_ONLY/RETURN_AND_RESTOCK`, `reason_code`: `DAMAGED/EXPIRED_ON_ARRIVAL/WRONG_ITEM/MISSING_ITEM/CHANGE_OF_MIND`, `description`, `evidence_urls_json`, `refund_amount`, `reviewed_by`, `reviewed_note`), `aftersales.return_items` (`id`, `return_request_id`, `order_item_id`, `quantity`, `restocked_batch_id`, `refund_line_amount`).
  - API: `POST /api/v1/orders/{orderCode}/returns`, `GET /api/v1/me/returns`, `GET /api/v1/manager/stores/{storeId}/returns`, `POST /api/v1/manager/returns/{id}/approve`, `POST /api/v1/manager/returns/{id}/reject`, `POST /api/v1/manager/returns/{id}/confirm-restock`.
- **Module 11 (`review`):**
  - Rules: `BR-REV-01` chỉ được đánh giá khi `order.user_id == currentUser` và `order.status IN ('DELIVERED', 'COMPLETED')` (*verified purchase*); `BR-REV-02` mỗi `order_item_id` chỉ có **1 review** (`UNIQUE(order_item_id)`); `BR-REV-03` khi tạo/ẩn review, phát `ReviewChangedEvent(productId)` để `catalog` tính lại `avg_rating` và `review_count`.
  - Bảng: `review.reviews` (`id`, `product_id`, `sku_id`, `order_id`, `order_item_id UNIQUE`, `user_id`, `rating SMALLINT CHECK 1..5`, `comment`, `image_urls_json`, `status`: `PUBLISHED/HIDDEN`, `created_at`).
  - API: `GET /api/v1/products/{productId}/reviews`, `POST /api/v1/orders/{orderCode}/items/{itemId}/review`, `PATCH /api/v1/admin/reviews/{id}/hide`.
- **Module 12 (`notification` — sẽ là microservice đầu tiên tách ở Chặng 4!):**
  - Thiết kế `NotificationSender` interface + implementation `SmtpMailNotificationSender` (gửi vào **Mailpit** local Docker, xem email đẹp như thật ở `http://localhost:8025` mà không cần cấu hình Gmail App Password!).
  - Bảng: `notification.notification_logs` (`id`, `recipient_user_id`, `channel`: `EMAIL/IN_APP`, `recipient_address`, `template_code`: `ORDER_CONFIRMED`, `ORDER_CANCELLED`, `ORDER_DELIVERED`, `REFUND_CREATED`, `PASSWORD_RESET`, `LOW_STOCK_ALERT`, `NEAR_EXPIRY_ALERT`, `subject`, `payload_json`, `status`: `PENDING/SENT/FAILED`, `retry_count`, `error_message`, `event_id UNIQUE` chống gửi mail trùng!, `sent_at`, `created_at`).

---

## Phần C — Cẩm nang Thực hành Redis 7, Kafka KRaft, Storage, Search & Observability (Chặng 3)

> Nguyên tắc chống ngộp: **Chặng 3 chỉ bắt đầu sau khi MVP Backend + Next.js đã chạy mượt!** Ở mỗi Sprint, bật thêm **đúng 1 Docker profile**, giải quyết đúng 1 bài toán có thể đo đạc trước/sau.

### C.1 Redis 7 — 5 Pattern thực chiến (Sprint 8)

Dependency `pom.xml`: `spring-boot-starter-data-redis` (thêm `redisson-spring-boot-starter` *chỉ khi* làm mục 5 hoặc dùng Lua script thuần với `StringRedisTemplate` để hiểu bản chất).

| # | Use case thực tế | Key Pattern | Kiểu dữ liệu | TTL | Invalidation / Failure mode |
|---|---|---|---|---|---|
| 1a | Cây danh mục | `sm:cat:tree:v{ver}` | `STRING` (JSON) | 60 phút | `INCR sm:cat:ver` khi Admin sửa/xóa category (đổi version không cần `KEYS *`) |
| 1b | Chi tiết sản phẩm | `sm:prod:detail:{slug}:{storeId}` | `STRING` (JSON) | 10 phút (+ jitter 0–120s tránh stampede) | Evict qua `@TransactionalEventListener(AFTER_COMMIT)` khi sửa SP hoặc giá chi nhánh |
| 1c | Giá hiệu lực SKU | `sm:catalog:price:{storeId}:{skuId}` | `STRING` (JSON) | 15 phút | Evict ngay khi `PUT /manager/stores/{storeId}/prices/{skuId}`. Lưu sentinel `"__NULL__"` TTL 60s chống *cache penetration* |
| 2 | Giỏ hàng khách vãng lai | `sm:cart:guest:{guestToken}` | `HASH` (`_storeId`, `sku:{id} -> qty\|policy\|note`) | 7 ngày (sliding `EXPIRE`) | Chuyển logic `GuestCartStore` sang Redis; khi login `HGETALL` merge vào PostgreSQL rồi `DEL`. Nếu Redis down → fallback DB |
| 3 | Thu hồi Access Token ngay lúc logout/đổi pass | `sm:auth:bl:{jti}` | `STRING` (`"1"`) | `token.exp - NOW()` (tối đa 15p) | Filter sau `JwtAuthenticationFilter` gọi `EXISTS`. Fail-closed cho endpoint nhạy cảm, fail-open có cảnh báo nếu chấp nhận đánh đổi |
| 4 | Rate Limiting API công khai & nhạy cảm | `sm:rl:{bucket}:{ipOrUser}` | `ZSET` / Lua Sliding Window | 60 giây | `/auth/login`: 10 req/phút/IP; `/auth/forgot-password`: 3 req/15p; `/vouchers/claim`: 10 req/phút/user; public catalog: 120 req/phút/IP → vượt trả `429` + header `Retry-After` |
| 5 | Chống săn mã / Flash sale (`[V1.5]`) | `sm:lock:voucher:{code}` | `STRING` (`SET NX PX` + Lua release so sánh owner token) | 3 giây | **Ghi nhớ:** Redis lock là lớp **giảm tải** bảo vệ DB; ràng buộc `used_count < usage_limit_total` & `reserved_qty <= sellable_on_hand` ở **PostgreSQL** vẫn là chốt chặn chân lý cuối cùng! |

> [!TIP]
> **Cấm tuyệt đối** lệnh `KEYS *` trên production/code Redis (chặn single thread Redis). Luôn dùng `DEL` theo key chính xác, `SCAN`, hoặc pattern **versioned key** (`sm:cat:ver`).

---

### C.2 Kafka KRaft + Transactional Outbox + Idempotent Consumer + DLT (Sprint 9)

Chạy **Apache Kafka chế độ KRaft** (1 broker, **không cần Zookeeper**) kèm **Kafka UI** (`http://localhost:8090`). Dependency `pom.xml`: `spring-boot-starter-kafka`.

#### Tại sao phải dùng Transactional Outbox?
Nếu trong `OrderService.confirmOrder()` bạn viết `orderRepo.save(order)` rồi gọi thẳng `kafkaTemplate.send(...)`:
- DB commit xong nhưng app crash / Kafka rớt mạng ngay mili-giây sau → **mất event vĩnh viễn** (đơn đã trả tiền nhưng không sinh `pick_list`, không gửi email!).
- Ngược lại, gửi Kafka trước rồi DB rollback → **bắn event ma**!
- **Giải pháp chuẩn:** Lưu event vào bảng `shared.outbox_events` **trong CÙNG `@Transactional` với nghiệp vụ DB**. Một worker định kỳ (mỗi 1 giây) đọc bằng `FOR UPDATE SKIP LOCKED`, publish lên Kafka, nhận `ack` thành công rồi đánh dấu `PUBLISHED`. *(Đảm bảo delivery **At-Least-Once**, kết hợp bảng `shared.processed_events` ở phía consumer để thành **Effectively-Once**!)*

#### Sơ đồ 13 — Kiến trúc Kafka KRaft + Transactional Outbox + DLT

```mermaid
flowchart LR
    SVC["Business Service (@Transactional)"] -->|"1. Ghi du lieu nghiep vu"| DOM[("Module Schema Table")]
    SVC -->|"2. INSERT cung transaction"| OUT[("shared.outbox_events (PENDING)")]
    PUB["OutboxPublisherJob (poll 1s, FOR UPDATE SKIP LOCKED)"] -->|"3. Doc batch 50 dong"| OUT
    PUB -->|"4. Publish (key = aggregateId)"| KF[["Kafka Topic (3 partitions)"]]
    PUB -->|"5. Ack OK -> status = PUBLISHED"| OUT
    KF --> CG1["Consumer Group: notification-cg"]
    KF --> CG2["Consumer Group: fulfillment-cg"]
    KF --> CG3["Consumer Group: promotion-cg"]
    CG1 --> IDEM{"INSERT shared.processed_events (event_id, group_name) ON CONFLICT DO NOTHING"}
    IDEM -->|"Da xu ly (0 rows)"| SKIP["Bo qua & commit offset (Idempotent)"]
    IDEM -->|"Moi (1 row)"| EXEC["Thuc thi nghiep vu consumer"]
    EXEC -->|"Loi tam thoi"| RTY[["Retry Topics (5s -> 30s -> 5m)"]]
    RTY -->|"Het 3 lan retry"| DLT[["Dead Letter Topic (*.DLT) + canh bao"]]
```

#### Schema SQL (`shared`)
```sql
CREATE TABLE shared.outbox_events (
    id             UUID PRIMARY KEY,               -- Chinh la eventId
    aggregate_type VARCHAR(50)  NOT NULL,          -- ORDER, PAYMENT, INVENTORY, REVIEW, USER
    aggregate_id   UUID         NOT NULL,          -- Dung lam Kafka Partition Key de GIU THU TU
    topic          VARCHAR(100) NOT NULL,          -- VD: supermarket.ordering.events
    event_type     VARCHAR(80)  NOT NULL,          -- VD: OrderConfirmed
    event_version  SMALLINT     NOT NULL DEFAULT 1,
    payload_json   JSONB        NOT NULL,
    correlation_id VARCHAR(64)  NULL,              -- OpenTelemetry traceId
    status         VARCHAR(20)  NOT NULL DEFAULT 'PENDING', -- PENDING, PUBLISHED, FAILED
    retry_count    INT          NOT NULL DEFAULT 0,
    next_retry_at  TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    last_error     TEXT         NULL,
    created_at     TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    published_at   TIMESTAMPTZ  NULL
);
CREATE INDEX idx_outbox_pending ON shared.outbox_events(next_retry_at, created_at) WHERE status = 'PENDING';

CREATE TABLE shared.processed_events (
    event_id       UUID         NOT NULL,
    consumer_group VARCHAR(80)  NOT NULL,
    processed_at   TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    PRIMARY KEY (event_id, consumer_group)
);
```

#### Envelope JSON chuẩn cho mọi Kafka message
```json
{
  "eventId": "0193b5a1-7e20-7c4a-9b11-123456789abc",
  "eventType": "OrderConfirmed",
  "eventVersion": 1,
  "occurredAt": "2026-12-10T03:45:12Z",
  "producer": "ordering",
  "correlationId": "4bf92f3577b34da6a3ce929d0e0e4736",
  "aggregateId": "0193b5a0-1111-7000-8000-abcdef012345",
  "payload": {
    "orderId": "0193b5a0-1111-7000-8000-abcdef012345",
    "orderCode": "ORD-20261210-000142",
    "storeId": "0193a000-0000-7000-8000-000000000001",
    "fulfillmentType": "HOME_DELIVERY",
    "finalAmount": 285000
  }
}
```

#### Event Catalog đầy đủ (10 Event / Topic chính)
| Topic | `eventType` | Producer | Partition Key | Consumer Group(s) | Hành động |
|---|---|---|---|---|---|
| `sm.order.placed.v1` | `OrderPlaced` | `ordering` | `orderId` | `fulfillment-cg`, `notification-cg` | Đơn COD: sinh `pick_list` + gửi mail xác nhận đặt đơn |
| `sm.order.confirmed.v1` | `OrderConfirmed` | `ordering` | `orderId` | `fulfillment-cg`, `notification-cg` | Đơn online đã trả tiền: sinh `pick_list` + gửi hóa đơn điện tử |
| `sm.order.cancelled.v1` | `OrderCancelled` | `ordering` | `orderId` | `notification-cg`, `fulfillment-cg` | Hủy `pick_list` (nếu đang `OPEN`), gửi mail báo hủy *(nhả kho/slot/voucher giữ đồng bộ hoặc Saga ở Chặng 4)* |
| `sm.order.packed.v1` | `OrderPacked` | `ordering` | `orderId` | `notification-cg` | Báo khách đơn đã đóng gói kèm thông báo chênh lệch (nếu có short-pick) |
| `sm.order.delivered.v1` | `OrderDelivered` | `ordering` | `orderId` | `notification-cg` | Gửi mail xác nhận đã giao & nhắc quyền khiếu nại đồ tươi trong 24h |
| `sm.order.completed.v1` | `OrderCompleted` | `ordering` | `orderId` | `promotion-cg`, `catalog-cg` | Cộng điểm Loyalty theo hạng + tăng `catalog.products.sold_count` |
| `sm.refund.created.v1` | `RefundCreated` | `payment` | `orderId` | `notification-cg` | Gửi mail thông báo hoàn tiền toàn phần/một phần |
| `sm.inventory.low-stock.v1` | `InventoryLowStock` | `inventory` | `storeId` | `notification-cg` | Cảnh báo email `STORE_MANAGER` khi tồn khả dụng `<= reorder_point` |
| `sm.inventory.near-expiry.v1` | `InventoryNearExpiry` | `inventory` | `storeId` | `notification-cg`, `promotion-cg` | Gửi báo cáo lô sắp hết hạn (`[V1.5]`: gợi ý tạo clearance markdown) |
| `sm.review.changed.v1` | `ReviewChanged` | `review` | `productId` | `catalog-cg` | Tính lại `avg_rating` và `review_count` trên `catalog.products` |

*(Cấu hình `@RetryableTopic(attempts = "4", backoff = @Backoff(delay = 5000, multiplier = 4), dltTopicSuffix = ".dlt")` trong Spring Kafka để tự sinh retry topics và DLT cực gọn.)*

---

### C.3 Storage (MinIO), Search tiếng Việt, Docker Compose Profiles, Testing & Observability (Sprint 10)

- **Docker Compose phân theo `profiles` (`docker/docker-compose.yml` — RAM yếu chỉ bật đúng phần đang học!):**
  - `--profile core`: `postgres:16-alpine` (`:5432`)
  - `--profile mail`: `axllent/mailpit` (SMTP `:1025`, Web UI `:8025`)
  - `--profile cache`: `redis:7-alpine` (`:6379`)
  - `--profile messaging`: `apache/kafka` KRaft (`:9092`) + `provectuslabs/kafka-ui` (`:8090`)
  - `--profile storage`: `minio/minio` (API `:9000`, Console `:9001`, bucket `supermarket-media`)
  - `--profile observability`: `jaegertracing/all-in-one` (UI `:16686`, OTLP `:4318`) + `prom/prometheus` (`:9090`) + `grafana/grafana` (`:3001`)
  - Ví dụ ở Chặng 1 chỉ chạy: `docker compose -f docker/docker-compose.yml --profile core --profile mail up -d`.
- **MinIO S3 Storage:** Thêm `MinioFileStorageService` implement interface `FileStorageService` đã có từ Sprint 2 (bật bằng property `app.storage.type=minio`). Dùng **presigned URL** (hoặc public-read prefix `products/**`, private presigned URL cho `pod/**` và `returns/**`).
- **Tìm kiếm tiếng Việt không dấu bằng PostgreSQL (chưa cần Elasticsearch!):**
  ```sql
  CREATE EXTENSION IF NOT EXISTS unaccent;
  CREATE EXTENSION IF NOT EXISTS pg_trgm;
  CREATE OR REPLACE FUNCTION catalog.immutable_unaccent(text) RETURNS text AS $$
    SELECT public.unaccent('public.unaccent', $1);
  $$ LANGUAGE sql IMMUTABLE PARALLEL SAFE STRICT;

  CREATE INDEX idx_products_name_trgm
    ON catalog.products USING gin (lower(catalog.immutable_unaccent(name)) gin_trgm_ops);
  -- Query: "sua tuoi khong duong" tim ra ngay "Sữa tươi tiệt trùng không đường Vinamilk" ke ca go sai 1 ky tu!
  ```
- **Chiến lược Testing (Kim tự tháp thực dụng):**
  1. **Unit test (`JUnit 5 + Mockito`, không load Spring Context):** `OrderStateMachine`, `PricingCalculator`, `ProRataAllocator`, `FefoSuggestionService`, `ReturnWindowPolicy`.
  2. **Concurrency & Integration test (`Testcontainers`: Postgres 16, Redis 7, Kafka):**
     - Bắn **20 thread đồng thời (`ExecutorService` + `CountDownLatch`)** mua cùng 1 sản phẩm chỉ còn tồn `5` → assert **đúng 5 đơn thành công**, `15` đơn nhận `409`, `reserved_qty == 5`, không âm kho.
     - Test **deadlock avoidance**: Thread 1 đặt `[SP_A, SP_B]`, Thread 2 đặt `[SP_B, SP_A]` đồng thời 50 vòng → `0` deadlock!
     - Test **Idempotency-Key**: gửi 2 request checkout giống hệt nhau → chỉ tạo `1` order trong DB.
     - Test **Late Payment Webhook**: hủy đơn quá hạn 15p → bắn IPN thành công → đơn vẫn `CANCELLED`, sinh `1` dòng `payment.refunds` lý do `LATE_PAYMENT_AFTER_EXPIRY`.
     - Test **Outbox → Kafka → Idempotent Consumer**: bắn lại cùng `eventId` 2 lần → chỉ gửi `1` email trong `notification.notification_logs`.
- **Architecture Boundary Test (`ArchUnit`):** 3 dòng test tự động fail build CI nếu có class nào trong `modules.A` import `modules.B.infrastructure..` hoặc `modules.B.domain.entity..`.
- **Observability:** `spring-boot-starter-actuator` + `micrometer-registry-prometheus` + `spring-boot-starter-opentelemetry` (gắn tự động `traceId`/`spanId` vào log console JSON và truyền sang header Kafka).

---

## Phần D — Frontend Next.js 16 & Playbook Tách Microservices

### D.1 Thiết kế Next.js 16.3.4 (`frontend/` — Chặng 2 / Sprint 7)

Cấu trúc App Router gọn theo 3 vai trò người dùng:
```text
frontend/app/
├── (storefront)/                 # Khach hang (responsive mobile-first)
│   ├── page.tsx                  # Trang chu: chon chi nhanh, banner, danh muc, ban chay
│   ├── products/page.tsx         # Danh sach + filter category/brand/storageType/price + sort
│   ├── products/[slug]/page.tsx  # Chi tiet SP: chon SKU (Lon/Loc/Thung), ton theo store, review
│   ├── cart/page.tsx             # Gio hang, doi chi nhanh co canh bao, chon substitution_policy
│   ├── checkout/page.tsx         # Dia chi, chon khung gio giao, ap 2 voucher + diem, COD/Mock/VNPay
│   ├── checkout/result/page.tsx  # Hien thi trang thai thanh toan (poll GET /orders/{code} cho IPN)
│   └── account/                  # addresses, orders, orders/[code] (timeline + huy + khieu nai), loyalty
├── picker/                       # Nhan vien sieu thi / Picker (toi uu man hinh dien thoai/tablet)
│   ├── page.tsx                  # Hang doi Pick List OPEN / IN_PROGRESS cua chi nhanh minh
│   └── [pickListId]/page.tsx     # Checklist chia nhom kho/mat/tuoi/dong, chon lo FEFO, can nang, POD
└── admin/                        # Quan ly chi nhanh & Admin
    ├── products/page.tsx         # CRUD san pham, SKU da don vi, anh, gia override theo store
    ├── inventory/page.tsx        # Nhap lo GRN, xem lo can date, kiem kho, lich su movement
    ├── vouchers/page.tsx         # CRUD voucher / promotion
    ├── orders/page.tsx           # Quan ly don & xuat khung gio delivery_slots
    └── returns/page.tsx          # Duyet khieu nai do tuoi / xac nhan nhap lai do kho
```
- **Quản lý JWT an toàn trên Client (`frontend/lib/api-client.ts`):** Giữ `accessToken` trong bộ nhớ JS (React store/module variable, **không** lưu `localStorage` để giảm rủi ro XSS). Mọi request gửi `credentials: 'include'` (đính kèm `HttpOnly` refresh cookie + `guest_token`). Khi gặp `401`, dùng **1 biến `refreshPromise` dùng chung (mutex)** để nhiều API gọi song song trên cùng 1 trang chỉ bắn **duy nhất 1 lệnh** `POST /api/v1/auth/refresh`, rồi retry hàng loạt request đang chờ!

### D.2 Playbook Tách Microservices — Strangler Fig Pattern (Chặng 4 / Sprint 11)

**5 tiêu chí nhận biết bạn đã đủ chín để tách:** (1) Toàn bộ Tầng 1 MVP + Redis + Kafka Outbox đang chạy xanh; (2) Test `ArchUnit` không có vi phạm import xuyên module; (3) Không còn bất kỳ SQL JOIN/FK xuyên schema nào; (4) Bộ Integration Test end-to-end checkout chạy pass qua Testcontainers; (5) OpenTelemetry traceId đọc được trên Jaeger.

#### Sơ đồ 14 — Kiến trúc đích sau 4 đợt tách Microservices

```mermaid
flowchart TB
    FE["Next.js 16 Frontend"] --> GW["Spring Cloud Gateway (:8080) - Route + RateLimit + Verify JWT qua JWKS"]
    GW -->|"/api/v1/auth/**"| AUTH["auth-service (Dot 4 - tuy chon) - Phat RS256 + JWKS"]
    GW -->|"/api/v1/products/**, /categories/**"| CAT["catalog-service (Dot 2)"]
    GW -->|"/api/v1/warehouse/**"| INV["inventory-service (Dot 3)"]
    GW -->|"/api/v1/payments/**"| PAY["payment-service (Dot 4 - tuy chon)"]
    GW -->|"Con lai: store, cart, ordering, promotion, fulfillment, aftersales, review"| ORD["commerce-core / order-service"]

    ORD -->|"Sync REST + Resilience4j Timeout/Retry/CB"| CAT
    ORD -->|"Sync Reserve hoac Saga"| INV
    ORD <-->|"Kafka KRaft Events (Outbox)"| KF[["Apache Kafka"]]
    INV <-->|"Kafka KRaft Events (Outbox)"| KF
    CAT <-->|"Kafka KRaft Events"| KF
    KF --> NOTI["notification-service (Dot 1 - de nhat)"]

    AUTH --> DB1[("auth_db")]
    CAT --> DB2[("catalog_db")]
    CAT --> RD2[("Redis Catalog")]
    INV --> DB3[("inventory_db")]
    ORD --> DB4[("order_db")]
    PAY --> DB5[("payment_db")]
    NOTI --> DB6[("notification_db")]
```

| Đợt | Service tách ra | Kiến thức Microservices học được | Cách di chuyển dữ liệu (nhờ ADR-04!) |
|---|---|---|---|
| **Đợt 1** | `notification-service` | Pure Kafka consumer, Docker multi-service networking, độc lập deploy, không ảnh hưởng luồng synchronous | `pg_dump --schema=notification e-commerce \| psql notification_db` |
| **Đợt 2** | `catalog-service` + **Spring Cloud Gateway** | API Gateway routing, CORS tập trung, database-per-service, Redis cache riêng, HTTP sync client (`RestClient` + Resilience4j Circuit Breaker) từ Monolith thay `CatalogFacade` | `pg_dump --schema=catalog e-commerce \| psql catalog_db` |
| **Đợt 3** | `inventory-service` | **Distributed Transaction / Saga** (so sánh *Sync Reserve + Compensating Cancel Event* vs *Orchestration Saga*), idempotent reserve key `orderId`, OpenTelemetry tracing xuyên Gateway → Order → Inventory → Kafka → Notification | `pg_dump --schema=inventory e-commerce \| psql inventory_db` |
| **Đợt 4** *(tùy chọn)* | `payment-service` & `auth-service` | Cách ly webhook bảo mật, **stateless JWT verification via JWKS URI** ở Gateway & mọi service (không cần gọi `auth-service` mỗi request) | `pg_dump --schema=payment` & `--schema=identity` |

---

## Phần E — Lộ trình Tự code Chi tiết Theo Phase / Sprint (12 Sprint — Chống ngộp)

### Sơ đồ 15 — Timeline 4 chặng (~20 tuần, nhịp 1.5–2 giờ/ngày)

```mermaid
flowchart LR
    S1["Chặng 1: Core Backend MVP (Sprint 0 - 6 | Tuan 1 - 13) - Spring Boot + PostgreSQL + Mailpit"]
    --> S2["Chặng 2: Frontend MVP (Sprint 7 | Tuan 14 - 16) - Next.js 16 Storefront + Picker + Admin"]
    --> S3["Chặng 3: Scale & Async (Sprint 8 - 10 | Tuan 17 - 20) - Redis -> Kafka Outbox -> MinIO/FTS/Test/OTel"]
    --> S4["Chặng 4: Microservices (Sprint 11 | Mo rong) - Strangler Fig 4 dot + Gateway + Saga"]
```

### Bảng kế hoạch từng Phase / Sprint (Vertical Slice: Migration → Entity → Repo → DTO → Service/Facade → Controller → Test)

| Phase / Sprint | Thời gian | Docker Profile | Dependency thêm vào `pom.xml` | Trọng tâm công việc | Definition of Done (DoD) |
|---|---|---|---|---|---|
| **Sprint 0 — Foundation** | Tuần 1 | `core`, `mail` | `flyway-core`, `flyway-database-postgresql`, `springdoc-openapi-starter-webmvc-ui`, `java-uuid-generator` | Tạo `docker-compose.yml` (`core`/`mail`), đổi `application.yaml` đọc env vars + `ddl-auto: validate`, `V1__init_schemas.sql` (13 schema), tạo gói `common/` (`ApiResponse`, `PageResponse`, `ErrorCode`, `GlobalExceptionHandler`, `BaseAuditEntity`, `UuidV7Generator`), `ClockConfig`, xóa 8 thư mục layer trống khi chuyển `modules/` | `./mvnw.cmd test` xanh, app chạy `:8082`, mở được Swagger UI, Flyway tạo đủ 13 schema trong Postgres |
| **Sprint 1 — Identity & Store** | Tuần 2–3 | `core`, `mail` | **Thay** `jjwt 0.11.5` bằng `spring-boot-starter-oauth2-resource-server` | Sinh cặp khóa RSA dev, `V2__identity_tables.sql`, RS256 + `/.well-known/jwks.json`, register/login/refresh rotation (cookie) + reuse detection + forgot/reset password, CRUD addresses, staff seeding; `V3__store_tables.sql`, CRUD stores, `service_areas`, `resolve?wardCode=`, sinh & atomic reserve `delivery_slots` | Đăng nhập nhận JWT + HttpOnly cookie; test reuse refresh token thu hồi cả family; 10 request đặt slot cuối cùng chỉ `1` thành công |
| **Sprint 2 — Catalog (Multi-UOM)** | Tuần 4–5 | `core`, `mail` | *(chưa thêm)* | `V4__catalog_tables.sql`, CRUD category tree (materialized path), brand, product (`storage_type`, `sale_type`, `min_shelf_life_days`), SKU đa đơn vị (`conversion_factor`, EAN-13), `store_product_prices` override, `LocalFileStorageService` upload ảnh, filter + sort + pagination bằng JPA Specification | Tạo 1 SP sữa với 3 SKU (`Hộp=1`, `Lốc=4`, `Thùng=48`), override giá riêng Chi nhánh Q1 trả đúng `COALESCE(spp, base)` |
| **Sprint 3 — Inventory & FEFO** | Tuần 6–7 | `core`, `mail` | *(chưa thêm)* | `V5__inventory_tables.sql`, suppliers, nhập kho GRN (`DRAFT → POSTED`), `inventory_batches`, `store_stock_balances`, `stock_reservations`, `stock_movements` ledger, `reserveForOrder` (sort chống deadlock), `suggestFefoBatches`, `consumeBatchesOnPick`, kiểm kho `stock_takes`, xuất hủy & job quét cận date/hết hạn (`00:05`) | Nhập 2 lô khác HSD (1 lô còn 2 ngày < `min_shelf_life_days=3`, 1 lô còn 20 ngày) → lô 2 ngày **không** cộng vào tồn bán online; test 20 thread đặt vượt tồn → `0` oversell |
| **Sprint 4 — Cart, Promotion & Loyalty** | Tuần 8–9 | `core`, `mail` | *(chưa thêm)* | `V6__cart_tables.sql`, giỏ theo `store_id`, guest cart (DB tạm), đổi store preview chênh giá/hết hàng, merge guest cart; `V7__promotion_tables.sql`, Pricing Pipeline 4 tầng, phân bổ *pro-rata*, atomic claim voucher, Loyalty account & ledger | Test giỏ 3 món áp đồng thời 1 voucher đơn `%` (chạm trần) + 1 voucher freeship + điểm Loyalty (chạm trần 20%) → `SUM(allocated_discount) == totalDiscount` không lệch 1đ |
| **Sprint 5 — Order, Payment & Fulfillment** | Tuần 10–12 | `core`, `mail` | *(chưa thêm)* | `V8__ordering_tables.sql`, Checkout `Idempotency-Key`, snapshot, `OrderStateMachine`, job hủy `PENDING_PAYMENT` quá 15p; `V9__payment_tables.sql`, COD + Mock Online Gateway redirect + IPN HMAC + late payment auto-refund + `refunds`; `V10__fulfillment_tables.sql`, Pick List chia vùng nhiệt độ + gợi ý FEFO + short-pick settle + Shipment + POD. *(Tùy chọn `[V1.5]`: cân lệch + VNPay Sandbox)* | **MỐC MVP BACKEND:** Đi trọn 4 kịch bản end-to-end trên Swagger/Postman: (1) COD giao thành công; (2) Mock Online IPN trùng 2 lần vẫn idempotent; (3) Hết 15p tự hủy & nhả kho/slot/voucher; (4) Short-pick 1 món prepaid tự tạo `partial refund` |
| **Sprint 6 — Aftersales, Review & Notification** | Tuần 13 | `core`, `mail` | `spring-boot-starter-mail` | `V11__aftersales_review_notification.sql`, khiếu nại tươi sống (24h, `REFUND_ONLY`) vs đồ khô (7 ngày, `RETURN_AND_RESTOCK`), thu hồi điểm Loyalty, verified purchase review + cập nhật `avg_rating`, `SmtpMailNotificationSender` qua Mailpit + `ApplicationEventPublisher` `@TransactionalEventListener(AFTER_COMMIT)` | Mail xác nhận/hủy/hoàn tiền hiện đầy đủ trong Mailpit `:8025`; user chưa mua không thể review (`403`); đồ tươi duyệt hoàn không cộng ngược tồn kho |
| **Sprint 7 — Next.js 16 MVP** | Tuần 14–16 | `core`, `mail` | *(frontend: `lucide-react`, `zod`, `@tanstack/react-query`)* | Dựng `api-client.ts` (memory JWT + mutex auto-refresh cookie), Store selector, `(storefront)/`, `picker/` (nhặt hàng FEFO trên điện thoại), `admin/` (Catalog, GRN nhập lô, lô cận date, Voucher, Return approval) | Tự mở trình duyệt đóng vai Khách đặt đơn → đóng vai Picker nhặt lô FEFO → đóng vai Manager duyệt nhập lô & xem Mailpit |
| **Sprint 8 — Redis 7** | Tuần 17 | `core`, `mail`, `cache` | `spring-boot-starter-data-redis` | Triển khai đủ 5 pattern mục C.1: Cache-aside (category versioned key, product detail jitter, SKU store price), Guest cart Redis Hash TTL 7d, Access token `jti` blacklist, Rate limiting Lua/Sliding Window (`429`), Distributed lock voucher/flash sale (`[V1.5]`) | Đo bằng log SQL: request lần 2 vào product detail `0` câu query DB; sửa giá chi nhánh → request kế trả giá mới ngay; spam login quá 10 lần nhận `429` |
| **Sprint 9 — Kafka KRaft + Outbox** | Tuần 18–19 | `core`, `mail`, `cache`, `messaging` | `spring-boot-starter-kafka` | `V12__shared_outbox_tables.sql`, chuyển toàn bộ side-effect ở Sprint 6 sang `OutboxService.save(...)`, `OutboxPublisherJob` (`FOR UPDATE SKIP LOCKED`), cấu hình 10 topic Event Catalog, `ProcessedEvent` idempotent consumer, `@RetryableTopic` + `.dlt` | Tắt container Kafka → đặt đơn vẫn thành công (nằm `PENDING` trong `outbox_events`) → bật Kafka lại → event tự xả sang Kafka UI `:8090` và email gửi đi đúng 1 lần |
| **Sprint 10 — MinIO, Search VN, Testcontainers, CI & OTel** | Tuần 20 | Bật theo nhu cầu / `full` | MinIO/AWS S3 SDK v2, `testcontainers-*`, `archunit-junit5`, `actuator`, `micrometer-registry-prometheus`, `spring-boot-starter-opentelemetry` | Chuyển upload ảnh sang MinIO, `V13__catalog_vietnamese_fts.sql` (`unaccent` + `pg_trgm`), viết bộ Integration/Concurrency test (20 thread oversell, deadlock, late payment, outbox DLT) + ArchUnit boundary tests, GitHub Actions `.github/workflows/ci.yml`, dashboard Jaeger traceId | CI GitHub Actions xanh; tìm `"sua tuoi vinamilk"` ra `"Sữa tươi Vinamilk"`; xem được TraceId trọn luồng trên Jaeger `:16686` |
| **Sprint 11 — Tách Microservices** | Mở rộng | `full` | `spring-cloud-starter-gateway-server-webmvc`, Resilience4j | Thực hiện *Strangler Fig* từng đợt theo bảng mục D.2: `notification-service` → `catalog-service` + Gateway → `inventory-service` + Saga → *(tùy chọn)* `payment-service` & `auth-service` (JWKS) | Tắt `notification-service` không ảnh hưởng checkout; `order-service` gọi `catalog-service` có circuit breaker; traceId nối xuyên Gateway → Order → Inventory → Kafka → Notification |

- **Gợi ý Seed Data mẫu siêu thị (tạo ở `V99__dev_seed.sql` chỉ kích hoạt trong profile `dev`):**
  - 2 chi nhánh: `HCM-Q1-001` (Quận 1) và `HCM-Q7-001` (Quận 7), 4 khung giờ/ngày trong 7 ngày tới.
  - 5 tài khoản mẫu cho 5 role (`admin`, `manager.q1`, `warehouse.q1`, `picker.q1`, `customer1`).
  - 8–10 sản phẩm đủ 4 vùng nhiệt độ: Sữa tươi Vinamilk (`CHILLED`, 3 SKU: Hộp 1 / Lốc 4 / Thùng 48, `min_shelf_life_days = 5`), Ba rọi heo (`FRESH`, `WEIGHT`, `KG`, `min_shelf_life_days = 1`), Cá hồi đông lạnh (`FROZEN`), Mì Hảo Hảo (`AMBIENT`, Gói 1 / Thùng 30), Coca-Cola (`AMBIENT`, Lon 1 / Lốc 6 / Thùng 24), Nước rửa chén (`AMBIENT`, `exp_date = NULL`).
  - Mỗi sản phẩm thực phẩm nhập **3 lô**: 1 lô cận dưới `min_shelf_life_days` (để test lọc), 1 lô `NEAR_EXPIRY` (để test ưu tiên FEFO + cảnh báo), 1 lô hạn dài.

---

## Phần F — Proposed Changes & Verification Plan (Bước thực thi sau khi bạn duyệt)

Sau khi bạn bấm **Proceed**, mình sẽ chuyển toàn bộ thiết kế trên (bổ sung chi tiết đầy đủ cho từng file: full RBAC table per module, sample JSON request/response, DTO validation annotations, full column tables, test case matrix từng module, `docker-compose.yml` snippet đầy đủ và `V1`–`V13` Flyway map) vào repo:

### Bộ tài liệu Markdown (`docs/blueprint/`)
- `[NEW]` [00-overview-and-architecture.md](file:///d:/du%20an/e-commerce-java/docs/blueprint/00-overview-and-architecture.md) — Tổng quan, 11 ADR, package Modular Monolith, quy ước kỹ thuật, RBAC 5 vai trò, lưu ý Spring Boot 4.0.6 + H2/Testcontainers.
- `[NEW]` [01-domain-identity-and-store.md](file:///d:/du%20an/e-commerce-java/docs/blueprint/01-domain-identity-and-store.md) — Đặc tả 9 mục đầy đủ cho Module 01 (`identity`) & Module 02 (`store`).
- `[NEW]` [02-domain-catalog-and-inventory.md](file:///d:/du%20an/e-commerce-java/docs/blueprint/02-domain-catalog-and-inventory.md) — Đặc tả 9 mục đầy đủ cho Module 03 (`catalog`) & Module 04 (`inventory` FEFO 2 tầng + Ledger + Concurrency).
- `[NEW]` [03-domain-cart-promotion-loyalty.md](file:///d:/du%20an/e-commerce-java/docs/blueprint/03-domain-cart-promotion-loyalty.md) — Đặc tả 9 mục đầy đủ cho Module 05 (`cart`) & Module 06 (`promotion` Pricing 4 tầng + Pro-rata + Loyalty).
- `[NEW]` [04-domain-order-payment-fulfillment.md](file:///d:/du%20an/e-commerce-java/docs/blueprint/04-domain-order-payment-fulfillment.md) — Đặc tả 9 mục đầy đủ cho Module 07 (`ordering`), Module 08 (`payment` COD + Mock + VNPay Sandbox) & Module 09 (`fulfillment`).
- `[NEW]` [05-domain-aftersales-review-notification.md](file:///d:/du%20an/e-commerce-java/docs/blueprint/05-domain-aftersales-review-notification.md) — Đặc tả 9 mục đầy đủ cho Module 10 (`aftersales`), Module 11 (`review`) & Module 12 (`notification`).
- `[NEW]` [06-scale-redis-kafka-quality.md](file:///d:/du%20an/e-commerce-java/docs/blueprint/06-scale-redis-kafka-quality.md) — Cẩm nang Redis 7 (5 pattern + Lua), Kafka KRaft + Transactional Outbox + 10-topic Event Catalog + DLT, `docker-compose.yml` profiles, MinIO, Postgres FTS tiếng Việt, Testing (Testcontainers + ArchUnit), CI & OpenTelemetry.
- `[NEW]` [07-frontend-and-microservices.md](file:///d:/du%20an/e-commerce-java/docs/blueprint/07-frontend-and-microservices.md) — Blueprint Next.js 16.3.4 (`(storefront)`, `picker`, `admin`, JWT refresh mutex) & Playbook tách Microservices 4 đợt (*Strangler Fig*).
- `[NEW]` [08-coding-roadmap-checklist.md](file:///d:/du%20an/e-commerce-java/docs/blueprint/08-coding-roadmap-checklist.md) — Lộ trình 12 Sprint kèm checkbox `- [ ]`, vertical slice guide, seed data mẫu siêu thị, DoD & bộ câu hỏi tự kiểm tra cuối mỗi chặng.

### Sơ đồ PNG tiếng Việt & File Word (`docs/scripts/`, `docs/word/`)
- `[NEW]` [render_diagrams.py](file:///d:/du%20an/e-commerce-java/docs/scripts/render_diagrams.py) — Vẽ 8 sơ đồ PNG (200 DPI, font `Segoe UI` hỗ trợ đầy đủ tiếng Việt) vào `docs/word/diagrams/`: `01-system-architecture.png`, `02-learning-roadmap.png`, `03-two-tier-inventory-fefo.png`, `04-pricing-stacking-pipeline.png`, `05-checkout-payment-sequence.png`, `06-order-state-machine.png`, `07-kafka-outbox-flow.png`, `08-microservices-strangler.png`.
- `[NEW]` [build_docx.py](file:///d:/du%20an/e-commerce-java/docs/scripts/build_docx.py) — Biên dịch 9 file Markdown + nhúng 8 ảnh PNG thành file Word chuẩn (trang bìa, TOC field tự cập nhật, bảng có header màu + lặp dòng khi sang trang, code block nền xám `Consolas`, callout box, đánh số trang).
- `[NEW]` [Supermarket-Ecommerce-Blueprint-v1.docx](file:///d:/du%20an/e-commerce-java/docs/word/Supermarket-Ecommerce-Blueprint-v1.docx) — File Word thành phẩm đọc/in offline.

### Điều hướng & Quy ước repo
- `[MODIFY]` [README.md](file:///d:/du%20an/e-commerce-java/docs/README.md) — Mục lục điều hướng + hướng dẫn chạy lại 2 script khi bạn sửa blueprint (giữ nguyên file nháp cũ để tham khảo).
- `[MODIFY]` [AGENTS.md](file:///d:/du%20an/e-commerce-java/AGENTS.md) — Đồng bộ cấu trúc package Modular Monolith (`modules/<domain>/{api,application,domain,infrastructure}` + `common/` + `config/`) theo ADR-02 và trỏ link tới `docs/blueprint/`.

> [!NOTE]
> **Không chỉnh sửa** file nào trong `backend/` hoặc `frontend/`, và **không động** vào `docs/word/ThesisHub-v1.docx` (trạng thái deleted sẵn trong git) hay `docs/supermarket-ecommerce-development-plan (1).md`.

### Verification Plan (Kiểm chứng sau khi xuất)
1. **Kiểm tra Markdown:** Chạy script Python xác nhận đủ 9 file trong `docs/blueprint/`, UTF-8 hợp lệ, số cặp `` ``` `` mở/đóng cân bằng, và mọi link nội bộ không hỏng.
2. **Sinh & kiểm tra 8 sơ đồ PNG:** `python docs/scripts/render_diagrams.py` — xác nhận đủ 8 ảnh tồn tại, kích thước > 0, độ phân giải chuẩn qua `Pillow`.
3. **Sinh & kiểm tra file Word:** `python docs/scripts/build_docx.py` — đọc ngược `Supermarket-Ecommerce-Blueprint-v1.docx` bằng `python-docx` xác nhận mở không lỗi, nhúng đủ `8` ảnh, thống kê Heading / Paragraph / Table, xác nhận dấu tiếng Việt không lỗi.
4. **Kiểm tra `git status`:** Đảm bảo phạm vi thay đổi chỉ nằm trong `docs/` và `AGENTS.md`.
5. **Kiểm tra thủ công (bạn xem lại):** Mở file `.docx` trong Word → chuột phải mục lục → **Update Field → Update entire table** và duyệt sơ đồ/bảng biểu.
