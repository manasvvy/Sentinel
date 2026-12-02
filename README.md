# Sentinel

Sentinel is an active project exploring a governance layer between people and large language models. Its focus is making uncertainty visible, recording system behavior for review, and reducing the risk that fluent but unreliable answers are accepted without question.

## Goals and principles

- Make confidence and uncertainty visible instead of presenting every answer as equally reliable
- Treat overconfidence as a failure mode and allow the system to say when it does not know
- Support user corrections and use them as signals for evaluation and calibration
- Keep memory opt-in and privacy-conscious
- Put safety and governance logic in the backend, separate from the user interface
- Make important decisions auditable

Sentinel is not intended to make AI seem authoritative or to replace human judgment. Its goal is to make AI systems harder to misuse.

## High-level architecture

```text
User interface
    ↓
Backend API
    ↓
Confidence, safety, and governance logic
    ↓
State and consent-based memory
    ↓
Logs and monitoring
    ↓
External LLM provider
```

The model is external; Sentinel is responsible for the application behavior around it.

## Project status

The repository is under active, iterative development. Current work centers on system design, backend architecture, confidence logic, and monitoring/evaluation strategy. It is scoped as a learning and demonstration project, not a production-scale service.

## Getting started

See [`GETTING_STARTED.md`](GETTING_STARTED.md) for local and Docker setup instructions, and [`SETUP.md`](SETUP.md) / [`INSTALL.md`](INSTALL.md) for additional setup notes. The documented local workflow runs the backend and frontend separately:

```bash
python run.py
```

```bash
cd frontend
npm install
npm run dev
```

Configuration uses environment files. Follow the setup guide for required values, and never commit API keys or other secrets.

## Documentation

- [`GETTING_STARTED.md`](GETTING_STARTED.md) — setup and local verification
- [`INSTALL.md`](INSTALL.md) — installation notes
- [`SETUP.md`](SETUP.md) — configuration guidance
- [`FRONTEND_IMPLEMENTATION.md`](FRONTEND_IMPLEMENTATION.md) — frontend implementation notes

## License

No license is specified. Contact the repository owner before reuse or redistribution.
