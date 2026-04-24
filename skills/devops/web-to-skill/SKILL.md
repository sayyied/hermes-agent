---
name: web-to-skill
description: Extract structured knowledge from web sources (docs, blogs, GitHub repos) and compile into a local Hermes skill. Use when the user asks to "grab docs from X", "extract knowledge from Y", "make a reference skill for Z", or wants web content saved for offline agent use.
metadata:
  author: Hermes
  keywords:
  - web scraping
  - knowledge extraction
  - skill creation
  - documentation
  - github
  - offline reference
---

# Web-to-Skill Pipeline

Extract structured knowledge from web sources and compile into a reusable local skill.

## When to Use

- User provides URLs and wants content extracted into a reference
- Official docs/blog posts need to be captured as offline agent knowledge
- GitHub repos contain SKILL.md files to install locally
- Multi-source compilation into a single knowledge base

## Prerequisites

- Browser may be blocked (network restrictions, JS-rendered pages)
- curl + Python stdlib are the fallback extraction tools
- GitHub API works for public repos without auth

## Step 1: Parallel Source Fetch

Fetch all independent sources simultaneously using curl:

```bash
# Fetch HTML and strip tags in one pipeline
curl -sL --max-time 15 "https://example.com/page" | python3 -c '
import sys, re
html = sys.stdin.read()
text = re.sub(r"<script[^>]*>.*?</script>", "", html, flags=re.DOTALL)
text = re.sub(r"<style[^>]*>.*?</style>", "", text, flags=re.DOTALL)
text = re.sub(r"<[^>]+>", "\n", text)
text = re.sub(r"\n{3,}", "\n\n", text)
lines = [l.strip() for l in text.split("\n") if l.strip()]
print("\n".join(lines[:500]))
'
```

**Pitfall**: Python inline -c with complex quotes. Use single-quoted heredoc or `<< 'PYEOF'` for multi-line scripts. Backslash escaping in f-strings fails inside -c.

## Step 2: GitHub Repo Exploration

Use the GitHub API to discover repo structure without cloning:

```bash
# Top-level contents
curl -sL "https://api.github.com/repos/OWNER/REPO/contents/" | python3 -c '
import sys, json
for item in json.load(sys.stdin):
    kind = "DIR" if item["type"] == "dir" else "FILE"
    print(kind + ": " + item["name"])
'

# Nested directory drill-down
for dir in dir1 dir2 dir3; do
  echo "=== $dir ==="
  curl -sL "https://api.github.com/repos/OWNER/REPO/contents/$dir" | python3 -c '...'
done
```

**Rate limit**: 60 req/hour unauthenticated. Batch and cache responses.

## Step 3: Raw Content Retrieval

For actual file contents, use raw.githubusercontent.com:

```bash
curl -sL "https://raw.githubusercontent.com/OWNER/REPO/main/PATH/TO/FILE.md"
```

**Pattern**: Pipe through `head -c LIMIT` to cap large files. Cap at 8-15KB per file for context window management.

## Step 4: Local Skill Installation

For repos containing SKILL.md files (agent skills):

```bash
SKILLS_DIR="$HOME/.hermes/skills/CATEGORY"
mkdir -p "$SKILLS_DIR"

# Copy skill directories with renamed paths
cp -r "repo/path/to/skill-name" "$SKILLS_DIR/desired-name"
```

Verify with `find "$SKILLS_DIR" -name "SKILL.md" | sort`.

## Step 5: Knowledge Base Skill Creation

Compile extracted knowledge into a single reference skill:

1. **Structure**: Use clear sections matching the source material hierarchy
2. **Commands/APIs**: Table format for CLI commands, parameters
3. **Code patterns**: Include RIGHT/WRONG examples when available
4. **Cross-references**: Link to original URLs and installed local skills
5. **Metadata**: Set descriptive keywords for auto-triggering

## Error Handling

| Failure | Cause | Fix |
|---------|-------|-----|
| `ERR_TUNNEL_CONNECTION_FAILED` | Browser blocked by network | Use curl fallback |
| 404 on guessed URLs | Dynamic/JS-rendered download links | Don't guess — extract from page source |
| Empty GitHub API response | Rate limit or auth issue | Check with `curl -I` for status code |
| Python SyntaxError in -c | Quote escaping in inline scripts | Use heredoc `<< 'PYEOF'` |

## Quality Checks

- [ ] No truncated content in critical sections
- [ ] All URLs verified accessible
- [ ] SKILL.md files have valid YAML frontmatter
- [ ] Keywords populated for discoverability
- [ ] Reference to source URLs preserved
