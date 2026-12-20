# 02 — Nghiệp Vụ: Thanh Toán, Đơn Hàng, Chi Nhánh & Giao Hàng

> Tài liệu đặc tả chi tiết **Module 2.4 (`payment`)**, **Module 2.5 (`ordering`)**, và **Module 2.8 (`store` + `fulfillment`)** gồm quy tắc thực tế siêu thị Việt Nam, Order State Machine, VNPay/MoMo IPN, Short-pick/lệch cân và Đối soát COD shipper.

---

## 2.4 Thanh toán (`payment`)

### Mục tiêu & Phạm vi
Quản lý toàn bộ luồng thanh toán đa phương thức chuẩn thị trường Việt Nam (`COD`, `MOCK_ONLINE` ở Phase 1, `VNPAY` Sandbox ở Phase 2, `MOMO` mở rộng), tách biệt trạng thái thanh toán với trạng thái đơn hàng, đảm bảo **idempotency tuyệt đối**, xử lý hoàn tiền toàn phần/một phần và đối soát tài chính T+1 với cổng thanh toán.

### Use case chính
1. Khởi tạo thanh toán thông qua Strategy `PaymentGatewayAdapter` (`CodAdapter`, `MockOnlineAdapter`, `VnPayAdapter`, `MoMoAdapter`).
2. Tiếp nhận **IPN Webhook** server-to-server, lưu raw audit log, xác thực chữ ký HMAC và đối chiếu số tiền.
3. Tạo & theo dõi lệnh hoàn tiền toàn phần/một phần (`refunds`) khi hủy đơn, short-pick, lệch cân tươi sống hoặc duyệt trả hàng.
4. Kế toán nhập file đối soát T+1 từ VNPay/MoMo (`payment_reconciliations`) để tự phát hiện lệch số tiền, giao dịch mồ côi hoặc hoàn tiền treo.

### Quy tắc nghiệp vụ
- `BR-PAY-01` **Tuân thủ pháp lý ví điện tử (Nghị định 52/2024/NĐ-CP):** Có hiệu lực từ `01/07/2024`, việc cung ứng dịch vụ ví điện tử (nạp/rút/chuyển tiền) đòi hỏi giấy phép Trung gian thanh toán của NHNN và bắt buộc liên kết tài khoản/thẻ ngân hàng chính chủ (*Nguồn: Nghị định 52/2024/NĐ-CP, chinhphu.vn*). Do đó siêu thị **chỉ tích hợp ví điện tử bên thứ ba (MoMo, VNPay)** và **không tự xây ví nạp/rút tiền mặt**; hoàn tiền luôn trả về phương thức thanh toán gốc (hoặc chuyển khoản ngân hàng cho đơn COD).
- `BR-PAY-02` **Chỉ IPN Webhook chốt thanh toán:** `ReturnUrl` trên trình duyệt Next.js chỉ hiển thị trạng thái (và poll `GET /orders/{code}`); **tuyệt đối không** cập nhật `PAID` từ query string trình duyệt.
- `BR-PAY-03` **5 bước bắt buộc xử lý IPN:** (1) Lưu raw payload vào `payment_webhook_logs` → (2) Verify HMAC bằng `MessageDigest.isEqual` (constant-time) → (3) Lock `payments` theo `merchant_txn_ref FOR UPDATE` → (4) Kiểm tra idempotency (`provider_txn_id` đã xử lý hoặc `status == SUCCEEDED` → trả `"00"` ngay) → (5) So khớp `webhookAmount == payment.amount`.
- `BR-PAY-04` **Giới hạn tổng tiền hoàn:** `SUM(refunds.amount WHERE status IN ('PENDING','PROCESSING','SUCCEEDED')) <= payment.amount`.
- `BR-PAY-05` **Đặc thù VNPay Sandbox (`Phase 2`):** `vnp_Amount = amountVnd * 100`; `vnp_CreateDate`/`vnp_ExpireDate` định dạng `yyyyMMddHHmmss` (`GMT+7`); sort tham số alphabet (`TreeMap`), URL-encode `US_ASCII` trước khi ký **HMAC-SHA512** bằng `vnp_HashSecret`; kiểm tra cả `vnp_ResponseCode == "00"` và `vnp_TransactionStatus == "00"`; phản hồi JSON `{"RspCode":"00","Message":"Confirm Success"}`.

### Edge cases thực tế
- **Late Payment Race Condition:** Khách thanh toán thành công ở giây thứ 901 đúng lúc job 15 phút vừa hủy đơn và nhả kho → vẫn ghi `payment = SUCCEEDED`, **không** hồi sinh đơn, lập tức tạo `refunds` (`reason_code = LATE_PAYMENT_AFTER_EXPIRY`, `idempotency_ref = "LATE:" + paymentId`) và gửi thông báo xin lỗi cho khách + kế toán.
- **Webhook bắn trùng nhiều lần:** Trả `"00"` idempotent, ghi `processing_status = IGNORED_DUPLICATE`.
- **Hoàn tiền nhiều đợt trên cùng 1 đơn:** Lần 1 hoàn short-pick `25.000đ`, lần 2 khách khiếu nại hàng tươi hỏng hoàn thêm `60.000đ` — mỗi đợt có `idempotency_ref` riêng biệt.

### State Machine
- `Payment`: `INITIATED → SUCCEEDED / FAILED / EXPIRED`
- `Refund`: `PENDING → PROCESSING → SUCCEEDED / FAILED` *(nếu `FAILED`, cho phép retry hoặc chuyển Kế toán chi thủ công)*

### Dữ liệu cốt lõi (Schema `payment`)
```sql
CREATE TABLE payment.payments (
    id               UUID PRIMARY KEY,
    order_id         UUID           NOT NULL,
    merchant_txn_ref VARCHAR(64)    NOT NULL UNIQUE,
    provider         VARCHAR(20)    NOT NULL CHECK (provider IN ('COD','MOCK_ONLINE','VNPAY','MOMO')),
    provider_txn_id  VARCHAR(100)   NULL UNIQUE,
    amount           NUMERIC(12, 2) NOT NULL CHECK (amount >= 0),
    currency         CHAR(3)        NOT NULL DEFAULT 'VND',
    status           VARCHAR(20)    NOT NULL, -- INITIATED, SUCCEEDED, FAILED, EXPIRED
    failure_code     VARCHAR(40)    NULL,
    paid_at          TIMESTAMPTZ    NULL,
    expires_at       TIMESTAMPTZ    NULL,
    created_at       TIMESTAMPTZ    NOT NULL DEFAULT NOW()
);

CREATE TABLE payment.payment_webhook_logs (
    id                UUID PRIMARY KEY,
    provider          VARCHAR(20)  NOT NULL,
    merchant_txn_ref  VARCHAR(64)  NULL,
    provider_txn_id   VARCHAR(100) NULL,
    raw_payload       TEXT         NOT NULL,
    signature_header  VARCHAR(256) NULL,
    signature_valid   BOOLEAN      NOT NULL,
    processing_status VARCHAR(25)  NOT NULL, -- RECEIVED, PROCESSED, IGNORED_DUPLICATE, REJECTED
    error_message     VARCHAR(400) NULL,
    received_at       TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

CREATE TABLE payment.refunds (
    id                 UUID PRIMARY KEY,
    refund_code        VARCHAR(40)    NOT NULL UNIQUE,
    payment_id         UUID           NULL REFERENCES payment.payments(id), -- NULL neu hoan CK cho don COD
    order_id           UUID           NOT NULL,
    amount             NUMERIC(12, 2) NOT NULL CHECK (amount > 0),
    refund_channel     VARCHAR(25)    NOT NULL, -- ORIGINAL_GATEWAY, BANK_TRANSFER, STORE_VOUCHER
    bank_info_json     JSONB          NULL,     -- Cho don COD hoan chuyen khoan
    reason_code        VARCHAR(40)    NOT NULL, -- ORDER_CANCELLED, SHORT_PICK_OR_WEIGHT_DIFF, RETURN_APPROVED, LATE_PAYMENT_AFTER_EXPIRY
    reason_note        VARCHAR(400),
    status             VARCHAR(20)    NOT NULL, -- PENDING, PROCESSING, SUCCEEDED, FAILED
    provider_refund_id VARCHAR(100)   NULL,
    idempotency_ref    VARCHAR(120)   NOT NULL UNIQUE,
    processed_by       UUID           NULL,
    processed_at       TIMESTAMPTZ    NULL,
    created_at         TIMESTAMPTZ    NOT NULL DEFAULT NOW()
);

CREATE TABLE payment.payment_reconciliations (
    id               UUID PRIMARY KEY,
    provider         VARCHAR(20)    NOT NULL,
    settlement_date  DATE           NOT NULL,
    file_url         VARCHAR(500)   NOT NULL,
    total_provider_tx INT           NOT NULL DEFAULT 0,
    total_matched    INT            NOT NULL DEFAULT 0,
    total_mismatched INT            NOT NULL DEFAULT 0,
    status           VARCHAR(20)    NOT NULL DEFAULT 'PROCESSING', -- PROCESSING, COMPLETED, HAS_DISCREPANCY
    created_by       UUID           NOT NULL,
    created_at       TIMESTAMPTZ    NOT NULL DEFAULT NOW(),
    UNIQUE (provider, settlement_date)
);
```

---

## 2.5 Đơn hàng (`ordering`)

### Mục tiêu & Phạm vi
Điều phối trọn vòng đời đơn hàng siêu thị từ lúc Checkout (`Idempotency-Key`), chụp ảnh bất biến toàn bộ dữ liệu sản phẩm/giá/VAT/khuyến mãi, quản lý hủy đơn, sửa đơn trước khi nhặt, xử lý thiếu hàng/thay thế (`substitution`), tất toán cân nặng thực tế và hỗ trợ đơn giao một phần (*split shipment* ở mức mở rộng).

### Use case chính
1. Tạo đơn từ giỏ hàng (`POST /api/v1/orders` bắt buộc header `Idempotency-Key`).
2. Khách xem lịch sử đơn, chi tiết từng dòng hàng và timeline trạng thái (`order_status_history`).
3. Hủy đơn hàng (khách tự hủy trước `PICKING`, hệ thống tự hủy đơn `PENDING_PAYMENT` quá 15 phút, hoặc cửa hàng hủy khi hết hàng).
4. Sửa đơn trước `PICKING` (`order_amendments`: đổi SĐT/địa chỉ trong cùng vùng chi nhánh hoặc dời sang `delivery_slot` khác còn trống).
5. Tất toán đơn sau đóng gói (`PACKED`): tính lại `actual_final_amount` theo `picked_qty` thực tế và sinh `partial refund` nếu khách prepaid thừa tiền.

### Quy tắc nghiệp vụ
- `BR-ORD-01` **Idempotency Checkout:** Lưu `(user_id, idem_key, request_hash)` vào `ordering.idempotency_keys`. Gửi lại cùng key + cùng `request_hash` → trả lại đúng JSON cũ; cùng key + khác `request_hash` → `409 ORD_IDEMPOTENCY_CONFLICT`.
- `BR-ORD-02` **Snapshot bất biến:** Lưu cứng tên SP, SKU, barcode, ĐVT, `conversion_factor`, `storage_type`, `sale_type`, `vat_rate`, đơn giá, giảm giá từng tầng, `allocated_discount_amount`, địa chỉ (`JSONB`) và khung giờ (`JSONB`).
- `BR-ORD-03` **Chính sách thay thế (`substitution_policy`):**
  - `REMOVE_ITEM`: bỏ món thiếu, tất toán giảm tiền.
  - `CALL_ME`: Picker/CSKH gọi khách tối đa 5 phút; nếu khách đồng ý đổi món thay thế, ghi `substituted_sku_id`; nếu không nghe máy chuyển sang bỏ món.
  - `ALLOW_SIMILAR`: Picker chủ động chọn SKU tương đương cùng nhóm, giá không vượt quá giá gốc (hoặc `+10%` tối đa và **không thu thêm** với đơn online prepaid).
- `BR-ORD-04` **Tất toán lệch cân hàng `WEIGHT` & Short-pick:**
  ```text
  FUNCTION settlePackedOrder(order, items[]):
    actualGoodsTotal = 0
    FOR each it IN items:
      unitNet = it.line_final_amount / it.ordered_qty
      it.actual_line_amount = ROUND_VND(unitNet * it.picked_qty)
      actualGoodsTotal += it.actual_line_amount

    netShipping = order.shipping_fee - order.shipping_discount
    rawActualTotal = actualGoodsTotal + netShipping

    IF order.payment_method != COD AND order.payment_status == PAID:
      IF rawActualTotal < order.final_amount:
        order.actual_final_amount = rawActualTotal
        PaymentFacade.createRefund(order.id, order.final_amount - rawActualTotal, "SHORT_PICK_OR_WEIGHT_DIFF")
      ELSE:
        // Can thua nhe trong dung sai <= 5%: sieu thi hap thu, KHONG thu them don prepaid
        order.actual_final_amount = order.final_amount
    ELSE:
      order.actual_final_amount = rawActualTotal // COD thu dung so thuc te
  ```
- `BR-ORD-05` **Tự chốt `COMPLETED`:** Job quét đơn `DELIVERED` quá **24 giờ** không có `return_requests` đang mở → chuyển `COMPLETED` và bắn `OrderCompletedEvent` cộng điểm Loyalty.

### State Machine (`Order.status`)
```mermaid
stateDiagram-v2
    [*] --> PENDING_PAYMENT: Checkout online
    [*] --> PLACED: Checkout COD
    PENDING_PAYMENT --> CONFIRMED: Payment IPN SUCCEEDED
    PENDING_PAYMENT --> CANCELLED: Het 15p / Khach huy / Payment FAILED
    PLACED --> CONFIRMED: Cua hang / He thong xac nhan
    PLACED --> CANCELLED: Khach huy / Cua hang huy
    CONFIRMED --> PICKING: Picker nhan Pick List
    CONFIRMED --> CANCELLED: Khach huy kip luc / Het hang
    PICKING --> PACKED: Quet xong FEFO va dong tui
    PICKING --> CANCELLED: Het toan bo mon luc nhat
    PACKED --> READY_FOR_PICKUP: Don Click and Collect
    PACKED --> OUT_FOR_DELIVERY: Ban giao shipper
    PACKED --> PARTIALLY_DELIVERED: Giao truoc 1 van don (split shipment)
    PARTIALLY_DELIVERED --> DELIVERED: Giao xong van don con lai
    READY_FOR_PICKUP --> DELIVERED: Khach nhan tai quay (OTP)
    OUT_FOR_DELIVERY --> DELIVERED: Giao thanh cong (anh POD)
    OUT_FOR_DELIVERY --> DELIVERY_FAILED: Khong lien lac duoc / Tu choi
    DELIVERY_FAILED --> OUT_FOR_DELIVERY: Giao lai theo chinh sach nhiet do
    DELIVERY_FAILED --> CANCELLED: Nhap lai do kho / Huy do tuoi
    DELIVERED --> COMPLETED: Khach xac nhan hoac sau 24h
    DELIVERED --> RETURN_REQUESTED: Mo yeu cau doi tra
    RETURN_REQUESTED --> PARTIALLY_REFUNDED: Hoan tien 1 phan
    RETURN_REQUESTED --> RETURNED: Tra toan bo va hoan tien
```

### Dữ liệu cốt lõi (Schema `ordering`)
```sql
CREATE TABLE ordering.orders (
    id                      UUID PRIMARY KEY,
    order_code              VARCHAR(32)    NOT NULL UNIQUE, -- ORD-20261220-000142
    user_id                 UUID           NOT NULL,
    store_id                UUID           NOT NULL,
    delivery_slot_id        UUID           NOT NULL,
    fulfillment_type        VARCHAR(20)    NOT NULL CHECK (fulfillment_type IN ('HOME_DELIVERY','CLICK_AND_COLLECT')),
    status                  VARCHAR(30)    NOT NULL,
    payment_method          VARCHAR(20)    NOT NULL,
    payment_status          VARCHAR(25)    NOT NULL,
    substitution_policy     VARCHAR(20)    NOT NULL,
    subtotal_amount         NUMERIC(12, 2) NOT NULL,
    item_discount_amount    NUMERIC(12, 2) NOT NULL DEFAULT 0,
    order_voucher_code      VARCHAR(40)    NULL,
    order_voucher_discount  NUMERIC(12, 2) NOT NULL DEFAULT 0,
    shipping_fee            NUMERIC(12, 2) NOT NULL DEFAULT 0,
    shipping_voucher_code   VARCHAR(40)    NULL,
    shipping_discount       NUMERIC(12, 2) NOT NULL DEFAULT 0,
    loyalty_points_used     BIGINT         NOT NULL DEFAULT 0,
    loyalty_discount_amount NUMERIC(12, 2) NOT NULL DEFAULT 0,
    final_amount            NUMERIC(12, 2) NOT NULL CHECK (final_amount >= 0),
    actual_final_amount     NUMERIC(12, 2) NULL,
    shipping_address_json   JSONB          NOT NULL,
    slot_snapshot_json      JSONB          NOT NULL,
    buyer_tax_info_json     JSONB          NULL,            -- MST/Ten cong ty neu yeu cau HDDT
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
    is_gift                   BOOLEAN        NOT NULL DEFAULT FALSE,
    sku_code_snapshot         VARCHAR(60)    NOT NULL,
    barcode_snapshot          VARCHAR(32)    NULL,
    product_name_snapshot     VARCHAR(255)   NOT NULL,
    unit_name_snapshot        VARCHAR(50)    NOT NULL,
    storage_type_snapshot     VARCHAR(20)    NOT NULL,
    sale_type_snapshot        VARCHAR(20)    NOT NULL,
    vat_rate_snapshot         NUMERIC(4, 2)  NOT NULL,
    conversion_factor         NUMERIC(10, 3) NOT NULL,
    unit_price                NUMERIC(12, 2) NOT NULL,
    ordered_qty               NUMERIC(10, 3) NOT NULL,
    picked_qty                NUMERIC(10, 3) NULL,
    item_discount_amount      NUMERIC(12, 2) NOT NULL DEFAULT 0,
    allocated_discount_amount NUMERIC(12, 2) NOT NULL DEFAULT 0,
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

CREATE TABLE ordering.order_amendments (
    id            UUID PRIMARY KEY,
    order_id      UUID         NOT NULL REFERENCES ordering.orders(id),
    field_changed VARCHAR(50)  NOT NULL, -- ADDRESS, DELIVERY_SLOT, ITEM_SUBSTITUTION
    before_json   JSONB        NOT NULL,
    after_json    JSONB        NOT NULL,
    reason        VARCHAR(300) NOT NULL,
    amended_by    UUID         NOT NULL,
    created_at    TIMESTAMPTZ  NOT NULL DEFAULT NOW()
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

---

## 2.8 Chi nhánh (`store`) & Giao hàng (`fulfillment`)

### Mục tiêu & Phạm vi
Quản lý mạng lưới siêu thị/kho trung tâm, vùng phục vụ theo địa chỉ 2 cấp Việt Nam, khung giờ giao có giới hạn năng lực (`delivery_slots`), quy trình nhặt hàng FEFO & đóng gói chuỗi lạnh tại cửa hàng (`pick_lists`), phân tuyến/gán shipper (`delivery_routes`, `shipments`), xử lý giao thất bại/giao lại theo nhóm hàng và **đối soát tiền thu hộ COD với shipper (`cod_remittances`)**.

### Quy tắc nghiệp vụ
- `BR-FUL-01` **Khóa slot giao hàng nguyên tử:**
  ```sql
  UPDATE store.delivery_slots
  SET booked_orders = booked_orders + 1,
      status = CASE WHEN booked_orders + 1 >= max_orders THEN 'FULL' ELSE status END
  WHERE id = :slotId AND store_id = :storeId
    AND status = 'OPEN' AND cutoff_at > NOW() AND booked_orders < max_orders;
  ```
- `BR-FUL-02` **Thứ tự nhặt bảo vệ chuỗi lạnh:** Pick List sắp theo `AMBIENT → CHILLED → FRESH → FROZEN` để hàng đông lạnh luôn được nhặt sau cùng trước khi niêm phong túi giữ nhiệt.
- `BR-FUL-03` **Quy tắc giao lại theo nhóm bảo quản:** Đơn có `FRESH` / `CHILLED` / `FROZEN` **không giữ qua đêm** giao lại ngày hôm sau (tối đa giao lại 1 lần trong cùng buổi nếu đảm bảo lạnh; quá hạn thì hủy & xử lý hủy hàng hỏng). Đơn thuần `AMBIENT` cho phép giao lại tối đa **2 lần** trong 48h.
- `BR-FUL-04` **Bắt buộc bằng chứng giao hàng (POD):** Không cho chuyển `DELIVERED` nếu thiếu `proof_of_delivery_url` (hoặc `otp_verified = true` với Click & Collect).
- `BR-FUL-05` **Đối soát COD & trần giữ tiền Shipper:** Tổng `cod_collected_amount` chưa đối soát của 1 shipper không vượt quá trần cấu hình (vd `5.000.000 VND`); vượt trần → khóa gán thêm đơn COD mới cho đến khi lập `cod_remittances` và được Quản lý/Kế toán xác nhận `CONFIRMED`.

### Dữ liệu cốt lõi (Schemas `store` & `fulfillment`)
```sql
-- Schema: store
CREATE TABLE store.stores (
    id            UUID PRIMARY KEY,
    code          VARCHAR(30)   NOT NULL UNIQUE, -- HCM-Q1-001, DC-HCM-01
    store_type    VARCHAR(20)   NOT NULL DEFAULT 'STORE' CHECK (store_type IN ('STORE','DC')),
    name          VARCHAR(150)  NOT NULL,
    phone         VARCHAR(20)   NOT NULL,
    province_code VARCHAR(20)   NOT NULL,
    ward_code     VARCHAR(20)   NOT NULL,
    street_line   VARCHAR(255)  NOT NULL,
    latitude      NUMERIC(9, 6),
    longitude     NUMERIC(9, 6),
    open_time     TIME          NOT NULL DEFAULT '07:00',
    close_time    TIME          NOT NULL DEFAULT '22:00',
    status        VARCHAR(25)   NOT NULL DEFAULT 'ACTIVE',
    created_at    TIMESTAMPTZ   NOT NULL DEFAULT NOW()
);

CREATE TABLE store.store_service_areas (
    id                   UUID PRIMARY KEY,
    store_id             UUID           NOT NULL REFERENCES store.stores(id),
    province_code        VARCHAR(20)    NOT NULL,
    ward_code            VARCHAR(20)    NOT NULL,
    priority             INT            NOT NULL DEFAULT 1,
    base_shipping_fee    NUMERIC(12, 2) NOT NULL DEFAULT 15000,
    cold_chain_surcharge NUMERIC(12, 2) NOT NULL DEFAULT 5000,
    heavy_surcharge_per_5kg NUMERIC(12, 2) NOT NULL DEFAULT 10000,
    free_shipping_min    NUMERIC(12, 2) NOT NULL DEFAULT 300000,
    estimated_minutes    INT            NOT NULL DEFAULT 120,
    UNIQUE (store_id, province_code, ward_code)
);

CREATE TABLE store.delivery_slots (
    id               UUID PRIMARY KEY,
    store_id         UUID           NOT NULL REFERENCES store.stores(id),
    fulfillment_type VARCHAR(20)    NOT NULL DEFAULT 'HOME_DELIVERY',
    slot_date        DATE           NOT NULL,
    start_time       TIME           NOT NULL,
    end_time         TIME           NOT NULL,
    cutoff_at        TIMESTAMPTZ    NOT NULL,
    max_orders       INT            NOT NULL CHECK (max_orders > 0),
    booked_orders    INT            NOT NULL DEFAULT 0 CHECK (booked_orders >= 0 AND booked_orders <= max_orders),
    extra_fee        NUMERIC(12, 2) NOT NULL DEFAULT 0,
    status           VARCHAR(20)    NOT NULL DEFAULT 'OPEN',
    UNIQUE (store_id, fulfillment_type, slot_date, start_time, end_time)
);

-- Schema: fulfillment
CREATE TABLE fulfillment.pick_lists (
    id                 UUID PRIMARY KEY,
    pick_code          VARCHAR(40) NOT NULL UNIQUE,
    order_id           UUID        NOT NULL UNIQUE,
    store_id           UUID        NOT NULL,
    assigned_picker_id UUID        NULL,
    status             VARCHAR(20) NOT NULL DEFAULT 'OPEN', -- OPEN, IN_PROGRESS, COMPLETED, CANCELLED
    ambient_bags       INT         NOT NULL DEFAULT 0,
    chilled_bags       INT         NOT NULL DEFAULT 0,
    frozen_bags        INT         NOT NULL DEFAULT 0,
    started_at         TIMESTAMPTZ NULL,
    completed_at       TIMESTAMPTZ NULL,
    created_at         TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE fulfillment.pick_list_items (
    id                     UUID PRIMARY KEY,
    pick_list_id           UUID           NOT NULL REFERENCES fulfillment.pick_lists(id) ON DELETE CASCADE,
    order_item_id          UUID           NOT NULL,
    product_id             UUID           NOT NULL,
    sku_id                 UUID           NOT NULL,
    storage_type           VARCHAR(20)    NOT NULL,
    aisle_location         VARCHAR(40),
    ordered_qty            NUMERIC(10, 3) NOT NULL,
    picked_qty             NUMERIC(10, 3) NULL,
    suggested_batches_json JSONB          NULL,
    picked_batches_json    JSONB          NULL, -- [{batchId, batchCode, expDate, qtyBase, overrideReason}]
    status                 VARCHAR(20)    NOT NULL DEFAULT 'PENDING' -- PENDING, PICKED, SHORT_PICKED, SUBSTITUTED
);

CREATE TABLE fulfillment.delivery_routes (
    id          UUID PRIMARY KEY,
    route_code  VARCHAR(40) NOT NULL UNIQUE,
    store_id    UUID        NOT NULL,
    driver_id   UUID        NULL,
    route_date  DATE        NOT NULL,
    slot_window VARCHAR(30) NOT NULL,
    status      VARCHAR(20) NOT NULL DEFAULT 'PLANNED', -- PLANNED, IN_PROGRESS, COMPLETED
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE fulfillment.shipments (
    id                    UUID PRIMARY KEY,
    shipment_code         VARCHAR(40)    NOT NULL UNIQUE,
    order_id              UUID           NOT NULL,
    store_id              UUID           NOT NULL,
    route_id              UUID           NULL REFERENCES fulfillment.delivery_routes(id),
    carrier_type          VARCHAR(20)    NOT NULL DEFAULT 'IN_HOUSE', -- IN_HOUSE, MOCK_3PL
    driver_id             UUID           NULL,
    driver_name           VARCHAR(120),
    driver_phone          VARCHAR(20),
    tracking_code         VARCHAR(80),
    pickup_otp_hash       CHAR(64)       NULL,
    status                VARCHAR(25)    NOT NULL DEFAULT 'READY',
    attempt_count         INT            NOT NULL DEFAULT 0,
    proof_of_delivery_url VARCHAR(500)   NULL,
    cod_amount_to_collect NUMERIC(12, 2) NOT NULL DEFAULT 0,
    cod_collected_amount  NUMERIC(12, 2) NOT NULL DEFAULT 0,
    cod_remitted          BOOLEAN        NOT NULL DEFAULT FALSE,
    delivered_at          TIMESTAMPTZ    NULL,
    created_at            TIMESTAMPTZ    NOT NULL DEFAULT NOW()
);

CREATE TABLE fulfillment.shipment_events (
    id          UUID PRIMARY KEY,
    shipment_id UUID         NOT NULL REFERENCES fulfillment.shipments(id) ON DELETE CASCADE,
    status      VARCHAR(25)  NOT NULL,
    note        VARCHAR(300),
    actor_id    UUID         NULL,
    occurred_at TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

CREATE TABLE fulfillment.cod_remittances (
    id                 UUID PRIMARY KEY,
    remittance_code    VARCHAR(40)    NOT NULL UNIQUE,
    store_id           UUID           NOT NULL,
    driver_id          UUID           NOT NULL,
    expected_amount    NUMERIC(12, 2) NOT NULL,
    submitted_amount   NUMERIC(12, 2) NOT NULL,
    discrepancy_amount NUMERIC(12, 2) GENERATED ALWAYS AS (submitted_amount - expected_amount) STORED,
    payment_channel    VARCHAR(20)    NOT NULL, -- CASH_TO_STORE, BANK_TRANSFER
    receipt_ref        VARCHAR(100),
    status             VARCHAR(20)    NOT NULL DEFAULT 'SUBMITTED', -- SUBMITTED, CONFIRMED, DISCREPANCY
    confirmed_by       UUID           NULL,
    confirmed_at       TIMESTAMPTZ    NULL,
    created_at         TIMESTAMPTZ    NOT NULL DEFAULT NOW()
);

CREATE TABLE fulfillment.cod_remittance_items (
    remittance_id UUID           NOT NULL REFERENCES fulfillment.cod_remittances(id) ON DELETE CASCADE,
    shipment_id   UUID           NOT NULL UNIQUE REFERENCES fulfillment.shipments(id), -- Chong doi soat trung 1 van don
    cod_amount    NUMERIC(12, 2) NOT NULL,
    PRIMARY KEY (remittance_id, shipment_id)
);
```

### REST API Contract chính (`payment`, `ordering`, `store`, `fulfillment`)
- **Store:** `GET /api/v1/stores`, `GET /api/v1/stores/resolve?provinceCode=&wardCode=`, `GET /api/v1/stores/{id}/delivery-slots`, `POST /api/v1/manager/stores/{id}/delivery-slots/generate`.
- **Ordering:** `POST /api/v1/orders` *(header `Idempotency-Key`)*, `GET /api/v1/orders`, `GET /api/v1/orders/{code}`, `POST /api/v1/orders/{code}/cancel`, `PATCH /api/v1/orders/{code}/amend`, `POST /api/v1/orders/{code}/confirm-received`.
- **Payment:** `POST /api/v1/payments/mock-gateway/simulate` *(dev)*, `GET/POST /api/v1/payments/webhooks/{mock,vnpay,momo}/ipn`, `GET /api/v1/accountant/refunds`, `POST /api/v1/accountant/refunds/{id}/complete-bank-transfer`, `POST /api/v1/accountant/reconciliations/import`.
- **Fulfillment:** `GET /api/v1/picker/pick-lists`, `POST /api/v1/picker/pick-lists/{id}/claim`, `PATCH /api/v1/picker/pick-lists/{id}/items/{itemId}`, `POST /api/v1/picker/pick-lists/{id}/complete`, `POST /api/v1/picker/routes`, `POST /api/v1/shipper/shipments/{id}/{dispatch,deliver,fail}`, `POST /api/v1/shipper/cod-remittances`, `POST /api/v1/accountant/cod-remittances/{id}/confirm`.
