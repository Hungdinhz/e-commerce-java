# 03 — Nghiệp Vụ: Kho & Tồn Kho (FEFO) và Mua Hàng & Nhà Cung Cấp

> Tài liệu đặc tả chi tiết **Module 2.6 (`inventory`)** và **Module 2.7 (`procurement`)** — hai trụ cột tạo nên sự khác biệt lớn nhất của siêu thị bán lẻ so với e-commerce tổng quát.

---

## 2.6 Kho & Tồn kho (`inventory`)

### Mục tiêu & Phạm vi
Quản lý chính xác tồn kho đa điểm (Kho trung tâm `DC` + nhiều cửa hàng `STORE`) theo đơn vị gốc `base_unit`, theo dõi hạn sử dụng đến từng lô hàng (**FEFO**), tách bạch **tồn khả dụng** với **tồn giữ chỗ (`reserved_qty`)** theo cơ chế **2 tầng**, hỗ trợ kiểm kê định kỳ/đột xuất (`stock_take`), điều chuyển nội bộ 2 bước (`stock_transfer`) và quản trị hao hụt/xuất hủy (`stock_write_off`).

### Use case chính
1. Nhập lô từ phiếu nhận hàng (`GRN` đã qua QC), tự sinh hoặc cộng dồn `inventory_batches` kèm `unit_cost` và cập nhật `store_stock_balances`.
2. **Giữ tồn kho Tầng 1 lúc Checkout** (khóa dòng `store_stock_balances` sắp thứ tự chống deadlock) & nhả khi hết TTL 15 phút hoặc hủy đơn.
3. **Gợi ý & trừ tồn Tầng 2 theo FEFO lúc Picking** (trừ đúng lô Picker quét, ghi sổ cái bất biến `stock_movements`).
4. **Kiểm kê kho (`stock_take`):** Toàn kho hoặc *cycle count* hằng ngày cho thực phẩm tươi sống; duyệt theo nguyên tắc Maker–Checker (`approved_by <> created_by`).
5. **Điều chuyển nội bộ (`stock_transfer`):** Xuất từ DC về Store hoặc giữa 2 Store qua trạng thái trung gian `SHIPPED_IN_TRANSIT`, xử lý chênh lệch hao hụt trên đường vận chuyển.
6. **Job quét cận date & xuất hủy/hao hụt (`stock_write_off`):** Tách lô dưới `min_shelf_life_days` khỏi tồn bán online lúc `00:05` hằng ngày; lập phiếu hủy hàng hết hạn / vỡ / hao hụt tự nhiên (rau củ mất nước).

### Quy tắc nghiệp vụ
- `BR-INV-01` **Bất biến tồn bán được:** `store_stock_balances.sellable_on_hand` luôn bằng tổng `qty_on_hand` của mọi `inventory_batches` cùng `(store_id, product_id)` có `is_counted_sellable = TRUE` (`status IN ('ACTIVE', 'NEAR_EXPIRY')` và `exp_date >= CURRENT_DATE + min_shelf_life_days` hoặc `exp_date IS NULL`). Ràng buộc DB cứng: `0 <= reserved_qty <= sellable_on_hand`.
- `BR-INV-02` **FEFO (First Expired, First Out):** Truy vấn gợi ý lô luôn sắp theo `exp_date ASC NULLS LAST, received_at ASC, id ASC`. Cấm xuất lô `EXPIRED`, `QUARANTINE`, `BELOW_MIN_SHELF_LIFE` cho đơn online.
- `BR-INV-03` **Sổ cái bất biến (`stock_movements`):** Mọi biến động tồn đều `INSERT` append-only kèm `unit_cost` của lô để tính giá vốn hàng bán (COGS) & chi phí hủy hàng.
- `BR-INV-04` **Chống deadlock:** Trước khi `SELECT ... FOR UPDATE` nhiều dòng `store_stock_balances`, bắt buộc sort tăng dần theo `(store_id, product_id)`.
- `BR-INV-05` **Điều chuyển 2 bước:** Kho gửi xuất hàng → trừ tồn kho gửi (ghi `TRANSFER_OUT`), kho nhận **chưa** được bán cho tới khi xác nhận nhận thực tế (`TRANSFER_IN`). Phần hụt giữa `shipped_qty` và `received_qty` ghi `TRANSFER_LOSS`.
- `BR-INV-06` **Kiểm kê khi siêu thị vẫn bán:** Ghi `system_qty_at_freeze` lúc mở phiên kiểm; khi chốt tính `expected_qty = system_qty_at_freeze + SUM(movements trong lúc kiểm)` để không sai lệch nếu có đơn xuất xen ngang.

### Thuật toán cốt lõi (Pseudo-code Giữ kho 2 tầng & Xuất FEFO)
```text
FUNCTION reserveForOrder(orderId, storeId, items[], isOnlinePrepaid):
  // 1. Gom nhom theo productId (vi 1 don co the mua ca 1 Lon + 1 Loc cung 1 Product)
  grouped = SUM(item.qty * item.conversionFactor) GROUP BY item.productId
  sortedProductIds = SORT_ASC(grouped.keys())   // CHONG DEADLOCK

  // 2. Khoa bi quan tung dong balance theo thu tu xac dinh
  balances = SELECT * FROM inventory.store_stock_balances
             WHERE store_id = :storeId AND product_id IN (:sortedProductIds)
             ORDER BY product_id ASC
             FOR UPDATE

  FOR each productId IN sortedProductIds:
    needed = grouped[productId]
    bal = balances[productId]
    IF bal == NULL OR (bal.sellable_on_hand - bal.reserved_qty) < needed:
      THROW BusinessException(INV_INSUFFICIENT_STOCK, productId)

  FOR each productId IN sortedProductIds:
    balances[productId].reserved_qty += grouped[productId]

  FOR each item IN items:
    INSERT stock_reservations(
      orderId, item.orderItemId, storeId, item.productId,
      reservedBase = item.qty * item.conversionFactor,
      status = isOnlinePrepaid ? 'HELD' : 'COMMITTED',
      expiresAt = isOnlinePrepaid ? NOW() + 15m : NULL
    )
    INSERT stock_movements(RESERVE, delta = -reservedBase, ref = ORDER/orderId)

FUNCTION consumeBatchesOnPick(orderItemId, storeId, productId, picks[{batchId, pickedBaseQty}]):
  res = lockReservation(orderItemId) // assert status == COMMITTED
  totalPicked = SUM(p.pickedBaseQty)
  bal = lockBalance(storeId, productId)
  batches = lockBatchesSortedById(picks.batchIds)

  FOR each p IN picks:
    assert batches[p.batchId].is_counted_sellable == TRUE
    assert batches[p.batchId].qty_on_hand >= p.pickedBaseQty
    batches[p.batchId].qty_on_hand -= p.pickedBaseQty
    IF batches[p.batchId].qty_on_hand == 0: batches[p.batchId].status = 'DEPLETED'
    INSERT stock_movements(DEDUCT_SALE, batchId = p.batchId, unitCost = batches[p.batchId].unit_cost,
                           delta = -p.pickedBaseQty, ref = ORDER/res.orderId)

  bal.sellable_on_hand -= totalPicked
  bal.reserved_qty     -= res.reserved_base
  res.status = (totalPicked == 0) ? 'RELEASED' : 'CONSUMED'
  IF (bal.sellable_on_hand - bal.reserved_qty) <= bal.reorder_point:
    publishOutboxEvent(InventoryLowStock(storeId, productId, bal.sellable_on_hand - bal.reserved_qty))
```

### Edge cases thực tế
- **Job quét hết hạn gặp lô bị `reserved_qty` phủ kín:** Không để 1 sản phẩm làm lỗi toàn bộ job quét; tách transaction riêng (`REQUIRES_NEW`) cho từng `(store_id, product_id)`, ghi cờ cảnh báo khẩn gửi `STORE_MANAGER` xử lý đơn bị ảnh hưởng.
- **Lô cũ nhất trên kệ bị móp khi Picker nhặt:** Picker chọn lô kế tiếp vẫn thuộc `ACTIVE`/`NEAR_EXPIRY` kèm `overrideReason = "DAMAGED_ON_SHELF"` và mở phiếu kiểm tra/hủy lô móp.

### State Machine
- `InventoryBatch`: `ACTIVE → NEAR_EXPIRY → BELOW_MIN_SHELF_LIFE → EXPIRED → WRITTEN_OFF` (nhánh `QUARANTINE`, `DEPLETED`).
- `StockTransfer`: `REQUESTED → APPROVED → SHIPPED_IN_TRANSIT → PARTIALLY_RECEIVED / RECEIVED` (nhánh `CANCELLED`).
- `StockTake`: `DRAFT → COUNTING → PENDING_APPROVAL → APPROVED / REJECTED`.

### Dữ liệu cốt lõi (Schema `inventory`)
```sql
CREATE TABLE inventory.inventory_batches (
    id                  UUID PRIMARY KEY,
    store_id            UUID           NOT NULL,
    product_id          UUID           NOT NULL,
    grn_id              UUID           NULL, -- ID-only -> procurement.goods_receipts
    batch_code          VARCHAR(60)    NOT NULL,
    mfg_date            DATE           NULL,
    exp_date            DATE           NULL,
    qty_on_hand         NUMERIC(12, 3) NOT NULL CHECK (qty_on_hand >= 0),
    unit_cost           NUMERIC(12, 2) NOT NULL DEFAULT 0,
    is_counted_sellable BOOLEAN        NOT NULL DEFAULT TRUE,
    status              VARCHAR(30)    NOT NULL DEFAULT 'ACTIVE',
    received_at         TIMESTAMPTZ    NOT NULL DEFAULT NOW(),
    version             BIGINT         NOT NULL DEFAULT 0,
    UNIQUE (store_id, product_id, batch_code)
);
CREATE INDEX idx_batches_fefo ON inventory.inventory_batches(store_id, product_id, exp_date ASC, received_at ASC)
    WHERE qty_on_hand > 0 AND status IN ('ACTIVE','NEAR_EXPIRY');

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
    id             UUID PRIMARY KEY,
    store_id       UUID           NOT NULL,
    product_id     UUID           NOT NULL,
    batch_id       UUID           NULL REFERENCES inventory.inventory_batches(id),
    movement_type  VARCHAR(30)    NOT NULL, -- GOODS_RECEIPT, RESERVE, RELEASE, DEDUCT_SALE, RETURN_RESTOCK, RETURN_TO_VENDOR, TRANSFER_OUT, TRANSFER_IN, TRANSFER_LOSS, STOCK_TAKE_ADJUST, WRITE_OFF_EXPIRED, SHRINKAGE, SHELF_LIFE_HOLD
    quantity_delta NUMERIC(12, 3) NOT NULL,
    unit_cost      NUMERIC(12, 2) NULL,
    reference_type VARCHAR(30)    NOT NULL,
    reference_id   UUID           NOT NULL,
    reason         VARCHAR(300),
    created_by     UUID           NULL,
    created_at     TIMESTAMPTZ    NOT NULL DEFAULT NOW()
);

CREATE TABLE inventory.stock_takes (
    id           UUID PRIMARY KEY,
    take_code    VARCHAR(40) NOT NULL UNIQUE,
    store_id     UUID        NOT NULL,
    take_type    VARCHAR(20) NOT NULL, -- FULL, CYCLE_COUNT
    status       VARCHAR(25) NOT NULL DEFAULT 'DRAFT',
    created_by   UUID        NOT NULL,
    approved_by  UUID        NULL,
    started_at   TIMESTAMPTZ NULL,
    approved_at  TIMESTAMPTZ NULL,
    CHECK (approved_by IS NULL OR approved_by <> created_by)
);

CREATE TABLE inventory.stock_take_items (
    id                   UUID PRIMARY KEY,
    stock_take_id        UUID           NOT NULL REFERENCES inventory.stock_takes(id) ON DELETE CASCADE,
    product_id           UUID           NOT NULL,
    batch_id             UUID           NOT NULL REFERENCES inventory.inventory_batches(id),
    system_qty_at_freeze NUMERIC(12, 3) NOT NULL,
    counted_qty          NUMERIC(12, 3) NULL,
    variance_qty         NUMERIC(12, 3) NULL,
    note                 VARCHAR(255)
);

CREATE TABLE inventory.stock_transfers (
    id            UUID PRIMARY KEY,
    transfer_code VARCHAR(40) NOT NULL UNIQUE,
    from_store_id UUID        NOT NULL,
    to_store_id   UUID        NOT NULL,
    status        VARCHAR(25) NOT NULL DEFAULT 'REQUESTED',
    created_by    UUID        NOT NULL,
    approved_by   UUID        NULL,
    shipped_at    TIMESTAMPTZ NULL,
    received_at   TIMESTAMPTZ NULL,
    CHECK (from_store_id <> to_store_id)
);

CREATE TABLE inventory.stock_transfer_items (
    id            UUID PRIMARY KEY,
    transfer_id   UUID           NOT NULL REFERENCES inventory.stock_transfers(id) ON DELETE CASCADE,
    product_id    UUID           NOT NULL,
    batch_id      UUID           NOT NULL REFERENCES inventory.inventory_batches(id),
    requested_qty NUMERIC(12, 3) NOT NULL CHECK (requested_qty > 0),
    shipped_qty   NUMERIC(12, 3) NULL,
    received_qty  NUMERIC(12, 3) NULL
);

CREATE TABLE inventory.stock_write_offs (
    id          UUID PRIMARY KEY,
    writeoff_code VARCHAR(40)    NOT NULL UNIQUE,
    store_id    UUID           NOT NULL,
    batch_id    UUID           NOT NULL REFERENCES inventory.inventory_batches(id),
    product_id  UUID           NOT NULL,
    reason_code VARCHAR(30)    NOT NULL, -- EXPIRED, DAMAGED, COLD_CHAIN_BROKEN, SHRINKAGE
    qty_base    NUMERIC(12, 3) NOT NULL CHECK (qty_base > 0),
    total_cost  NUMERIC(12, 2) NOT NULL,
    status      VARCHAR(20)    NOT NULL DEFAULT 'PENDING_APPROVAL',
    created_by  UUID           NOT NULL,
    approved_by UUID           NULL,
    created_at  TIMESTAMPTZ    NOT NULL DEFAULT NOW(),
    CHECK (approved_by IS NULL OR approved_by <> created_by)
);
```

---

## 2.7 Mua hàng & Nhà cung cấp (`procurement`)

### Mục tiêu & Phạm vi
Quản lý toàn bộ chuỗi cung ứng đầu vào: hồ sơ NCC & hợp đồng thương mại, cảnh báo tồn thấp → yêu cầu mua hàng (`PR`), đơn đặt hàng (`PO`), nhận hàng (`GRN`) gắn **QC nhiệt độ & HSD**, đối chiếu 3 chiều (**3-Way Match**) quản lý công nợ phải trả NCC (`AP`), và trả hàng ngược cho NCC (`RTV`) kèm Debit Note cấn trừ công nợ.

### Use case chính
1. Quản lý NCC (`suppliers`) và danh mục sản phẩm nhập (`supplier_products`: giá nhập thỏa thuận, MOQ, `lead_time_days`, điều khoản đổi trả hàng cận date, kỳ hạn thanh toán `NET15`/`NET30`).
2. Cảnh báo hết hàng tự động sinh đề xuất `PR` (hoặc nhân viên kho tự lập `PR`) → duyệt gộp theo NCC tạo `PO`.
3. Nhận hàng theo `PO` qua `GRN` (hỗ trợ giao nhiều đợt *partial delivery*), thực hiện bước **QC** (đo nhiệt độ xe bảo ôn, kiểm tra tỷ lệ HSD còn lại, đếm đạt/loại).
4. Kế toán nhập Hóa đơn GTGT đầu vào của NCC (`supplier_invoices`), chạy **3-Way Match (`PO ↔ GRN ↔ Invoice`)** trước khi phê duyệt thanh toán công nợ (`supplier_payments`).
5. Lập & xuất phiếu **Trả hàng nhà cung cấp (`RTV`)** cho hàng lỗi QC, lô bị thu hồi, hoặc hàng ký gửi cận date → sinh Debit Note trừ công nợ AP.

### Quy tắc nghiệp vụ
- `BR-PUR-01` **Quy tắc nhận HSD (Receiving Shelf-Life Rule):** Từ chối nhận (hoặc cần duyệt ngoại lệ từ Buyer) nếu `exp_date - today < supplier_product.min_receiving_shelf_life_days` (thực tế siêu thị thường yêu cầu còn `>= 2/3` tổng hạn sử dụng).
- `BR-PUR-02` **Kiểm nhiệt độ chuỗi lạnh lúc QC:** Hàng `CHILLED` (`0–4°C`) và `FROZEN` (`<= -18°C`) bắt buộc ghi `measured_temp_c` trên `goods_receipt_items`; vượt ngưỡng → `qc_status = REJECTED`.
- `BR-PUR-03` **3-Way Matching bắt buộc trước chi tiền:** Hóa đơn NCC chỉ chuyển `MATCHED` khi:
  - `invoice.qty == SUM(grn.accepted_qty)` (sai lệch lượng = `0`), và
  - `ABS(invoice.unit_price - po.unit_price) <= 0` (hoặc tổng tiền chênh làm tròn `<= 1.000 VND`).
  Nếu lệch → trạng thái `DISCREPANCY` chờ Buyer & Kế toán xử lý.
- `BR-PUR-04` **Maker–Checker:** Người tạo `PO` hoặc `RTV` không được tự duyệt (`approved_by <> created_by`).
- `BR-PUR-05` **RTV chỉ trả hàng không bị giữ:** Chỉ cho phép lập & xuất RTV trên số lượng `qty_on_hand` chưa bị `reserved_qty` giữ chỗ.

### Edge cases thực tế
- **NCC giao thiếu hoặc nhiều đợt:** PO đặt 100 thùng, giao đợt 1 `60 thùng` → PO chuyển `PARTIALLY_RECEIVED`; nếu NCC báo hết hàng không giao tiếp 40 thùng → Buyer đóng phần thiếu `SHORT_CLOSED`.
- **1 lô giao lẫn hàng đạt & hỏng:** GRN ghi `received_qty = 100`, `accepted_qty = 95` (nhập lô `ACTIVE`), `rejected_qty = 5` (từ chối trả luôn xe giao hoặc nhập `QUARANTINE` chờ lập `RTV`).
- **NCC giao thừa nhẹ hàng nông sản cân ký:** Cho phép vượt `<= 5%` trên PO với nhóm `WEIGHT`; vượt quá bị chặn trừ khi Buyer sửa/duyệt PO.

### State Machine
- `PO`: `DRAFT → PENDING_APPROVAL → APPROVED → SENT → PARTIALLY_RECEIVED → RECEIVED → CLOSED` *(nhánh `SHORT_CLOSED`, `CANCELLED`)*.
- `GRN`: `DRAFT → QC_PENDING → POSTED / REJECTED`.
- `RTV`: `DRAFT → APPROVED → SHIPPED_TO_VENDOR → VENDOR_CONFIRMED → CREDIT_APPLIED`.
- `SupplierInvoice (AP)`: `RECEIVED → MATCHED / DISCREPANCY → APPROVED_FOR_PAYMENT → PARTIALLY_PAID → PAID`.

### Dữ liệu cốt lõi (Schema `procurement`)
```sql
CREATE TABLE procurement.suppliers (
    id                 UUID PRIMARY KEY,
    code               VARCHAR(40)  NOT NULL UNIQUE,
    name               VARCHAR(200) NOT NULL,
    tax_code           VARCHAR(20)  NOT NULL UNIQUE,
    contact_name       VARCHAR(120),
    phone              VARCHAR(20),
    email              VARCHAR(255),
    payment_term_days  INT          NOT NULL DEFAULT 30, -- NET15, NET30
    bank_account_json  JSONB        NULL,
    status             VARCHAR(20)  NOT NULL DEFAULT 'ACTIVE'
);

CREATE TABLE procurement.supplier_products (
    id                            UUID PRIMARY KEY,
    supplier_id                   UUID           NOT NULL REFERENCES procurement.suppliers(id),
    product_id                    UUID           NOT NULL,
    contract_unit_cost            NUMERIC(12, 2) NOT NULL CHECK (contract_unit_cost >= 0),
    moq_base_qty                  NUMERIC(12, 3) NOT NULL DEFAULT 1,
    lead_time_days                INT            NOT NULL DEFAULT 2,
    min_receiving_shelf_life_days INT            NOT NULL DEFAULT 0,
    returnable_near_expiry        BOOLEAN        NOT NULL DEFAULT FALSE,
    UNIQUE (supplier_id, product_id)
);

CREATE TABLE procurement.purchase_requisitions (
    id           UUID PRIMARY KEY,
    pr_code      VARCHAR(40) NOT NULL UNIQUE,
    store_id     UUID        NOT NULL,
    source       VARCHAR(20) NOT NULL, -- MANUAL, LOW_STOCK_ALERT
    status       VARCHAR(25) NOT NULL DEFAULT 'DRAFT', -- DRAFT, APPROVED, CONVERTED_TO_PO, REJECTED
    items_json   JSONB       NOT NULL,
    created_by   UUID        NULL,
    approved_by  UUID        NULL,
    created_at   TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE procurement.purchase_orders (
    id            UUID PRIMARY KEY,
    po_code       VARCHAR(40)    NOT NULL UNIQUE, -- PO-20261220-0018
    store_id      UUID           NOT NULL,
    supplier_id   UUID           NOT NULL REFERENCES procurement.suppliers(id),
    status        VARCHAR(25)    NOT NULL DEFAULT 'DRAFT',
    expected_date DATE           NOT NULL,
    total_amount  NUMERIC(14, 2) NOT NULL DEFAULT 0,
    created_by    UUID           NOT NULL,
    approved_by   UUID           NULL,
    created_at    TIMESTAMPTZ    NOT NULL DEFAULT NOW(),
    CHECK (approved_by IS NULL OR approved_by <> created_by)
);

CREATE TABLE procurement.purchase_order_items (
    id                UUID PRIMARY KEY,
    po_id             UUID           NOT NULL REFERENCES procurement.purchase_orders(id) ON DELETE CASCADE,
    product_id        UUID           NOT NULL,
    ordered_base_qty  NUMERIC(12, 3) NOT NULL CHECK (ordered_base_qty > 0),
    received_base_qty NUMERIC(12, 3) NOT NULL DEFAULT 0,
    unit_cost         NUMERIC(12, 2) NOT NULL CHECK (unit_cost >= 0),
    vat_rate          NUMERIC(4, 2)  NOT NULL DEFAULT 8.00
);

CREATE TABLE procurement.goods_receipts (
    id           UUID PRIMARY KEY,
    grn_code     VARCHAR(40) NOT NULL UNIQUE, -- GRN-20261220-0012
    po_id        UUID        NULL REFERENCES procurement.purchase_orders(id), -- Cho phep NULL o MVP Phase 1
    store_id     UUID        NOT NULL,
    supplier_id  UUID        NOT NULL REFERENCES procurement.suppliers(id),
    status       VARCHAR(20) NOT NULL DEFAULT 'DRAFT', -- DRAFT, QC_PENDING, POSTED, REJECTED
    received_by  UUID        NOT NULL,
    qc_by        UUID        NULL,
    posted_at    TIMESTAMPTZ NULL,
    created_at   TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE procurement.goods_receipt_items (
    id              UUID PRIMARY KEY,
    grn_id          UUID           NOT NULL REFERENCES procurement.goods_receipts(id) ON DELETE CASCADE,
    po_item_id      UUID           NULL REFERENCES procurement.purchase_order_items(id),
    product_id      UUID           NOT NULL,
    batch_code      VARCHAR(60)    NOT NULL,
    mfg_date        DATE           NULL,
    exp_date        DATE           NULL,
    received_qty    NUMERIC(12, 3) NOT NULL CHECK (received_qty > 0),
    accepted_qty    NUMERIC(12, 3) NOT NULL CHECK (accepted_qty >= 0),
    rejected_qty    NUMERIC(12, 3) NOT NULL DEFAULT 0 CHECK (rejected_qty >= 0),
    unit_cost       NUMERIC(12, 2) NOT NULL CHECK (unit_cost >= 0),
    measured_temp_c NUMERIC(5, 2)  NULL,
    qc_status       VARCHAR(20)    NOT NULL DEFAULT 'PENDING', -- PENDING, PASSED, PARTIAL, REJECTED
    qc_note         VARCHAR(300),
    CHECK (accepted_qty + rejected_qty = received_qty)
);

CREATE TABLE procurement.return_to_vendors (
    id               UUID PRIMARY KEY,
    rtv_code         VARCHAR(40)    NOT NULL UNIQUE,
    store_id         UUID           NOT NULL,
    supplier_id      UUID           NOT NULL REFERENCES procurement.suppliers(id),
    reason_code      VARCHAR(30)    NOT NULL, -- QC_FAILED, NEAR_EXPIRY_CONSIGNMENT, RECALL, DAMAGED_ON_ARRIVAL
    status           VARCHAR(25)    NOT NULL DEFAULT 'DRAFT',
    total_debit_amt  NUMERIC(14, 2) NOT NULL DEFAULT 0,
    created_by       UUID           NOT NULL,
    approved_by      UUID           NULL,
    shipped_at       TIMESTAMPTZ    NULL,
    created_at       TIMESTAMPTZ    NOT NULL DEFAULT NOW(),
    CHECK (approved_by IS NULL OR approved_by <> created_by)
);

CREATE TABLE procurement.return_to_vendor_items (
    id         UUID PRIMARY KEY,
    rtv_id     UUID           NOT NULL REFERENCES procurement.return_to_vendors(id) ON DELETE CASCADE,
    product_id UUID           NOT NULL,
    batch_id   UUID           NOT NULL, -- ID-only -> inventory.inventory_batches
    qty_base   NUMERIC(12, 3) NOT NULL CHECK (qty_base > 0),
    unit_cost  NUMERIC(12, 2) NOT NULL
);

CREATE TABLE procurement.supplier_invoices (
    id             UUID PRIMARY KEY,
    supplier_id    UUID           NOT NULL REFERENCES procurement.suppliers(id),
    po_id          UUID           NOT NULL REFERENCES procurement.purchase_orders(id),
    invoice_no     VARCHAR(60)    NOT NULL,
    invoice_date   DATE           NOT NULL,
    due_date       DATE           NOT NULL,
    invoice_amount NUMERIC(14, 2) NOT NULL,
    debit_applied  NUMERIC(14, 2) NOT NULL DEFAULT 0, -- Can tru tu RTV
    paid_amount    NUMERIC(14, 2) NOT NULL DEFAULT 0,
    match_status   VARCHAR(25)    NOT NULL DEFAULT 'RECEIVED', -- RECEIVED, MATCHED, DISCREPANCY, APPROVED_FOR_PAYMENT, PARTIALLY_PAID, PAID
    UNIQUE (supplier_id, invoice_no)
);

CREATE TABLE procurement.supplier_payments (
    id           UUID PRIMARY KEY,
    invoice_id   UUID           NOT NULL REFERENCES procurement.supplier_invoices(id),
    amount       NUMERIC(14, 2) NOT NULL CHECK (amount > 0),
    payment_ref  VARCHAR(100)   NOT NULL,
    paid_at      TIMESTAMPTZ    NOT NULL DEFAULT NOW(),
    created_by   UUID           NOT NULL
);
```
