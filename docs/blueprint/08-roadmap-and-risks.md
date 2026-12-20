# 08 — Lộ Trình Thực Hiện (Phase 0–4), Bảng Mock/Cắt Bỏ & 12 Rủi Ro Thực Chiến

> Thiết kế riêng cho **1 developer mới đi làm (15–18 giờ/tuần)**: hoàn thiện **Phase 1 MVP chạy End-to-End có giao diện Next.js** trong ~8 tuần trước khi nâng cấp lên chuẩn siêu thị đầy đủ, Redis, Kafka và Microservices.

---

## 7. Lộ trình thực hiện từng Phase

### 7.1 Phase 0 — Nền tảng kỹ thuật *(Tuần 1 — ~15–18 giờ)*
- **Mục tiêu:** Dựng Docker tối giản (Postgres + Mailpit), bật Flyway 16 schemas và khung Modular Monolith sạch.
- **Dependencies thêm vào `pom.xml`:** `flyway-core`, `flyway-database-postgresql`, `springdoc-openapi-starter-webmvc-ui`, `com.fasterxml.uuid:java-uuid-generator`.
- **Checklist theo thứ tự & phụ thuộc:**
  - [ ] `T0.1` Tạo `docker/docker-compose.yml` với profiles (`core`, `mail`, để sẵn `cache`, `messaging`, `storage`, `observability`) và file `.env.example`.
  - [ ] `T0.2` Sửa `backend/src/main/resources/application.yaml` đọc env vars (`${DB_USERNAME:postgres}`), cấu hình Flyway, đổi `ddl-auto: validate` *(phụ thuộc T0.1)*.
  - [ ] `T0.3` Viết `V1__init_schemas.sql` khởi tạo 16 schema *(phụ thuộc T0.2)*.
  - [ ] `T0.4` Tạo gói `common/` (`ApiResponse`, `PageResponse`, `ErrorCode`, `GlobalExceptionHandler`, `BaseAuditEntity`, `UuidV7Generator`, `CodeGenerator`, `ClockConfig`, `OpenApiConfig`) và dọn 8 thư mục layer trống cũ.
- **Definition of Done:** `docker compose --profile core --profile mail up -d` chạy ổn; `./mvnw.cmd test` xanh; mở được Swagger `:8082/swagger-ui.html`; Postgres có đủ 16 schema.

---

### 7.2 Phase 1 — MVP Chạy End-to-End *(Tuần 2–8 — 7 tuần)*
- **Mục tiêu:** Khách hàng mở Next.js → chọn chi nhánh → xem sản phẩm đa ĐVT → thêm giỏ → đặt hàng (COD / Mock Online IPN) → Picker nhặt lô FEFO → Giao chụp POD → Hoàn tất đơn.
- **Dependencies thêm:** Gỡ `jjwt 0.11.5`, thêm `spring-boot-starter-oauth2-resource-server`, `spring-boot-starter-mail`. Frontend thêm `lucide-react`, `zod`, `@tanstack/react-query`.
- **Checklist theo thứ tự & phụ thuộc:**
  - [ ] **Tuần 2 (`identity` + `store`):** Sinh cặp khóa RSA dev, cấu hình RS256 + `/.well-known/jwks.json`, register/login/refresh cookie rotation + reuse detection, CRUD `user_addresses` (Tỉnh–Xã 2 cấp), CRUD `stores`, `store_service_areas`, `delivery_slots` (atomic reserve) — `V2__identity_and_store.sql`.
  - [ ] **Tuần 3 (`catalog`):** `V3__catalog_tables.sql`, cây danh mục, Brand, Product (`storage_type`, `min_shelf_life_days`, `vat_rate`), SKU đa ĐVT + `sku_barcodes`, `store_product_prices`, `LocalFileStorageService`, filter + paging + sort *(phụ thuộc Tuần 2)*.
  - [ ] **Tuần 4 (`inventory` MVP):** `V4__inventory_core.sql`, nhập lô GRN đơn giản, `inventory_batches`, `store_stock_balances`, giữ tồn 2 tầng (`reserveForOrder` sort chống deadlock), gợi ý & trừ **FEFO**, `stock_movements`, job quét hết hạn `00:05`, viết test 20 thread không oversell *(phụ thuộc Tuần 3)*.
  - [ ] **Tuần 5 (`cart` + `ordering` + `payment` MVP + `notification` Mailpit):** `V5__cart_ordering_payment_fulfillment_mvp.sql`, giỏ theo `store_id` + guest cart (DB tạm) + merge; Checkout `Idempotency-Key` + snapshot + `OrderStateMachine` + job hủy quá 15p; `COD` + `Mock Online Gateway` (redirect + IPN HMAC + late payment); gửi email xác nhận/hủy qua Mailpit *(phụ thuộc Tuần 2–4)*.
  - [ ] **Tuần 6 (`fulfillment` MVP):** Sinh `PickList` chia vùng nhiệt độ + gợi ý FEFO, Picker claim → quét lô → đóng gói, tạo `Shipment` + giao + upload ảnh POD, khách hủy đơn trước `PICKING` *(phụ thuộc Tuần 5)*.
  - [ ] **Tuần 7–8 (`Next.js 16 MVP`):** Dựng `frontend/lib/api-client.ts` (memory Access Token + **mutex auto-refresh cookie**), Store Selector, `(storefront)` (Home, Product List, Product Detail chọn Lon/Lốc/Thùng, Cart, Checkout, Order Tracking), `/picker` (màn hình nhặt FEFO trên điện thoại) và `/admin` cơ bản (CRUD SP + Nhập lô) *(phụ thuộc Tuần 6)*.
- **Definition of Done:** Tự đóng vai 3 actor (Khách, Picker, Admin) chạy trọn vẹn cả luồng **COD** và **Mock Online IPN** trên trình duyệt; email hiển thị trong Mailpit `:8025`; test 20 thread không oversell và test `Idempotency-Key` xanh.

---

### 7.3 Phase 2 — Chuẩn Nghiệp Vụ Siêu Thị Thực Tế *(Tuần 9–14 — 6 tuần)*
- **Mục tiêu:** Đưa hệ thống lên đầy đủ 14 module chuẩn siêu thị Omnichannel Việt Nam.
- **Checklist theo thứ tự & phụ thuộc:**
  - [ ] **Tuần 9 (`promotion` & `loyalty`):** `V6__promotion_and_loyalty.sql`, Pricing Pipeline 4 tầng (SP/cận date/Happy Hour/BXGY/Combo + 1 voucher đơn + 1 freeship + điểm Loyalty trần 20%), phân bổ *pro-rata*, anti-abuse, earn/burn/clawback điểm.
  - [ ] **Tuần 10 (`ordering` & `payment` nâng cao):** Short-pick, `substitution_policy`, hàng cân ký `WEIGHT` (dung sai `<= 5%`), sửa đơn trước `PICKING`, `payment.refunds` (partial/full), tích hợp **VNPay Sandbox** (HMAC-SHA512 + IPN qua ngrok/Cloudflare Tunnel), đối soát file thanh toán T+1.
  - [ ] **Tuần 11 (`procurement` & `inventory` nâng cao):** `V7__procurement_and_inventory_ops.sql`, `suppliers` & `supplier_products`, cảnh báo tồn thấp → `PR → PO → GRN + QC` (nhiệt độ & HSD 2/3) → Công nợ AP (**3-Way Match**) → Trả hàng NCC `RTV`; Kiểm kê (`stock_take`), Điều chuyển (`stock_transfer`), Xuất hủy (`stock_write_offs` Maker–Checker).
  - [ ] **Tuần 12 (`fulfillment` nâng cao & `aftersales`):** `V8__fulfillment_cod_and_aftersales.sql`, quy tắc giao thất bại/giao lại theo vùng nhiệt độ, **Đối soát COD shipper (`cod_remittances`)**, Đổi trả tươi sống (24h `REFUND_ONLY`) vs đồ khô (7 ngày `RETURN_AND_RESTOCK`), bổ sung màn hình Warehouse/Manager/Accountant trên Next.js.
  - [ ] **Tuần 13 (`support`, `einvoice`, `review`):** `V9__support_einvoice_audit_reporting.sql`, Ticket CSKH theo SLA P1–P3, Verified Review (`avg_rating`), **Mock E-Invoice Provider chuẩn NĐ 70/2025** (HĐ gốc đa VAT + HĐ điều chỉnh giảm) & sổ bút toán COGS/doanh thu/hao hụt.
  - [ ] **Tuần 14 (`audit_logs` & `reporting`):** Aspect/Event ghi `audit_logs` cho mọi thao tác nhạy cảm, xây 5 nhóm Báo cáo & Dashboard Next.js (Doanh thu/Lãi gộp, Tồn kho, Expiry Aging/Shrinkage, OTIF, Return Rate).
- **Definition of Done:** Chạy thông suốt **toàn bộ 7 luồng End-to-End** (tài liệu `05-e2e-business-flows.md`); có đủ chứng từ mô phỏng (PO, GRN, RTV, HĐĐT gốc + điều chỉnh, biên bản đối soát COD, audit log).

---

### 7.4 Phase 3 — Scale, Event-Driven & Production Quality *(Tuần 15–18 — 4 tuần)*
- **Mục tiêu:** Làm chủ **Redis 7**, **Kafka KRaft + Outbox**, **MinIO**, **PostgreSQL FTS tiếng Việt**, **Testcontainers**, **ArchUnit**, **CI** và **OpenTelemetry**.
- **Checklist theo thứ tự:**
  - [ ] **Tuần 15 (`Redis 7` — bật profile `cache`):** Thêm `spring-boot-starter-data-redis`; triển khai đủ 6 use case (Cache-aside + eviction/jitter, Guest cart Redis Hash, Access token `jti` blacklist, Rate limit Sliding Window `429`, Flash Sale Lua script, Idempotency fast-path) + test `k6`.
  - [ ] **Tuần 16–17 (`Kafka KRaft + Outbox` — bật profile `messaging`):** Thêm `spring-boot-starter-kafka`, `V10__shared_outbox_tables.sql`; chuyển 15 event sang `OutboxService` + `OutboxPublisherJob` (`FOR UPDATE SKIP LOCKED`) → Kafka → `ProcessedEvent` idempotent consumer + `@RetryableTopic` + `.dlt`.
  - [ ] **Tuần 18 (`MinIO`, `FTS VN`, `Testing`, `CI`, `Observability`):** Bật profile `storage` & `observability`; `MinioFileStorageService`; `V11__catalog_vietnamese_fts.sql` (`unaccent` + `pg_trgm`); hoàn thiện bộ **Testcontainers** (oversell, deadlock, late payment, outbox DLT) + **ArchUnit**; `.github/workflows/ci.yml`; Actuator + Prometheus + Grafana + Jaeger.
- **Definition of Done:** Tắt container Kafka khi đặt đơn → bật lại event tự xả không mất & không gửi mail trùng; gõ `"sua tuoi khong duong"` tìm đúng `"Sữa tươi không đường"`; `ArchUnit` 0 vi phạm; GitHub Actions xanh; thấy trọn TraceId trên Jaeger `:16686`.

---

### 7.5 Phase 4 — Tách Microservices có kiểm soát *(Tuần 19–22+ — Mở rộng)*
- **Mục tiêu:** Học thật kiến trúc phân tán theo *Strangler Fig Pattern* mà không bị ngộp vận hành.
- **Checklist:**
  - [ ] **Đợt 1:** Tách `notification-service` + DB `notification_db` (Kafka consumer thuần).
  - [ ] **Đợt 2:** Tách `reporting-service` + DB `reporting_db` (CQRS Read Side).
  - [ ] **Đợt 3:** Dựng **Spring Cloud Gateway** (`:8080`) + tách `catalog-service` + `catalog_db` + Redis Catalog + `RestClient` với Resilience4j Circuit Breaker.
  - [ ] **Đợt 4:** Tách `inventory-service` + `inventory_db` + **Orchestration Saga** cho Checkout + kiểm chứng Distributed Tracing trên Jaeger.
  - [ ] **Đợt 5–6 *(tùy chọn)*:** Tách `payment-service` / `einvoice-service` và `auth-service` (JWKS).
- **Definition of Done:** Tắt `notification`/`reporting` không ảnh hưởng checkout; `catalog` chậm kích hoạt Circuit Breaker an toàn; Saga tự compensate sạch khi thiếu kho; TraceId xuyên Gateway → Order → Inventory → Kafka → Notification.

---

### 7.6 Bảng phân định: Làm sau / Mock / Cắt bỏ (vì học 1 mình)

| Phân loại | Hạng mục cụ thể | Lý do & Cách thay thế thực dụng |
|---|---|---|
| **Mock có chủ đích** *(giữ interface chuẩn production)* | Nhà cung cấp HĐĐT (MISA/Viettel S-Invoice); Hãng 3PL (AhaMove/GHN); SMS/ZNS OTP; Cổng thanh toán ở Phase 1 | Không cần giấy phép doanh nghiệp/phí SMS thật. Dùng **Mailpit** xem mail, **Mock IPN** ký HMAC thật, **Mock E-Invoice** sinh JSON/XML chuẩn NĐ 70/2025. Sang Phase 2 gắn **VNPay Sandbox** (miễn phí cho dev). |
| **Làm sau** *(để sẵn cột DB từ đầu, code logic sau)* | Split shipment (DC + Store), Click & Collect OTP, MoMo Sandbox song song VNPay, Supplier Portal riêng, Elasticsearch | Giữ Phase 1–2 gọn để về đích đúng hạn mà không phải đập bảng DB. |
| **Cắt bỏ hoàn toàn** | Đồng bộ máy POS quầy vật lý; Tự xây ví điện tử nạp/rút (vướng NĐ 52/2024/NĐ-CP); VRP tối ưu lộ trình bản đồ thời gian thực; Kế toán tổng hợp đủ tài khoản Thông tư 200; Multi-tenant; App mobile Native | Chi phí phát triển lớn, ít giá trị thêm cho mục tiêu học Backend Java & Microservices của 1 người. |

### 7.7 Gợi ý Seed Data mẫu siêu thị (`db/seed/V99__dev_seed.sql`)
- **2 chi nhánh + 1 kho DC:** `DC-HCM-01`, `HCM-SG-01` (Phường Sài Gòn / Bến Nghé), `HCM-TD-01` (TP. Thủ Đức), mỗi chi nhánh sinh sẵn 4 khung giờ/ngày cho 7 ngày tới.
- **Tài khoản mẫu:** `admin`, `manager.sg`, `warehouse.sg`, `picker.sg`, `shipper.sg`, `accountant`, `cs.agent`, `customer1` (mật khẩu dev chuẩn BCrypt).
- **8 sản phẩm đại diện đủ 4 vùng nhiệt độ & đa ĐVT:**
  1. Sữa tươi Vinamilk 180ml (`CHILLED`, `min_shelf_life_days=5`, `vat=8%`, 3 SKU: Hộp=1, Lốc 4=4, Thùng 48=48)
  2. Thịt ba rọi heo VietGAP (`FRESH`, `WEIGHT`, `KG`, `min_shelf_life_days=1`, `vat=0%`, `min=0.3kg`, `step=0.1kg`)
  3. Cá hồi phi lê đông lạnh (`FROZEN`, `min_shelf_life_days=15`, `vat=5%`)
  4. Mì Hảo Hảo tôm chua cay (`AMBIENT`, `min_shelf_life_days=30`, `vat=8%`, Gói=1, Thùng 30=30)
  5. Coca-Cola 330ml (`AMBIENT`, `min_shelf_life_days=30`, `vat=10%`, Lon=1, Lốc 6=6, Thùng 24=24)
  6. Nước rửa chén Sunlight (`AMBIENT`, `has_expiry=false`, `vat=10%`)
- **Mỗi SP thực phẩm seed 3 lô:** 1 lô còn hạn `< min_shelf_life_days` (kiểm chứng lọc online), 1 lô `NEAR_EXPIRY` (kiểm chứng FEFO lấy trước + cảnh báo), 1 lô hạn dài.

---

## 8. Rủi Ro & 12 Lỗi Hay Mắc Nhất Khi Làm Hệ Thống Bán Lẻ Siêu Thị

| # | Sai lầm phổ biến | Hậu quả thực tế | Cách phòng tránh chuẩn |
|---|---|---|---|
| 1 | **Tách Microservices ngay từ tuần đầu** | Chưa hiểu ranh giới domain, tốn 70% thời gian xử lý mạng/Docker/DTO lặp → nản và bỏ dự án. | Làm **Modular Monolith + 16 schema + ArchUnit** xong Phase 3 rồi mới tách từng đợt. |
| 2 | **Quản lý tồn kho theo từng SKU thay vì `base_unit`** | Bán 1 Thùng 24 lon nhưng tồn SKU Lon lẻ vẫn hiện còn 24 → bán âm kho tức thì. | Tồn kho luôn neo ở `(store_id, product_id)` theo `base_unit`; mọi SKU quy đổi qua `conversion_factor`. |
| 3 | **Khóa cứng `batch_id` ngay lúc Checkout** | Ngoài kệ thùng đó bị móp/rách, Picker không thể đổi lô kế tiếp mà không phá reservation. | Dùng cơ chế **2 tầng**: Checkout giữ tổng tồn bán được, Picker xác nhận lô FEFO thực tế. |
| 4 | **Quên lọc `min_shelf_life_days` cho bán online** | Giao sữa tươi còn hạn 1 ngày → khách khiếu nại, hoàn tiền, mất uy tín. | Job `00:05` hằng ngày tự chuyển lô dưới ngưỡng sang `BELOW_MIN_SHELF_LIFE` và trừ khỏi `sellable_on_hand`. |
| 5 | **Không sort thứ tự khóa khi giữ nhiều sản phẩm** | Đơn 1 mua `[A, B]` và Đơn 2 mua `[B, A]` chạy đồng thời → PostgreSQL bắn `deadlock detected`. | Luôn sort tăng dần theo `(store_id, product_id)` trước khi `SELECT ... FOR UPDATE`. |
| 6 | **Dùng `double`/`float` cho tiền & quên phân bổ *pro-rata*** | Lệch tiền làm tròn khi đối soát; trả 1 món trong đơn áp voucher 50k bị hoàn thừa tiền. | Luôn dùng `BigDecimal` / `NUMERIC(12,2)` và lưu `allocated_discount_amount` (dồn dư vào dòng cuối). |
| 7 | **Chốt thanh toán bằng `ReturnUrl` trình duyệt** | Khách tắt tab sau khi trừ tiền → mất đơn; hoặc giả mạo URL báo thành công. | Chỉ chốt qua **IPN Webhook** đã verify HMAC + so khớp số tiền + xử lý **Late Payment Auto-Refund**. |
| 8 | **Nhập lại kho thực phẩm tươi sống/lạnh khách trả về** | Vi phạm an toàn thực phẩm (đứt chuỗi lạnh), rủi ro pháp lý nghiêm trọng. | Ép cứng `storage_type IN (FRESH, CHILLED, FROZEN)` → `REFUND_ONLY`, cấm nhập lại kệ. |
| 9 | **Xóa hóa đơn điện tử cũ khi khách trả hàng** | Vi phạm **Nghị định 123/2020 & 70/2025/NĐ-CP** do hóa đơn máy tính tiền đã truyền cơ quan thuế. | Cấm xóa HĐ `ISSUED`; luôn phát hành **HĐĐT điều chỉnh giảm** trỏ tới `original_invoice_id`. |
| 10 | **Dual-Write (ghi DB rồi gọi thẳng `kafkaTemplate.send`)** | Crash giữa chừng gây mất event vĩnh viễn hoặc bắn event ma khi DB rollback. | Dùng **Transactional Outbox** (`shared.outbox_events`) + **Idempotent Consumer** (`shared.processed_events`). |
| 11 | **Bỏ quên đối soát COD shipper & 3-Way Match NCC** | Thất thoát tiền mặt thu hộ hoặc trả dư tiền cho hóa đơn NCC giao thiếu hàng. | Bắt buộc có `cod_remittances` (chặn gán đơn mới khi vượt hạn mức COD) và `3-Way Match` (`PO ↔ GRN ↔ Invoice`). |
| 12 | **Tự xây ví nạp/rút hoặc ép địa chỉ 3 cấp bắt buộc** | Ví nạp/rút vướng giấy phép TGTT (**NĐ 52/2024/NĐ-CP**); địa chỉ 3 cấp `district_code NOT NULL` lệch mô hình 2 cấp VN 2025. | Chỉ tích hợp ví bên thứ ba (MoMo/VNPay); thiết kế địa chỉ 2 cấp `province_code + ward_code` (`legacy_district_code NULL`). |

---

### Bộ câu hỏi tự kiểm tra kiến thức sau mỗi chặng (Interview Readiness)
- **Sau Phase 1:** Tại sao khóa tổng tồn lúc checkout rồi mới chọn lô FEFO lúc picking lại tốt hơn khóa cứng `batch_id` từ đầu? Giải thích cách chống deadlock khi 2 đơn đặt ngược thứ tự sản phẩm.
- **Sau Phase 2:** Khi khách trả 1 trong 3 món của đơn có áp voucher 50.000đ và đã xuất HĐĐT máy tính tiền, hệ thống phải chạy những bước bù trừ nào (tiền, kho, điểm, thuế)?
- **Sau Phase 3:** Tại sao cần cả `Outbox` lẫn `ProcessedEvent` thay vì chỉ dùng 1 trong 2? Trong kịch bản Flash Sale 2.000 người tranh 100 suất, điều gì xảy ra nếu chỉ dùng DB lock mà không có Redis Lua?
- **Sau Phase 4:** Vì sao `notification-service` và `reporting-service` nên tách trước `inventory-service`? Nếu bước giữ tồn kho trong Saga thành công nhưng bước claim voucher thất bại, hệ thống phục hồi thế nào?
