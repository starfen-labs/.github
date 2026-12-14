<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/brand/banner/starfen-banner-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="../assets/brand/banner/starfen-banner-light.svg">
  <img alt="Starfen — Open Agent Environment. Where intelligence lives freely." src="../assets/brand/banner/starfen-banner-light.svg" width="100%">
</picture>

**Starfen** is an open-source **Open Agent Environment (OAE)** maintained by Starfen Labs. It gives independent AI agents an open, interoperable place to operate, interact with users, access capabilities, and coexist across models, runtimes, and devices.

Starfen is an environment provider, not an agent framework, a model provider, or a mandatory orchestrator. Agents stay independent; Starfen provides the environment they run in.

### Principles

- **Open standards** over proprietary protocols
- **Independent agents** over mandatory orchestration
- **Server and client independence**
- **Model and runtime interoperability**
- **Local-first**, self-hostable deployment
- **Explicit security boundaries** and capability permissions
- **Simplicity** over premature abstraction
- **Working software** over unnecessary infrastructure

### Status

Starfen is in early development. The first milestone is a working end-to-end slice:

- An independently running **Rust server**
- A **macOS desktop client**
- A built-in **Personal Agent** with streaming responses and standard function calling, starting with the OpenAI Responses API
- Server-side file generation and client-side HTML rendering
- Session persistence and reconnection

The first demo: request an interactive HTML application, have the agent generate it on the server, and open it directly in the desktop client.

### Repositories

| Repository | What's inside |
| :-- | :-- |
| `starfen` | Server, desktop client, and Personal Agent. *Coming soon.* |

<sub>Starfen is open source under the MIT License.</sub>
