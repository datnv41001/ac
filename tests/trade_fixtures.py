"""Four invented companies from four trades, in the shape `campaign_planner_fixtures.prepare_inputs` reads.

Nobody here exists: names, prices and claims are made up, and no trade is the one the older fixtures lean on (wood panels, tiles, pumps).
They differ where a rule could hide a habit of one trade: the unit sold (a visit, a piece, a monthly seat, a kilogram), what the buyer
does (books, buys, asks for a quote), the smallest order, the channel and the region. Add a trade here, not in a test.
"""

CLINIC = {
    "id": "clinic", "sector": "Phòng khám da liễu", "company": "Phòng khám giả định Hoa Sữa", "brand": "Da liễu Hoa Sữa",
    "product": "Buổi khám da lần đầu", "sku": "HS-KHAM1", "audience": "Người đi làm bị mụn kéo dài", "region": "Đà Nẵng", "channel": "zalo",
    "objective": "Tăng lịch khám da lần đầu vào ngày trong tuần", "kpi": "Lịch khám được phòng khám xác nhận", "kpi_unit": "lịch", "kpi_baseline": "14", "kpi_target": "30",
    "buyer_action": "appointment", "unit": "visit", "amount": 250000, "wording": "Bác sĩ soi da và ghi phiếu theo dõi.",
    "qualifier": "Không thay cho cấp cứu.", "cta": "Gửi đề nghị hẹn khám trong tuần.",
    "details": {"schema_id": "service_v1", "service_scope": "Khám da lần đầu"}, "quantity": "1", "money": 250000,
    "discovery": {"problem": "Lịch khám ngày thường còn trống, cuối tuần thì quá tải.", "user": "Người đi làm bị mụn kéo dài", "proof": "Sổ hẹn của tháng trước"},
}
FASHION = {
    "id": "fashion", "sector": "Bán lẻ thời trang trực tuyến", "company": "Tiệm áo giả định Lá Me", "brand": "Lá Me",
    "product": "Áo sơ mi vải lanh Lá Me", "sku": "LM-SM01", "audience": "Nhân viên văn phòng mua áo trên mạng", "region": "Toàn quốc", "channel": "facebook",
    "objective": "Bán hết đợt áo vải lanh trong một tháng", "kpi": "Đơn áo đã xác nhận", "kpi_unit": "đơn", "kpi_baseline": "40", "kpi_target": "90",
    "buyer_action": "purchase", "unit": "piece", "amount": 420000, "wording": "Vải lanh giặt máy ở chế độ nhẹ.",
    "qualifier": "Đổi cỡ trong 7 ngày khi còn tem.", "cta": "Chọn cỡ rồi đặt mua.",
    "details": None, "quantity": "2", "money": 840000,
    "discovery": {"problem": "Khách xem nhiều nhưng ngại chọn sai cỡ.", "user": "Nhân viên văn phòng mua áo trên mạng", "proof": "Bảng đo cỡ của tiệm"},
}
SOFTWARE = {
    "id": "software", "sector": "Phần mềm cho doanh nghiệp", "company": "Công ty giả định Nhịp Ca", "brand": "Nhịp Ca",
    "product": "Phần mềm xếp ca Nhịp Ca", "sku": "NC-THANG", "audience": "Quản lý nhân sự chuỗi cửa hàng", "region": "TP. Hồ Chí Minh", "channel": "linkedin",
    "objective": "Tăng yêu cầu báo giá gói xếp ca theo tháng", "kpi": "Yêu cầu báo giá đủ số người dùng", "kpi_unit": "yêu cầu", "kpi_baseline": "3", "kpi_target": "12",
    "buyer_action": "rfq", "unit": "subscription_month", "amount": 90000, "moq": "10", "wording": "Quản lý đổi ca ngay trên điện thoại.",
    "qualifier": "Cần kết nối mạng.", "cta": "Gửi yêu cầu báo giá theo tháng thuê bao.",
    "details": {"schema_id": "seats_v1", "program": "Xếp ca cho chuỗi cửa hàng", "delivery_mode": "online"}, "quantity": "24", "money": 2160000,
    "discovery": {"problem": "Cửa hàng trưởng xếp ca bằng bảng tính và hay trùng người.", "user": "Quản lý nhân sự chuỗi cửa hàng", "proof": "Bản dùng thử nội bộ"},
}
FOOD = {
    "id": "food", "sector": "Cơ sở sản xuất thực phẩm", "company": "Xưởng mứt giả định Vườn Nắng", "brand": "Vườn Nắng",
    "product": "Mứt gừng Vườn Nắng bán sỉ", "sku": "VN-GUNG", "audience": "Chủ cửa hàng đặc sản", "region": "Cần Thơ", "channel": "web",
    "objective": "Nhận yêu cầu báo giá mứt gừng trước mùa Tết", "kpi": "Yêu cầu báo giá đủ khối lượng", "kpi_unit": "yêu cầu", "kpi_baseline": "5", "kpi_target": "18",
    "buyer_action": "rfq", "unit": "kg", "amount": 160000, "moq": "20", "wording": "Gừng thái lát sên với đường mía.",
    "qualifier": "Bảo quản nơi khô ráo.", "cta": "Gửi yêu cầu báo giá theo ký.",
    "details": {"schema_id": "materials_v1", "application": "Bán lại tại cửa hàng đặc sản"}, "quantity": "37.5", "money": 6000000,
    "discovery": {"problem": "Cửa hàng hỏi giá sỉ muộn nên xưởng không kịp sên.", "user": "Chủ cửa hàng đặc sản", "proof": "Phiếu công bố sản phẩm"},
}
TRADES = [CLINIC, FASHION, SOFTWARE, FOOD]
