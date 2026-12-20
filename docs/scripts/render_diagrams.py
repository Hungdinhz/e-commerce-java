#!/usr/bin/env python3
"""Generate 9 crisp Vietnamese PNG architecture & business flow diagrams (200 DPI)
for Supermarket-Ecommerce-Blueprint-v1.docx.
"""
from pathlib import Path
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

# Configure Vietnamese-capable Windows font stack
plt.rcParams["font.family"] = "sans-serif"
plt.rcParams["font.sans-serif"] = ["Segoe UI", "Arial", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "word" / "diagrams"
OUT_DIR.mkdir(parents=True, exist_ok=True)

# Clean modern executive color palette
C_NAVY = "#0F2942"
C_BLUE = "#1D4ED8"
C_BLUE_BG = "#EFF6FF"
C_BLUE_BD = "#3B82F6"
C_TEAL = "#0F766E"
C_TEAL_BG = "#F0FDFA"
C_TEAL_BD = "#14B8A6"
C_GREEN = "#15803D"
C_GREEN_BG = "#F0FDF4"
C_GREEN_BD = "#22C55E"
C_AMBER = "#B45309"
C_AMBER_BG = "#FFFBEB"
C_AMBER_BD = "#F59E0B"
C_RED = "#B91C1C"
C_RED_BG = "#FEF2F2"
C_RED_BD = "#EF4444"
C_PURPLE = "#6D28D9"
C_PURPLE_BG = "#F5F3FF"
C_PURPLE_BD = "#8B5CF6"
C_SLATE = "#334155"
C_SLATE_BG = "#F8FAFC"
C_SLATE_BD = "#94A3B8"
C_MUTED = "#64748B"


def new_canvas(title: str, subtitle: str, figsize=(13.2, 7.4)):
    fig, ax = plt.subplots(figsize=figsize, dpi=200)
    fig.patch.set_facecolor("white")
    ax.set_facecolor("white")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    # Header bar
    hdr = FancyBboxPatch(
        (0.015, 0.905), 0.97, 0.08,
        boxstyle="round,pad=0.005,rounding_size=0.012",
        facecolor=C_NAVY, edgecolor="none", zorder=2
    )
    ax.add_patch(hdr)
    ax.text(0.035, 0.953, title, color="white", fontsize=13.5, fontweight="bold", va="center", zorder=3)
    ax.text(0.035, 0.922, subtitle, color="#CBD5E1", fontsize=8.8, va="center", zorder=3)
    return fig, ax


def draw_group(ax, x, y, w, h, title, fc=C_SLATE_BG, ec=C_SLATE_BD, tc=C_NAVY, ls="--"):
    box = FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.004,rounding_size=0.014",
        facecolor=fc, edgecolor=ec, linewidth=1.3, linestyle=ls, zorder=1
    )
    ax.add_patch(box)
    ax.text(x + 0.012, y + h - 0.016, title, color=tc, fontsize=9.2, fontweight="bold", va="top", zorder=2)


def draw_box(ax, x, y, w, h, title, sub="", fc=C_BLUE_BG, ec=C_BLUE_BD, tc=C_NAVY,
             title_size=9.0, sub_size=7.6, lw=1.4, zorder=4):
    box = FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.004,rounding_size=0.012",
        facecolor=fc, edgecolor=ec, linewidth=lw, zorder=zorder
    )
    ax.add_patch(box)
    cx = x + w / 2
    if sub:
        nt = title.count("\n") + 1
        ns = sub.count("\n") + 1
        total = nt + ns
        # Dynamically partition vertical height by line weight so multi-line titles never touch subtitles
        title_y = y + h * (1.0 - (nt / (total + 0.5)) * 0.52 - 0.08)
        sub_y = y + h * ((ns / (total + 0.5)) * 0.46 + 0.08)
        ax.text(cx, title_y, title, color=tc, fontsize=title_size, fontweight="bold",
                ha="center", va="center", linespacing=1.15, zorder=zorder + 1)
        ax.text(cx, sub_y, sub, color=C_SLATE, fontsize=sub_size,
                ha="center", va="center", linespacing=1.18, zorder=zorder + 1)
    else:
        ax.text(cx, y + h / 2, title, color=tc, fontsize=title_size, fontweight="bold",
                ha="center", va="center", linespacing=1.18, zorder=zorder + 1)


def draw_arrow(ax, x1, y1, x2, y2, label="", color=C_SLATE, ls="-", rad=0.0,
               lx=None, ly=None, fontsize=7.5, lw=1.35):
    arr = FancyArrowPatch(
        (x1, y1), (x2, y2),
        arrowstyle="-|>,head_length=6,head_width=3.5",
        connectionstyle=f"arc3,rad={rad}",
        color=color, linestyle=ls, linewidth=lw, zorder=6
    )
    ax.add_patch(arr)
    if label:
        mx = lx if lx is not None else (x1 + x2) / 2
        my = ly if ly is not None else (y1 + y2) / 2 + 0.016
        ax.text(
            mx, my, label, color=color, fontsize=fontsize, fontweight="bold",
            ha="center", va="center", zorder=7,
            bbox=dict(boxstyle="round,pad=0.18", facecolor="white", edgecolor="none", alpha=0.88)
        )


def save_fig(fig, filename: str):
    out = OUT_DIR / filename
    fig.savefig(out, dpi=200, bbox_inches="tight", pad_inches=0.08)
    plt.close(fig)
    print(f"Rendered: {out.name}")


# 1. System Architecture
def render_01_system_architecture():
    fig, ax = new_canvas(
        "Hình 1 — Kiến Trúc Tổng Thể: Modular Monolith (15 Modules, 16 Schemas) & Hạ Tầng Phase 3",
        "Spring Boot 4.0.6 · Java 25 · PostgreSQL 16 · Next.js 16.3.4 · Redis 7 · Kafka KRaft · MinIO · OpenTelemetry"
    )
    # Top Clients
    draw_box(ax, 0.03, 0.785, 0.28, 0.09, "Khách hàng (Next.js 16 Storefront)", "Chọn chi nhánh · Mua sắm · Theo dõi đơn", C_BLUE_BG, C_BLUE_BD, C_BLUE)
    draw_box(ax, 0.36, 0.785, 0.28, 0.09, "Nội bộ (Picker / Kho / Admin / Kế toán)", "Nhặt FEFO · PO/GRN/RTV · COD · Báo cáo", C_TEAL_BG, C_TEAL_BD, C_TEAL)
    draw_box(ax, 0.69, 0.785, 0.28, 0.09, "Đối tác ngoài (VNPay / MoMo / HĐĐT)", "IPN Webhook HMAC · Mock Provider (V1)", C_AMBER_BG, C_AMBER_BD, C_AMBER)

    # Monolith Container
    draw_group(ax, 0.025, 0.255, 0.95, 0.482, "Spring Boot 4.0.6 Modular Monolith — com.example.e_commerce_java (Port 8082)", "#F8FAFC", C_NAVY, C_NAVY, "-")
    draw_box(ax, 0.045, 0.630, 0.91, 0.055, "Security & Cross-Cutting Layer: OAuth2 Resource Server (RS256 + JWKS) · RBAC + Store Scope · Idempotency · Audit Log", "", "#E0E7FF", "#4F46E5", "#312E81", title_size=8.6)

    # 15 Modules in 3 rows x 5 cols
    modules = [
        ("01. identity", "Auth, RBAC, Audit", C_PURPLE_BG, C_PURPLE_BD, C_PURPLE),
        ("02. store", "Chi nhánh, Slots", C_BLUE_BG, C_BLUE_BD, C_BLUE),
        ("03. catalog", "SKU đa ĐVT, VAT", C_BLUE_BG, C_BLUE_BD, C_BLUE),
        ("04. promotion", "Giá 4 tầng, Loyalty", C_BLUE_BG, C_BLUE_BD, C_BLUE),
        ("05. cart", "Giỏ theo store", C_BLUE_BG, C_BLUE_BD, C_BLUE),
        ("06. ordering", "Checkout, State", C_GREEN_BG, C_GREEN_BD, C_GREEN),
        ("07. payment", "COD, VNPay, Refund", C_GREEN_BG, C_GREEN_BD, C_GREEN),
        ("08. inventory", "Tồn 2 tầng, FEFO", C_TEAL_BG, C_TEAL_BD, C_TEAL),
        ("09. procurement", "PR/PO/GRN/RTV/AP", C_TEAL_BG, C_TEAL_BD, C_TEAL),
        ("10. fulfillment", "PickList, Ship, COD", C_TEAL_BG, C_TEAL_BD, C_TEAL),
        ("11. aftersales", "Đổi trả tươi/khô", C_AMBER_BG, C_AMBER_BD, C_AMBER),
        ("12. support", "CSKH Ticket, SLA", C_AMBER_BG, C_AMBER_BD, C_AMBER),
        ("13. einvoice", "HĐĐT NĐ 70, COGS", C_AMBER_BG, C_AMBER_BD, C_AMBER),
        ("14. reporting", "5 nhóm Dashboard", C_PURPLE_BG, C_PURPLE_BD, C_PURPLE),
        ("15. notification", "Email/Mailpit/Log", C_PURPLE_BG, C_PURPLE_BD, C_PURPLE),
    ]
    cw, ch = 0.168, 0.095
    gx, gy = 0.017, 0.022
    start_x, start_y = 0.045, 0.515
    for idx, (mtitle, msub, fc, ec, tc) in enumerate(modules):
        r, c = divmod(idx, 5)
        mx = start_x + c * (cw + gx)
        my = start_y - r * (ch + gy)
        draw_box(ax, mx, my, cw, ch, mtitle, msub, fc, ec, tc, title_size=8.6, sub_size=7.3)

    # Arrows top to monolith
    draw_arrow(ax, 0.17, 0.785, 0.17, 0.74, "REST + JWT", C_BLUE, lx=0.225, ly=0.763)
    draw_arrow(ax, 0.50, 0.785, 0.50, 0.74, "REST + RBAC", C_TEAL, lx=0.558, ly=0.763)
    draw_arrow(ax, 0.83, 0.785, 0.83, 0.74, "IPN HMAC", C_AMBER, lx=0.888, ly=0.763)

    # Bottom Infra Layer
    draw_group(ax, 0.025, 0.025, 0.95, 0.178, "Tầng Hạ Tầng Docker Compose (Bật từng Profile chống ngộp)", "#F1F5F9", C_SLATE_BD, C_NAVY, "--")
    infra = [
        ("PostgreSQL 16", "Profile: core\n16 Schemas (OLTP)", C_BLUE_BG, C_BLUE_BD, C_BLUE),
        ("Mailpit SMTP", "Profile: mail\nEmail Dev (:8025)", C_GREEN_BG, C_GREEN_BD, C_GREEN),
        ("Redis 7", "Profile: cache\nCache·Cart·Lua·RL", C_RED_BG, C_RED_BD, C_RED),
        ("Kafka KRaft + UI", "Profile: messaging\nOutbox · 15 Topics", C_AMBER_BG, C_AMBER_BD, C_AMBER),
        ("MinIO + OTel", "storage / observability\nS3 · Jaeger · Prom", C_PURPLE_BG, C_PURPLE_BD, C_PURPLE),
    ]
    for i, (t, s, fc, ec, tc) in enumerate(infra):
        ix = 0.045 + i * (0.168 + 0.017)
        draw_box(ax, ix, 0.042, 0.168, 0.115, t, s, fc, ec, tc, title_size=8.5, sub_size=7.2)
        ls = "-" if i < 2 else "--"
        draw_arrow(ax, ix + 0.084, 0.255, ix + 0.084, 0.206, "Phase 1" if i < 2 else "Phase 3", tc, ls=ls, lx=ix + 0.125, ly=0.231, fontsize=7.0)

    save_fig(fig, "01-system-architecture.png")


# 2. Order State Machine
def render_02_order_state_machine():
    fig, ax = new_canvas(
        "Hình 2 — Vòng Đời Đơn Hàng Siêu Thị (Order State Machine)",
        "Mọi chuyển trạng thái đi qua OrderStateMachine.assertCanTransition() & ghi ordering.order_status_history"
    )
    # Main happy path row
    draw_box(ax, 0.03, 0.72, 0.16, 0.09, "PENDING_PAYMENT", "Online (TTL 15p)", C_AMBER_BG, C_AMBER_BD, C_AMBER, 8.3, 7.2)
    draw_box(ax, 0.03, 0.54, 0.16, 0.09, "PLACED", "Đơn COD", C_BLUE_BG, C_BLUE_BD, C_BLUE, 8.6, 7.2)
    draw_box(ax, 0.25, 0.63, 0.145, 0.09, "CONFIRMED", "Giữ kho COMMITTED", C_BLUE_BG, C_BLUE_BD, C_BLUE, 8.6, 7.2)
    draw_box(ax, 0.445, 0.63, 0.145, 0.09, "PICKING", "Picker quét FEFO", C_TEAL_BG, C_TEAL_BD, C_TEAL, 8.6, 7.2)
    draw_box(ax, 0.64, 0.63, 0.145, 0.09, "PACKED", "Tách túi lạnh · Tất toán", C_TEAL_BG, C_TEAL_BD, C_TEAL, 8.6, 7.2)

    # Delivery branches
    draw_box(ax, 0.825, 0.74, 0.15, 0.085, "READY_FOR_PICKUP", "Click & Collect (OTP)", C_PURPLE_BG, C_PURPLE_BD, C_PURPLE, 7.8, 7.0)
    draw_box(ax, 0.825, 0.53, 0.15, 0.085, "OUT_FOR_DELIVERY", "Giao Shipper / 3PL", C_BLUE_BG, C_BLUE_BD, C_BLUE, 7.9, 7.0)

    # Delivered & Completed
    draw_box(ax, 0.635, 0.32, 0.155, 0.09, "DELIVERED", "Ảnh POD · Xuất HĐĐT", C_GREEN_BG, C_GREEN_BD, C_GREEN, 8.6, 7.2)
    draw_box(ax, 0.83, 0.32, 0.145, 0.09, "COMPLETED", "Sau 24h · Cộng điểm", "#DCFCE7", C_GREEN, C_GREEN, 8.6, 7.2)

    # Exception nodes
    draw_box(ax, 0.24, 0.32, 0.19, 0.095, "CANCELLED", "Nhả slot/kho/voucher\nFull Refund nếu PAID", C_RED_BG, C_RED_BD, C_RED, 8.6, 7.2)
    draw_box(ax, 0.45, 0.12, 0.175, 0.09, "DELIVERY_FAILED", "Đồ khô giao lại ≤2 lần\nĐồ tươi không qua đêm", C_AMBER_BG, C_AMBER_BD, C_AMBER, 8.2, 7.0)
    draw_box(ax, 0.66, 0.12, 0.145, 0.09, "RETURN_REQUESTED", "Tươi ≤24h | Khô ≤7d", C_AMBER_BG, C_AMBER_BD, C_AMBER, 7.8, 7.0)
    draw_box(ax, 0.835, 0.12, 0.14, 0.09, "PARTIAL / RETURNED", "Hoàn tiền + HĐ điều chỉnh", C_RED_BG, C_RED_BD, C_RED, 7.6, 6.8)

    # Happy path arrows
    draw_arrow(ax, 0.19, 0.76, 0.25, 0.695, "IPN OK", C_GREEN, lx=0.22, ly=0.745)
    draw_arrow(ax, 0.19, 0.585, 0.25, 0.655, "Xác nhận", C_BLUE, lx=0.22, ly=0.60)
    draw_arrow(ax, 0.395, 0.675, 0.445, 0.675, "Nhận", C_TEAL, lx=0.42, ly=0.702)
    draw_arrow(ax, 0.59, 0.675, 0.64, 0.675, "Đóng gói", C_TEAL, lx=0.615, ly=0.702)
    draw_arrow(ax, 0.785, 0.70, 0.825, 0.77, "", C_PURPLE)
    draw_arrow(ax, 0.785, 0.65, 0.825, 0.58, "", C_BLUE)
    draw_arrow(ax, 0.89, 0.74, 0.75, 0.41, "OTP OK", C_GREEN, rad=-0.12, lx=0.80, ly=0.49)
    draw_arrow(ax, 0.86, 0.53, 0.76, 0.41, "POD OK", C_GREEN, lx=0.835, ly=0.46)
    draw_arrow(ax, 0.79, 0.365, 0.83, 0.365, "+24h", C_GREEN, lx=0.81, ly=0.39)

    # Cancel arrows
    draw_arrow(ax, 0.11, 0.72, 0.27, 0.415, "Hết 15p / Lỗi TT", C_RED, rad=0.18, lx=0.13, ly=0.47)
    draw_arrow(ax, 0.15, 0.54, 0.29, 0.415, "Hủy", C_RED, lx=0.21, ly=0.46)
    draw_arrow(ax, 0.32, 0.63, 0.32, 0.415, "Khách / CH hủy", C_RED, lx=0.37, ly=0.51)
    draw_arrow(ax, 0.48, 0.63, 0.38, 0.415, "Hết sạch hàng", C_RED, lx=0.46, ly=0.50)

    # Delivery failed & return arrows
    draw_arrow(ax, 0.825, 0.55, 0.57, 0.21, "Không nghe / Từ chối", C_AMBER, rad=0.12, lx=0.57, ly=0.43)
    draw_arrow(ax, 0.53, 0.21, 0.825, 0.535, "Giao lại", C_BLUE, ls="--", rad=-0.12, lx=0.63, ly=0.24)
    draw_arrow(ax, 0.45, 0.175, 0.335, 0.32, "Hủy / Hoàn kho", C_RED, lx=0.34, ly=0.22)
    draw_arrow(ax, 0.71, 0.32, 0.72, 0.21, "Khiếu nại", C_AMBER, lx=0.76, ly=0.265)
    draw_arrow(ax, 0.805, 0.165, 0.835, 0.165, "Duyệt", C_RED, lx=0.82, ly=0.195)

    # Legend note
    draw_box(ax, 0.03, 0.04, 0.38, 0.145, "Quy tắc chuyển trạng thái cốt lõi",
             "• Khách tự hủy chỉ trước PICKING.\n• Late Payment IPN sau 15p: KHÔNG hồi sinh đơn -> Auto-Refund.\n• Split Shipment (V1.5): PACKED -> PARTIALLY_DELIVERED -> DELIVERED.",
             C_SLATE_BG, C_SLATE_BD, C_NAVY, title_size=8.2, sub_size=7.2)

    save_fig(fig, "02-order-state-machine.png")


# 3. E2E Order Checkout -> Fulfillment -> E-Invoice
def render_03_e2e_checkout_fulfillment():
    fig, ax = new_canvas(
        "Hình 3 — Luồng 1 End-to-End: Đặt Hàng → Thanh Toán IPN → Đóng Gói FEFO → Giao → HĐĐT",
        "Đồng bộ (Sync) tại bước giữ slot/tồn kho lúc Checkout · Bất đồng bộ (Event/Outbox) cho PickList, HĐĐT, Loyalty & Email"
    )
    steps_top = [
        ("1. Checkout", "Header Idempotency-Key\nValidate & Re-price 4 tầng", C_BLUE_BG, C_BLUE_BD, C_BLUE),
        ("2. Khóa Slot & Kho", "Atomic slot +1\nLock balance sort ASC (Tầng 1)", C_TEAL_BG, C_TEAL_BD, C_TEAL),
        ("3. Snapshot & Pay", "Lưu Order/VAT/Pro-rata\nCOD hoặc URL VNPay (15p)", C_BLUE_BG, C_BLUE_BD, C_BLUE),
        ("4. IPN Webhook", "Verify HMAC-SHA512\nĐổi HELD -> COMMITTED", C_AMBER_BG, C_AMBER_BD, C_AMBER),
    ]
    steps_bot = [
        ("5. Pick List FEFO", "Chia vùng: Khô->Mát->Tươi->Đông\nQuét lô FEFO & cân WEIGHT", C_TEAL_BG, C_TEAL_BD, C_TEAL),
        ("6. Đóng gói & Tất toán", "Trừ lô thực + Sổ cái\nPartial Refund nếu thiếu/hụt", C_GREEN_BG, C_GREEN_BD, C_GREEN),
        ("7. Giao & Đối soát COD", "Shipper chụp POD / OTP\nCập nhật cod_collected", C_GREEN_BG, C_GREEN_BD, C_GREEN),
        ("8. HĐĐT & Loyalty", "Xuất HĐĐT MTT (NĐ 70)\nGhi COGS · +24h cộng điểm", C_PURPLE_BG, C_PURPLE_BD, C_PURPLE),
    ]
    w, h = 0.21, 0.175
    gap = 0.032
    x0 = 0.03
    for i, (t, s, fc, ec, tc) in enumerate(steps_top):
        x = x0 + i * (w + gap)
        draw_box(ax, x, 0.62, w, h, t, s, fc, ec, tc, 9.2, 7.7)
        if i < 3:
            draw_arrow(ax, x + w, 0.708, x + w + gap, 0.708, "Sync" if i < 2 else "Server IPN", C_SLATE, lx=x + w + gap / 2, ly=0.735, fontsize=7.0)

    # Vertical connector 4 -> 5
    draw_arrow(ax, x0 + 3 * (w + gap) + w / 2, 0.62, x0 + 3 * (w + gap) + w / 2, 0.495, "", C_AMBER)
    draw_box(ax, 0.28, 0.445, 0.67, 0.055, "Outbox / Kafka Event: OrderConfirmed (Online) hoặc OrderPlaced (COD)  →  Tự động sinh PickList & gửi Email", "", "#FEF3C7", C_AMBER_BD, C_AMBER, title_size=8.2)
    draw_arrow(ax, x0 + w / 2, 0.445, x0 + w / 2, 0.375, "Event", C_AMBER, lx=x0 + w / 2 + 0.04, ly=0.41)

    for i, (t, s, fc, ec, tc) in enumerate(steps_bot):
        x = x0 + i * (w + gap)
        draw_box(ax, x, 0.20, w, h, t, s, fc, ec, tc, 9.2, 7.7)
        if i < 3:
            lbl = "PACKED" if i == 0 else ("Shipper" if i == 1 else "DELIVERED")
            draw_arrow(ax, x + w, 0.288, x + w + gap, 0.288, lbl, C_SLATE, lx=x + w + gap / 2, ly=0.315, fontsize=7.0)

    # Footer callout
    draw_box(ax, 0.03, 0.04, 0.94, 0.105, "Bảo vệ giao dịch trong toàn bộ Luồng 1",
             "• Double-click Checkout -> chặn bằng Idempotency-Key + SHA-256 request_hash.   • Thiếu tồn / Hết slot / Hết voucher -> Rollback sạch trong 1 transaction.\n• Hết 15p chưa thanh toán -> Job hủy đơn & nhả kho/slot/voucher; IPN tới trễ (Late Payment) -> tự động tạo payment.refunds.",
             C_SLATE_BG, C_SLATE_BD, C_NAVY, title_size=8.6, sub_size=7.6)

    save_fig(fig, "03-e2e-order-checkout-fulfillment.png")


# 4. Two-Tier Inventory + FEFO + Expiry Sweep
def render_04_two_tier_inventory_fefo():
    fig, ax = new_canvas(
        "Hình 4 — Cơ Chế Tồn Kho 2 Tầng, Xuất Lô FEFO & Quét Hạn Sử Dụng (Luồng 7)",
        "Tồn kho quản lý theo base_unit (Lon/Gói/Kg) · Checkout giữ tổng tồn bán được · Picking trừ đúng lô FEFO thực tế"
    )
    # Tier 1 Group
    draw_group(ax, 0.025, 0.50, 0.46, 0.365, "Tầng 1 — Checkout (Khóa tổng tồn theo chi nhánh)", C_BLUE_BG, C_BLUE_BD, C_BLUE, "-")
    draw_box(ax, 0.045, 0.72, 0.42, 0.095, "1. Quy đổi SKU -> base_unit & Sort chống deadlock", "VD: 2 Thùng (x24) + 1 Lốc (x6) = 54 Lon\nSort tăng dần theo (store_id, product_id)", "white", C_BLUE_BD, C_NAVY, 8.3, 7.4)
    draw_box(ax, 0.045, 0.59, 0.42, 0.095, "2. Lock store_stock_balances FOR UPDATE", "Kiểm: sellable_on_hand - reserved_qty >= 54\nCHECK DB cứng: reserved_qty <= sellable_on_hand", "white", C_BLUE_BD, C_NAVY, 8.3, 7.4)
    draw_box(ax, 0.045, 0.515, 0.42, 0.055, "3. reserved_qty += 54  ·  stock_reservations (TTL 15p)", "", "#DBEAFE", C_BLUE, C_NAVY, 8.0)
    draw_arrow(ax, 0.255, 0.72, 0.255, 0.685, "", C_BLUE)
    draw_arrow(ax, 0.255, 0.59, 0.255, 0.57, "", C_BLUE)

    # Tier 2 Group
    draw_group(ax, 0.515, 0.50, 0.46, 0.365, "Tầng 2 — Picking (Gợi ý & trừ đúng lô FEFO)", C_TEAL_BG, C_TEAL_BD, C_TEAL, "-")
    draw_box(ax, 0.535, 0.72, 0.42, 0.095, "4. Gợi ý lô FEFO hợp lệ", "Lọc: exp_date >= today + min_shelf_life_days\nORDER BY exp_date ASC, received_at ASC", "white", C_TEAL_BD, C_NAVY, 8.3, 7.4)
    draw_box(ax, 0.535, 0.59, 0.42, 0.095, "5. Picker quét lô thực tế trên kệ", "VD: Lô A (30 lon) + Lô B (24 lon)\nNếu lô móp -> lấy lô kế kèm override_reason", "white", C_TEAL_BD, C_NAVY, 8.3, 7.4)
    draw_box(ax, 0.535, 0.515, 0.42, 0.055, "6. Trừ batch & sellable · Nhả reserved · Ghi stock_movements", "", "#CCFBF1", C_TEAL, C_NAVY, 7.9)
    draw_arrow(ax, 0.745, 0.72, 0.745, 0.685, "", C_TEAL)
    draw_arrow(ax, 0.745, 0.59, 0.745, 0.57, "", C_TEAL)

    draw_arrow(ax, 0.485, 0.67, 0.515, 0.67, "CONFIRMED", C_NAVY, lx=0.50, ly=0.70, fontsize=7.0)

    # Bottom Group: Expiry Sweep & Shrinkage (Flow 7)
    draw_group(ax, 0.025, 0.045, 0.95, 0.405, "Luồng 7 — Job Quét Hạn Sử Dụng FEFO (00:05 hằng ngày + mỗi giờ hàng tươi) & Hao Hụt", C_AMBER_BG, C_AMBER_BD, C_AMBER, "-")
    draw_box(ax, 0.045, 0.22, 0.19, 0.14, "Job Quét Lô\n(REQUIRES_NEW\ntheo từng SP)", "So sánh exp_date\nvới CURRENT_DATE", "white", C_AMBER_BD, C_NAVY, 8.3, 7.4)

    draw_box(ax, 0.285, 0.31, 0.28, 0.095, "exp_date <= today + warn_days", "Đổi NEAR_EXPIRY -> Cảnh báo Manager\nGợi ý tạo Clearance giảm 30–50%", "#FEF3C7", C_AMBER_BD, C_AMBER, 8.0, 7.2)
    draw_box(ax, 0.285, 0.19, 0.28, 0.095, "exp_date < today + min_shelf_life", "Đổi BELOW_MIN_SHELF_LIFE -> Trừ tồn online\nChỉ xả tại quầy hoặc RTV nếu ký gửi", "#FFEDD5", "#EA580C", "#9A3412", 8.0, 7.2)
    draw_box(ax, 0.285, 0.07, 0.28, 0.095, "exp_date <= today (Hết hạn)", "Đổi EXPIRED -> Khóa xuất bán hoàn toàn\nYêu cầu gom hàng tiêu hủy vật lý", C_RED_BG, C_RED_BD, C_RED, 8.0, 7.2)

    draw_box(ax, 0.625, 0.19, 0.155, 0.15, "Phiếu Xuất Hủy\n(WRITE_OFF /\nSHRINKAGE)", "Maker–Checker:\nManager duyệt\n(khác người tạo)", "white", C_RED_BD, C_RED, 8.1, 7.2)
    draw_box(ax, 0.815, 0.19, 0.14, 0.15, "Sổ Cái & Kế Toán", "batch.qty = 0\nMovement (-)\nBút toán TK 6329", C_PURPLE_BG, C_PURPLE_BD, C_PURPLE, 8.1, 7.2)

    draw_arrow(ax, 0.235, 0.31, 0.285, 0.355, "", C_AMBER)
    draw_arrow(ax, 0.235, 0.29, 0.285, 0.24, "", "#EA580C")
    draw_arrow(ax, 0.235, 0.25, 0.285, 0.12, "", C_RED)
    draw_arrow(ax, 0.565, 0.12, 0.625, 0.23, "Lập phiếu", C_RED, lx=0.59, ly=0.145)
    draw_arrow(ax, 0.78, 0.265, 0.815, 0.265, "Duyệt", C_PURPLE, lx=0.798, ly=0.292)

    save_fig(fig, "04-two-tier-inventory-fefo.png")


# 5. Pricing 4-Tier Pipeline + Flow 4 Returns (Fresh vs Dry)
def render_05_pricing_and_returns():
    fig, ax = new_canvas(
        "Hình 5 — Pipeline Khuyến Mãi 4 Tầng (Pro-Rata) & Luồng 4: Đổi Trả Hàng Tươi vs Đồ Khô",
        "Tuân thủ Luật BVQLNTD 19/2023/QH15, Nghị định 85/2021/NĐ-CP và Nghị định 70/2025/NĐ-CP (HĐĐT điều chỉnh giảm)"
    )
    # Top: Pricing 4 Tiers
    draw_group(ax, 0.025, 0.535, 0.95, 0.335, "Pricing Engine 4 Tầng Có Kiểm Soát (Tách khỏi OrderService)", C_BLUE_BG, C_BLUE_BD, C_BLUE, "-")
    tiers = [
        ("Giá gốc SKU", "COALESCE(store,\nbase_price)", "white", C_SLATE_BD, C_NAVY),
        ("Tầng 1: SP", "Cận date / Flash\nCombo / BXGY", "#DBEAFE", C_BLUE_BD, C_BLUE),
        ("Tầng 2: Đơn", "Tối đa 1 Voucher\nđơn hàng (trần)", "#CCFBF1", C_TEAL_BD, C_TEAL),
        ("Tầng 3: Ship", "Tối đa 1 Voucher\nFreeship", "#FEF3C7", C_AMBER_BD, C_AMBER),
        ("Tầng 4: Điểm", "Burn Loyalty\nTrần <= 20%", C_PURPLE_BG, C_PURPLE_BD, C_PURPLE),
        ("Pro-Rata", "Phân bổ về từng\norder_item (0đ dư)", C_GREEN_BG, C_GREEN_BD, C_GREEN),
    ]
    tw, th = 0.135, 0.165
    tgap = 0.02
    tx0 = 0.045
    for i, (t, s, fc, ec, tc) in enumerate(tiers):
        x = tx0 + i * (tw + tgap)
        draw_box(ax, x, 0.635, tw, th, t, s, fc, ec, tc, 8.3, 7.3)
        if i < len(tiers) - 1:
            draw_arrow(ax, x + tw, 0.718, x + tw + tgap, 0.718, "", C_NAVY)

    draw_box(ax, 0.045, 0.552, 0.91, 0.055, "Công thức chuẩn:  finalAmount = MAX(0, subtotal - itemDiscount - orderVoucher - loyaltyDiscount) + MAX(0, shippingFee - shippingVoucher)", "", "white", C_BLUE_BD, C_NAVY, title_size=8.1)

    # Bottom: Flow 4 Returns
    draw_group(ax, 0.025, 0.04, 0.95, 0.455, "Luồng 4 — Đổi Trả & Hoàn Tiền Phân Tách Theo Nhóm Hàng (An Toàn Thực Phẩm)", C_AMBER_BG, C_AMBER_BD, C_AMBER, "-")
    draw_box(ax, 0.045, 0.21, 0.16, 0.16, "1. Yêu cầu trả hàng", "Chọn món + SL\nUpload ảnh/video\nKiểm tra hạn", "white", C_AMBER_BD, C_NAVY, 8.2, 7.3)
    draw_box(ax, 0.245, 0.30, 0.25, 0.125, "2a. FRESH / CHILLED / FROZEN", "Hạn <= 24h (lỗi/hỏng có ảnh)\nREFUND_ONLY (Cấm nhập kho!)", C_RED_BG, C_RED_BD, C_RED, 8.1, 7.3)
    draw_box(ax, 0.245, 0.12, 0.25, 0.135, "2b. AMBIENT (Đồ khô)", "Hạn <= 7 ngày (nguyên seal)\nThu hồi về kho -> QC:\nĐạt: RESTOCK | Hỏng: WRITE_OFF", C_TEAL_BG, C_TEAL_BD, C_TEAL, 8.1, 7.1)
    draw_box(ax, 0.545, 0.21, 0.165, 0.16, "3. Tính hoàn Pro-Rata", "actual_line_amount\n× return_qty / picked\n(Không lệch voucher)", C_GREEN_BG, C_GREEN_BD, C_GREEN, 8.1, 7.3)

    draw_box(ax, 0.76, 0.34, 0.195, 0.095, "4a. payment.refunds", "VNPay/MoMo API hoặc\nCK ngân hàng (COD)", C_BLUE_BG, C_BLUE_BD, C_BLUE, 8.0, 7.1)
    draw_box(ax, 0.76, 0.21, 0.195, 0.095, "4b. HĐĐT Điều Chỉnh", "NĐ 70/2025: Lập HĐ giảm\nKHÔNG xóa HĐ gốc", C_PURPLE_BG, C_PURPLE_BD, C_PURPLE, 8.0, 7.1)
    draw_box(ax, 0.76, 0.08, 0.195, 0.095, "4c. Clawback Loyalty", "Thu hồi điểm đã earn\nGhi bút toán giảm DT", C_AMBER_BG, C_AMBER_BD, C_AMBER, 8.0, 7.1)

    draw_arrow(ax, 0.205, 0.32, 0.245, 0.355, "", C_RED)
    draw_arrow(ax, 0.205, 0.24, 0.245, 0.195, "", C_TEAL)
    draw_arrow(ax, 0.495, 0.355, 0.545, 0.31, "Duyệt", C_RED, lx=0.52, ly=0.355)
    draw_arrow(ax, 0.495, 0.195, 0.545, 0.255, "QC xong", C_TEAL, lx=0.52, ly=0.20)
    draw_arrow(ax, 0.71, 0.33, 0.76, 0.385, "", C_BLUE)
    draw_arrow(ax, 0.71, 0.285, 0.76, 0.26, "", C_PURPLE)
    draw_arrow(ax, 0.71, 0.235, 0.76, 0.13, "", C_AMBER)

    save_fig(fig, "05-pricing-stacking-prorata.png")


# 6. Flow 5 & 6: Procurement (PR -> PO -> GRN+QC -> 3-Way Match AP) & RTV
def render_06_procurement_rtv():
    fig, ax = new_canvas(
        "Hình 6 — Luồng 5 & 6: Nhập Hàng NCC (3-Way Match AP) & Trả Hàng NCC (RTV)",
        "Kiểm soát chất lượng đầu vào (nhiệt độ xe lạnh + HSD >= 2/3 vòng đời) và cấn trừ công nợ Debit Note"
    )
    # Flow 5 top
    draw_group(ax, 0.025, 0.485, 0.95, 0.385, "Luồng 5 — Nhập Hàng Từ Nhà Cung Cấp (PR → PO → GRN + QC → Kho & Công Nợ AP)", C_TEAL_BG, C_TEAL_BD, C_TEAL, "-")
    f5 = [
        ("1. Cảnh báo / PR", "Tồn <= reorder_point\nhoặc NV kho lập PR", "white", C_TEAL_BD, C_NAVY),
        ("2. Duyệt tạo PO", "Gom theo NCC · MOQ\nMaker–Checker duyệt", C_BLUE_BG, C_BLUE_BD, C_BLUE),
        ("3. Nhận GRN + QC", "Đo nhiệt độ xe lạnh\nKiểm HSD >= 2/3", C_AMBER_BG, C_AMBER_BD, C_AMBER),
        ("4. Nhập Lô Kho", "accepted -> Lô ACTIVE\nrejected -> QUARANTINE", C_GREEN_BG, C_GREEN_BD, C_GREEN),
        ("5. 3-Way Match AP", "Khớp PO ↔ GRN ↔ HĐ\nChi trả NET15/NET30", C_PURPLE_BG, C_PURPLE_BD, C_PURPLE),
    ]
    w, h, gap = 0.165, 0.18, 0.022
    x0 = 0.045
    for i, (t, s, fc, ec, tc) in enumerate(f5):
        x = x0 + i * (w + gap)
        draw_box(ax, x, 0.625, w, h, t, s, fc, ec, tc, 8.4, 7.3)
        if i < len(f5) - 1:
            draw_arrow(ax, x + w, 0.715, x + w + gap, 0.715, "", C_TEAL)

    draw_box(ax, 0.045, 0.51, 0.91, 0.075, "Quy tắc kiểm soát đầu vào & đối chiếu tài chính",
             "• Giao nhiều đợt (Partial Delivery): PO chuyển PARTIALLY_RECEIVED; thiếu không giao tiếp -> SHORT_CLOSED.\n• Sai lệch giá hoặc lượng giữa PO / GRN / Hóa đơn GTGT của NCC -> Treo trạng thái DISCREPANCY, chặn chi tiền tự động.",
             "white", C_TEAL_BD, C_NAVY, 8.1, 7.3)

    # Flow 6 bottom
    draw_group(ax, 0.025, 0.045, 0.95, 0.39, "Luồng 6 — Trả Hàng Cho Nhà Cung Cấp (RTV — Return To Vendor & Debit Note)", C_RED_BG, C_RED_BD, C_RED, "-")
    f6 = [
        ("1. Phát hiện hàng trả", "Lỗi QC / QUARANTINE\nThu hồi NSX / Ký gửi cận date", "white", C_RED_BD, C_NAVY),
        ("2. Lập & Duyệt RTV", "Chọn đúng batch_id\nSL <= chưa bị reserved", C_AMBER_BG, C_AMBER_BD, C_AMBER),
        ("3. Xuất kho trả NCC", "SHIPPED_TO_VENDOR\nTrừ lô + Movement RTV", C_RED_BG, C_RED_BD, C_RED),
        ("4. NCC xác nhận", "Ký biên bản giao nhận\nChứng từ trả hàng", C_BLUE_BG, C_BLUE_BD, C_BLUE),
        ("5. Debit Note AP", "Cấn trừ trực tiếp vào\nsupplier_invoices.debit", C_PURPLE_BG, C_PURPLE_BD, C_PURPLE),
    ]
    for i, (t, s, fc, ec, tc) in enumerate(f6):
        x = x0 + i * (w + gap)
        draw_box(ax, x, 0.175, w, h, t, s, fc, ec, tc, 8.4, 7.2)
        if i < len(f6) - 1:
            draw_arrow(ax, x + w, 0.265, x + w + gap, 0.265, "", C_RED)

    draw_box(ax, 0.045, 0.068, 0.91, 0.068, "Liên kết trực tiếp Kế toán (AP):  Số tiền phải thanh toán NCC = invoice_amount - debit_applied (từ RTV) - paid_amount", "", "white", C_RED_BD, C_NAVY, 8.2)

    save_fig(fig, "06-procurement-rtv-3waymatch.png")


# 7. Kafka Outbox + DLT & Flash Sale Lua
def render_07_kafka_outbox_flashsale():
    fig, ax = new_canvas(
        "Hình 7 — Transactional Outbox / Kafka KRaft / DLT & Flash Sale Lua Gatekeeper",
        "Triệt tiêu lỗi Dual-Write DB ↔ Kafka và bảo vệ PostgreSQL khi 2.000 người săn 100 suất Flash Sale"
    )
    # Top: Outbox + Kafka + Idempotent Consumer + DLT
    draw_group(ax, 0.025, 0.48, 0.95, 0.39, "Kiến Trúc Event-Driven Chuẩn Production (Transactional Outbox + Effectively-Once)", C_AMBER_BG, C_AMBER_BD, C_AMBER, "-")
    draw_box(ax, 0.045, 0.65, 0.16, 0.15, "Business Service\n(@Transactional)", "1. Ghi bảng nghiệp vụ\n2. INSERT outbox_events\n(CÙNG 1 transaction)", C_BLUE_BG, C_BLUE_BD, C_BLUE, 8.1, 7.1)
    draw_box(ax, 0.245, 0.65, 0.16, 0.15, "OutboxPublisher\n(Poll mỗi 1 giây)", "FOR UPDATE\nSKIP LOCKED (50 dòng)\nAck OK -> PUBLISHED", C_TEAL_BG, C_TEAL_BD, C_TEAL, 8.1, 7.1)
    draw_box(ax, 0.445, 0.65, 0.16, 0.15, "Kafka KRaft\n(15 Topics)", "Key = aggregateId\nGiữ đúng thứ tự\n(3 partitions/topic)", "#FEF3C7", C_AMBER_BD, C_AMBER, 8.2, 7.1)
    draw_box(ax, 0.645, 0.65, 0.165, 0.15, "Idempotent\nConsumer Group", "INSERT processed_events\nON CONFLICT DO NOTHING\n(Chống xử lý trùng)", C_GREEN_BG, C_GREEN_BD, C_GREEN, 8.0, 7.0)
    draw_box(ax, 0.845, 0.65, 0.11, 0.15, "Retry &\nDLT (.dlt)", "5s -> 30s -> 5m\nHết 4 lần ->\nDLT + Alert", C_RED_BG, C_RED_BD, C_RED, 8.0, 7.0)

    draw_arrow(ax, 0.205, 0.725, 0.245, 0.725, "PG", C_NAVY, lx=0.225, ly=0.75)
    draw_arrow(ax, 0.405, 0.725, 0.445, 0.725, "Publish", C_AMBER, lx=0.425, ly=0.75)
    draw_arrow(ax, 0.605, 0.725, 0.645, 0.725, "Consume", C_GREEN, lx=0.625, ly=0.75)
    draw_arrow(ax, 0.81, 0.725, 0.845, 0.725, "Lỗi", C_RED, lx=0.828, ly=0.75)

    draw_box(ax, 0.045, 0.505, 0.91, 0.09, "Lợi ích cốt lõi của Outbox Pattern",
             "• Tắt container Kafka khi khách đặt đơn -> Đơn vẫn đặt thành công (event chờ PENDING trong shared.outbox_events).\n• Bật Kafka lại -> OutboxPublisher tự xả hết event; nhờ bảng shared.processed_events, email / điểm thưởng / HĐĐT KHÔNG bao giờ bị lặp 2 lần.",
             "white", C_AMBER_BD, C_NAVY, 8.1, 7.3)

    # Bottom: Flash Sale High Traffic Architecture
    draw_group(ax, 0.025, 0.045, 0.95, 0.39, "Giải Pháp Flash Sale Chịu Tải Cao (VD: 2.000 người tranh 100 suất lúc 12:00)", C_RED_BG, C_RED_BD, C_RED, "-")
    fs = [
        ("2.000 Users", "F5 trang Flash Sale\nĐọc từ Next.js / Redis\n(0 query PostgreSQL)", "white", C_SLATE_BD, C_NAVY),
        ("Rate Limit", "Redis Sliding Window\n10 req/phút/user\nChặn bot (429)", C_AMBER_BG, C_AMBER_BD, C_AMBER),
        ("Redis Lua Script", "Pre-warm quota = 100\nCheck userLimit + DECRBY\nnguyên tử (< 2ms)", C_RED_BG, C_RED_BD, C_RED),
        ("100 Suất Thắng", "1.900 req loại ngay!\n100 req đẩy vào Queue /\nCheckout PostgreSQL", C_GREEN_BG, C_GREEN_BD, C_GREEN),
        ("Bù Trừ Timeout", "Quá 5p không trả tiền\n-> Cộng lại quota Redis\n& nhả reservation DB", C_PURPLE_BG, C_PURPLE_BD, C_PURPLE),
    ]
    w, h, gap = 0.165, 0.21, 0.022
    x0 = 0.045
    for i, (t, s, fc, ec, tc) in enumerate(fs):
        x = x0 + i * (w + gap)
        draw_box(ax, x, 0.12, w, h, t, s, fc, ec, tc, 8.3, 7.2)
        if i < len(fs) - 1:
            draw_arrow(ax, x + w, 0.225, x + w + gap, 0.225, "", C_RED)

    save_fig(fig, "07-kafka-outbox-saga.png")


# 8. Microservices Strangler Fig Target
def render_08_microservices_strangler():
    fig, ax = new_canvas(
        "Hình 8 — Kiến Trúc Đích & Lộ Trình Tách Microservices 6 Đợt (Strangler Fig Pattern)",
        "Chỉ bắt đầu ở Phase 4 sau khi Modular Monolith & ArchUnit 0 vi phạm · Mỗi service tách từ đúng schema PostgreSQL sẵn có"
    )
    draw_box(ax, 0.30, 0.79, 0.40, 0.085, "Next.js 16 Frontend + Đối tác IPN", "HTTP / HTTPS · Access Token RS256 + Refresh Cookie", C_BLUE_BG, C_BLUE_BD, C_BLUE, 9.0, 7.5)
    draw_box(ax, 0.05, 0.645, 0.90, 0.085, "Spring Cloud Gateway (:8080) — Đợt 3", "Routing · CORS tập trung · Rate Limiting Redis · Verify JWT stateless qua JWKS URI", "#E0E7FF", "#4F46E5", "#312E81", 9.0, 7.5)
    draw_arrow(ax, 0.50, 0.79, 0.50, 0.73, "", C_NAVY)

    # Row of Services
    svcs = [
        ("Đợt 6 (Tùy chọn)\nauth-service", "RS256 + JWKS\nauth_db", C_PURPLE_BG, C_PURPLE_BD, C_PURPLE),
        ("Đợt 3\ncatalog-service", "Read-heavy 95%\ncatalog_db + Redis", C_BLUE_BG, C_BLUE_BD, C_BLUE),
        ("Commerce Core\norder-service", "store·cart·order\npromo·fulfill·procure", C_GREEN_BG, C_GREEN_BD, C_GREEN),
        ("Đợt 4\ninventory-service", "FEFO · Saga Reserve\ninventory_db", C_TEAL_BG, C_TEAL_BD, C_TEAL),
        ("Đợt 5 (Tùy chọn)\npayment + einvoice", "Webhook · NĐ 70\npay/tax_db", C_AMBER_BG, C_AMBER_BD, C_AMBER),
    ]
    sw, sh, sgap = 0.17, 0.16, 0.022
    sx0 = 0.03
    for i, (t, s, fc, ec, tc) in enumerate(svcs):
        x = sx0 + i * (sw + sgap)
        draw_box(ax, x, 0.40, sw, sh, t, s, fc, ec, tc, 8.2, 7.2)
        draw_arrow(ax, x + sw / 2, 0.645, x + sw / 2, 0.56, "", tc)

    # Sync arrows from Commerce Core
    draw_arrow(ax, sx0 + 2 * (sw + sgap), 0.46, sx0 + 1 * (sw + sgap) + sw, 0.46, "CB", C_BLUE, lx=0.402, ly=0.485, fontsize=7.0)
    draw_arrow(ax, sx0 + 2 * (sw + sgap) + sw, 0.46, sx0 + 3 * (sw + sgap), 0.46, "Saga", C_TEAL, lx=0.594, ly=0.485, fontsize=7.0)

    # Kafka Event Bus
    draw_box(ax, 0.08, 0.24, 0.84, 0.08, "Apache Kafka Event Bus (KRaft) — 15 Topics · Transactional Outbox · OpenTelemetry Trace Propagation", "", "#FEF3C7", C_AMBER_BD, C_AMBER, 8.6)
    for i in (1, 2, 3, 4):
        x = sx0 + i * (sw + sgap) + sw / 2
        draw_arrow(ax, x, 0.40, x, 0.32, "", C_AMBER, ls="--")

    # Wave 1 & Wave 2 pure consumers
    draw_box(ax, 0.14, 0.06, 0.32, 0.115, "Đợt 1 (Tách ĐẦU TIÊN): notification-service", "Pure Kafka Consumer · Mailpit/SMS · notification_db\nAn toàn nhất — lỗi không ảnh hưởng Checkout", C_GREEN_BG, C_GREEN_BD, C_GREEN, 8.3, 7.2)
    draw_box(ax, 0.54, 0.06, 0.32, 0.115, "Đợt 2 (Tách THỨ HAI): reporting-service", "CQRS Read Side · Nhận 100% event từ Kafka · reporting_db\nGỡ hoàn toàn tải báo cáo nặng khỏi OLTP", C_PURPLE_BG, C_PURPLE_BD, C_PURPLE, 8.3, 7.2)
    draw_arrow(ax, 0.30, 0.24, 0.30, 0.175, "Consume", C_GREEN, lx=0.355, ly=0.208)
    draw_arrow(ax, 0.70, 0.24, 0.70, 0.175, "Consume", C_PURPLE, lx=0.755, ly=0.208)

    save_fig(fig, "08-microservices-strangler.png")


# 9. Roadmap Timeline Phase 0 -> Phase 4
def render_09_roadmap():
    fig, ax = new_canvas(
        "Hình 9 — Lộ Trình Triển Khai 5 Phase Cho 1 Developer Solo (~15–18 giờ/tuần)",
        "Chiến lược Monolith First: MVP chạy End-to-End có Next.js trong 8 tuần đầu rồi mới mở rộng Redis, Kafka & Microservices"
    )
    phases = [
        ("Phase 0\nNền tảng", "Tuần 1 (1w)", "Docker core/mail\nFlyway 16 schemas\ncommon/ · Swagger", "App chạy :8082\n16 schema xanh", C_SLATE_BG, C_SLATE_BD, C_NAVY),
        ("Phase 1\nMVP End-to-End", "Tuần 2–8 (7w)", "Auth RS256 · Store\nCatalog · FEFO 2 tầng\nCheckout · COD/Mock\nPick/POD · Next.js", "Tự đặt -> nhặt ->\ngiao trọn vẹn trên\ntrình duyệt", C_GREEN_BG, C_GREEN_BD, C_GREEN),
        ("Phase 2\nChuẩn Siêu Thị", "Tuần 9–14 (6w)", "KM 4 tầng · Loyalty\nVNPay · Cân · Short-pick\nPO/GRN/QC/RTV/AP\nCOD · Đổi trả · HĐĐT", "Chạy đủ 7 luồng\nE2E + 5 nhóm\nDashboard", C_BLUE_BG, C_BLUE_BD, C_BLUE),
        ("Phase 3\nScale & Async", "Tuần 15–18 (4w)", "Redis 7 (6 cases)\nKafka Outbox + DLT\nMinIO · FTS VN\nTestcontainers · OTel", "Tắt Kafka không mất\nevent · ArchUnit 0\nCI & Jaeger xanh", C_AMBER_BG, C_AMBER_BD, C_AMBER),
        ("Phase 4\nMicroservices", "Tuần 19–22+ (4w+)", "Đợt 1: notification\nĐợt 2: reporting\nĐợt 3: catalog + GW\nĐợt 4: inventory Saga", "Tách 4–6 service\nCircuit Breaker &\nSaga hoạt động thật", C_PURPLE_BG, C_PURPLE_BD, C_PURPLE),
    ]
    w, gap = 0.17, 0.022
    x0 = 0.03
    for i, (name, time_lbl, scope, dod, fc, ec, tc) in enumerate(phases):
        x = x0 + i * (w + gap)
        draw_box(ax, x, 0.72, w, 0.115, name, time_lbl, fc, ec, tc, 9.0, 7.8)
        draw_box(ax, x, 0.36, w, 0.32, "Trọng tâm thực hiện", scope, "white", ec, C_NAVY, 8.2, 7.6)
        draw_box(ax, x, 0.17, w, 0.155, "Definition of Done", dod, fc, ec, tc, 8.0, 7.4)
        draw_arrow(ax, x + w / 2, 0.72, x + w / 2, 0.68, "", ec)
        draw_arrow(ax, x + w / 2, 0.36, x + w / 2, 0.325, "", ec)
        if i < len(phases) - 1:
            draw_arrow(ax, x + w, 0.778, x + w + gap, 0.778, "", C_NAVY)

    draw_box(ax, 0.03, 0.035, 0.94, 0.095, "Nguyên tắc chống ngộp cho 1 người làm",
             "• Mock có chủ đích (giữ interface chuẩn): HĐĐT, 3PL, SMS/ZNS, Mock IPN trước khi gắn VNPay Sandbox.   • Cắt bỏ: POS quầy vật lý, tự xây ví nạp/rút (NĐ 52/2024), VRP bản đồ, Multi-tenant.\n• Luôn bật đúng Docker profile cần cho Phase hiện tại (Phase 1 chỉ cần core + mail -> nhẹ RAM máy cá nhân).",
             C_SLATE_BG, C_SLATE_BD, C_NAVY, 8.4, 7.5)

    save_fig(fig, "09-roadmap-phases.png")


def main():
    render_01_system_architecture()
    render_02_order_state_machine()
    render_03_e2e_checkout_fulfillment()
    render_04_two_tier_inventory_fefo()
    render_05_pricing_and_returns()
    render_06_procurement_rtv()
    render_07_kafka_outbox_flashsale()
    render_08_microservices_strangler()
    render_09_roadmap()
    print(f"All 9 diagrams generated in: {OUT_DIR}")


if __name__ == "__main__":
    main()
