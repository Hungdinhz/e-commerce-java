# 05 — Bảy Luồng Nghiệp Vụ End-to-End Chuẩn Siêu Thị

> Tài liệu mô tả trực quan **7 quy trình nghiệp vụ cốt lõi từ đầu đến cuối** (kèm sơ đồ Mermaid và nhánh ngoại lệ/bù trừ) để đối chiếu khi viết code từng module và xây dựng kịch bản Integration Test.

---

## Luồng 1 — Đặt hàng → Thanh toán → Đóng gói FEFO → Giao → Hoàn tất

```mermaid
sequenceDiagram
    actor C as Khach hang
    participant O as Ordering
    participant ST as Store
    participant PR as Promotion
    participant IN as Inventory
    participant PA as Payment / VNPay
    participant FU as Fulfillment (Picker & Shipper)
    participant TX as E-Invoice & Loyalty

    C->>O: 1. POST /orders (Header: Idempotency-Key, slotId, address, vouchers, points, method)
    O->>O: 2. Kiem tra idempotency_keys (trung key+hash -> tra lai ket qua cu)
    O->>PR: 3. Chay Pricing Pipeline 4 tang + phan bo Pro-Rata
    O->>ST: 4. Atomic reserve delivery_slot (booked_orders + 1)
    O->>IN: 5. Tang 1: Sort (store_id, product_id) -> FOR UPDATE -> Reserve tong ton ban duoc
    O->>PR: 6. Atomic claim voucher + burn diem Loyalty (neu co)
    O->>O: 7. Luu snapshot orders + order_items + order_status_history
    O->>PA: 8. Tao giao dich Payment (COD hoac URL VNPay/Mock TTL 15p)
    alt Online Prepaid (VNPay / MoMo / Mock)
        C->>PA: 9a. Thanh toan -> IPN Server-to-Server (verify HMAC + amount) -> SUCCEEDED
        PA->>O: 9b. Chuyen CONFIRMED + doi reservation HELD -> COMMITTED
    else COD
        O->>O: 9c. PLACED -> CONFIRMED (reservation COMMITTED ngay)
    end
    O-->>FU: 10. Event -> Sinh PickList (nhom AMBIENT -> CHILLED -> FRESH -> FROZEN + goi y lo FEFO)
    FU->>IN: 11. Picker quet barcode SKU & lo FEFO thuc te (+ can hang WEIGHT) -> Tru batch & nha reservation
    FU->>O: 12. PACKED -> Tat toan chenh lech short-pick/can -> Partial Refund neu prepaid thua tien
    FU->>C: 13. Ban giao Shipper -> OUT_FOR_DELIVERY -> Chup POD (+ thu COD) -> DELIVERED
    O-->>TX: 14. Event DELIVERED -> Xuat HDDT may tinh tien (ND 70/2025) + Ghi COGS theo lo FEFO
    O-->>TX: 15. Sau 24h (hoac khach xac nhan) -> COMPLETED -> Cong diem Loyalty & tang sold_count
```

**Các điểm kiểm tra bắt buộc khi tự test Luồng 1:**
- Kiểm tra `order_items` có chụp đúng `vat_rate_snapshot`, `conversion_factor`, `allocated_discount_amount`.
- Kiểm tra tổng `allocated_discount_amount` bằng đúng `order_voucher_discount + loyalty_discount_amount` (không lệch 1 VND).
- Kiểm tra sau khi Picker hoàn tất đóng gói: `store_stock_balances.reserved_qty` giảm đúng lượng đã giữ ban đầu, `sellable_on_hand` giảm đúng lượng nhặt thực tế, và `stock_movements` có bản ghi `DEDUCT_SALE` gắn đúng `batch_id` & `unit_cost`.

---

## Luồng 2 — Hủy đơn hàng (3 kịch bản theo thời điểm hủy)

```mermaid
flowchart TD
    REQ["Yeu cau huy don (Khach / Job qua 15p / Cua hang / CSKH)"] --> CHK{"Trang thai don hien tai?"}
    CHK -->|"PENDING_PAYMENT"| C1["1. Chuyen CANCELLED -> Nha delivery_slot + Nha reservation (RELEASED) + Hoan voucher + Hoan diem burn (REFUND_BURN)"]
    CHK -->|"PLACED / CONFIRMED (chua PICKING)"| C2["2. Chuyen CANCELLED + Huy PickList (OPEN) + Nha slot/reservation/voucher/diem burn"]
    C2 --> PAID{"payment_status == PAID?"}
    PAID -->|"Co"| REF1["Tao payment.refunds (Full Refund) + Gui email xac nhan huy & hoan tien"]
    PAID -->|"Khong (COD)"| NOTI1["Gui email xac nhan huy don"]
    CHK -->|"PICKING / PACKED (chi Manager/CSKH duyet)"| C3["3. Huy don -> Picker tra hang ve dung lo ke (RETURN_RESTOCK) + Huy PickList/Shipment + Hoan voucher/diem + Full Refund neu PAID"]
    CHK -->|"OUT_FOR_DELIVERY tro di"| DENY["Tu choi huy truc tiep -> Xu ly theo Luong 3 (Giao that bai) hoac Luong 4 (Doi tra)"]
```

**Nhánh đặc biệt — Late Payment sau khi Job 15 phút vừa hủy đơn:**
1. Phút 15:00 — Job hủy đơn chuyển `PENDING_PAYMENT → CANCELLED`, nhả tồn kho/slot/voucher.
2. Phút 15:02 — IPN VNPay báo `SUCCEEDED` do khách bấm thanh toán ở giây cuối.
3. `PaymentService` vẫn cập nhật `payments.status = SUCCEEDED`, **không mở lại đơn**, lập tức tạo `payment.refunds` (`reason_code = LATE_PAYMENT_AFTER_EXPIRY`) và gửi email thông báo hoàn tiền tự động.

---

## Luồng 3 — Giao thất bại → Giao lại hoặc Hủy hoàn kho

```mermaid
flowchart TD
    FAIL["1. Shipper bao DELIVERY_FAILED (khong nghe may / sai dia chi / tu choi) + log/anh"] --> FRESH{"2. Don co chua hang FRESH / CHILLED / FROZEN?"}
    FRESH -->|"Co"| S1{"Con kip giao lai trong cung buoi va giu lanh?"}
    S1 -->|"Co (lan 1)"| R1["3a. Len lich giao lai trong ca (RETRY_SCHEDULED -> OUT_FOR_DELIVERY)"]
    S1 -->|"Khong / Lan 2 van fail"| H1["3b. Huy don (CANCELLED): Do tuoi/lanh kiem tra -> thuong WRITE_OFF (dut chuoi lanh); do kho nhap lai lo (RETURN_RESTOCK)"]
    FRESH -->|"Khong (100% AMBIENT)"| S2{"attempt_count < 2?"}
    S2 -->|"Co"| R2["3c. CSKH goi khach dat lai slot -> Giao lai (toi da 2 lan trong 48h)"]
    S2 -->|"Khong"| H2["3d. Tra ve chi nhanh -> Nhap lai lo kho (RETURN_RESTOCK) + Huy don"]
    H1 --> P{"4. Don da thanh toan online?"}
    H2 --> P
    P -->|"Co"| RF["5a. Hoan tien qua payment.refunds (co the khau tru phi ship chieu di neu khach tu choi khong do loi sieu thi, theo chinh sach cong khai)"]
    P -->|"Khong (COD)"| END["5b. Dong don (khong thu COD) + hoan diem burn + ghi but toan chi phi huy neu co"]
```

---

## Luồng 4 — Khách trả hàng → Hoàn tiền (+ HĐĐT điều chỉnh & Thu hồi điểm)

```mermaid
flowchart LR
    A["1. Khach gui yeu cau tra hang kem anh/video"] --> B["2. Kiem tra han & nhom hang: Tuoi/Mat/Dong <= 24h | Kho <= 7 ngay"]
    B --> C["3. CSKH / Store Manager xem bang chung & duyet (APPROVE)"]
    C --> D{"4. Phan nhanh theo storage_type"}
    D -->|"FRESH / CHILLED / FROZEN"| E1["5a. REFUND_ONLY (cam nhap lai kho vi an toan thuc pham)"]
    D -->|"AMBIENT"| E2["5b. Thu hoi hang ve cua hang -> Kho kiem tra nguyen tem seal"]
    E2 --> E3{"Dat QC ban lai?"}
    E3 -->|"Co"| E4["Nhap lai lo goc (RETURN_RESTOCK)"]
    E3 -->|"Khong (rach/vo)"| E5["Lap phieu huy (WRITE_OFF)"]
    E1 --> F["6. Tinh tien hoan theo actual_line_amount (pro-rata)"]
    E4 --> F
    E5 --> F
    F --> G["7. Tao payment.refunds (VNPay/MoMo API hoac CK ngan hang voi COD)"]
    F --> H["8. Phat hanh HDDT dieu chinh giam (ND 70/2025 - KHONG xoa hoa don cu)"]
    F --> I["9. Thu hoi diem Loyalty da earn (CLAWBACK_EARN) & ghi but toan giam doanh thu"]
```

---

## Luồng 5 — Nhập hàng từ Nhà cung cấp (PR → PO → GRN → QC → Kho & Công nợ AP)

```mermaid
flowchart LR
    A["1. Canh bao ton <= reorder_point hoac NV kho tao PR"] --> B["2. Manager/Buyer duyet PR -> Gom theo NCC tao PO (APPROVED -> SENT)"]
    B --> C["3. Xe NCC giao hang -> Tao phieu nhan GRN (DRAFT, ho tro giao nhieu dot)"]
    C --> D["4. QC kiem tra: nhiet do xe lanh + HSD con >= 2/3 vong doi + bao bi"]
    D --> E{"5. Ket qua QC"}
    E -->|"Dat (accepted_qty)"| F["6a. POST GRN -> Tao lo inventory_batches + Cong sellable_on_hand + Ghi stock_movements (unit_cost)"]
    E -->|"Khong dat (rejected_qty)"| G["6b. Tu choi tai cho hoac nhap tam QUARANTINE cho lap RTV"]
    F --> H["7. NCC gui Hoa don GTGT -> Ke toan chay 3-Way Match (PO <-> GRN <-> Invoice)"]
    H --> I{"8. Khop?"}
    I -->|"Khop"| J["9a. Ghi cong no AP (APPROVED_FOR_PAYMENT) -> Chi tra theo han NET15/NET30"]
    I -->|"Lech gia/luong"| K["9b. Treo DISCREPANCY -> Buyer lam viec lai voi NCC"]
```

---

## Luồng 6 — Trả hàng cho Nhà cung cấp (RTV & Cấn trừ công nợ)

```mermaid
flowchart LR
    A["1. Phat hien hang loi QC/QUARANTINE, lo thu hoi NSX, hoac hang ky gui can date"] --> B["2. NV kho tao phieu RTV chon dung batch_id & so luong (<= chua bi reserve)"]
    B --> C["3. Buyer & Store Manager duyet RTV (Maker-Checker: approved_by <> created_by)"]
    C --> D["4. Xuat kho ban giao NCC (SHIPPED_TO_VENDOR): Tru batch.qty_on_hand & sellable_on_hand + Ghi movement RETURN_TO_VENDOR"]
    D --> E["5. NCC ky xac nhan nhan hang (VENDOR_CONFIRMED) + xuat chung tu tra hang"]
    E --> F["6. Ke toan lap Debit Note can tru truc tiep vao cong no phai tra AP (supplier_invoices.debit_applied)"]
```

---

## Luồng 7 — Hàng hết hạn & Hao hụt tự nhiên (FEFO Expiry Sweep & Shrinkage)

```mermaid
flowchart TD
    J["1. Job quet FEFO luc 00:05 hang ngay (+ moi gio voi hang tuoi)"] --> C{"2. So sanh exp_date voi CURRENT_DATE"}
    C -->|"exp_date <= today + warn_days (vd 14d)"| N1["Chuyen batch -> NEAR_EXPIRY + Canh bao Manager + Goi y tao Clearance Markdown giam 30-50%"]
    C -->|"exp_date < today + min_shelf_life_days"| N2["Chuyen batch -> BELOW_MIN_SHELF_LIFE: Tru khoi sellable_on_hand online (SHELF_LIFE_HOLD), chi ban xa tai quay / RTV neu ky gui"]
    C -->|"exp_date <= today"| N3["Chuyen batch -> EXPIRED: Tru khoi sellable_on_hand (neu con) + Khoa xuat ban"]
    N3 --> W["3. NV kho thu gom hang thuc te -> Lap phieu WRITE_OFF (hoac SHRINKAGE neu hao hut rau cu)"]
    W --> APP["4. Store Manager duyet (Maker-Checker; vuot dinh muc can Admin/Ke toan)"]
    APP --> LED["5. Tru batch.qty_on_hand -> Ghi stock_movements (WRITE_OFF_EXPIRED) + Ghi but toan chi phi hao hut (TK 6329) theo unit_cost"]
```
