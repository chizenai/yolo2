from ultralytics import YOLO
import torch
import os

def main():
    print("=" * 60)
    print("YOLOv8 行人检测模型训练")
    print("=" * 60)
    
    device = 'cuda' if torch.cuda.is_available() else 'cpu'
    print(f"\n使用设备: {device}")
    
    model = YOLO('yolov8n.pt')
    print("\n已加载预训练模型: yolov8n.pt")
    
    print("\n开始训练...")
    print(f"训练轮数: 30")
    print(f"批次大小: 16")
    print(f"图像大小: 640")
    
    results = model.train(
        data='data.yaml',
        epochs=30,
        imgsz=640,
        batch=16,
        device=device,
        patience=10,
        save=True,
        save_period=5,
        project='runs',
        name='pedestrian_detection',
        exist_ok=True,
        pretrained=True,
        optimizer='AdamW',
        lr0=0.01,
        lrf=0.01,
        momentum=0.937,
        weight_decay=0.0005,
        warmup_epochs=3,
        warmup_momentum=0.8,
        box=7.5,
        cls=0.5,
        dfl=1.5,
        hsv_h=0.015,
        hsv_s=0.7,
        hsv_v=0.4,
        degrees=0.0,
        translate=0.1,
        scale=0.5,
        shear=0.0,
        perspective=0.0,
        flipud=0.0,
        fliplr=0.5,
        mosaic=1.0,
        mixup=0.0,
        copy_paste=0.0,
    )
    
    print("\n" + "=" * 60)
    print("训练完成！")
    print("=" * 60)
    
    print(f"\n模型保存位置: runs/pedestrian_detection/")
    print(f"最优模型: runs/pedestrian_detection/weights/best.pt")
    print(f"最终模型: runs/pedestrian_detection/weights/last.pt")
    
    print("\n开始验证...")
    metrics = model.val()
    print(f"\n验证结果:")
    print(f"  mAP50: {metrics.box.map50:.4f}")
    print(f"  mAP50-95: {metrics.box.map:.4f}")
    print(f"  Precision: {metrics.box.mp:.4f}")
    print(f"  Recall: {metrics.box.mr:.4f}")
    
    return model

if __name__ == '__main__':
    main()
