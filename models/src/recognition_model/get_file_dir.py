import os

def get_file_dir(video_name: str):
    # 1. Định nghĩa thư mục chứa dữ liệu
    # Lưu ý: "././raw_data" tương đương với "raw_data" (thư mục con nằm ngay cạnh file code Python)
    data_dir = os.path.join(".", "raw_data")

    # 2. Kết hợp lại thành đường dẫn đầy đủ
    video_path = os.path.join(data_dir, video_name)

    # 3. Chuyển thành đường dẫn tuyệt đối (Để OpenCV đọc chuẩn nhất)
    absolute_video_path = os.path.abspath(video_path)

    return absolute_video_path
