<template>
  <div class="video-detection">
    <el-card class="upload-card">
      <template #header>
        <div class="card-header">
          <span>视频上传与检测</span>
          <el-button type="primary" @click="handleDetect" :loading="detecting" :disabled="!videoFile">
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
          accept="video/*"
          :on-exceed="handleExceed"
        >
          <el-icon class="el-icon--upload"><UploadFilled /></el-icon>
          <div class="el-upload__text">
            将视频拖到此处，或<em>点击上传</em>
          </div>
          <template #tip>
            <div class="el-upload__tip">
              支持 mp4、avi、mov 等常见视频格式
            </div>
          </template>
        </el-upload>
      </div>
      
      <div class="settings-section" v-if="videoFile">
        <el-divider>检测设置</el-divider>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="置信度阈值">
              <el-slider v-model="confidence" :min="0.1" :max="1" :step="0.05" show-input />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="采样间隔（帧）">
              <el-slider v-model="sampleInterval" :min="1" :max="100" :step="1" show-input />
              <div class="tip">数值越小，检测越密集，耗时越长</div>
            </el-form-item>
          </el-col>
        </el-row>
      </div>
    </el-card>
    
    <el-row :gutter="20" v-if="videoFile">
      <el-col :span="12">
        <el-card class="result-card">
          <template #header>
            <span>原始视频</span>
          </template>
          <div class="video-container">
            <video :src="previewUrl" controls class="preview-video" />
          </div>
        </el-card>
      </el-col>
      
      <el-col :span="12">
        <el-card class="result-card">
          <template #header>
            <span>检测统计</span>
          </template>
          <div class="stats-container">
            <div v-if="!detectionResult" class="empty-result">
              <el-icon size="64" color="#c0c4cc"><VideoCamera /></el-icon>
              <p>点击"开始检测"按钮进行视频检测</p>
            </div>
            
            <div v-else class="stats-content">
              <el-row :gutter="20">
                <el-col :span="12">
                  <el-statistic title="总帧数">
                    <template #default>
                      <span style="color: #409eff">{{ detectionResult.total_frames }}</span>
                    </template>
                  </el-statistic>
                </el-col>
                <el-col :span="12">
                  <el-statistic title="视频时长">
                    <template #default>
                      <span style="color: #67c23a">{{ detectionResult.duration_seconds }}秒</span>
                    </template>
                  </el-statistic>
                </el-col>
              </el-row>
              
              <el-divider />
              
              <el-row :gutter="20">
                <el-col :span="12">
                  <el-statistic title="检测到的行人数">
                    <template #default>
                      <span style="color: #e6a23c; font-size: 32px">
                        {{ detectionResult.total_persons_detected }}
                      </span>
                    </template>
                  </el-statistic>
                </el-col>
                <el-col :span="12">
                  <el-statistic title="平均每帧人数">
                    <template #default>
                      <span style="color: #909399">{{ detectionResult.average_persons_per_frame }}</span>
                    </template>
                  </el-statistic>
                </el-col>
              </el-row>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>
    
    <el-card class="samples-card" v-if="detectionResult && detectionResult.sample_results.length > 0">
      <template #header>
        <span>采样检测结果</span>
      </template>
      
      <el-carousel :interval="5000" indicator-position="outside">
        <el-carousel-item v-for="(sample, index) in detectionResult.sample_results" :key="index">
          <div class="carousel-item">
            <div class="sample-info">
              <el-tag>第 {{ sample.frame }} 帧</el-tag>
              <el-tag type="success" style="margin-left: 10px">
                检测到 {{ sample.person_count }} 个行人
              </el-tag>
              <el-tag type="warning" style="margin-left: 10px">
                置信度: {{ (sample.confidence * 100).toFixed(1) }}%
              </el-tag>
            </div>
            <img 
              :src="'data:image/jpeg;base64,' + sample.image_base64" 
              :alt="'采样帧 ' + index" 
              class="sample-image"
            />
          </div>
        </el-carousel-item>
      </el-carousel>
    </el-card>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { ElMessage } from 'element-plus'
import axios from 'axios'

const videoFile = ref(null)
const previewUrl = ref('')
const confidence = ref(0.5)
const sampleInterval = ref(10)
const detecting = ref(false)
const detectionResult = ref(null)

const handleFileChange = (file) => {
  videoFile.value = file.raw
  previewUrl.value = URL.createObjectURL(file.raw)
  detectionResult.value = null
}

const handleExceed = () => {
  ElMessage.warning('只能上传一个视频')
}

const handleDetect = async () => {
  if (!videoFile.value) {
    ElMessage.warning('请先上传视频')
    return
  }
  
  detecting.value = true
  detectionResult.value = null
  
  try {
    const formData = new FormData()
    formData.append('file', videoFile.value)
    
    const response = await axios.post('/api/detect/video', formData, {
      params: { 
        confidence: confidence.value,
        sample_interval: sampleInterval.value
      },
      headers: { 'Content-Type': 'multipart/form-data' },
      timeout: 300000
    })
    
    detectionResult.value = response.data
    ElMessage.success('视频检测完成！')
  } catch (error) {
    console.error('检测失败:', error)
    ElMessage.error('检测失败: ' + (error.response?.data?.detail || error.message))
  } finally {
    detecting.value = false
  }
}
</script>

<style scoped>
.video-detection {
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

.tip {
  font-size: 12px;
  color: #909399;
  margin-top: 5px;
}

.result-card {
  margin-top: 20px;
}

.video-container {
  min-height: 350px;
  display: flex;
  justify-content: center;
  align-items: center;
  background-color: #f5f7fa;
  border-radius: 8px;
  overflow: hidden;
}

.preview-video {
  max-width: 100%;
  max-height: 400px;
}

.stats-container {
  min-height: 350px;
  display: flex;
  justify-content: center;
  align-items: center;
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

.stats-content {
  width: 100%;
  padding: 20px;
}

.samples-card {
  margin-top: 20px;
}

.carousel-item {
  height: 500px;
  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: center;
  background-color: #f5f7fa;
  border-radius: 8px;
  padding: 20px;
}

.sample-info {
  margin-bottom: 20px;
}

.sample-image {
  max-width: 100%;
  max-height: 400px;
  object-fit: contain;
}

:deep(.el-upload-dragger) {
  width: 100%;
  padding: 40px 0;
}

:deep(.el-carousel__container) {
  height: 500px;
}
</style>
