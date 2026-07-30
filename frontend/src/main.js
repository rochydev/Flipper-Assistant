import { createApp } from 'vue'
import App from './App.vue'
import './style.css'

// Tema inicial antes de montar, para evitar parpadeo.
// Oscuro por defecto; respeta la última elección del usuario.
document.documentElement.dataset.theme = localStorage.getItem('flipper-theme') || 'dark'

createApp(App).mount('#app')
