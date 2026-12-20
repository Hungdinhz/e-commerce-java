# Kế Hoạch Phát Triển Supermarket E-commerce System

> Tài liệu tham khảo cho toàn bộ quá trình xây dựng, từ monolith đến khi đủ chín để tách microservices. Nên cập nhật lại khi phạm vi hoặc quyết định kiến trúc thay đổi.

## 1. Tổng quan

- **Mục tiêu:** xây một hệ thống e-commerce ngành siêu thị đủ phức tạp về nghiệp vụ để làm vật liệu thực hành, sau đó dùng chính hệ thống này để học microservices có ngữ cảnh thật (không phải app demo rỗng nghiệp vụ).
- **Chiến lược:** Monolith First — hoàn thiện đúng nghiệp vụ trong 1 Spring Boot app trước, chỉ tách service khi đã hiểu rõ ranh giới domain.
- **Stack:** Spring Boot 4.1.0 (Java 17+), PostgreSQL (Docker), Redis, Kafka, Next.js (frontend).
- **Trạng thái hiện tại:** đã có entity Product/Category/Unit/Brand/ProductImage, đang làm CRUD, tổ chức package-by-layer trong `com.supermarket.app`.

## 2. Nguyên tắc phát triển

- Làm trọn vẹn 1 module theo chiều dọc (entity → repository → service → controller → test) rồi mới chuyển module khác — tránh dàn trải nhiều thứ dở dang cùng lúc.
- Ưu tiên đúng nghiệp vụ trước, tối ưu hiệu năng (cache, async, event) sau — làm sớm quá khi nghiệp vụ chưa ổn định dễ phải sửa lại.
- Thiết kế mỗi module như thể sau này sẽ tách thành 1 service riêng: hạn chế gọi thẳng repository của module khác, giao tiếp qua service layer (và sau này là API/event).

## 3. Phân tích nghiệp vụ (Domain Analysis)

### 3.1 Vai trò người dùng

- **Khách hàng:** duyệt sản phẩm, đặt hàng, thanh toán, theo dõi đơn, đánh giá sản phẩm.
- **Quản trị viên:** quản lý danh mục/sản phẩm/khuyến mãi, xem báo cáo.
- **Nhân viên kho:** nhập/xuất kho, xác nhận đơn để giao.
- *(Nâng cao, có thể bỏ qua ở V1)* Đối tác vận chuyển.

### 3.2 Các domain nghiệp vụ chính (bounded context)

| Domain | Trách nhiệm | Entity tiêu biểu |
|---|---|---|
| Catalog | Danh mục, sản phẩm | Product, Category, Brand, Unit, ProductImage |
| Identity & Access | Đăng ký/đăng nhập, phân quyền | User, Role |
| Cart & Order | Giỏ hàng, vòng đời đơn hàng | Cart, CartItem, Order, OrderItem |
| Inventory | Tồn kho theo kho/chi nhánh, hạn sử dụng | Warehouse, StockItem, StockMovement |
| Payment | Thanh toán, đối soát | Payment, PaymentMethod |
| Promotion & Loyalty | Khuyến mãi, tích điểm | Voucher, PromotionRule, LoyaltyAccount |
| Shipping/Fulfillment | Giao hàng, nhận tại cửa hàng | Shipment, DeliveryAddress |
| Review | Đánh giá sản phẩm | Review |
| Notification | Thông báo email/SMS | NotificationLog |

### 3.3 Đặc thù nghiệp vụ ngành siêu thị

Khác với e-commerce tổng quát, siêu thị có vài đặc thù nên tính trước để không phải đập đi làm lại:

- **Đơn vị tính đa dạng:** cùng 1 sản phẩm bán theo kg/gói/thùng/lốc — Unit entity đã có là đúng hướng, cần thêm hệ số quy đổi giữa các unit của cùng sản phẩm.
- **Hạn sử dụng:** đặc biệt với thực phẩm tươi sống, ảnh hưởng cách xuất kho (ưu tiên xuất hàng cận hạn trước — FEFO) và cảnh báo cận date.
- **Giá theo bậc số lượng / combo:** mua nhiều rẻ hơn, mua kèm giảm giá.
- **Nhiều chi nhánh/kho:** tồn kho phải tính theo từng kho, không phải 1 con số tổng duy nhất.
- **Nhận hàng tại cửa hàng (click & collect):** phổ biến khi đã có sẵn hệ thống cửa hàng vật lý — có thể để giai đoạn sau.
- **Tích điểm thành viên:** rất phổ biến ở siêu thị Việt Nam, đáng đưa vào Promotion module.

### 3.4 Luồng nghiệp vụ mua hàng cốt lõi

```mermaid
flowchart LR
    A[Duyệt sản phẩm] --> B[Thêm giỏ hàng]
    B --> C[Checkout]
    C --> D{Áp mã giảm giá?}
    D -->|Có| E[Tính lại tổng tiền]
    D -->|Không| F[Giữ tổng tiền]
    E --> G[Chọn thanh toán]
    F --> G
    G --> H[Xử lý thanh toán]
    H --> I[Trừ tồn kho]
    I --> J[Tạo lệnh giao hàng]
    J --> K[Gửi thông báo xác nhận]
```

Các luồng khác cần thiết kế riêng: nhập/xuất kho, hoàn/hủy đơn (ảnh hưởng ngược lại tồn kho + điểm thành viên), đồng bộ tồn kho khi có nhiều đơn đặt cùng lúc.

## 4. Kiến trúc hệ thống

### 4.1 Giai đoạn Monolith

```mermaid
flowchart TB
    FE[Next.js Frontend] -->|REST API| APP
    subgraph APP["Spring Boot Monolith — com.supermarket.app"]
        direction TB
        M1[Catalog]
        M2[Identity]
        M3[Cart / Order]
        M4[Inventory]
        M5[Payment]
        M6[Promotion]
    end
    APP --> PG[(PostgreSQL)]
    APP --> RD[(Redis)]
    APP -.event bất đồng bộ.-> KF[[Kafka]]
```

Cấu trúc package-by-layer hiện tại (`controller/`, `service/`, `repository/`...) phù hợp ở giai đoạn này. Khi mỗi layer có 15-20 file trở lên, cân nhắc gom nhóm theo domain ngay trong layer đó (`service/catalog/`, `service/order/`...) để dễ đọc và dễ tách service sau mà không phải đảo cấu trúc.

### 4.2 Vai trò Redis

- Cache danh sách/chi tiết sản phẩm, danh mục (đọc nhiều — ghi ít).
- Lưu giỏ hàng tạm cho khách chưa đăng nhập.
- Rate limiting cho các API public.

### 4.3 Vai trò Kafka

- Tách side-effect ra khỏi luồng chính: đơn tạo xong → publish `order.created` → consumer khác lo trừ kho async, gửi email, cộng điểm.
- Là nền cho việc tách microservices sau này — khi tách, chỉ cần đổi consumer/producer từ "cùng process" sang "khác service", không phải thiết kế lại luồng giao tiếp.

### 4.4 Lưu ý kỹ thuật Spring Boot 4.x

Stack hiện tại ghi Spring Boot 4.1.0 — vài điểm khác 3.x đáng nắm trước khi đi sâu:

- Nền tảng chuyển sang Spring Framework 7 và Jakarta EE 11, yêu cầu container hỗ trợ Servlet 6.1+; Java 17 vẫn là baseline tối thiểu nên không cần đổi JDK, Java 25 được hỗ trợ đầy đủ nếu muốn nâng cấp dần.
- Auto-configuration được module hóa nhỏ hơn nhiều — khai báo đúng starter cần dùng (web, data-jpa, security, validation...) thì chỉ nhận cấu hình liên quan, không kéo theo cấu hình dư thừa như trước.
- Jackson 3 trở thành JSON mapper mặc định, đổi một số default khi serialize (định dạng ngày, thứ tự field) — nên viết test cho JSON response sớm để tránh vỡ ngầm khi nâng cấp version.
- API Versioning có sẵn qua thuộc tính `version` trên `@RequestMapping`/`@GetMapping` thay vì tự hardcode `/v1/` trong path — đáng cân nhắc dùng ngay từ Phase 2 nếu định public API cho frontend lâu dài.

*Tham khảo: Spring Boot 4.0 Release Notes (spring.io), Baeldung – "Spring Boot 4 & Spring Framework 7", Java Code Geeks – "Spring Boot 4 vs. 3".*

### 4.5 Định hướng tách Microservices (giai đoạn sau)

| Bounded context | Service tương lai | Ghi chú |
|---|---|---|
| Notification | notification-service | Consumer thuần túy — tách dễ nhất, nên làm trước |
| Catalog | catalog-service | Ít phụ thuộc module khác |
| Identity & Access | auth-service | Cần cho mọi service khác (JWT issuer) |
| Cart & Order | order-service | Trung tâm hệ thống, phụ thuộc catalog + inventory |
| Inventory | inventory-service | Giao tiếp order qua event Kafka |
| Payment | payment-service | Cách ly riêng vì lý do bảo mật |
| Promotion | promotion-service | Có thể gộp vào order-service ban đầu, tách sau |

Không cần tách hết một lần — tách dần từ service ít phụ thuộc nhất trước.

## 5. Lộ trình phát triển theo Phase

| Phase | Module | Trạng thái |
|---|---|---|
| 0 | Khởi tạo dự án, cấu hình DB | ✅ Đã xong |
| 1 | Catalog | 🔄 Đang làm |
| 2 | Identity & Access | ⬜ Chưa bắt đầu |
| 3 | Cart & Order | ⬜ |
| 4 | Inventory | ⬜ |
| 5 | Payment | ⬜ |
| 6 | Promotion & Loyalty | ⬜ |
| 7 | Shipping/Fulfillment | ⬜ |
| 8 | Review & Rating | ⬜ |
| 9 | Redis caching | ⬜ |
| 10 | Kafka event-driven | ⬜ |
| 11 | Testing + CI/CD + Docker Compose | ⬜ |
| 12 | Tích hợp Next.js frontend | ⬜ |
| 13 | *(Nâng cao)* Tách microservices | ⬜ |

### Phase 1 — Catalog *(đang làm, việc còn thiếu)*

- Pagination + filter theo category/brand/khoảng giá.
- Validation cho DTO (Bean Validation).
- Upload/quản lý ProductImage (storage local trước, S3-compatible sau).
- Search cơ bản theo tên (full-text/Elasticsearch để dành cho sau).

### Phase 2 — Identity & Access

- **Nghiệp vụ:** đăng ký, đăng nhập, quên mật khẩu, phân quyền Customer/Admin/Warehouse staff.
- **Entity/API:** User, Role, RefreshToken; `POST /auth/register`, `/auth/login`, `/auth/refresh`.
- **Kỹ thuật:** Spring Security + JWT (access + refresh token), mã hóa mật khẩu BCrypt, `@PreAuthorize` theo role.

### Phase 3 — Cart & Order

- **Nghiệp vụ:** giỏ hàng theo user (và theo session cho khách vãng lai), tạo đơn từ giỏ, vòng đời đơn `PENDING → CONFIRMED → PROCESSING → SHIPPED → DELIVERED / CANCELLED`, kiểm tra tồn kho trước khi cho đặt.
- **Entity/API:** Cart, CartItem, Order, OrderItem, OrderStatusHistory; `POST /cart/items`, `POST /orders`, `GET /orders/{id}`.
- **Kỹ thuật:** snapshot giá vào OrderItem tại thời điểm đặt (đổi giá sau không ảnh hưởng đơn cũ); dùng transaction khi vừa trừ tồn kho vừa tạo đơn.

### Phase 4 — Inventory

- **Nghiệp vụ:** nhập/xuất kho, kiểm kho, cảnh báo tồn thấp hoặc cận hạn sử dụng.
- **Entity/API:** Warehouse, StockItem (product + warehouse + số lượng + lô/hạn sử dụng), StockMovement.
- **Kỹ thuật:** optimistic lock (hoặc pessimistic nếu cần chắc chắn hơn) khi trừ tồn kho để tránh oversell lúc nhiều đơn cùng lúc. Nên làm sớm vì Order phụ thuộc trực tiếp — đừng để dồn xuống cuối.

### Phase 5 — Payment

- **Nghiệp vụ:** chọn phương thức thanh toán (COD, chuyển khoản, ví điện tử), đối soát trạng thái thanh toán với đơn hàng.
- **Entity/API:** Payment, PaymentMethod; `POST /payments`, endpoint webhook nhận callback từ cổng thanh toán.
- **Kỹ thuật:** bắt đầu với COD + mock gateway để không phụ thuộc bên thứ ba khi học nghiệp vụ; sau đó tích hợp sandbox thật (VNPay/Momo, hoặc Stripe) để thực hành webhook và idempotency.

### Phase 6 — Promotion & Loyalty

- **Nghiệp vụ:** voucher theo % hoặc số tiền cố định, điều kiện áp dụng (đơn tối thiểu, danh mục cụ thể), tích điểm sau khi đơn hoàn tất, đổi điểm lấy voucher.
- **Entity/API:** Voucher, PromotionRule, LoyaltyAccount, LoyaltyTransaction.
- **Kỹ thuật:** validate điều kiện voucher ở service riêng, tránh để logic khuyến mãi lẫn vào OrderService làm phình to.

### Phase 7 — Shipping/Fulfillment

- **Nghiệp vụ:** chọn nhận hàng (giao tận nơi / nhận tại cửa hàng), tính phí ship, theo dõi trạng thái giao hàng.
- **Entity/API:** Shipment, DeliveryAddress, ShippingFeeRule.
- **Kỹ thuật:** có thể mock đơn vị vận chuyển ở giai đoạn học, tập trung vào state machine của trạng thái giao hàng.

### Phase 8 — Review & Rating

- **Nghiệp vụ:** chỉ cho đánh giá nếu có đơn `DELIVERED` chứa sản phẩm đó (verified purchase), hiển thị điểm trung bình ở Catalog.
- **Entity/API:** Review; `POST /products/{id}/reviews`.
- **Kỹ thuật:** cân nhắc denormalize điểm trung bình vào Product để tránh tính lại mỗi lần load trang sản phẩm.

### Phase 9 — Redis caching

- Cache-aside pattern cho API đọc nhiều (sản phẩm, danh mục), TTL hợp lý, invalidate khi Admin cập nhật sản phẩm/giá.
- Cache giỏ hàng khách chưa đăng nhập theo session.

### Phase 10 — Kafka event-driven

- `order.created` → trừ kho async + gửi email xác nhận + cộng điểm; `payment.completed` → cập nhật trạng thái đơn.
- Thiết kế event payload rõ ràng, có version; cân nhắc outbox pattern để tránh mất event khi transaction fail giữa DB write và publish event.

### Phase 11 — Testing, CI/CD, Docker Compose hoàn chỉnh

- Integration test cho các luồng chính (đặt hàng, thanh toán, trừ kho) bằng JUnit + Testcontainers (Postgres, Kafka thật thay vì mock).
- CI cơ bản (GitHub Actions), `docker-compose.yml` gộp đủ Postgres + Redis + Kafka + app.

### Phase 12 — Tích hợp Next.js frontend

- Gọi API từ Next.js, SSR cho trang sản phẩm (tốt cho SEO), quản lý JWT phía client.
- Cân nhắc có cần tầng BFF (Backend for Frontend) riêng hay gọi thẳng monolith.

### Phase 13 *(nâng cao)* — Tách Microservices

- Chỉ bắt đầu sau khi monolith chạy ổn định hết nghiệp vụ chính.
- Tách theo thứ tự ít phụ thuộc nhất trước: Notification → Catalog → các service còn lại.
- Cần thêm: API Gateway, Service Discovery (Eureka/Consul), Config Server, Distributed Tracing (đã có sẵn nền OpenTelemetry từ Spring Boot 4 observability).

## 6. Phạm vi KHÔNG làm ở V1

Để tránh scope creep khi đây là project học:

- Đa ngôn ngữ / đa tiền tệ.
- Ứng dụng mobile riêng.
- Gợi ý sản phẩm bằng AI/ML.
- Multi-tenant (nhiều siêu thị dùng chung 1 hệ thống).

## 7. Rủi ro thường gặp

- Tách microservices quá sớm khi chưa hiểu rõ ranh giới domain → rework nhiều, tốn thời gian hơn là học được thêm.
- Dồn Inventory xuống làm cuối — nên làm ngay sau Catalog vì Order phụ thuộc trực tiếp vào nó.
- Bỏ qua test vì "chỉ là project học" — sẽ trả giá đúng lúc refactor sang microservices, khi cần chắc chắn hành vi cũ không đổi.

## 8. Bước tiếp theo ngay bây giờ

- Hoàn thiện phần còn thiếu của Phase 1 (Catalog): pagination, filter, validation DTO.
- Thiết kế entity User/Role trước khi bắt đầu Phase 3, vì Order cần liên kết đến User.
- Mở rộng `docker-compose.yml` thêm service Redis (Kafka để dành đến Phase 9-10).
