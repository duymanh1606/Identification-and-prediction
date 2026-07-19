uv venv
source .venv/bin/activate
uv pip install -r requirements.txt

# training
uv run pipeline.py --pipeline   

# Dự đoán
uv run pipeline.py --predict --video "Project_traffic_counting/processed_video/input.mp4" --hour 36

đoạn này lấy đường dẫn video theo máy, trên chỉ là 
