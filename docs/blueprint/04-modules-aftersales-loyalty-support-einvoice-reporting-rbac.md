# 04 — Nghiệp Vụ: Đổi Trả, Loyalty, CSKH, Hóa Đơn Điện Tử, Báo Cáo & RBAC

> Tài liệu đặc tả chi tiết **Modules 2.9 (`aftersales`)**, **2.10 (`customer` / `loyalty` / `review`)**, **2.11 (`notification` / `support`)**, **2.12 (`einvoice` / `accounting`)**, **2.13 (`reporting`)** và **2.14 (`identity` / RBAC / `audit_logs`)** — kèm trích dẫn khung pháp lý Việt Nam 2025–2026.

---

## 2.9 Đổi trả & Hoàn tiền (`aftersales`)

### Mục tiêu & Phạm vi
Xử lý khiếu nại và trả hàng minh bạch theo luật Việt Nam, phân tách nghiêm ngặt **hàng tươi sống/lạnh** (ưu tiên an toàn thực phẩm — hoàn tiền không nhập lại kho) với **hàng khô** (có thể thu hồi kiểm tra nhập lại lô kho), tự động kích hoạt hoàn tiền theo đúng phương thức thanh toán ban đầu, thu hồi điểm thưởng và phát hành hóa đơn điện tử điều chỉnh.

### Quy tắc nghiệp vụ
- `BR-RET-01` **Tuân thủ pháp luật Việt Nam:** Theo **Luật Bảo vệ quyền lợi người tiêu dùng số 19/2023/QH15** (hiệu lực `01/07/2024`, Chương III về giao dịch từ xa) và **Nghị định 85/2021/NĐ-CP** (sửa đổi NĐ 52/2013/NĐ-CP), siêu thị phải công bố trước khi đặt hàng về thời hạn, phương thức đổi trả, cách hoàn tiền và bên chịu chi phí; khi hàng lỗi/hư hỏng/sai mô tả, người tiêu dùng được đổi trả/hoàn tiền và **siêu thị chịu toàn bộ chi phí phát sinh**.
- `BR-RET-02` **Phân tách nhóm hàng bắt buộc (An toàn thực phẩm):**
  | `storage_type` | Thời hạn khiếu nại | Điều kiện | Hướng xử lý kho |
  |---|---|---|---|
  | `FRESH`, `CHILLED`, `FROZEN` | Trong **24 giờ** từ `delivered_at` *(2–4h cho đồ đông lạnh tan đá/chế biến sẵn)* | Bắt buộc ảnh/video minh chứng hàng hư/sai/thiếu/cận date; không đổi ý | **`REFUND_ONLY`** — tuyệt đối **không nhập lại kho** thực phẩm đã rời chuỗi lạnh! |
  | `AMBIENT` (đồ khô, hóa mỹ phẩm) | Trong **7 ngày** từ `delivered_at` | Hàng lỗi: miễn phí ship ngược. Đổi ý: còn nguyên tem/seal, chưa mở, đủ HSD tối thiểu | **`RETURN_AND_RESTOCK`** (đạt QC → nhập lại lô gốc; bao bì rách → `RETURN_AND_WRITE_OFF`) |
- `BR-RET-03` **Công thức tính tiền hoàn theo *pro-rata*:** `refund_line_amount = ROUND_VND(order_item.actual_line_amount * return_qty / order_item.picked_qty)`. Kiểm tra `already_returned_qty + return_qty <= order_item.picked_qty`.
- `BR-RET-04` **Hoàn tiền theo phương thức thanh toán gốc:** `VNPAY`/`MOMO` → Refund API cổng thanh toán (T+1..T+7); `COD` → chuyển khoản vào tài khoản ngân hàng khách cung cấp (`bank_info_json`) hoặc khách tự chọn voucher tương đương.

### State Machine (`ReturnRequest.status`)
`REQUESTED → UNDER_REVIEW → APPROVED / REJECTED`; nhánh `REFUND_ONLY`: `APPROVED → REFUND_PENDING → REFUNDED`; nhánh `RETURN_AND_RESTOCK`: `APPROVED → AWAITING_PICKUP → ITEMS_RECEIVED → QC_CHECKED → REFUND_PENDING → REFUNDED`.

### Dữ liệu cốt lõi (Schema `aftersales`)
```sql
CREATE TABLE aftersales.return_requests (
    id                 UUID PRIMARY KEY,
    return_code        VARCHAR(40)    NOT NULL UNIQUE, -- RET-20261220-0005
    order_id           UUID           NOT NULL,
    user_id            UUID           NOT NULL,
    store_id           UUID           NOT NULL,
    reason_code        VARCHAR(30)    NOT NULL, -- DAMAGED, EXPIRED_ON_ARRIVAL, WRONG_ITEM, MISSING_ITEM, CHANGE_OF_MIND
    resolution         VARCHAR(30)    NULL,     -- REFUND_ONLY, RETURN_AND_RESTOCK, RETURN_AND_WRITE_OFF
    description        VARCHAR(1000),
    evidence_urls_json JSONB          NOT NULL DEFAULT '[]',
    refund_channel     VARCHAR(25)    NULL,
    bank_info_json     JSONB          NULL,
    refund_amount      NUMERIC(12, 2) NOT NULL DEFAULT 0 CHECK (refund_amount >= 0),
    status             VARCHAR(25)    NOT NULL DEFAULT 'REQUESTED',
    reviewed_by        UUID           NULL,
    reviewed_note      VARCHAR(500)   NULL,
    created_at         TIMESTAMPTZ    NOT NULL DEFAULT NOW(),
    updated_at         TIMESTAMPTZ    NOT NULL DEFAULT NOW()
);

CREATE TABLE aftersales.return_items (
    id                 UUID PRIMARY KEY,
    return_request_id  UUID           NOT NULL REFERENCES aftersales.return_requests(id) ON DELETE CASCADE,
    order_item_id      UUID           NOT NULL,
    product_id         UUID           NOT NULL,
    storage_type       VARCHAR(20)    NOT NULL,
    quantity           NUMERIC(10, 3) NOT NULL CHECK (quantity > 0),
    restocked_batch_id UUID           NULL,
    qc_outcome         VARCHAR(20)    NULL, -- RESTOCK, WRITE_OFF, NOT_APPLICABLE
    refund_line_amount NUMERIC(12, 2) NOT NULL CHECK (refund_line_amount >= 0)
);
```

---

## 2.10 Khách hàng, Địa chỉ hành chính VN, Loyalty & Đánh giá (`identity` + `promotion` + `review`)

### Quy tắc nghiệp vụ
- `BR-CUS-01` **Địa chỉ hành chính 2 cấp Việt Nam (từ 2025):** Bỏ cấp huyện; lưu chuẩn `province_code` (34 Tỉnh/TP trực thuộc TW) + `ward_code` (Xã/Phường/Đặc khu) + `street_line`, giữ cột `legacy_district_code NULL` chỉ để ánh xạ 3PL cũ (*Nguồn: Cải cách chính quyền địa phương 2 cấp 2025, chinhphu.vn*).
- `BR-CUS-02` **Bảo vệ dữ liệu cá nhân (Luật 91/2025/QH15, hiệu lực 01/01/2026):** Ghi nhận sự đồng ý của khách trong `identity.consent_logs` (`version`, `accepted_at`, `ip`). Khi khách yêu cầu xóa tài khoản → ẩn danh hóa PII (`full_name = 'Deleted User'`, hash/xóa `email`, `phone`, `user_addresses`), **giữ nguyên dữ liệu đơn hàng/HĐĐT ẩn danh** để tuân thủ nghĩa vụ lưu trữ chứng từ 10 năm.
- `BR-LOY-01` **Tích & Tiêu điểm:** Tích `1 điểm / 1.000 VND` tiền hàng thực trả khi đơn chuyển `COMPLETED`, nhân hệ số hạng (`MEMBER x1.0`, `SILVER x1.2`, `GOLD x1.5`, `PLATINUM x2.0`). Tiêu `1 điểm = 10 VND`, tối đa **20%** giá trị hàng sau voucher. Điểm hết hạn sau **12 tháng** theo cơ chế FIFO.
- `BR-LOY-02` **Clawback điểm chống trục lợi:** Nếu khách đã tiêu điểm vừa tích từ đơn A ở đơn B rồi trả hàng đơn A → ghi `CLAWBACK_EARN`, cho phép `points_balance` tạm âm (hoặc khấu trừ trực tiếp vào số tiền hoàn).
- `BR-REV-01` **Verified Purchase Review:** Chỉ user mua đơn đã `DELIVERED`/`COMPLETED` mới được đánh giá; tối đa `1 review / order_item_id` (`UNIQUE`). Khi tạo/ẩn review → phát event để `catalog` tính lại `avg_rating` và `review_count`.

### Dữ liệu cốt lõi (`promotion` loyalty & `review`)
```sql
CREATE TABLE promotion.loyalty_tiers (
    code               VARCHAR(20)   PRIMARY KEY, -- MEMBER, SILVER, GOLD, PLATINUM
    min_yearly_spend   NUMERIC(14,2) NOT NULL,
    earn_multiplier    NUMERIC(3, 2) NOT NULL DEFAULT 1.00,
    monthly_freeship   INT           NOT NULL DEFAULT 0
);

CREATE TABLE promotion.loyalty_accounts (
    user_id            UUID        PRIMARY KEY,
    tier               VARCHAR(20) NOT NULL DEFAULT 'MEMBER' REFERENCES promotion.loyalty_tiers(code),
    points_balance     BIGINT      NOT NULL DEFAULT 0, -- Cho phep am khi clawback
    lifetime_points    BIGINT      NOT NULL DEFAULT 0,
    yearly_spend_vnd   NUMERIC(14,2) NOT NULL DEFAULT 0,
    updated_at         TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    version            BIGINT      NOT NULL DEFAULT 0
);

CREATE TABLE promotion.loyalty_transactions (
    id             UUID PRIMARY KEY,
    user_id        UUID        NOT NULL REFERENCES promotion.loyalty_accounts(user_id),
    tx_type        VARCHAR(30) NOT NULL, -- EARN_ORDER, BURN_ORDER, REFUND_BURN, CLAWBACK_EARN, EXPIRE, ADMIN_ADJUST
    points_delta   BIGINT      NOT NULL,
    balance_after  BIGINT      NOT NULL,
    expires_at     DATE        NULL,
    reference_type VARCHAR(30) NOT NULL,
    reference_id   UUID        NOT NULL,
    note           VARCHAR(255),
    created_at     TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE review.reviews (
    id              UUID PRIMARY KEY,
    product_id      UUID        NOT NULL,
    sku_id          UUID        NOT NULL,
    order_id        UUID        NOT NULL,
    order_item_id   UUID        NOT NULL UNIQUE,
    user_id         UUID        NOT NULL,
    rating          SMALLINT    NOT NULL CHECK (rating BETWEEN 1 AND 5),
    comment         VARCHAR(2000),
    image_urls_json JSONB       NOT NULL DEFAULT '[]',
    status          VARCHAR(20) NOT NULL DEFAULT 'PUBLISHED', -- PUBLISHED, HIDDEN
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
```

---

## 2.11 Thông báo, CSKH & Khiếu nại (`notification` & `support`)

- **Notification (`notification`):**
  - `NotificationSender` interface (`SmtpMailNotificationSender` kết nối **Mailpit** local `:1025/:8025` ở Phase 1–2; Mock SMS/ZNS log; chuyển thành Kafka Consumer độc lập đầu tiên ở Phase 4).
  - Ràng buộc idempotency: `UNIQUE(event_id, channel, recipient_address)` trên `notification.notification_logs` chống gửi mail lặp khi Kafka retry.
- **CSKH & Khiếu nại (`support`):**
  - **Phân mức SLA chuẩn siêu thị:**
    - `P1 (<= 30 phút)`: giao thiếu món, giao nhầm, hàng tươi sống/đông lạnh hỏng, trừ tiền online nhưng đơn báo lỗi.
    - `P2 (<= 4 giờ)`: giao trễ khung giờ, sai thông tin hóa đơn điện tử.
    - `P3 (<= 24 giờ)`: thắc mắc điểm thưởng, góp ý dịch vụ.
  - State Machine `Ticket`: `OPEN → ASSIGNED → WAITING_CUSTOMER ↔ IN_PROGRESS → ESCALATED → RESOLVED → CLOSED` *(cho phép `REOPENED` trong 48h)*.
  - Hỗ trợ cấp **voucher đền bù** trong hạn mức của `CS_AGENT` (vượt hạn mức phải `STORE_MANAGER`/`ADMIN` duyệt).

```sql
CREATE TABLE notification.notification_logs (
    id                UUID PRIMARY KEY,
    event_id          UUID         NOT NULL,
    recipient_user_id UUID         NULL,
    channel           VARCHAR(20)  NOT NULL, -- EMAIL, IN_APP, SMS_MOCK
    recipient_address VARCHAR(255) NOT NULL,
    template_code     VARCHAR(60)  NOT NULL,
    subject           VARCHAR(255),
    payload_json      JSONB        NOT NULL,
    status            VARCHAR(20)  NOT NULL DEFAULT 'PENDING', -- PENDING, SENT, FAILED
    retry_count       INT          NOT NULL DEFAULT 0,
    error_message     VARCHAR(500),
    sent_at           TIMESTAMPTZ  NULL,
    created_at        TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    UNIQUE (event_id, channel, recipient_address)
);

CREATE TABLE support.support_tickets (
    id                UUID PRIMARY KEY,
    ticket_code       VARCHAR(40)  NOT NULL UNIQUE, -- TCK-20261220-0010
    user_id           UUID         NOT NULL,
    order_id          UUID         NULL,
    store_id          UUID         NULL,
    category          VARCHAR(40)  NOT NULL, -- MISSING_ITEM, SPOILED_FRESH, LATE_DELIVERY, PAYMENT_ISSUE, EINVOICE, OTHER
    priority          VARCHAR(5)   NOT NULL CHECK (priority IN ('P1','P2','P3')),
    status            VARCHAR(25)  NOT NULL DEFAULT 'OPEN',
    assigned_agent_id UUID         NULL,
    sla_due_at        TIMESTAMPTZ  NOT NULL,
    first_response_at TIMESTAMPTZ  NULL,
    resolved_at       TIMESTAMPTZ  NULL,
    compensation_code VARCHAR(40)  NULL,     -- Voucher den bu neu co
    created_at        TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

CREATE TABLE support.ticket_messages (
    id            UUID PRIMARY KEY,
    ticket_id     UUID        NOT NULL REFERENCES support.support_tickets(id) ON DELETE CASCADE,
    sender_id     UUID        NOT NULL,
    sender_role   VARCHAR(30) NOT NULL,
    is_internal   BOOLEAN     NOT NULL DEFAULT FALSE,
    body          TEXT        NOT NULL,
    attachments   JSONB       NOT NULL DEFAULT '[]',
    created_at    TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
```

---

## 2.12 Hóa đơn điện tử & Kế toán cơ bản (`einvoice`)

### Quy tắc nghiệp vụ (Theo quy định Việt Nam)
- `BR-TAX-01` **Bắt buộc Hóa đơn điện tử khởi tạo từ máy tính tiền đối với siêu thị:** Theo **Nghị định 123/2020/NĐ-CP**, được sửa đổi bổ sung bởi **Nghị định 70/2025/NĐ-CP** (hiệu lực từ `01/06/2025`), doanh nghiệp kinh doanh siêu thị, trung tâm thương mại và bán lẻ trực tiếp đến người tiêu dùng **bắt buộc dùng hóa đơn điện tử khởi tạo từ máy tính tiền có kết nối chuyển dữ liệu điện tử với cơ quan thuế** (*Nguồn: chinhphu.vn / luatvietnam.vn*).
- `BR-TAX-02` **Thời điểm lập hóa đơn:** Phát hành ngay khi hoàn tất giao hàng (`DELIVERED`) cho từng giao dịch bán lẻ (khách không cung cấp MST vẫn xuất hóa đơn lẻ ghi *"Người mua không cung cấp thông tin"*). Tích hợp qua interface `EInvoiceProviderAdapter` (**Mock Provider** ở dự án học sinh số hóa đơn, mã cơ quan thuế giả lập & JSON/XML chuẩn cấu trúc Thông tư 78/2021/TT-BTC).
- `BR-TAX-03` **Cấm xóa hóa đơn đã xuất khi trả hàng — phải lập Hóa đơn điều chỉnh:** Theo NĐ 123/2020/NĐ-CP & NĐ 70/2025/NĐ-CP, khi khách trả toàn bộ hoặc một phần hàng hóa, **tuyệt đối không xóa bỏ hóa đơn gốc** mà phải lập **Hóa đơn điện tử điều chỉnh giảm** (`invoice_type = 'ADJUSTMENT'`, `original_invoice_id = ...`) ghi rõ số lượng, tiền hàng và thuế GTGT giảm trừ.
- `BR-TAX-04` **Tổng hợp đa thuế suất GTGT:** Một đơn siêu thị chứa lẫn hàng `0%`, `5%`, `8%`, `10%` → lưu chi tiết `vat_rate` trên `einvoice_items` và bảng tổng hợp `subtotal_by_vat_json`.
- `BR-TAX-05` **Kế toán quản trị cơ bản (Double-Entry Journal):** Tự động sinh bút toán ghi sổ kép cân đối (`SUM(debit) == SUM(credit)`) cho 5 sự kiện tài chính chính: (1) Bán hàng & Thuế GTGT đầu ra, (2) Giá vốn hàng bán COGS tính từ `unit_cost` của đúng lô FEFO đã xuất, (3) Hoàn trả hàng bán & giảm VAT/COGS, (4) Ghi nhận & thanh toán Công nợ NCC (AP) / Debit Note RTV, (5) Chi phí hủy hàng hết hạn / hao hụt kho.

### Dữ liệu cốt lõi (Schema `einvoice`)
```sql
CREATE TABLE einvoice.einvoices (
    id                   UUID PRIMARY KEY,
    order_id             UUID           NOT NULL,
    return_request_id    UUID           NULL,
    invoice_type         VARCHAR(20)    NOT NULL CHECK (invoice_type IN ('ORIGINAL','ADJUSTMENT','REPLACEMENT')),
    original_invoice_id  UUID           NULL REFERENCES einvoice.einvoices(id),
    template_code        VARCHAR(20)    NOT NULL DEFAULT '1', -- Ky hieu mau so
    serial_no            VARCHAR(20)    NOT NULL,             -- VD: C26MTT
    invoice_no           VARCHAR(20)    NULL,
    tax_authority_code   VARCHAR(60)    NULL,                 -- Ma cua co quan thue (MTT)
    buyer_tax_code       VARCHAR(20)    NULL,
    buyer_name           VARCHAR(255)   NOT NULL,
    buyer_address        VARCHAR(500)   NULL,
    buyer_email          VARCHAR(255)   NULL,
    subtotal_by_vat_json JSONB          NOT NULL,             -- {"0":..., "5":..., "8":..., "10":...}
    total_before_vat     NUMERIC(14, 2) NOT NULL,
    total_vat_amount     NUMERIC(14, 2) NOT NULL,
    total_amount         NUMERIC(14, 2) NOT NULL,
    provider_name        VARCHAR(30)    NOT NULL DEFAULT 'MOCK_MTT',
    xml_url              VARCHAR(500)   NULL,
    pdf_url              VARCHAR(500)   NULL,
    status               VARCHAR(20)    NOT NULL DEFAULT 'DRAFT', -- DRAFT, ISSUING, ISSUED, ISSUE_FAILED, ADJUSTED
    issued_at            TIMESTAMPTZ    NULL,
    created_at           TIMESTAMPTZ    NOT NULL DEFAULT NOW(),
    UNIQUE (serial_no, invoice_no),
    CHECK (invoice_type = 'ORIGINAL' OR original_invoice_id IS NOT NULL)
);

CREATE TABLE einvoice.einvoice_items (
    id               UUID PRIMARY KEY,
    einvoice_id      UUID           NOT NULL REFERENCES einvoice.einvoices(id) ON DELETE CASCADE,
    product_name     VARCHAR(255)   NOT NULL,
    unit_name        VARCHAR(50)    NOT NULL,
    quantity         NUMERIC(10, 3) NOT NULL, -- Co the am voi hoa don dieu chinh
    unit_price_net   NUMERIC(12, 2) NOT NULL,
    vat_rate         NUMERIC(4, 2)  NOT NULL,
    line_before_vat  NUMERIC(14, 2) NOT NULL,
    line_vat_amount  NUMERIC(14, 2) NOT NULL,
    is_promotion     BOOLEAN        NOT NULL DEFAULT FALSE
);

CREATE TABLE einvoice.accounting_journal_entries (
    id             UUID PRIMARY KEY,
    entry_code     VARCHAR(40)  NOT NULL UNIQUE,
    entry_date     DATE         NOT NULL,
    store_id       UUID         NOT NULL,
    reference_type VARCHAR(30)  NOT NULL, -- ORDER_DELIVERED, RETURN_REFUNDED, GRN_POSTED, RTV_DEBIT, WRITE_OFF, COD_REMITTANCE
    reference_id   UUID         NOT NULL,
    description    VARCHAR(400) NOT NULL,
    created_at     TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

CREATE TABLE einvoice.accounting_journal_lines (
    id            UUID PRIMARY KEY,
    entry_id      UUID           NOT NULL REFERENCES einvoice.accounting_journal_entries(id) ON DELETE CASCADE,
    account_code  VARCHAR(20)    NOT NULL, -- VD: 131 Phai thu, 331 Phai tra NCC, 156 Hang hoa, 511 Doanh thu, 632 Gia von, 3331 VAT, 6329 Hao hut
    debit_amount  NUMERIC(14, 2) NOT NULL DEFAULT 0 CHECK (debit_amount >= 0),
    credit_amount NUMERIC(14, 2) NOT NULL DEFAULT 0 CHECK (credit_amount >= 0),
    CHECK ((debit_amount > 0) <> (credit_amount > 0))
);
```

---

## 2.13 Báo cáo & Dashboard (`reporting`)

Tách hoàn toàn truy vấn báo cáo sang các bảng tổng hợp (`reporting.*`) cập nhật theo ngày/giờ (hoặc từ Kafka consumer ở Phase 3–4) để không bao giờ khóa bảng OLTP.

| Nhóm Dashboard | Chỉ số cốt lõi & Công thức tính |
|---|---|
| **1. Doanh thu & Lợi nhuận** | `GMV` (tổng giá trị đặt), `Net Revenue` (sau giảm giá & trả hàng), `COGS` (giá vốn theo lô FEFO), `Gross Margin % = (NetRev - COGS) / NetRev`, `AOV = NetRev / DeliveredOrders`, phân rã theo chi nhánh / danh mục / phương thức TT. |
| **2. Tồn kho** | Giá trị tồn hiện tại `SUM(qty_on_hand * unit_cost)`, `Stockout Rate %` (tỷ lệ SKU hết hàng trên tổng SKU mở bán), `Days of Supply = available / avg_daily_sales_14d`, top SKU chậm luân chuyển (*slow-moving*). |
| **3. Hàng sắp hết hạn & Hao hụt** | **Expiry Aging Buckets:** giá trị & số lượng lô còn hạn `<= 3 ngày`, `4–7 ngày`, `8–15 ngày`, `16–30 ngày`; `Shrinkage/Waste Rate % = WriteOff Value / Net Revenue`. |
| **4. Hiệu suất đóng gói & giao** | `OTIF %` (On-Time In-Full: giao đúng khung giờ và đủ số lượng), `Pick Fill Rate % = SUM(picked_qty) / SUM(ordered_qty)`, thời gian nhặt trung bình/đơn, tỷ lệ giao thất bại theo khu vực & shipper. |
| **5. Đổi trả & Chất lượng NCC** | `Return Rate % = Returned Value / Net Revenue` tách riêng Tươi sống vs Đồ khô, top lý do khiếu nại, top NCC có tỷ lệ hàng hỏng/trả/QC reject cao nhất. |

---

## 2.14 Phân quyền (RBAC), Audit Log & Quản trị hệ thống (`identity`)

- **Kiến trúc bảo mật (ADR-08):** `spring-boot-starter-oauth2-resource-server` (Nimbus **RS256** + `/.well-known/jwks.json`). Access Token `15 phút` (`sub`, `jti`, `roles`, `storeId`); Refresh Token `14 ngày` cookie `HttpOnly; Secure; SameSite=Lax`, xoay vòng mỗi lần gọi `/auth/refresh` và thu hồi toàn bộ `family_id` ngay khi phát hiện **reuse attack**.
- **Phân quyền 2 lớp:** `@PreAuthorize("hasAuthority('INVENTORY_APPROVE')")` + kiểm tra Data-Scope `assertStoreScope(currentUser, storeId)` (trừ `ADMIN`/`ACCOUNTANT`/`CS_AGENT`).
- **Audit Log bất biến & Maker–Checker:** Bảng `identity.audit_logs` chỉ cho phép `INSERT` (dùng Spring AOP `@Audited` hoặc EventListener), bắt buộc ghi cho mọi thao tác: sửa giá bán, tạo/sửa khuyến mãi, duyệt PO/RTV/Kiểm kê/Xuất hủy, duyệt hoàn tiền, xác nhận COD, thay đổi quyền user.

```sql
CREATE TABLE identity.users (
    id                UUID PRIMARY KEY,
    email             VARCHAR(255) NOT NULL UNIQUE,
    phone             VARCHAR(20)  NOT NULL UNIQUE,
    password_hash     VARCHAR(255) NOT NULL,
    full_name         VARCHAR(150) NOT NULL,
    status            VARCHAR(20)  NOT NULL DEFAULT 'ACTIVE', -- ACTIVE, LOCKED, ANONYMIZED
    assigned_store_id UUID         NULL,
    last_login_at     TIMESTAMPTZ  NULL,
    created_at        TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    updated_at        TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

CREATE TABLE identity.roles (
    id   SMALLSERIAL PRIMARY KEY,
    code VARCHAR(30) NOT NULL UNIQUE
);

CREATE TABLE identity.permissions (
    id   SMALLSERIAL PRIMARY KEY,
    code VARCHAR(60) NOT NULL UNIQUE -- VD: CATALOG_WRITE, PRICE_OVERRIDE, PO_APPROVE, REFUND_APPROVE
);

CREATE TABLE identity.role_permissions (
    role_id       SMALLINT NOT NULL REFERENCES identity.roles(id),
    permission_id SMALLINT NOT NULL REFERENCES identity.permissions(id),
    PRIMARY KEY (role_id, permission_id)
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

CREATE TABLE identity.user_addresses (
    id                   UUID PRIMARY KEY,
    user_id              UUID          NOT NULL REFERENCES identity.users(id) ON DELETE CASCADE,
    recipient_name       VARCHAR(150)  NOT NULL,
    phone                VARCHAR(20)   NOT NULL,
    province_code        VARCHAR(20)   NOT NULL,
    ward_code            VARCHAR(20)   NOT NULL,
    legacy_district_code VARCHAR(20)   NULL, -- Tuong thich 3PL cu neu can
    street_line          VARCHAR(255)  NOT NULL,
    note                 VARCHAR(255),
    latitude             NUMERIC(9, 6) NULL,
    longitude            NUMERIC(9, 6) NULL,
    is_default           BOOLEAN       NOT NULL DEFAULT FALSE,
    created_at           TIMESTAMPTZ   NOT NULL DEFAULT NOW()
);
CREATE UNIQUE INDEX uq_user_default_addr ON identity.user_addresses(user_id) WHERE is_default = TRUE;

CREATE TABLE identity.consent_logs (
    id             UUID PRIMARY KEY,
    user_id        UUID        NOT NULL REFERENCES identity.users(id),
    policy_type    VARCHAR(30) NOT NULL, -- PRIVACY_POLICY, TERMS_OF_SERVICE, MARKETING
    policy_version VARCHAR(20) NOT NULL,
    accepted       BOOLEAN     NOT NULL,
    ip_address     VARCHAR(45),
    recorded_at    TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE identity.audit_logs (
    id            UUID PRIMARY KEY,
    actor_id      UUID         NULL,
    actor_role    VARCHAR(30)  NOT NULL,
    action        VARCHAR(60)  NOT NULL,
    resource_type VARCHAR(50)  NOT NULL,
    resource_id   VARCHAR(80)  NOT NULL,
    before_json   JSONB        NULL,
    after_json    JSONB        NULL,
    ip_address    VARCHAR(45)  NULL,
    trace_id      VARCHAR(64)  NULL,
    created_at    TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

CREATE TABLE identity.system_settings (
    setting_key   VARCHAR(80) PRIMARY KEY, -- VD: RESERVATION_TTL_MINUTES, COD_DRIVER_LIMIT_VND
    setting_value VARCHAR(500) NOT NULL,
    value_type    VARCHAR(20)  NOT NULL,   -- INT, DECIMAL, BOOLEAN, JSON
    description   VARCHAR(300),
    updated_by    UUID         NULL,
    updated_at    TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);
```
