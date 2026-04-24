---
name: android-cli-kb
description: Android CLI, Skills, and Knowledge Base reference — Google's official agentic Android development toolkit. Use when working with Android projects, scaffolding apps, managing SDKs/emulators, or applying Android best practices via AI agents.
license: Apache License 2.0
metadata:
  author: Google LLC / compiled by Hermes
  keywords:
  - android
  - android-cli
  - android skills
  - agentic development
  - SDK management
  - project scaffolding
  - emulator
  - Jetpack Compose
  - Navigation 3
  - AGP 9
  - edge-to-edge
  - R8
  - Play Billing
---

# Android Agentic Development Toolkit

Reference guide for Google's official Android CLI, Skills, and Knowledge Base — released April 2026.

## Overview

Google released three integrated components for AI-assisted Android development:

1. **Android CLI** — Command-line interface for Android SDK/project/device management
2. **Android Skills** — Modular SKILL.md instruction sets for LLMs (follows agentskills.io open standard)
3. **Android Knowledge Base** — Searchable latest official docs accessible via `android docs`

These work with any agent: Claude Code, Gemini CLI, Codex, Antigravity, etc.

**Key results from Google's internal experiments:**
- 70% reduction in LLM token usage for project/environment setup
- 3x faster task completion vs agents using standard toolsets only

## Android CLI Commands

### Installation
```bash
curl -fsSL https://dl.google.com/android/cli/latest/linux_x86_64/install.sh | bash
```
- Verify: `which android` or `command -v android`
- Update: `android update`
- Init (installs android-cli skill for all detected agents): `android init`
- Install all skills: `android skills add --all`
- SDK location: `/home/tcf/Android/Sdk`
- Version as of install: 0.7.15232955

### Core Commands

| Command | Purpose |
|---------|---------|
| `android init` | Install the android-cli skill for detected agents |
| `android update` | Update Android CLI to latest version |
| `android sdk install` | Download specific SDK components (lean environment) |
| `android create` | Scaffold new project from official templates |
| `android emulator` | Create and manage virtual devices |
| `android run` | Deploy apps to devices/emulators |
| `android docs` | Search Android Knowledge Base |
| `android skills add` | Install Android skills for agents |
| `android skills list` | Browse available skills |

### Skills Installation

```bash
# Install all skills for all detected agents
android skills add --all

# Install specific skill for specific agent
android skills add --agent=claude-code --skill=navigation-3

# Default (no flags): installs android-cli skill only, for Gemini and Antigravity
android skills add
```

Skills install to agent-specific directories (e.g., `~/.gemini/antigravity/skills`).

## Available Android Skills (6 skills)

### 1. Navigation 3 (`navigation/navigation-3`)
Setup and migration from Navigation 2 to Navigation 3. Covers:
- Type-safe navigation with NavKey/NavHost/NavDisplay
- Deep links, multiple backstacks
- Scenes: dialogs, bottom sheets, list-detail, two-pane, supporting pane
- Conditional navigation (logged-in vs anonymous)
- Hilt/Koin modularization, ViewModel integration, View interop
- 15+ recipe examples

### 2. R8 Analyzer (`performance/r8-analyzer`)
Analyzes build files and R8/ProGuard keep rules. Workflow:
- Check R8 configuration against build files
- Identify redundant rules (Google/AndroidX/Kotlin/Room/Gson/Retrofit libraries)
- Assess rule impact hierarchy
- Suggest narrower rules for reflection usage
- Recommend AGP 9 for built-in optimizations
- Outputs: R8_Configuration_Analysis.md report

### 3. Play Billing Library Upgrade (`play/play-billing-library-version-upgrade`)
Migrates legacy PBL to latest stable. Phased approach:
- Phase 0: Intent declaration
- Phase 1: Discovery — detect effective version (not just build.gradle version)
- Phase 2: Map migration path (direct if ≤2 versions behind, stepped otherwise)
- Phase 3: Execute — SDK alignment, intent-based refactoring, sequential verification
- Phase 4: Final validation checklist

### 4. Edge-to-Edge (`system/edge-to-edge`)
Migrate Compose apps to edge-to-edge. Covers:
- `enableEdgeToEdge()` in Activities
- Scaffold + PaddingValues pattern
- Material 3 auto-inset handling
- IME insets (`fitInside`, `imePadding`)
- Adaptive scaffolds (NavigationSuiteScaffold, ListDetailPaneScaffold)
- Common WRONG patterns with explanations
- Requires targetSdk 35+

### 5. AGP 9 Upgrade (`build/agp/agp-9-upgrade`)
Migrate to Android Gradle Plugin 9. Steps:
- Update dependencies (KSP ≥2.3.6, Hilt ≥2.59.2)
- Migrate to built-in Kotlin
- Migrate to new AGP DSL
- Migrate kapt to KSP or legacy-kapt
- Handle BuildConfig changes
- Clean up gradle.properties flags
- Not for KMP projects

### 6. XML to Jetpack Compose (`jetpack-compose/migration`)
10-step structured migration:
1. Identify optimal XML candidate
2. Analyze project and layout
3. Create migration plan
4. Capture XML UI (screenshot)
5. Set up Compose dependencies
6. Set up Compose theming
7. Migrate XML to Compose code
8. Replace usages (Compose in Views / Views in Compose)
9. Validate visual parity
10. Remove XML code

## Android Knowledge Base

Accessible via `android docs` command or Android Studio. Grounds agents in:
- Latest Android developer docs
- Firebase documentation
- Google Developers guides
- Kotlin docs
- Frequently updated (overrides stale LLM training data)

## Integration with Hermes

To use Android skills with Hermes, you can:
1. Install Android CLI on this system
2. Run `android skills add --agent=hermes --all` (if supported)
3. Or manually clone the skills repo and symlink to `~/.hermes/skills/android-*`

**GitHub repo:** https://github.com/android/skills
**Docs:** https://developer.android.com/tools/agents/android-skills
**CLI docs:** https://developer.android.com/tools/agents/android-cli
**Blog post:** https://android-developers.googleblog.com/2026/04/build-android-apps-3x-faster-using-any-agent.html

## References

Each skill includes a `references/` directory with detailed guides, code samples, and migration docs. These are embedded in the SKILL.md files and provide the authoritative technical detail for each workflow.
