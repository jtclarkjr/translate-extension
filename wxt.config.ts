import { defineConfig } from 'wxt'

// See https://wxt.dev/api/config.html
export default defineConfig({
  modules: ['@wxt-dev/module-react'],
  manifest: ({ browser }) => ({
    name: 'Natural Translator',
    description: 'Translate selected text, hear pronunciation, and ask follow-up questions.',
    permissions: ['storage', 'contextMenus', 'scripting', 'activeTab'],
    optional_permissions:
      browser === 'chrome' || browser === 'edge' ? ['nativeMessaging'] : undefined,
    host_permissions: ['https://api.openai.com/*', 'https://ai-gateway.vercel.sh/*'],
    action: {
      default_title: 'Natural Translator'
    }
  })
})
