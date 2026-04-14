---
name: context7
category: research
description: Up-to-date code documentation retrieval using Context7 API
author: The Seven
version: 1.0.0
---

# Context7 Skill

Retrieve up-to-date, version-specific documentation and code examples for any library using the Context7 platform. Eliminates outdated code and hallucinated APIs by sourcing directly from indexed documentation.

## Trigger

Use this skill when:
- Researching how to use a specific library or framework
- Need code examples for a particular API or function
- Want version-specific documentation
- Building features that depend on external libraries
- Verifying current best practices for a technology

## Prerequisites

1. Context7 API key set in environment or `~/.hermes/.env`:
   ```
   CONTEXT7_API_KEY=ctx7sk-...
   ```

2. The API key can be obtained from context7.com/dashboard

## Steps

### Step 1: Search for a Library

Find the library ID using the search tool:

```bash
python ~/.hermes/skills/context7/tools/search_library.py --name "next.js" --limit 5
```

Or search by description:

```bash
python ~/.hermes/skills/context7/tools/search_library.py --query "react state management"
```

**Output includes:**
- Library ID (e.g., `/vercel/next.js`)
- Description
- Version information
- Star count (for GitHub repos)
- Homepage URL

### Step 2: Retrieve Documentation Context

Get specific documentation and code examples:

```bash
python ~/.hermes/skills/context7/tools/get_context.py \
  --library-id "/vercel/next.js" \
  --query "how to implement middleware" \
  --limit 5
```

**Options:**
- `--version v15.1.8`: Pin to specific version
- `--code-only`: Show only code examples
- `--docs-only`: Show only documentation text
- `--json`: Output raw JSON for processing

### Step 3: Use Complete Workflow (Optional)

Search and retrieve in one command:

```bash
python ~/.hermes/skills/context7/tools/context7_workflow.py \
  --search "react hooks" \
  --question "how to use useEffect cleanup" \
  --limit 3
```

## Tools Reference

### search_library.py

Search for libraries in the Context7 database.

**Parameters:**
| Flag | Description | Required |
|------|-------------|----------|
| `--query` | Natural language description | No* |
| `--name` | Specific library name | No* |
| `--limit` | Max results (default: 10) | No |
| `--json` | Output JSON format | No |

*At least one of `--query` or `--name` required

**Example:**
```bash
python search_library.py --name "react" --limit 3
```

### get_context.py

Retrieve documentation snippets for a specific library.

**Parameters:**
| Flag | Description | Required |
|------|-------------|----------|
| `--library-id` | Context7 library ID | Yes |
| `--query` | Natural language question | Yes |
| `--version` | Specific version | No |
| `--limit` | Max snippets (default: 5) | No |
| `--json` | Output JSON format | No |
| `--code-only` | Code examples only | No |
| `--docs-only` | Text docs only (no code) | No |

**Example:**
```bash
python get_context.py \
  --library-id "/facebook/react" \
  --query "useState hook patterns" \
  --version "v18.2.0"
```

### context7_workflow.py

Combined search and retrieve workflow.

**Parameters:**
| Flag | Description | Required |
|------|-------------|----------|
| `--search` | Search query for libraries | Yes |
| `--question` | Question about the library | Yes |
| `--library` | Filter by library name | No |
| `--version` | Specific version | No |
| `--limit` | Max snippets (default: 5) | No |
| `--first` | Auto-select first result | No |
| `--json` | Output JSON format | No |

**Example:**
```bash
python context7_workflow.py \
  --search "typescript validation" \
  --question "how to validate object schemas" \
  --first
```

## API Response Format

### Search Response
```json
{
  "results": [
    {
      "id": "/vercel/next.js",
      "title": "Next.js",
      "description": "The React Framework...",
      "version": "v15.1.8",
      "language": "TypeScript",
      "stars": 120000,
      "homepage": "https://nextjs.org"
    }
  ]
}
```

### Context Response
```json
{
  "codeSnippets": [
    {
      "codeTitle": "Middleware Example",
      "codeList": [
        {
          "code": "export function middleware(request) {...}",
          "language": "typescript"
        }
      ]
    }
  ],
  "infoSnippets": [
    {
      "content": "Middleware runs before..."
    }
  ]
}
```

## Verification

### Test 1: Search for React
```bash
python ~/.hermes/skills/context7/tools/search_library.py --name "react" --limit 1
```
**Expected:** Returns React library with ID `/facebook/react`

### Test 2: Get Context for React Hooks
```bash
python ~/.hermes/skills/context7/tools/get_context.py \
  --library-id "/facebook/react" \
  --query "useState examples" \
  --limit 2
```
**Expected:** Returns code snippets showing useState usage patterns

### Test 3: Complete Workflow
```bash
python ~/.hermes/skills/context7/tools/context7_workflow.py \
  --search "react" \
  --question "useEffect cleanup" \
  --first
```
**Expected:** Searches for React, retrieves useEffect cleanup documentation

## Error Handling

Common errors and solutions:

| Error | Cause | Solution |
|-------|-------|----------|
| `CONTEXT7_API_KEY not found` | Missing API key | Add to ~/.hermes/.env |
| `Library not found` | Invalid library ID | Use search_library.py to find correct ID |
| `Rate limit exceeded` | Too many requests | Wait and retry (check Retry-After header) |
| `Library still processing` | Newly added library | Wait a few minutes and retry |
| `401 Unauthorized` | Invalid API key | Verify key format (starts with ctx7sk-) |

## Rate Limits

- Free tier: Limited requests per day
- Paid plans: Higher limits based on subscription
- Check dashboard for current usage

Rate limit headers returned on 429 responses:
- `Retry-After`: Seconds until reset
- `RateLimit-Remaining`: Requests left in window

## Best Practices

1. **Be Specific**: Use detailed queries
   - ✅ Good: "How do I implement authentication with middleware?"
   - ❌ Bad: "auth"

2. **Pin Versions**: Specify version for consistent results
   ```bash
   --version "v15.1.8"
   ```

3. **Cache Results**: Documentation updates infrequently
   - Cache responses for hours or days
   - Reduces API calls and improves performance

4. **Handle Redirects**: Library IDs may change (301 response)
   - Use `redirectUrl` from error response
   - Update stored library IDs accordingly

## Python Integration

```python
import sys
sys.path.insert(0, "~/.hermes/skills/context7/tools")

from search_library import search_libraries
from get_context import get_context

# Search
results = search_libraries(name="react", limit=5)

# Get context
docs = get_context(
    library_id="/facebook/react",
    query="useState patterns",
    limit=5
)

for snippet in docs["codeSnippets"]:
    print(snippet["codeTitle"])
```

## Related Skills

- `llm-wiki`: For building persistent knowledge bases
- `karpathy-autoresearch`: For deep research workflows
- `autoresearch-claw`: For literature review automation

## Changelog

### v1.0.0
- Initial implementation
- Search, get_context, and workflow tools
- Error handling for all API error codes
- Version pinning support
