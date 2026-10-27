import { createApp } from 'vue'
import { createPinia } from 'pinia'
import App from './App.vue'
import router from './router'
import { setupRouterGuard } from './router/guard'
import './styles/style.css'

const app = createApp(App)
app.use(createPinia())
app.use(router)
// 守卫需在首次导航前注册
setupRouterGuard(router)
app.mount('#app')
