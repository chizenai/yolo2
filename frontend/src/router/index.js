import { createRouter, createWebHistory } from 'vue-router'
import ImageDetection from '../views/ImageDetection.vue'
import VideoDetection from '../views/VideoDetection.vue'
import Statistics from '../views/Statistics.vue'
import History from '../views/History.vue'

const routes = [
  {
    path: '/',
    redirect: '/image'
  },
  {
    path: '/image',
    name: 'ImageDetection',
    component: ImageDetection,
    meta: { title: '图片检测' }
  },
  {
    path: '/video',
    name: 'VideoDetection',
    component: VideoDetection,
    meta: { title: '视频检测' }
  },
  {
    path: '/statistics',
    name: 'Statistics',
    component: Statistics,
    meta: { title: '客流统计' }
  },
  {
    path: '/history',
    name: 'History',
    component: History,
    meta: { title: '检测历史' }
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

router.beforeEach((to, from, next) => {
  document.title = to.meta.title ? `${to.meta.title} - 行人检测系统` : '行人检测系统'
  next()
})

export default router
