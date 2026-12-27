# Natural Translator Extension

Chromium-first browser extension for selected-text translation, pronunciation, and follow-up
questions through Vercel AI SDK, using OpenAI directly or Vercel AI Gateway.

## Development

This project uses Vite+, Bun, WXT, React, and TypeScript.

```sh
vp install
vp exec wxt prepare
vp run dev
vp run build
```

Load the built Chromium extension from `.output/chrome-mv3`.

## Usage

- Choose **OpenAI** or **Vercel AI Gateway** and enter the matching API key in the popup. Manual
  entry is the default. Each provider has its own key source and model settings. Chrome and Edge
  builds also offer [GCP Secret Manager](#gcp-secret-manager).
- **Models:** Text models handle follow-up questions and translation with voice off; realtime models
  provide matching translated text and speech. Edit model IDs in the popup using models available to
  your account that support the chosen API.
- **Audio & billing:** With voice enabled, opening the panel generates billable audio before you press
  Play. Replay reuses that audio. Closing cancels generation and clears buffered audio. Changing the
  provider, model, language, or voice prepares audio again for an open panel.
- The extension stores manual keys locally. It uses keys fetched from GCP in background memory
  without saving them to extension storage. Page scripts receive neither key. No microphone access
  is used.

## GCP Secret Manager

For a personal installation on macOS or Linux, the extension can ask a local helper to read the
latest version of a provider's secret with your active `gcloud` account. This gives the extension
access to the key during requests. Use this only with a browser profile you trust.

1. Enable the Secret Manager API in your Google Cloud project. Create one secret per provider,
   containing just its API key. Grant your account
   [Secret Manager Secret Accessor](https://cloud.google.com/secret-manager/docs/access-secret-version)
   on each of those secrets. The helper needs Python 3 and the
   [Google Cloud CLI](https://cloud.google.com/sdk/docs/install). Sign in with `gcloud auth login`
   if needed.
2. Build and load the extension. Copy its ID from `chrome://extensions` or `edge://extensions`
   with Developer mode on.
3. From the repository root, replace the sample values below with your extension ID, project ID and
   **secret names**. Keep the actual API keys in Secret Manager.

   ```sh
   python3 scripts/gcp_host.py install \
     --extension-id YOUR_EXTENSION_ID --project YOUR_PROJECT_ID \
     --openai openai-api-key --gateway vercel-gateway-api-key
   ```

   Omit either provider flag if you only need one. Run this command again after updating the
   helper, including every provider you want to keep. Each install replaces the previous mapping.
   The default directory is Chrome's per-user `NativeMessagingHosts` directory.
   For a different Chromium browser, add `--host-dir` with its directory. On macOS, use
   `--host-dir "$HOME/Library/Application Support/BraveSoftware/Brave-Browser/NativeMessagingHosts"`
   for Brave or `--host-dir "$HOME/Library/Application Support/Microsoft Edge/NativeMessagingHosts"`
   for Edge.
4. Select the provider in the popup, check **Use GCP Secret Manager** and allow native messaging.
   Open a translation to check access. Uncheck the box to resume using your saved manual key.
   To remove a saved manual key, clear its field and wait for **Saved** before enabling GCP.
   Saving the provider settings also removes any old copy from earlier extension versions.

The helper accepts only the configured extension ID and provider names. Each new translation or
follow-up reads `latest`. Translated and original audio for one selection share a lookup. A lookup
failure stops the request and leaves the manual key unused. If the extension ID or the installed
path to Python or `gcloud` changes, run the installer again.

To uninstall, switch back to manual entry and remove the three `com.natural_translator.gcp` files
(`.json`, `.conf`, `.py`) from the directory printed by the installer. Run
`python3 scripts/test_gcp_host.py` to test the helper with a fake CLI and a temporary profile.

## Per-browser builds

| Script             | Output                 | Notes                                          |
| ------------------ | ---------------------- | ---------------------------------------------- |
| `build:chrome`     | `.output/chrome-mv3`   | Also for Brave, Opera, Vivaldi, Arc            |
| `build:edge`       | `.output/edge-mv3`     |                                                |
| `build:firefox`    | `.output/firefox-mv2`  |                                                |
| `build:safari`     | `.output/safari-mv2`   | Web extension resources for the Xcode project  |
| `build:safari:app` | `safari/build/...`     | Builds the macOS wrapper app (requires Xcode)  |
| `zip:chrome` etc.  | `.output/*.zip`        | Store submission zips (`zip:edge`, `zip:firefox`) |

Run any of these with `vp run <script>`. Safari builds target MV2 (WXT's default for Safari); flip
to MV3 later with `wxt build -b safari --mv3` if needed.

## Safari (macOS)

Safari extensions ship inside a native app. The Xcode project in `safari/` was generated once with
`xcrun safari-web-extension-converter` and references the gitignored `.output/safari-mv2` build
output, so **run `vp run build:safari` before opening the project in Xcode** on a fresh clone.

To build and test locally:

1. `vp run build:safari:app` — rebuilds the web extension, then the app via `xcodebuild`.
2. `open "safari/build/Build/Products/Debug/Natural Translator.app"` — launch once to register the
   extension with Safari.
3. Safari → Settings → Developer → enable **Allow unsigned extensions** (resets each time Safari
   quits — re-enable per session).
4. Safari → Settings → Extensions → enable **Natural Translator**.
5. Grant site access when prompted ("Always Allow on Every Website" for testing) and approve access
   to the active provider (`api.openai.com` or `ai-gateway.vercel.sh`).

The app builds with ad-hoc signing ("Sign to Run Locally") and needs no Apple Developer team for
local use. Distributing the app to others requires Developer ID signing and notarization.
