<template>
  <div class="image-detection">
    <el-card class="upload-card">
      <template #header>
        <div class="card-header">
          <span>图片上传与检测</span>
          <el-button type="primary" @click="handleDetect" :loading="detecting" :disabled="!imageFile">
            <el-icon><Search /></el-icon>
            开始检测
          </el-button>
        </div>
      </template>
      
      <div class="upload-section">
        <el-upload
          drag
          :auto-upload="false"
          :on-change="handleFileChange"
          :limit="1"
          accept="image/*"
          :on-exceed="handleExceed"
        >
          <el-icon class="el-icon--upload"><UploadFilled /></el-icon>
          <div class="el-upload__text">
            将图片拖到此处，或<em>点击上传</em>
          </div>
          <template #tip>
            <div class="el-upload__tip">
              支持 jpg、png、bmp 等格式，建议图片尺寸 640x480 以上
            </div>
          </template>
        </el-upload>
      </div>
      
      <div class="settings-section" v-if="imageFile">
        <el-divider>检测设置</el-divider>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="置信度阈值">
              <el-slider v-model="confidence" :min="0.1" :max="1" :step="0.05" show-input />
            </el-form-item>
          </el-col>
        </el-row>
      </div>
    </el-card>
    
    <el-row :gutter="20" v-if="imageFile">
      <el-col :span="12">
        <el-card class="result-card">
          <template #header>
            <span>原始图片</span>
          </template>
          <div class="image-container">
            <img :src="previewUrl" alt="原始图片" class="preview-image" />
          </div>
        </el-card>
      </el-col>
      
      <el-col :span="12">
        <el-card class="result-card">
          <template #header>
            <div class="result-header">
              <span>检测结果</span>
              <el-tag v-if="detectionResult" type="success" size="large">
                检测到 {{ detectionResult.person_count }} 个行人
              </el-tag>
            </div>
          </template>
          <div class="image-container">
            <div v-if="!detectionResult" class="empty-result">
              <el-icon size="64" color="#c0c4cc"><Picture /></el-icon>
              <p>点击"开始检测"按钮进行行人检测</p>
            </div>
            <img 
              v-else 
              :src="'data:image/jpeg;base64,' + detectionResult.image_base64" 
              alt="检测结果" 
              class="preview-image"
            />
          </div>
        </el-card>
      </el-col>
    </el-row>
    
    <el-card class="detail-card" v-if="detectionResult">
      <template #header>
        <span>检测详情</span>
      </template>
      
      <el-row :gutter="20">
        <el-col :span="6">
          <el-statistic title="行人数量">
            <template #default>
              <span style="color: #67c23a">{{ detectionResult.person_count }}</span>
            </template>
          </el-statistic>
        </el-col>
        <el-col :span="6">
          <el-statistic title="平均置信度">
            <template #default>
              <span style="color: #409eff">{{ (detectionResult.confidence * 100).toFixed(1) }}%</span>
            </template>
          </el-statistic>
        </el-col>
        <el-col :span="6">
          <el-statistic title="检测时间">
            <template #default>
              <span>{{ formatTimestamp(detectionResult.timestamp) }}</span>
            </template>
          </el-statistic>
        </el-col>
        <el-col :span="6">
          <el-statistic title="检测状态">
            <template #default>
              <el-tag type="success">成功</el-tag>
            </template>
          </el-statistic>
        </el-col>
      </el-row>
      
      <el-divider v-if="detectionResult.boxes.length > 0">检测框详情</el-divider>
      <el-table :data="detectionResult.boxes" v-if="detectionResult.boxes.length > 0" stripe>
        <el-table-column label="序号" type="index" width="80" />
        <el-table-column label="置信度" prop="confidence">
          <template #default="scope">
            <el-tag :type="scope.row.confidence > 0.8 ? 'success' : 'warning'">
              {{ (scope.row.confidence * 100).toFixed(1) }}%
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="位置">
          <template #default="scope">
            ({{ scope.row.x1 }}, {{ scope.row.y1 }}) - ({{ scope.row.x2 }}, {{ scope.row.y2 }})
          </template>
        </el-table-column>
      </el-table>
    </el-card>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import { ElMessage } from 'element-plus'
import axios from 'axios'

const imageFile = ref(null)
const previewUrl = ref('')
const confidence = ref(0.5)
const detecting = ref(false)
const detectionResult = ref(null)

const handleFileChange = (file) => {
  imageFile.value = file.raw
  previewUrl.value = URL.createObjectURL(file.raw)
  detectionResult.value = null
}

const handleExceed = () => {
  ElMessage.warning('只能上传一张图片')
}

const handleDetect = async () => {
  if (!imageFile.value) {
    ElMessage.warning('请先上传图片')
    return
  }
  
  detecting.value = true
  detectionResult.value = null
  
  try {
    const formData = new FormData()
    formData.append('file', imageFile.value)
    
    const response = await axios.post('/api/detect/image', formData, {
      params: { confidence: confidence.value },
      headers: { 'Content-Type': 'multipart/form-data' }
    })
    
    detectionResult.value = response.data
    ElMessage.success('检测完成！')
  } catch (error) {
    console.error('检测失败:', error)
    ElMessage.error('检测失败: ' + (error.response?.data?.detail || error.message))
  } finally {
    detecting.value = false
  }
}

const formatTimestamp = (timestamp) => {
  const date = new Date(timestamp)
  return date.toLocaleString('zh-CN')
}
</script>

<style scoped>
.image-detection {
  max-width: 1400px;
  margin: 0 auto;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.upload-section {
  margin-bottom: 20px;
}

.settings-section {
  margin-top: 20px;
}

.result-card {
  margin-top: 20px;
}

.result-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.image-container {
  min-height: 400px;
  display: flex;
  justify-content: center;
  align-items: center;
  background-color: #f5f7fa;
  border-radius: 8px;
  overflow: hidden;
}

.preview-image {
  max-width: 100%;
  max-height: 500px;
  object-fit: contain;
}

.empty-result {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  color: #909399;
}

.empty-result p {
  margin-top: 16px;
}

.detail-card {
  margin-top: 20px;
}

:deep(.el-upload-dragger) {
  width: 100%;
  padding: 40px 0;
}
</style>
