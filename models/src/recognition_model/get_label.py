from get_total_vehicle_area import get_data, get_total_area

NORMAL_THRESHOLD = 0.2
CROWDED_THRESHOLD = 0.4

def get_label(vehicles, width, height):
    boxes = get_data(vehicles)
    area = get_total_area(boxes)

    screen_area = width * height

    thres = area / screen_area

    if thres < NORMAL_THRESHOLD:
        return 'empty'
    if thres < CROWDED_THRESHOLD:
        return 'normal'
    return 'crowded'

def create_data(timestamp: dict, vehicles: list, screen_area):
    label = get_label(vehicles, screen_area)
    month = timestamp.get('month', 0)
    day = timestamp.get('day', 0)
    hour = timestamp.get('hour', 0)
    minute = timestamp.get('minute', 0)

    return {'month': month,
            'day': day,
            'hour': hour,
            'minute': minute}