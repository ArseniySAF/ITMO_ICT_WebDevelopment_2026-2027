import { createApp } from 'vue'
import { createVuetify } from 'vuetify'
import { VApp, VMain, VBtn } from 'vuetify/components'
import { Ripple } from 'vuetify/directives'
import 'vuetify/styles'
import App from './App.vue'
import router from './router'

const vuetify = createVuetify({
  components: { VApp, VMain, VBtn },
  directives: { Ripple },
  defaults: { VBtn: { variant: 'flat', rounded: 'lg' } },
})
createApp(App).use(router).use(vuetify).mount('#app')
