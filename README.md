# Livento AI Runtime

The Livento AI Runtime turns a livestream plan, product facts and viewer comments into spoken Vietnamese segments for an avatar host. It lets a merchant prepare the script before the show while giving the host a way to answer related questions together as they arrive. This repository, `ai-livestream-commerce-vn`, contains the runtime services and a developer console.

Facebook Live is Livento's initial publishing focus. The runtime accepts normalized platform events through a common interface so its speech decisions can work independently of the destination. Livento API owns the merchant account, billing and publishing controls. Livento Web owns the merchant studio.

## From script to live speech

- **Prepare the show.** Script authoring uses product facts to draft Vietnamese segments. The runtime resolves the approved script version for the session and sends its approved spoken text to synthesis. Script checks cover areas such as commerce claims, repetition and speech readiness.
- **Respond to viewers.** The Director buffers incoming comments, clusters related questions and ranks them against the current product and phase of the show. It uses that context to decide when to continue the script, answer a question or move to the next product.
- **Deliver speech and handle failures.** The speech pipeline segments text, synthesizes audio and hands it to the configured renderer. If speech synthesis fails during the approved autonomous opening, the runtime retries that opening within a bounded failure budget. If the budget is exhausted, it fails the session so the show cannot silently advance past the opening.

## Architecture

The **control plane** is a Python 3.11+ FastAPI service. Its versioned HTTP API starts and stops sessions, accepts viewer events and handles speech and interruption requests. A WebSocket carries control events. Session metadata can use memory or Redis, and PostgreSQL can be configured for durable runtime records.

The **media plane** carries avatar audio and video over LiveKit and WebRTC. The browser receives connection information and a room token. Provider credentials and LiveKit signing keys stay server-side. FastAPI coordinates rendering without proxying browser video frames. Depending on the adapter, the avatar publishes audio or the backend publishes PCM audio to LiveKit.

The renderer interface has a mock backend for local development. Configured media paths include LemonSlice and Simli adapters and a separate avatar service for LiveAvatar. The repository also contains self-hosted engine code. Provider configuration, a running media stack and working playback are separate deployment requirements.

## Run the control plane locally

Install Python 3.11+ and `uv`. From the repository root, use a fresh PowerShell session for the credential-free configuration:

```powershell
$env:APP_ENV = "dev"
$env:RENDER_BACKEND = "mock"
$env:SESSION_STORE = "memory"
$env:LLM_ENGINE = "none"
$env:TTS_ENGINE = "tone"
$env:DIRECTOR_ENABLED = "0"
$env:LIVEKIT_PUBLISH = "0"
uv run --project services/product/backend_service uvicorn backend.main:app --port 8800
```

Open `http://127.0.0.1:8800/health/live` to confirm the process is running. This mode exercises the control API without provider credentials or a LiveKit server. It uses a mock renderer and tone audio. Script-set authoring requires a configured PostgreSQL database. To open the developer console, use Node.js and npm in a second terminal:

```bash
cd workbench
npm ci
npm run dev
```

Open the local URL printed by Vite and enter `http://127.0.0.1:8800` as the backend origin. Workbench adds `/api/v1` to the origin.

## Source and guides

| Path | Responsibility |
| --- | --- |
| [`services/product/backend_service/`](services/product/backend_service/) | Session API, Director, script authoring and provider coordination |
| [`llm_service`](services/product/llm_service/), [`tts_service`](services/product/tts_service/) and [`avatar_service`](services/product/avatar_service/) | Independent Python projects for text generation, speech synthesis and avatar rendering |
| [`services/platform/`](services/platform/) | Runtime assets for LiveKit, Redis, PostgreSQL and LMCache |
| [`workbench/`](workbench/) | TypeScript and Vite console for inspecting the runtime and simulating viewer events |

See the [architecture guide](docs/architecture.md) for the session lifecycle, the [configuration example](.env.example) for environment settings and the [documentation index](docs/README.md) for deployment and operational guides.

## Livento repositories

| Repository | Responsibility |
| --- | --- |
| [Livento API](https://github.com/YAHsaveme/Livento-API) | Merchant accounts, business rules and livestream orchestration |
| [Livento Web](https://github.com/YAHsaveme/Livento-Web) | Public site, merchant studio and internal administration |
| [Livento AI Runtime](https://github.com/justHman/ai-livestream-commerce-vn) | Script authoring, live speech decisions and avatar media coordination |
| [Livento Product Spec](https://github.com/nhatanh-dev/livento-product-spec) | Product decisions and cross-repository contracts |
