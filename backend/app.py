import os
import io
import base64
import uuid
import sys
from datetime import datetime, timedelta
from typing import List, Optional
from collections import defaultdict

from fastapi import FastAPI, File, UploadFile, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import torch
import cv2

app = FastAPI(title="行人检测与客流分析API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

TRAINED_MODEL_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), 
                                   'runs', 'pedestrian_detection', 'weights', 'best.pt')

model = None
model_loading = False
model_load_error = None
detection_history = []
daily_stats = defaultdict(lambda: {'count': 0, 'hours': defaultdict(int)})

def get_model_path():
    if os.path.exists(TRAINED_MODEL_PATH):
        return TRAINED_MODEL_PATH
    return 'yolov8n.pt'

def load_model():
    global model, model_loading, model_load_error
    
    if model is not None:
        return model
    
    if model_loading:
        raise HTTPException(status_code=503, detail="模型正在加载中，请稍后重试")
    
    if model_load_error:
        raise HTTPException(status_code=500, detail=f"模型加载失败: {model_load_error}")
    
    model_loading = True
    model_path = get_model_path()
    
    try:
        print(f"=" * 60)
        print(f"正在加载YOLO模型: {model_path}")
        print(f"=" * 60)
        
        from ultralytics import YOLO
        
        if model_path == 'yolov8n.pt' and not os.path.exists('yolov8n.pt'):
            print("\n注意: 正在从互联网下载预训练模型 yolov8n.pt...")
            print("这可能需要几分钟时间，请耐心等待。")
            print("如果网络较慢，您也可以先运行 train.py 训练自定义模型。\n")
        
        model = YOLO(model_path)
        print(f"模型加载成功!")
        print(f"模型路径: {model_path}")
        return model
        
    except Exception as e:
        model_load_error = str(e)
        print(f"模型加载失败: {e}")
        raise HTTPException(status_code=500, detail=f"模型加载失败: {str(e)}")
    finally:
        model_loading = False

class DetectionResult(BaseModel):
    id: str
    timestamp: str
    person_count: int
    confidence: float
    image_base64: Optional[str] = None
    boxes: List[dict]

class StatisticsResponse(BaseModel):
    total_count: int
    hourly_data: List[dict]
    peak_hour: Optional[dict]
    average_per_hour: float

def draw_detections(image, boxes, confidences):
    draw = ImageDraw.Draw(image)
    
    try:
        font = ImageFont.truetype("arial.ttf", 16)
    except:
        font = ImageFont.load_default()
    
    colors = ['#e74c3c', '#3498db', '#2ecc71', '#f39c12', '#9b59b6', '#1abc9c']
    
    for i, (box, conf) in enumerate(zip(boxes, confidences)):
        color = colors[i % len(colors)]
        
        x1, y1, x2, y2 = box
        draw.rectangle([x1, y1, x2, y2], outline=color, width=3)
        
        label = f"Person {conf:.2f}"
        bbox = draw.textbbox((x1, y1), label, font=font)
        text_width = bbox[2] - bbox[0]
        text_height = bbox[3] - bbox[1]
        
        draw.rectangle([x1, y1 - text_height - 5, x1 + text_width + 10, y1], fill=color)
        draw.text((x1 + 5, y1 - text_height - 2), label, fill='white', font=font)
    
    person_count = len(boxes)
    status_text = f"检测到 {person_count} 个行人"
    
    bbox = draw.textbbox((0, 0), status_text, font=font)
    text_width = bbox[2] - bbox[0]
    text_height = bbox[3] - bbox[1]
    
    draw.rectangle([10, 10, text_width + 30, text_height + 20], fill='#2c3e50')
    draw.text((20, 15), status_text, fill='white', font=font)
    
    return image

def process_image(image: Image.Image, confidence_threshold: float = 0.5):
    model = load_model()
    
    img_array = np.array(image)
    results = model(img_array, conf=confidence_threshold, classes=[0])
    
    boxes = []
    confidences = []
    
    for result in results:
        for box in result.boxes:
            x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
            conf = box.conf[0].cpu().numpy()
            cls = int(box.cls[0].cpu().numpy())
            
            if cls == 0 and conf >= confidence_threshold:
                boxes.append([int(x1), int(y1), int(x2), int(y2)])
                confidences.append(float(conf))
    
    avg_confidence = np.mean(confidences) if confidences else 0.0
    
    result_image = draw_detections(image.copy(), boxes, confidences)
    
    buffered = io.BytesIO()
    result_image.save(buffered, format="JPEG", quality=85)
    img_base64 = base64.b64encode(buffered.getvalue()).decode()
    
    return {
        'boxes': [{'x1': b[0], 'y1': b[1], 'x2': b[2], 'y2': b[3], 'confidence': c} 
                  for b, c in zip(boxes, confidences)],
        'person_count': len(boxes),
        'avg_confidence': float(avg_confidence),
        'image_base64': img_base64
    }

@app.post("/api/detect/image", response_model=DetectionResult)
async def detect_image(
    file: UploadFile = File(...),
    confidence: float = Query(0.5, ge=0.1, le=1.0)
):
    if not file.content_type.startswith('image/'):
        raise HTTPException(status_code=400, detail="请上传图片文件")
    
    try:
        contents = await file.read()
        image = Image.open(io.BytesIO(contents)).convert('RGB')
        
        result = process_image(image, confidence)
        
        detection_id = str(uuid.uuid4())
        timestamp = datetime.now().isoformat()
        
        hour = datetime.now().hour
        today = datetime.now().strftime('%Y-%m-%d')
        daily_stats[today]['count'] += result['person_count']
        daily_stats[today]['hours'][hour] += result['person_count']
        
        detection_history.append({
            'id': detection_id,
            'timestamp': timestamp,
            'person_count': result['person_count'],
            'confidence': result['avg_confidence']
        })
        
        if len(detection_history) > 1000:
            detection_history[:] = detection_history[-500:]
        
        return DetectionResult(
            id=detection_id,
            timestamp=timestamp,
            person_count=result['person_count'],
            confidence=result['avg_confidence'],
            image_base64=result['image_base64'],
            boxes=result['boxes']
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"处理图片时出错: {str(e)}")

@app.post("/api/detect/video")
async def detect_video(
    file: UploadFile = File(...),
    confidence: float = Query(0.5, ge=0.1, le=1.0),
    sample_interval: int = Query(10, ge=1, le=100)
):
    if not file.content_type.startswith('video/'):
        raise HTTPException(status_code=400, detail="请上传视频文件")
    
    temp_path = f"temp_{uuid.uuid4()}.mp4"
    try:
        contents = await file.read()
        with open(temp_path, 'wb') as f:
            f.write(contents)
        
        cap = cv2.VideoCapture(temp_path)
        
        fps = cap.get(cv2.CAP_PROP_FPS)
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        duration = total_frames / fps if fps > 0 else 0
        
        frame_count = 0
        total_persons = 0
        sample_results = []
        
        model = load_model()
        
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            
            if frame_count % sample_interval == 0:
                rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                pil_image = Image.fromarray(rgb_frame)
                
                result = process_image(pil_image, confidence)
                total_persons += result['person_count']
                
                if len(sample_results) < 5:
                    sample_results.append({
                        'frame': frame_count,
                        'person_count': result['person_count'],
                        'confidence': result['avg_confidence'],
                        'image_base64': result['image_base64']
                    })
            
            frame_count += 1
        
        cap.release()
        
        avg_persons = total_persons / (frame_count / sample_interval) if frame_count > 0 else 0
        
        detection_id = str(uuid.uuid4())
        timestamp = datetime.now().isoformat()
        
        return JSONResponse({
            'id': detection_id,
            'timestamp': timestamp,
            'total_frames': frame_count,
            'duration_seconds': round(duration, 2),
            'fps': round(fps, 2),
            'total_persons_detected': total_persons,
            'average_persons_per_frame': round(avg_persons, 2),
            'sample_results': sample_results
        })
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"处理视频时出错: {str(e)}")
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)

@app.get("/api/statistics", response_model=StatisticsResponse)
async def get_statistics(hours: int = Query(24, ge=1, le=168)):
    now = datetime.now()
    start_time = now - timedelta(hours=hours)
    
    relevant_history = [
        h for h in detection_history 
        if datetime.fromisoformat(h['timestamp']) >= start_time
    ]
    
    total_count = sum(h['person_count'] for h in relevant_history)
    
    hourly_counts = defaultdict(int)
    for h in relevant_history:
        ts = datetime.fromisoformat(h['timestamp'])
        hour_key = ts.strftime('%Y-%m-%d %H:00')
        hourly_counts[hour_key] += h['person_count']
    
    hourly_data = [
        {'hour': hour, 'count': count} 
        for hour, count in sorted(hourly_counts.items())
    ]
    
    peak_hour = None
    if hourly_data:
        peak = max(hourly_data, key=lambda x: x['count'])
        peak_hour = peak
    
    num_hours = len(set(h.split()[0] for h in hourly_counts.keys())) or 1
    average_per_hour = total_count / num_hours
    
    return StatisticsResponse(
        total_count=total_count,
        hourly_data=hourly_data,
        peak_hour=peak_hour,
        average_per_hour=round(average_per_hour, 2)
    )

@app.get("/api/history")
async def get_history(limit: int = Query(50, ge=1, le=200)):
    return {
        'total': len(detection_history),
        'history': list(reversed(detection_history[-limit:]))
    }

@app.get("/api/health")
async def health_check():
    return {"status": "healthy", "model_loaded": model is not None}

@app.on_event("startup")
async def startup_event():
    print("=" * 60)
    print("行人检测与客流分析API服务启动")
    print("=" * 60)
    print(f"服务地址: http://localhost:8000")
    print(f"API文档: http://localhost:8000/docs")
    print("")
    print("提示: 模型将在第一次检测请求时自动加载")
    print("      如果需要训练自定义模型，请运行: python train.py")
    print("=" * 60)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
