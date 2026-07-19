import random
import os
from get_file_dir import get_file_dir

POSSIBLE_YEAR = [2024, 2025]
DAY_HOUR = [i for i in range(7, 18)]
NIGHT_HOUR = [1, 2, 3, 4, 5, 6, 18, 19, 20, 21, 22, 23]
FULL_MONTH = [1, 3, 5, 7, 8, 10, 12]

def get_name(start_time, end_time, seg):
    name = 'Fenwick Hardware Traffic Cam_720p-'

    return name + start_time + end_time + 'seg' + str(seg) + '.mp4'

def normalize(x):
    res = str(x)
    if len(res) == 1:
        res = '0' + res
    return res
    
def generate_time(seg):

    year = POSSIBLE_YEAR[random.randint(0, 1)]
    year = normalize(year)

    month = random.randint(1, 12)
    month = normalize(month)

    if month in FULL_MONTH:
        day = random.randint(1, 31)
    elif month == 2:
        if year == '2024': day = random.randint(1, 29)
        else: day = random.randint(1, 28)
    else:
        day = random.randint(1, 30)
    day = normalize(day)

    if seg <= 24: 
        hour = DAY_HOUR[random.randint(0, len(DAY_HOUR)-1)]
    else:
        hour = NIGHT_HOUR[random.randint(0, len(NIGHT_HOUR)-1)]
    hour = normalize(hour)

    timestamp = f"{day}/{month}/{year} {hour}:00:00"

    return timestamp

def inc_time_by_minute(time, min_inc):
    h, m, s = map(int, time.split(':'))
    hour_inc = m // 60
    m %= 60
    h += hour_inc
    m += min_inc
    if m > 60:
        h += 1
        m %= 60
    h %= 24
    return normalize(h) + ':' + normalize(m) + ':00'

def rename_files():
    cur_time = '00:15:00'
    for seg in range(6, 56):
        next_time = inc_time_by_minute(cur_time, 3)
        file_name = get_name(cur_time, next_time, seg)
        file_dir = get_file_dir(file_name)

        new_file_name = generate_time(seg) + '.mp4'
        new_file_dir = get_file_dir(new_file_name)

        os.rename(file_dir, new_file_dir)