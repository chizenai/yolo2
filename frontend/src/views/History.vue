<template>
  <div class="history">
    <el-card class="control-card">
      <template #header>
        <div class="card-header">
          <span>检测历史记录</span>
          <el-button type="primary" @click="loadHistory" :loading="loading">
            <el-icon><Refresh /></el-icon>
            刷新
          </el-button>
        </div>
      </template>
      
      <el-row :gutter="20">
        <el-col :span="6">
          <el-form-item label="显示条数">
            <el-select v-model="limit" @change="loadHistory">
              <el-option :value="10" label="最近10条" />
              <el-option :value="20" label="最近20条" />
              <el-option :value="50" label="最近50条" />
              <el-option :value="100" label="最近100条" />
              <el-option :value="200" label="最近200条" />
            </el-select>
          </el-form-item>
        </el-col>
      </el-row>
    </el-card>
    
    <el-card class="stats-summary-card" v-if="history.length > 0">
      <el-row :gutter="20">
        <el-col :span="8">
          <el-statistic title="总检测次数">
            <template #default>
              <span style="color: #409eff">{{ totalRecords }}</span>
            </template>
          </el-statistic>
        </el-col>
        <el-col :span="8">
          <el-statistic title="累计检测人数">
            <template #default>
              <span style="color: #67c23a">{{ totalPersons }}</span>
            </template>
          </el-statistic>
        </el-col>
        <el-col :span="8">
          <el-statistic title="平均置信度">
            <template #default>
              <span style="color: #e6a23c">{{ avgConfidence }}%</span>
            </template>
          </el-statistic>
        </el-col>
      </el-row>
    </el-card>
    
    <el-card class="table-card">
      <el-table 
        :data="history" 
        stripe 
        v-loading="loading"
        empty-text="暂无检测记录"
      >
        <el-table-column label="序号" type="index" width="80" align="center" />
        
        <el-table-column label="检测ID" prop="id" min-width="200" show-overflow-tooltip>
          <template #default="scope">
            <el-tag type="info" size="small">{{ scope.row.id.substring(0, 12) }}...</el-tag>
          </template>
        </el-table-column>
        
        <el-table-column label="检测时间" prop="timestamp" min-width="180" sortable>
          <template #default="scope">
            <div class="time-cell">
              <el-icon size="14" color="#909399"><Clock /></el-icon>
              <span>{{ formatTimestamp(scope.row.timestamp) }}</span>
            </div>
          </template>
        </el-table-column>
        
        <el-table-column label="行人数量" prop="person_count" min-width="120" sortable align="center">
          <template #default="scope">
            <el-tag 
              :type="getPersonCountType(scope.row.person_count)" 
              size="large"
            >
              <el-icon><User /></el-icon>
              {{ scope.row.person_count }}
            </el-tag>
          </template>
        </el-table-column>
        
        <el-table-column label="置信度" prop="confidence" min-width="150" sortable align="center">
          <template #default="scope">
            <el-progress 
              :percentage="Math.round(scope.row.confidence * 100)" 
              :stroke-width="12"
              :color="getConfidenceColor(scope.row.confidence)"
              :show-text="true"
            />
          </template>
        </el-table-column>
        
        <el-table-column label="状态" min-width="100" align="center">
          <template #default="scope">
            <el-tag type="success" effect="dark" size="small">
              成功
            </el-tag>
          </template>
        </el-table-column>
        
        <el-table-column label="操作" min-width="120" align="center" fixed="right">
          <template #default="scope">
            <el-button 
              type="primary" 
              link 
              @click="showDetail(scope.row)"
            >
              <el-icon><View /></el-icon>
              详情
            </el-button>
          </template>
        </el-table-column>
      </el-table>
      
      <el-empty 
        v-if="!loading && history.length === 0" 
        description="暂无检测记录，去图片检测或视频检测页面开始检测吧"
      >
        <el-button type="primary" @click="$router.push('/image')">
          开始检测
        </el-button>
      </el-empty>
    </el-card>
    
    <el-dialog 
      v-model="detailVisible" 
      title="检测详情" 
      width="600px"
      :close-on-click-modal="false"
    >
      <el-descriptions :column="2" border v-if="currentDetail">
        <el-descriptions-item label="检测ID">{{ currentDetail.id }}</el-descriptions-item>
        <el-descriptions-item label="检测时间">
          {{ formatTimestamp(currentDetail.timestamp) }}
        </el-descriptions-item>
        <el-descriptions-item label="检测到的行人数">
          <el-tag type="success" size="large">{{ currentDetail.person_count }}</el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="平均置信度">
          <el-tag :type="currentDetail.confidence > 0.8 ? 'success' : 'warning'" size="large">
            {{ (currentDetail.confidence * 100).toFixed(1) }}%
          </el-tag>
        </el-descriptions-item>
      </el-descriptions>
      
      <el-divider v-if="currentDetail">数据说明</el-divider>
      <el-alert
        title="关于检测记录"
        type="info"
        :closable="false"
        show-icon
      >
        <template #default>
          <ul>
            <li>每条记录对应一次图片或视频检测操作</li>
            <li>"行人数量"表示该次检测中检测到的总人数</li>
            <li>"置信度"表示所有检测到的行人的平均置信度</li>
            <li>历史记录最多保留最近1000条</li>
          </ul>
        </template>
      </el-alert>
      
      <template #footer>
        <el-button @click="detailVisible = false">关闭</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import axios from 'axios'

const limit = ref(50)
const loading = ref(false)
const history = ref([])
const detailVisible = ref(false)
const currentDetail = ref(null)

const totalRecords = computed(() => history.value.length)

const totalPersons = computed(() => {
  return history.value.reduce((sum, item) => sum + item.person_count, 0)
})

const avgConfidence = computed(() => {
  if (history.value.length === 0) return '0.0'
  const avg = history.value.reduce((sum, item) => sum + item.confidence, 0) / history.value.length
  return (avg * 100).toFixed(1)
})

const formatTimestamp = (timestamp) => {
  if (!timestamp) return '-'
  const date = new Date(timestamp)
  return date.toLocaleString('zh-CN', {
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit'
  })
}

const getPersonCountType = (count) => {
  if (count === 0) return 'info'
  if (count <= 3) return ''
  if (count <= 6) return 'warning'
  return 'danger'
}

const getConfidenceColor = (confidence) => {
  if (confidence >= 0.9) return '#67c23a'
  if (confidence >= 0.7) return '#e6a23c'
  return '#f56c6c'
}

const loadHistory = async () => {
  loading.value = true
  try {
    const response = await axios.get('/api/history', {
      params: { limit: limit.value }
    })
    history.value = response.data.history
  } catch (error) {
    console.error('加载历史记录失败:', error)
    ElMessage.error('加载历史记录失败')
  } finally {
    loading.value = false
  }
}

const showDetail = (row) => {
  currentDetail.value = row
  detailVisible.value = true
}

onMounted(() => {
  loadHistory()
})
</script>

<style scoped>
.history {
  max-width: 1400px;
  margin: 0 auto;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.stats-summary-card {
  margin-top: 20px;
}

.table-card {
  margin-top: 20px;
}

.time-cell {
  display: flex;
  align-items: center;
  gap: 5px;
}

:deep(.el-table .el-table__empty-text) {
  padding: 40px 0;
}

:deep(.el-descriptions__label) {
  font-weight: bold;
}

:deep(.el-alert__description ul) {
  padding-left: 20px;
  margin: 10px 0;
}

:deep(.el-alert__description li) {
  margin-bottom: 5px;
  color: #606266;
}
</style>
