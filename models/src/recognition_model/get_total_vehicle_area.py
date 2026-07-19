def get_data(vehicles: list):
    boxes = []
    for vehicle in vehicles:
        boxes.append(vehicle.get('bbox'))

    return boxes


def calculate_total_area(boxes):
    """Diện tích hợp của các hình chữ nhật (không đếm trùng phần chồng lấn).

    Thay cho box_area_module (extension C++ build bằng pybind11/SegmentTree.cpp) -
    máy chạy worker không có MSVC để build extension đó. Cùng công thức (diện tích
    hợp của các bbox), chỉ khác cách triển khai bằng Python thuần thay vì C++.
    """
    rects = [box for box in boxes if box is not None]
    if not rects:
        return 0

    xs = sorted({coord for x1, y1, x2, y2 in rects for coord in (x1, x2)})
    ys = sorted({coord for x1, y1, x2, y2 in rects for coord in (y1, y2)})

    total = 0
    for i in range(len(xs) - 1):
        x1, x2 = xs[i], xs[i + 1]
        width = x2 - x1
        if width <= 0:
            continue
        mid_x = (x1 + x2) / 2
        for j in range(len(ys) - 1):
            y1, y2 = ys[j], ys[j + 1]
            height = y2 - y1
            if height <= 0:
                continue
            mid_y = (y1 + y2) / 2
            if any(rx1 <= mid_x <= rx2 and ry1 <= mid_y <= ry2 for rx1, ry1, rx2, ry2 in rects):
                total += width * height

    return total


def get_total_area(boxes):
    return calculate_total_area(boxes)
