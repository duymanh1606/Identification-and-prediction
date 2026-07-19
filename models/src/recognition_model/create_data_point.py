from datetime import datetime, timedelta

def extract_time(timestamp: str):
    # date/month/year hour:minute:second
    try:
        part1, part2 = map(str, timestamp.split(' '))
        day, month, year = map(int, part1.split('_'))
        hour, minute, second = map(int, part2.split('_'))

        return {'year':year, 'month': month, 'day': day, 'hour': hour, 'minute': minute, 'second': second}
    except ValueError:
        now = datetime.now()
        return {'year':now.year, 'month': now.month, 'day': now.day, 'hour': now.hour, 'minute': now.minute, 'second': now.second}

def is_weekend(day, month, year):
    try:
        date_obj = datetime(year, month, day)

        return date_obj.weekday() in [5, 6]
    except:
        print('Date value error.')

def get_current_time(video_time, current_frame, fps):
    """
    Tính thời gian ngoài đời thực tại khung hình hiện tại của video.
    
    video_time: dict chứa {'year', 'month', 'day', 'hour', 'minute', 'second'} lúc bắt đầu video.
    """
    # 1. Tính số giây đã trôi qua từ đầu video đến frame hiện tại
    second_passed = int(current_frame / fps)

    # 2. Tạo đối tượng datetime từ mốc thời gian bắt đầu ngoài đời thực
    # Nếu video_time của bạn không có ngày tháng năm, hãy dùng ngày hiện tại:
    # now = datetime.now()
    start_time = datetime(
        year=video_time.get('year', 2026), # Mặc định năm hiện tại nếu thiếu
        month=video_time.get('month', 6),
        day=video_time.get('day', 23),
        hour=video_time['hour'],
        minute=video_time['minute'],
        second=video_time['second']
    )
    
    # 3. Cộng thêm thời gian đã trôi qua bằng timedelta (tự động xử lý nhảy ngày/tháng/năm)
    current_real_time = start_time + timedelta(seconds=second_passed)
    
    # 4. Trả về kết quả thời gian ngoài đời thực dạng dict
    return {
        'year': current_real_time.year,
        'month': current_real_time.month,
        'day': current_real_time.day,
        'hour': current_real_time.hour,
        'minute': current_real_time.minute,
        'second': current_real_time.second
    }

def create_data(current_frame, fps, timestamp, weather, label):
    start_time = extract_time(timestamp)
    current_time = get_current_time(start_time, current_frame, fps)
    is_holiday = is_weekend(current_time['day'], current_time['month'], current_time['year'])

    return {
        'hour': current_time['hour'],
        'minute': current_time['minute'],
        'second': current_time['second'],
        'is_holiday': is_holiday,
        'weather': weather, 
        'label': label
    }
