# 00 — Tổng Quan Hệ Thống, Giả Định, Tác Nhân & MoSCoW

> **Dự án:** Hệ thống Thương mại Điện tử Bán lẻ Siêu thị Omnichannel (`e-commerce-java`)  
> **Đối tượng sử dụng tài liệu:** Developer tự thiết kế & triển khai toàn bộ hệ thống (1 người, chiến lược **Monolith First → Microservices**)  
> **Đọc kèm:** [docs/README.md](../README.md) · [08-roadmap-and-risks.md](08-roadmap-and-risks.md)

---

## 0. Giả định đầu vào & Hiện trạng kho mã nguồn

### 0.1 Đồng bộ hiện trạng repo `d:\du an\e-commerce-java`

| Hạng mục | Thực tế trong repo hiện tại | Định hướng áp dụng khi tự code |
|---|---|---|
| **Backend framework** | Spring Boot **4.0.6**, **Java 25** *(vượt yêu cầu Java 17+)*, Maven Wrapper (`backend/mvnw.cmd`) | Giữ nguyên Spring Boot 4.0.6 & Java 25; lưu ý Jackson 3 là mặc định (`tools.jackson.databind.*`). |
| **Base package** | `com.example.e_commerce_java` | Chuyển 8 thư mục layer trống sang **Modular Monolith** `modules/<domain>/{api,application,domain,infrastructure}` + `common/` + `config/`. |
| **Source backend sẵn có** | Chỉ có `ECommerceJavaApplication.java` và `SecurityConfig.java` (`permitAll` + `formLogin`) | Nền sạch hoàn toàn — không phải dọn nợ kỹ thuật cũ. |
| **JWT dependency** | Đang khai báo `io.jsonwebtoken:jjwt-*:0.11.5` (kéo Jackson 2) | **Gỡ ở Phase 1** và thay bằng `spring-boot-starter-oauth2-resource-server` (Nimbus JOSE+JWT, ký **RS256** + `/.well-known/jwks.json`) để tránh lệch Jackson 2/3 trên Spring Boot 4 và sẵn sàng cho API Gateway. |
| **Database & Port** | Port `8082`, PostgreSQL `localhost:5432/e-commerce`, `ddl-auto: update` | Ở Phase 0: đổi credentials sang biến môi trường `${DB_USERNAME:postgres}`, bật **Flyway** và chuyển sang `ddl-auto: validate`. |
| **Test DB** | H2 in-memory `MODE=PostgreSQL`, `ddl-auto=none` | Giữ H2 cho test nhẹ (nếu cần), nhưng mọi tính năng PostgreSQL đặc thù (`FOR UPDATE SKIP LOCKED`, `partial unique index`, `pg_trgm`, `unaccent`, `JSONB`) kiểm thử bằng **Testcontainers PostgreSQL 16**. |
| **Frontend** | **Next.js 16.3.4**, React 19.2.8, Tailwind CSS v4, TypeScript 5 (`frontend/`) | Template khởi tạo sạch, tích hợp ở cuối Phase 1 để có MVP end-to-end sớm. |

### 0.2 Giả định vận hành & thị trường Việt Nam (2025–2026)

1. **Nhân lực & nhịp học:** 1 developer mới đi làm, quỹ thời gian **15–18 giờ/tuần** (1.5–2h tối ngày thường + 4–6h cuối tuần).
2. **Tiền tệ & thời gian:** Chỉ dùng `VND` (lưu `NUMERIC(12, 2)`, Java `BigDecimal`, làm tròn hàng đồng `RoundingMode.HALF_UP`, **cấm `float`/`double`**); mọi mốc thời gian lưu `TIMESTAMPTZ` (UTC), ngày hạn sử dụng lưu `DATE` theo múi giờ vận hành `Asia/Ho_Chi_Minh (UTC+7)`.
3. **Địa chỉ hành chính Việt Nam (2 cấp mới từ 2025):** Áp dụng mô hình chính quyền địa phương **2 cấp** (**Tỉnh/Thành phố trực thuộc TW — 34 đơn vị → Xã/Phường/Đặc khu**, bỏ cấp huyện theo sắp xếp ĐVHC 2025 — *Nguồn: Cổng TTĐT Chính phủ chinhphu.vn*). Schema lưu `province_code` + `ward_code`, kèm `legacy_district_code NULL` để ánh xạ nếu tích hợp API 3PL cũ.
4. **Khung pháp lý tham chiếu trực tiếp trong thiết kế:**
   - **Hóa đơn điện tử:** Nghị định **123/2020/NĐ-CP** (sửa đổi, bổ sung bởi **Nghị định 70/2025/NĐ-CP**, hiệu lực `01/06/2025`) và **Thông tư 78/2021/TT-BTC** (cập nhật hướng dẫn 2025).
   - **Thanh toán không dùng tiền mặt:** **Nghị định 52/2024/NĐ-CP** (hiệu lực `01/07/2024`).
   - **Bảo vệ người tiêu dùng & TMĐT:** **Luật Bảo vệ quyền lợi người tiêu dùng 19/2023/QH15** (hiệu lực `01/07/2024`) và **Nghị định 52/2013/NĐ-CP** sửa đổi bởi **Nghị định 85/2021/NĐ-CP**.
   - **Bảo vệ dữ liệu cá nhân:** **Luật Bảo vệ dữ liệu cá nhân 91/2025/QH15** (hiệu lực `01/01/2026`, kế thừa Nghị định 13/2023/NĐ-CP).
   - **Lưu trữ chứng từ kế toán:** **Luật Kế toán 88/2015/QH13** (lưu trữ chứng từ tối thiểu 10 năm).

### 0.3 Bảng 11 Quyết định Kiến trúc cốt lõi (ADRs)

| Mã | Quyết định đã khóa | Lý do thực dụng |
|---|---|---|
| **ADR-01** | Modular Monolith (`modules/<domain>/{api,application,domain,infrastructure}`) | Tránh quá tải DevOps ban đầu nhưng vẫn có ranh giới sạch để tách Microservices. |
| **ADR-02** | Khóa chính `UUIDv7` sinh phía app + mã nghiệp vụ dễ đọc (`ORD-`, `PO-`, `GRN-`, `RTV-`) | Không lộ số đếm đơn hàng, ghép nhiều DB không trùng ID, sắp xếp theo thời gian nên tối ưu B-Tree index PostgreSQL. |
| **ADR-03** | **16 PostgreSQL schema riêng theo module** trong cùng 1 DB `e-commerce` | Cấm JOIN/FK xuyên module ngay trong Monolith; tách DB sau này chỉ cần `pg_dump --schema=<name>`. Dùng `ordering` thay từ khóa SQL `order`. |
| **ADR-04** | Giá chuẩn toàn chuỗi (`product_skus`) + ghi đè tùy chọn theo chi nhánh (`store_product_prices`) | Gọn ở V1 (không phải nhập giá lặp lại cho từng cửa hàng), mở rộng linh hoạt khuyến mãi vùng miền. |
| **ADR-05** | **Tồn kho 2 tầng & FEFO:** Checkout giữ tổng tồn bán được theo `(store_id, product_id)`; Picking xác nhận & trừ đúng lô FEFO thực tế | Sát thực tế siêu thị (lô cũ nhất ngoài kệ có thể móp/rách nên Picker lấy lô kế tiếp mà không phải hủy đơn). |
| **ADR-06** | Short-pick & cân lệch hàng tươi (`[V1.5]`): hoàn tiền 1 phần qua `payment.refunds`; cân thừa nhẹ (`<= 5%`) không thu thêm đơn prepaid (tính đúng thực thu với COD) | Không phải xây sổ cái ví nội bộ phức tạp và tránh vướng giấy phép trung gian thanh toán. |
| **ADR-07** | Cộng dồn khuyến mãi **4 tầng có kiểm soát** + phân bổ *pro-rata* `allocated_discount_amount` | Kiểm soát trần chiết khấu và tính tiền hoàn 1 món chính xác tới từng đồng VND. |
| **ADR-08** | OAuth2 Resource Server Nimbus (**RS256 + JWKS**), Access 15p JSON memory + Refresh 14d `HttpOnly` Cookie rotation & reuse detection | Tương thích sạch Spring Boot 4 (Jackson 3), chống XSS đánh cắp refresh token, sẵn sàng tách `auth-service` + Gateway. |
| **ADR-09** | Thanh toán: `COD` + `Mock Online Gateway` (Phase 1) → **VNPay Sandbox** (Phase 2) → MoMo (tùy chọn); chỉ tích hợp ví bên thứ 3 | Tuân thủ NĐ 52/2024/NĐ-CP và cho phép học trọn vẹn IPN HMAC + idempotency từ ngày đầu. |
| **ADR-10** | Giữ tồn đồng bộ khi Checkout; Kafka + Transactional Outbox cho mọi side-effect & liên kết không chặn khách | Khách biết hết hàng tức thì; không rơi vào lỗi dual-write mất event khi DB/Kafka rớt. |
| **ADR-11** | Lộ trình **Phase 0 → Phase 4** với **Phase 1 là MVP chạy End-to-End** (có Next.js) trước khi mở rộng Redis, Kafka, Microservices | Tạo thành quả trực quan sớm sau ~8 tuần, tránh ngộp kiến thức. |

### 0.4 Quy chuẩn chung xuyên suốt toàn hệ thống

- **Envelope REST API chuẩn (`ApiResponse<T>`):**
  ```json
  {
    "success": true,
    "code": "OK",
    "message": "Thành công",
    "data": {},
    "traceId": "4bf92f3577b34da6a3ce929d0e0e4736",
    "timestamp": "2026-12-20T10:30:00Z"
  }
  ```
- **Envelope phân trang (`PageResponse<T>`):** `{ items, page, size, totalElements, totalPages, hasNext }` (với bảng log lớn dùng `KeysetPageResponse<T>` kèm `nextCursor`).
- **Quy ước mã lỗi (`ErrorCode`):** `<MODULE>_<REASON>`, vd: `AUTH_INVALID_CREDENTIALS` (401), `AUTH_TOKEN_REUSED` (401), `STORE_SLOT_FULL` (409), `INV_INSUFFICIENT_STOCK` (409), `INV_BATCH_BELOW_SHELF_LIFE` (422), `PRO_VOUCHER_EXHAUSTED` (409), `ORD_INVALID_TRANSITION` (409), `ORD_IDEMPOTENCY_CONFLICT` (409), `PAY_INVALID_SIGNATURE` (400), `PAY_AMOUNT_MISMATCH` (422), `PUR_QC_TEMP_EXCEEDED` (422), `PUR_THREE_WAY_MISMATCH` (409), `RET_WINDOW_EXPIRED` (422), `TAX_INVOICE_ALREADY_ISSUED` (409).
- **Prefix API thống nhất:** `/api/v1/...` (riêng `/.well-known/jwks.json` đặt ở root theo chuẩn OIDC/OAuth2).

---

## 1. Phạm vi & Tác nhân

### 1.1 Danh sách 10 tác nhân (Actors) & Quyền chính

| # | Actor (`role_code`) | Phạm vi dữ liệu (Data Scope) | Quyền & Nghiệp vụ chính |
|---|---|---|---|
| 1 | **Khách vãng lai (`GUEST`)** | Public theo `store_id` | Chọn chi nhánh, tìm kiếm/lọc SP, xem giá & tồn theo chi nhánh, thêm giỏ tạm (`guest_token`), xem chính sách kiểm hàng/đổi trả công khai. |
| 2 | **Khách hàng (`CUSTOMER`)** | Sở hữu cá nhân (`user_id`) | Quản lý hồ sơ/sổ địa chỉ 2 cấp, merge giỏ, áp voucher/điểm, đặt/hủy/sửa nhẹ đơn (trước `PICKING`), thanh toán COD/VNPay/MoMo, theo dõi giao hàng, gửi khiếu nại/đổi trả, yêu cầu HĐĐT công ty, đánh giá SP (*verified purchase*), xem điểm & hạng thành viên. |
| 3 | **Nhân viên nhặt & đóng gói (`PICKER`)** | Đúng `assigned_store_id` | Nhận Pick List theo ca, quét barcode SKU & lô FEFO, cân hàng tươi sống, xử lý thiếu hàng/thay thế (`substitution`), tách túi thường/mát/đông lạnh, bàn giao shipper hoặc xác nhận Click & Collect bằng OTP. |
| 4 | **Nhân viên kho (`WAREHOUSE_STAFF`)** | Đúng `assigned_store_id` / `DC` | Lập yêu cầu mua hàng (PR), nhận hàng NCC (GRN) + kiểm QC (nhiệt độ, HSD), nhập lô kho, thực hiện kiểm kê (`stock_take`), xuất/nhận điều chuyển nội bộ, lập phiếu xuất hủy hàng hết hạn/hao hụt, xuất hàng trả NCC (RTV). |
| 5 | **Shipper (`SHIPPER`)** | Đúng chuyến/đơn được gán | Nhận tuyến giao theo khung giờ, cập nhật trạng thái giao, chụp ảnh POD, ghi nhận thu hộ COD thực tế, báo giao thất bại kèm lý do, tạo phiên nộp/đối soát COD cuối ca. |
| 6 | **Quản lý cửa hàng (`STORE_MANAGER`)** | Đúng `assigned_store_id` | Mở/đóng `delivery_slots`, ghi đè giá/trạng thái bán tại chi nhánh, duyệt kiểm kê/hủy hàng/điều chuyển/PR trong hạn mức (Maker–Checker), duyệt đổi trả tại chi nhánh, xác nhận thu tiền mặt COD shipper, xem dashboard chi nhánh. |
| 7 | **Mua hàng & Nhà cung cấp (`PROCUREMENT` / `SUPPLIER`)** | Toàn chuỗi / Đúng `supplier_id` | *Mua hàng:* quản lý NCC, bảng giá nhập & MOQ, duyệt PR → tạo/gửi PO, duyệt RTV. *NCC (email ở V1, portal tùy chọn V2):* xác nhận PO, thông báo lịch giao, xác nhận biên bản RTV & công nợ. |
| 8 | **CSKH (`CS_AGENT`)** | Toàn chuỗi (đọc đơn + ghi ticket) | Tiếp nhận & xử lý ticket khiếu nại theo SLA P1–P3, hỗ trợ hủy/sửa đơn trước `PICKING`, khởi tạo yêu cầu đổi trả/hoàn tiền, cấp voucher đền bù trong hạn mức. |
| 9 | **Kế toán (`ACCOUNTANT`)** | Toàn chuỗi (tài chính) | Đối soát giao dịch cổng thanh toán (T+1), chốt đối soát COD shipper, kiểm tra 3-Way Match & thanh toán công nợ NCC (AP), quản lý phát hành/điều chỉnh HĐĐT, duyệt hoàn tiền COD chuyển khoản, xem sổ bút toán & báo cáo tài chính. |
| 10 | **Marketing & Quản trị (`MARKETING` / `ADMIN`)** | Toàn chuỗi | *Marketing:* CRUD master Catalog, thiết lập khuyến mãi/voucher/flash sale/combo, cấu hình Loyalty. *Admin:* CRUD chi nhánh/kho, phân quyền RBAC, cấu hình động (`system_settings`), tra cứu `audit_logs`, quản trị hệ thống. |

> [!TIP]
> **Giảm tải cho 1 người khi code Phase 1:** Bảng `identity.roles` khởi tạo đủ danh sách trên, nhưng ở giao diện Admin Phase 1 bạn chỉ cần dùng 4 tài khoản test chính (`ADMIN`, `STORE_MANAGER`, `PICKER`, `CUSTOMER`), rồi bổ sung `WAREHOUSE_STAFF`, `SHIPPER`, `ACCOUNTANT`, `CS_AGENT`, `PROCUREMENT` ở Phase 2.

### 1.2 Ma trận phân loại MoSCoW theo từng Phase

| Phase | **Must Have** (Bắt buộc) | **Should Have** (Nên có) | **Could Have** (Làm thêm) | **Won't Have** (Cắt khỏi dự án học) |
|---|---|---|---|---|
| **Phase 1: MVP End-to-End** *(Tuần 1–8)* | Auth RS256 + RBAC cơ bản; Đa chi nhánh + Tỉnh/Xã 2 cấp + `delivery_slots`; Catalog + SKU đa ĐVT + giá chi nhánh; Nhập lô GRN cơ bản + Tồn 2 tầng + FEFO; Giỏ hàng theo store; Checkout (`Idempotency-Key`, snapshot); COD + Mock Gateway IPN; Order State Machine; Pick List + Giao hàng + POD; Next.js Storefront + Picker MVP. | Guest cart + merge; Mailpit email xác nhận/hủy; Job hủy `PENDING_PAYMENT` quá 15p; Job quét lô hết hạn / dưới `min_shelf_life_days`. | Click & Collect OTP; Wishlist. | VNPay thật, PO/công nợ NCC, HĐĐT, Redis, Kafka, Microservices. |
| **Phase 2: Chuẩn Siêu Thị Thực Tế** *(Tuần 9–14)* | Pricing 4 tầng (SP/Voucher đơn/Freeship/Loyalty) + *pro-rata*; Short-pick, Substitution & Partial Refund; VNPay Sandbox IPN; PR → PO → GRN + QC → AP 3-Way Match & RTV; Kiểm kê, Điều chuyển kho, Xuất hủy; Giao lại & Đối soát COD shipper; Đổi trả tươi sống vs đồ khô; HĐĐT (Mock Provider chuẩn NĐ 70/2025 + HĐ điều chỉnh) & COGS; Ticket CSKH SLA; Audit Log; 5 nhóm Báo cáo. | Hàng cân đo `WEIGHT` (dung sai `<= 5%`); Giá theo khung giờ / xả cận date; Combo / BXGY; MoMo Sandbox; Sửa đơn trước `PICKING`. | Split shipment (DC + Store); Supplier Portal; Export Excel/PDF. | Đồng bộ POS quầy thu ngân vật lý; Tự dựng ví điện tử nạp/rút (NĐ 52/2024); API cơ quan thuế thật. |
| **Phase 3: Scale & Event-Driven** *(Tuần 15–18)* | Redis 7 (5 patterns + Flash Sale Lua); Kafka KRaft + Outbox + Idempotent Consumer + Retry/DLT; MinIO S3; Postgres Vietnamese FTS (`unaccent` + `pg_trgm`); Testcontainers concurrency + ArchUnit; OpenTelemetry + Prometheus/Grafana; GitHub Actions CI. | `k6` load test Flash Sale; Tự động gợi ý PR khi chạm `reorder_point`. | Elasticsearch; Web Push Notification. | Multi-region Active-Active; AI Recommendation; Mobile Native App. |
| **Phase 4: Microservices** *(Tuần 19–22+)* | Spring Cloud Gateway + JWKS; Tách `notification-service`; Tách `reporting-service` (CQRS); Tách `catalog-service` (+ Circuit Breaker); Tách `inventory-service` (+ Orchestration Saga). | Tách `payment-service` & `auth-service`; Tracing xuyên Gateway → REST → Kafka. | Kubernetes manifests / Helm. | Multi-tenant; VRP tối ưu lộ trình bản đồ thời gian thực. |
