import type { AIProvider, ExtensionSettings, ProviderSettings } from './settings'

// Only display errors we wrote. Provider messages can echo credentials.
export class UserFacingError extends Error {}

export function providerErrorMessage(error: unknown) {
  return error instanceof UserFacingError
    ? error.message
    : 'Provider request failed. Check your API key and model settings.'
}

export function requireApiKey(provider: AIProvider, config: ProviderSettings) {
  const apiKey = config.apiKey.trim()
  if (!apiKey) {
    throw new UserFacingError(
      `Add your ${provider === 'openai' ? 'OpenAI' : 'Vercel AI Gateway'} API key in the extension popup first.`
    )
  }
  return apiKey
}

export async function resolveProviderConfig(
  settings: ExtensionSettings
): Promise<ProviderSettings> {
  const { provider, providers } = settings
  const profile = providers[provider]
  if (profile.keySource !== 'gcp') {
    requireApiKey(provider, profile)
    return profile
  }

  let reply: unknown
  try {
    reply = await browser.runtime.sendNativeMessage('com.natural_translator.gcp', { provider })
  } catch {
    throw new UserFacingError(
      'Install the GCP helper and allow native messaging in the extension popup.'
    )
  }

  if (reply && typeof reply === 'object') {
    if ('error' in reply && reply.error === 'unconfigured') {
      throw new UserFacingError('Configure a secret for this provider in the GCP helper.')
    }
    if ('apiKey' in reply && typeof reply.apiKey === 'string' && reply.apiKey.trim()) {
      return { ...profile, apiKey: reply.apiKey.trim() }
    }
  }
  throw new UserFacingError(
    'Unable to read the API key. Check your gcloud login and Secret Manager access.'
  )
}
