---
name: cli-anything
description: Generate CLI harnesses for any software using CLI-Anything methodology. Install pre-built CLIs via cli-hub or build new ones following the 7-phase HARNESS.md pipeline.
category: devops
---

# CLI-Anything: Making All Software Agent-Native

## What It Is
CLI-Anything transforms any GUI software into agent-controllable CLI harnesses. Two modes:
1. **Install pre-built CLIs** — 40+ available via `cli-hub`
2. **Generate new CLIs** — Follow the 7-phase HARNESS.md pipeline

## Quick Reference: Installing Pre-built CLIs

```bash
# List available harnesses
cli-hub list

# Install a harness
cli-hub install <name>    # e.g., cli-hub install gimp

# Run it
cli-anything-<name> --help
# or
cli-hub launch <name> -- --help

# Info about a harness
cli-hub info <name>
```

### Already Installed
- `ollama` — Local LLM inference and model management
- `chromadb` — Vector database operations (collections, documents, queries)
- `obsidian` — Knowledge management and note-taking

### Useful Available Harnesses
- `gimp` — Raster image processing (batch mode)
- `inkscape` — SVG vector graphics with export
- `libreoffice` — ODF documents, export to PDF/DOCX
- `n8n` — Workflow automation via REST API
- `drawio` — Diagram creation and export
- `zotero` — Reference management (52 MCP tools + 70+ CLI)
- `ollama` — Local LLM inference
- `chromadb` — Vector database operations

## Generating New CLIs (7-Phase Pipeline)

Use this when you need a CLI for software that doesn't have a pre-built harness.

### Phase 1: Codebase Analysis
1. Identify the backend engine (separate presentation from logic)
2. Map GUI actions → API calls
3. Identify data model (XML, JSON, binary formats)
4. Find existing CLI tools the backend ships (`melt`, `ffmpeg`, `convert`)
5. Catalog command/undo system

### Phase 2: CLI Architecture Design
1. Choose interaction model: Stateful REPL + Subcommand CLI (both recommended)
2. Define command groups: Project mgmt, Core ops, Import/Export, Config, Session
3. Design state model: What persists, where stored, how serializes
4. Plan output format: Human-readable + JSON (`--json` flag)

### Phase 3: Implementation
1. Start with data layer (XML/JSON manipulation)
2. Add probe/info commands (agents inspect before modify)
3. Add mutation commands (one per logical operation)
4. Add backend integration (`utils/<software>_backend.py`)
   - Find executable via `shutil.which()`
   - Invoke via `subprocess.run()`
   - Error handling with install instructions
5. Add rendering/export pipeline
6. Add session management (undo/redo, JSON with file locking)
7. Add REPL with unified skin (copy `repl_skin.py` from plugin)

### Phase 4: Test Planning (TEST.md)
Create test plan BEFORE writing test code:
- Test inventory (unit + E2E counts)
- Unit test plan per module
- E2E test plan with real-world scenarios
- Realistic workflow scenarios

### Phase 5: Test Implementation
1. Unit tests (test_core.py) — isolated, synthetic data
2. E2E intermediate files — verify structural correctness
3. E2E true backend — MUST invoke real software
4. Output verification — magic bytes, ZIP structure, pixel analysis
5. CLI subprocess tests — test installed command as real user

### Phase 6: Documentation & SKILL.md
1. Run all tests, document results
2. Generate SKILL.md via `skill_generator.py`
3. Update README with usage examples

### Phase 7: Publish
1. Create `setup.py` with proper dependencies
2. Install to PATH: `pip install -e .`
3. Add to registry.json

## Key Paths
- Repo: `/home/tcf/CLI-Anything/`
- HARNESS.md: `/home/tcf/CLI-Anything/cli-anything-plugin/HARNESS.md`
- Registry: `/home/tcf/CLI-Anything/registry.json`
- REPL Skin: `/home/tcf/CLI-Anything/cli-anything-plugin/repl_skin.py`
- Templates: `/home/tcf/CLI-Anything/cli-anything-plugin/templates/`
- Skill Generator: `/home/tcf/CLI-Anything/cli-anything-plugin/skill_generator.py`

## Dependencies (per harness)
- `click>=8.0.0` — CLI framework
- `prompt-toolkit>=3.0.0` — REPL interface
- `pytest>=7.0.0` — Testing (dev)
- Software-specific extras (e.g., Pillow for GIMP)

## Example: Generate a CLI for new software
```bash
# Read the methodology
cat /home/tcf/CLI-Anything/cli-anything-plugin/HARNESS.md

# Follow the 7 phases to build <software>/agent-harness/
# Then install:
cd <software>/agent-harness && pip install -e .

# Generate SKILL.md:
python /home/tcf/CLI-Anything/cli-anything-plugin/skill_generator.py <software>/agent-harness/
```

## API Service Pattern (Shortcut for REST/OpenAPI backends)

When the target software exposes an HTTP API (REST, OpenAPI, oRPC, GraphQL), the pipeline simplifies — no binary discovery or subprocess spawning needed.

**Phase 1 — API Analysis (simplified):**
- Read the OpenAPI spec, route definitions, or API docs
- Map endpoints → CLI commands
- Identify data models (request/response schemas)
- No need to find binaries or reverse-engineer GUI

**Phase 2-3 — Architecture & Implementation:**
```
agent-harness/
├── cli_anything/<software>/
│   ├── __init__.py
│   ├── <software>_cli.py      # Click CLI entry point
│   └── utils/
│       ├── api_client.py       # HTTP client wrapping the API
│       ├── formatters.py       # Human-readable + JSON formatters
│       └── repl_skin.py        # Copy from cli-anything-plugin/repl_skin.py
├── tests/
│   └── test_core.py            # Unit + CLI tests (mock API client)
├── pyproject.toml
└── skills/cli-anything-<software>/SKILL.md
```

**api_client.py:** `__init__(self, host)` for configurable base URL. `_post(path, data)` / `_get(path)` as generic methods. One method per endpoint. Use `requests.Session()`.

**formatters.py:** `format_<model>(data)` for human-readable output. `format_task_table(tasks)` for lists. Size/duration/timestamp helpers. JSON mode handled by CLI layer via `--json` flag.

**<software>_cli.py:** `@click.group(invoke_without_command=True)` with REPL as default. Global `--json` and `--host` options. `output(data, json_mode, formatter)` for conditional formatting. One `@cli.command()` per API endpoint. REPL command using ReplSkin.

**test_core.py:** Test formatters with raw dicts. Test CLI with `@patch` on the client class. Use Click's `CliRunner`. Test both human-readable and JSON output. See VidBee harness at `/home/tcf/VidBee/agent-harness/` for a complete reference implementation (28 tests, all passing).
