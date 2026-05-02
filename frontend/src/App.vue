<template>
  <el-container class="app-container">
    <el-header class="header">
      <div class="logo">
        <el-icon size="32" color="#409EFF"><VideoCamera /></el-icon>
        <span class="title">行人检测与客流分析系统</span>
      </div>
      <el-menu
        :default-active="activeMenu"
        mode="horizontal"
        background-color="transparent"
        text-color="#fff"
        active-text-color="#ffd04b"
        router
      >
        <el-menu-item index="/image">
          <el-icon><Picture /></el-icon>
          <span>图片检测</span>
        </el-menu-item>
        <el-menu-item index="/video">
          <el-icon><VideoCamera /></el-icon>
          <span>视频检测</span>
        </el-menu-item>
        <el-menu-item index="/statistics">
          <el-icon><DataAnalysis /></el-icon>
          <span>客流统计</span>
        </el-menu-item>
        <el-menu-item index="/history">
          <el-icon><Clock /></el-icon>
          <span>检测历史</span>
        </el-menu-item>
      </el-menu>
    </el-header>
    
    <el-main class="main-content">
      <router-view />
    </el-main>
    
    <el-footer class="footer">
      <span>© 2024 行人检测与客流分析系统 | Powered by YOLOv8 & Vue3</span>
    </el-footer>
  </el-container>
</template>

<script setup>
import { computed } from 'vue'
import { useRoute } from 'vue-router'

const route = useRoute()

const activeMenu = computed(() => route.path)
</script>

<style scoped>
.app-container {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
}

.header {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 40px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.15);
}

.logo {
  display: flex;
  align-items: center;
  gap: 12px;
}

.title {
  color: white;
  font-size: 22px;
  font-weight: 600;
  letter-spacing: 1px;
}

.main-content {
  flex: 1;
  padding: 24px;
  background-color: #f5f7fa;
}

.footer {
  background-color: #303133;
  color: #909399;
  text-align: center;
  line-height: 60px;
  font-size: 14px;
}

:deep(.el-menu--horizontal) {
  border-bottom: none;
}

:deep(.el-menu--horizontal > .el-menu-item) {
  border-bottom: none;
  height: 60px;
  line-height: 60px;
}

:deep(.el-menu--horizontal > .el-menu-item:hover) {
  background-color: rgba(255, 255, 255, 0.1);
}

:deep(.el-menu--horizontal > .el-menu-item.is-active) {
  border-bottom: none;
  color: #ffd04b;
}
</style>
