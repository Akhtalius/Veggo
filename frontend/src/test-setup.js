import { config } from '@vue/test-utils'
import ElementPlus from 'element-plus'
import * as ElementPlusIconsVue from '@element-plus/icons-vue'

// 全局注册 Element Plus 组件与图标，避免每个测试重复配置
config.global.plugins = [ElementPlus]
config.global.components = {
  ...ElementPlusIconsVue,
}
