<template>
  <div class="statistics">
    <el-card class="control-card">
      <template #header>
        <div class="card-header">
          <span>统计设置</span>
          <el-button type="primary" @click="loadStatistics" :loading="loading">
            <el-icon><Refresh /></el-icon>
            刷新数据
          </el-button>
        </div>
      </template>
      
      <el-row :gutter="20">
        <el-col :span="6">
          <el-form-item label="统计时长">
            <el-select v-model="hours" @change="loadStatistics">
              <el-option :value="1" label="最近1小时" />
              <el-option :value="6" label="最近6小时" />
              <el-option :value="12" label="最近12小时" />
              <el-option :value="24" label="最近24小时" />
              <el-option :value="48" label="最近2天" />
              <el-option :value="168" label="最近7天" />
            </el-select>
          </el-form-item>
        </el-col>
      </el-row>
    </el-card>
    
    <el-row :gutter="20" class="stats-cards">
      <el-col :span="6">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-content">
            <div class="stat-icon total">
              <el-icon size="40"><User /></el-icon>
            </div>
            <div class="stat-info">
              <div class="stat-value">{{ statistics.total_count }}</div>
              <div class="stat-label">总检测人数</div>
            </div>
          </div>
        </el-card>
      </el-col>
      
      <el-col :span="6">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-content">
            <div class="stat-icon peak">
              <el-icon size="40"><TrendCharts /></el-icon>
            </div>
            <div class="stat-info">
              <div class="stat-value">{{ peakHour?.count || 0 }}</div>
              <div class="stat-label">
                峰值人数
                <el-tag v-if="peakHour" type="danger" size="small" style="margin-left: 5px">
                  {{ formatPeakHour(peakHour.hour) }}
                </el-tag>
              </div>
            </div>
          </div>
        </el-card>
      </el-col>
      
      <el-col :span="6">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-content">
            <div class="stat-icon avg">
              <el-icon size="40"><Clock /></el-icon>
            </div>
            <div class="stat-info">
              <div class="stat-value">{{ statistics.average_per_hour }}</div>
              <div class="stat-label">平均每小时人数</div>
            </div>
          </div>
        </el-card>
      </el-col>
      
      <el-col :span="6">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-content">
            <div class="stat-icon status">
              <el-icon size="40"><Connection /></el-icon>
            </div>
            <div class="stat-info">
              <div class="stat-value">
                <el-tag :type="healthStatus ? 'success' : 'danger'">
                  {{ healthStatus ? '在线' : '离线' }}
                </el-tag>
              </div>
              <div class="stat-label">服务状态</div>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>
    
    <el-row :gutter="20">
      <el-col :span="16">
        <el-card class="chart-card">
          <template #header>
            <span>小时客流趋势</span>
          </template>
          <div class="chart-container">
            <Bar :data="chartData" :options="chartOptions" />
          </div>
        </el-card>
      </el-col>
      
      <el-col :span="8">
        <el-card class="list-card">
          <template #header>
            <span>时段客流排名</span>
          </template>
          <el-table :data="sortedHourlyData" stripe max-height="400">
            <el-table-column label="排名" width="80">
              <template #default="scope">
                <el-tag :type="getRankType(scope.$index)" v-if="scope.$index < 3">
                  {{ scope.$index + 1 }}
                </el-tag>
                <span v-else>{{ scope.$index + 1 }}</span>
              </template>
            </el-table-column>
            <el-table-column label="时段" prop="hour">
              <template #default="scope">
                {{ formatHour(scope.row.hour) }}
              </template>
            </el-table-column>
            <el-table-column label="人数" prop="count" sortable>
              <template #default="scope">
                <el-tag type="primary">{{ scope.row.count }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column label="占比">
              <template #default="scope">
                <el-progress 
                  :percentage="getPercentage(scope.row.count)" 
                  :stroke-width="10"
                  :color="getProgressColor(scope.$index)"
                />
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-col>
    </el-row>
    
    <el-card class="tips-card" style="margin-top: 20px">
      <template #header>
        <span>使用说明</span>
      </template>
      <el-alert
        title="客流统计说明"
        type="info"
        :closable="false"
      >
        <template #default>
          <ul>
            <li>统计数据基于历史检测记录，每次图片/视频检测都会自动记录</li>
            <li>"总检测人数"是指所有检测画面中检测到的行人数量之和</li>
            <li>建议在实际使用时，定期对监控画面进行采样检测以获得更准确的客流数据</li>
            <li>可以通过"图片检测"功能上传监控画面进行实时客流统计</li>
          </ul>
        </template>
      </el-alert>
    </el-card>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { Bar } from 'vue-chartjs'
import {
  Chart as ChartJS,
  Title,
  Tooltip,
  Legend,
  BarElement,
  CategoryScale,
  LinearScale
} from 'chart.js'
import axios from 'axios'

ChartJS.register(
  Title,
  Tooltip,
  Legend,
  BarElement,
  CategoryScale,
  LinearScale
)

const hours = ref(24)
const loading = ref(false)
const healthStatus = ref(false)
const statistics = ref({
  total_count: 0,
  hourly_data: [],
  peak_hour: null,
  average_per_hour: 0
})

const peakHour = computed(() => statistics.value.peak_hour)

const sortedHourlyData = computed(() => {
  return [...statistics.value.hourly_data].sort((a, b) => b.count - a.count)
})

const chartData = computed(() => {
  const labels = statistics.value.hourly_data.map(d => formatHour(d.hour))
  const data = statistics.value.hourly_data.map(d => d.count)
  
  return {
    labels,
    datasets: [
      {
        label: '检测人数',
        backgroundColor: 'rgba(64, 158, 255, 0.8)',
        borderColor: 'rgba(64, 158, 255, 1)',
        borderWidth: 1,
        data,
        borderRadius: 4
      }
    ]
  }
})

const chartOptions = {
  responsive: true,
  maintainAspectRatio: false,
  plugins: {
    legend: {
      display: true,
      position: 'top'
    },
    tooltip: {
      callbacks: {
        label: (context) => `检测人数: ${context.parsed.y}`
      }
    }
  },
  scales: {
    y: {
      beginAtZero: true,
      title: {
        display: true,
        text: '人数'
      }
    },
    x: {
      title: {
        display: true,
        text: '时段'
      }
    }
  }
}

const formatHour = (hourStr) => {
  if (!hourStr) return ''
  const parts = hourStr.split(' ')
  if (parts.length >= 2) {
    return parts[1]
  }
  return hourStr
}

const formatPeakHour = (hourStr) => {
  return formatHour(hourStr)
}

const getRankType = (index) => {
  if (index === 0) return 'warning'
  if (index === 1) return 'info'
  if (index === 2) return ''
  return 'info'
}

const getPercentage = (count) => {
  const total = statistics.value.total_count || 1
  return Math.round((count / total) * 100)
}

const getProgressColor = (index) => {
  if (index === 0) return '#e6a23c'
  if (index === 1) return '#909399'
  if (index === 2) return '#f56c6c'
  return '#409eff'
}

const checkHealth = async () => {
  try {
    const response = await axios.get('/api/health')
    healthStatus.value = response.data.status === 'healthy'
  } catch {
    healthStatus.value = false
  }
}

const loadStatistics = async () => {
  loading.value = true
  try {
    const response = await axios.get('/api/statistics', {
      params: { hours: hours.value }
    })
    statistics.value = response.data
  } catch (error) {
    console.error('加载统计数据失败:', error)
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  checkHealth()
  loadStatistics()
})
</script>

<style scoped>
.statistics {
  max-width: 1400px;
  margin: 0 auto;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.stats-cards {
  margin-top: 20px;
}

.stat-card {
  height: 120px;
}

.stat-content {
  display: flex;
  align-items: center;
  height: 100%;
}

.stat-icon {
  width: 80px;
  height: 80px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  margin-right: 20px;
}

.stat-icon.total {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
}

.stat-icon.peak {
  background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
  color: white;
}

.stat-icon.avg {
  background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
  color: white;
}

.stat-icon.status {
  background: linear-gradient(135deg, #43e97b 0%, #38f9d7 100%);
  color: white;
}

.stat-info {
  flex: 1;
}

.stat-value {
  font-size: 28px;
  font-weight: bold;
  color: #303133;
  margin-bottom: 5px;
}

.stat-label {
  font-size: 14px;
  color: #909399;
}

.chart-card, .list-card {
  margin-top: 20px;
}

.chart-container {
  height: 400px;
}

.tips-card {
  margin-top: 20px;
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
