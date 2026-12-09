# Repository Readiness Standard (Recruiter & Open-Source Checklist)

Use this checklist before publishing or pinning a repository (such as **RideLink**).

## 1. GitHub Repository Metadata
- **Description**: One crisp sentence explaining what the project does and its primary stack.
- **Website / Homepage**: Working live deployment URL (Vercel, Render, Hugging Face, etc.) — verify no broken links.
- **Topics**: 5–8 lowercase tags (e.g., `react`, `typescript`, `fastapi`, `flutter`, `ollama`, `docker`).
- **License**: Explicit `LICENSE` file (`MIT`, `Apache-2.0`, or `GPL-3.0`).
- **Pinned Selection**: Pin only your 1–6 highest-signal projects. Never pin empty or tutorial repos.

## 2. Repository Hygiene & Security
- **`.gitignore` first**: Ignore `.env`, `*.pem`, `*.key`, `service-account*.json`, `google-services*.json` (if private/sensitive), `node_modules/`, `venv/`, `__pycache__/`, `*.class`, `*.apk`, `*.zip`, `*.tar`, and debug logs/dumps.
- **`.env.example`**: Commit an example env template with placeholder values and comments—never real keys.
- **Clean commit history**: Use descriptive messages (`feat:`, `fix:`, `docs:`, `refactor:`) instead of `update` or `m`.

## 3. `README.md` Blueprint
1. **Title & Value Proposition**: Project name + 1-sentence summary of the problem it solves.
2. **Visual Proof**: Live Demo link + screenshot, GIF, or short architecture diagram above the fold.
3. **Core Features**: 3–5 concrete capabilities (focus on engineering depth, not generic CRUD).
4. **Tech Stack & Architecture**: Clean grouping of Frontend, Backend, Database, AI/ML, and DevOps/Infra.
5. **Engineering Decisions & Trade-offs**: 2–3 bullets explaining *why* key tools or patterns were chosen.
6. **Local Development Setup**: Copy-pasteable commands (`git clone`, env setup, install, run, test).
7. **Contributing & License**: Link to `CONTRIBUTING.md` (for OSS) and `LICENSE`.
