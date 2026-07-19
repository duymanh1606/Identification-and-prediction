from collections import Counter


def aggregate_traffic_data(raw_data_by_second: list, interval_seconds: int = 60) -> list:
    """
    Hàm gom nhóm dữ liệu đếm xe từ từng giây thành các block thời gian lớn hơn (ví dụ: 1 phút).
    
    Input (raw_data_by_second): 
    [{"second_mark": 1, "vehicles": 2}, {"second_mark": 2, "vehicles": 1}, ...]
    
    Output: 
    [{"time_block": "00:00 - 01:00", "total_vehicles": 45}, ...]
    """
    aggregated_results = []

    if not raw_data_by_second:
        return aggregated_results

    # Tìm thời gian kết thúc của video dựa trên giây cuối cùng
    max_second = max(item['second_mark'] for item in raw_data_by_second)
    vehicle_classes = ("motorcycle", "car", "bus", "truck")

    for start_sec in range(0, max_second + 1, interval_seconds):
        end_sec = start_sec + interval_seconds

        # Lọc các frame nằm trong block thời gian hiện tại
        block_items = [
            item for item in raw_data_by_second
            if start_sec <= item['second_mark'] < end_sec
        ]
        vehicles_in_block = sum(item['vehicles'] for item in block_items)

        # Định dạng text hiển thị phút (VD: 00:00 - 01:00)
        start_str = f"{start_sec // 60:02d}:{start_sec % 60:02d}"
        end_str = f"{end_sec // 60:02d}:{end_sec % 60:02d}"

        block = {
            "time": start_str,  # Frontend (api.ts) đọc field "time" để vẽ biểu đồ
            "time_block": f"{start_str} - {end_str}",
            "total_vehicles": vehicles_in_block,
        }
        # Cộng dồn số xe theo từng loại nếu dữ liệu thô có sẵn (mặc định 0 nếu thiếu)
        for vehicle_class in vehicle_classes:
            block[vehicle_class] = sum(item.get(vehicle_class, 0) for item in block_items)

        # Thời tiết đại diện cho cả block = nhãn xuất hiện nhiều nhất trong các giây mẫu
        weather_values = [item['weather'] for item in block_items if item.get('weather')]
        if weather_values:
            block["weather"] = Counter(weather_values).most_common(1)[0][0]

        # Nhãn mật độ (empty/normal/crowded từ get_label()) đại diện cho cả block
        label_values = [item['label'] for item in block_items if item.get('label')]
        if label_values:
            block["label"] = Counter(label_values).most_common(1)[0][0]

        aggregated_results.append(block)

    return aggregated_results