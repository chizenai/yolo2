import os
import random
import math
from PIL import Image, ImageDraw, ImageColor
import numpy as np

def generate_person_shape(draw, x, y, w, h, color, style=0):
    """生成不同姿态的人形"""
    if style == 0:
        draw.ellipse([x + w*0.3, y, x + w*0.7, y + h*0.25], fill=color)
        draw.rectangle([x + w*0.25, y + h*0.25, x + w*0.75, y + h*0.6], fill=color)
        draw.rectangle([x + w*0.25, y + h*0.6, x + w*0.45, y + h*0.95], fill=color)
        draw.rectangle([x + w*0.55, y + h*0.6, x + w*0.75, y + h*0.95], fill=color)
    elif style == 1:
        draw.ellipse([x + w*0.3, y, x + w*0.7, y + h*0.25], fill=color)
        draw.rectangle([x + w*0.2, y + h*0.25, x + w*0.8, y + h*0.6], fill=color)
        draw.rectangle([x + w*0.3, y + h*0.6, x + w*0.5, y + h*1.0], fill=color)
        draw.rectangle([x + w*0.5, y + h*0.6, x + w*0.7, y + h*1.0], fill=color)
    else:
        draw.ellipse([x + w*0.35, y, x + w*0.65, y + h*0.22], fill=color)
        draw.rectangle([x + w*0.3, y + h*0.22, x + w*0.7, y + h*0.58], fill=color)
        draw.rectangle([x + w*0.3, y + h*0.58, x + w*0.48, y + h*1.0], fill=color)
        draw.rectangle([x + w*0.52, y + h*0.58, x + w*0.7, y + h*1.0], fill=color)

def generate_mall_background(width, height):
    """生成商场背景"""
    bg = Image.new('RGB', (width, height), color='#f5f5f5')
    draw = ImageDraw.Draw(bg)
    
    for i in range(0, width, 50):
        draw.line([(i, 0), (i, height)], fill='#e0e0e0', width=1)
    for j in range(0, height, 50):
        draw.line([(0, j), (width, j)], fill='#e0e0e0', width=1)
    
    shop_colors = ['#e8f4f8', '#f8f0e8', '#f0e8f8', '#e8f8e8']
    for i in range(4):
        draw.rectangle([(i * width // 4, 0), ((i + 1) * width // 4, height // 6)], 
                        fill=random.choice(shop_colors), outline='#999999', width=2)
    
    draw.rectangle([(0, height * 2 // 3), (width, height)], fill='#d0d0d0')
    
    return bg

def generate_sample(image_idx, save_dir, img_size=(640, 480)):
    """生成单个样本"""
    width, height = img_size
    img = generate_mall_background(width, height)
    draw = ImageDraw.Draw(img)
    
    labels = []
    
    num_persons = random.randint(1, 8)
    
    colors = ['#2c3e50', '#34495e', '#7f8c8d', '#95a5a6', '#3498db', 
              '#2980b9', '#1abc9c', '#16a085', '#f39c12', '#d35400']
    
    positions = []
    min_distance = 80
    
    for i in range(num_persons):
        attempts = 0
        while attempts < 50:
            person_width = random.randint(30, 60)
            person_height = random.randint(60, 100)
            
            x = random.randint(20, width - person_width - 20)
            y = random.randint(height // 4, height - person_height - 50)
            
            too_close = False
            for (px, py, pw, ph) in positions:
                dist = math.sqrt((x - px)**2 + (y - py)**2)
                if dist < min_distance:
                    too_close = True
                    break
            
            if not too_close:
                positions.append((x, y, person_width, person_height))
                break
            attempts += 1
        
        if attempts >= 50:
            continue
        
        color = random.choice(colors)
        style = random.randint(0, 2)
        generate_person_shape(draw, x, y, person_width, person_height, color, style)
        
        x_center = (x + person_width / 2) / width
        y_center = (y + person_height / 2) / height
        bbox_width = person_width / width
        bbox_height = person_height / height
        
        labels.append(f"0 {x_center:.6f} {y_center:.6f} {bbox_width:.6f} {bbox_height:.6f}")
    
    img_path = os.path.join(save_dir, 'images', f'image_{image_idx:04d}.jpg')
    img.save(img_path, quality=95)
    
    label_path = os.path.join(save_dir, 'labels', f'image_{image_idx:04d}.txt')
    with open(label_path, 'w') as f:
        for label in labels:
            f.write(label + '\n')
    
    return len(labels)

def main():
    base_dir = 'd:/xm/新建文件夹/yolo2/dataset'
    
    splits = ['train', 'val']
    for split in splits:
        os.makedirs(os.path.join(base_dir, split, 'images'), exist_ok=True)
        os.makedirs(os.path.join(base_dir, split, 'labels'), exist_ok=True)
    
    train_count = 200
    val_count = 40
    
    print(f"正在生成训练集 ({train_count}张图片)...")
    train_persons = 0
    for i in range(train_count):
        cnt = generate_sample(i, os.path.join(base_dir, 'train'))
        train_persons += cnt
        if (i + 1) % 50 == 0:
            print(f"  已生成 {i + 1}/{train_count} 张图片")
    
    print(f"\n正在生成验证集 ({val_count}张图片)...")
    val_persons = 0
    for i in range(val_count):
        cnt = generate_sample(i, os.path.join(base_dir, 'val'))
        val_persons += cnt
        if (i + 1) % 10 == 0:
            print(f"  已生成 {i + 1}/{val_count} 张图片")
    
    print(f"\n数据集生成完成！")
    print(f"  训练集: {train_count} 张图片, {train_persons} 个行人标注")
    print(f"  验证集: {val_count} 张图片, {val_persons} 个行人标注")
    print(f"\n数据集目录: {base_dir}")

if __name__ == '__main__':
    main()
