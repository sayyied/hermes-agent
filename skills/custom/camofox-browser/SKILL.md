---
name: camofox-browser
description: "Anti-detection browser automation for AI agents. Bypass bot protection with C++-level fingerprint spoofing. REST API with accessibility snapshots, element refs, and session isolation."
version: 1.0.0
author: Adapted from jo-inc/camofox-browser
license: MIT
metadata:
  hermes:
    tags: [browser, automation, anti-detection, camoufox, scraping, headless, playwright]
    related_skills: [browser_tool, web_tools]
    source: github/jo-inc/camofox-browser
---

# Camofox Browser Skill

Anti-detection browser automation server for AI agents. Built on Camoufox - a Firefox fork with C++-level fingerprint spoofing that bypasses Google, Cloudflare, and most bot detection systems.

## When to Use

**Use this skill when:**
- Websites block standard browser automation (Playwright, Puppeteer)
- Need to bypass Cloudflare, DataDome, or PerimeterX protection
- Headless Chrome gets fingerprinted and blocked
- Need stable element references for reliable interaction
- Want token-efficient page snapshots (~90% smaller than raw HTML)
- Need session isolation with cookie management
- Scraping sites with aggressive anti-bot measures

**Don't use when:**
- Simple sites work with regular browser automation
- Need JavaScript execution in page context (limited)
- Real-time interactions requiring low latency

## Quick Start

### Installation

```bash
# Clone and install
git clone https://github.com/jo-inc/camofox-browser.git
cd camofox-browser
npm install

# First run downloads Camoufox (~300MB)
npm start
```

Server runs on `http://localhost:9377`

### Docker (Recommended)

```bash
docker build -t camofox-browser .
docker run -p 9377:9377 camofox-browser
```

## Core API

### Create Tab
```bash
POST /tabs
{
  "userId": "agent1",
  "sessionKey": "task1",
  "url": "https://example.com"
}
```
Returns: `{ "tabId": "abc123", "url": "...", "title": "..." }`

### Navigate
```bash
POST /tabs/:tabId/navigate
{
  "userId": "agent1",
  "url": "https://google.com"
}

# Or use search macros:
{
  "userId": "agent1",
  "macro": "@google_search",
  "query": "weather today"
}
```

### Get Snapshot
```bash
GET /tabs/:tabId/snapshot?userId=agent1
```
Returns accessibility tree with element refs:
```
[heading] Example Domain
[paragraph] This domain is for use in examples.
[link e1] More information...
```

### Click Element
```bash
POST /tabs/:tabId/click
{
  "userId": "agent1",
  "ref": "e1"
}
# Or use CSS selector:
{
  "userId": "agent1",
  "selector": "button.submit"
}
```

### Type Text
```bash
POST /tabs/:tabId/type
{
  "userId": "agent1",
  "ref": "e2",
  "text": "hello world"
}
# With Enter key:
{
  "userId": "agent1",
  "ref": "e2",
  "text": "search query",
  "pressEnter": true
}
```

### Scroll
```bash
POST /tabs/:tabId/scroll
{
  "userId": "agent1",
  "direction": "down",
  "amount": 500
}
```

### Navigation Controls
```bash
POST /tabs/:tabId/back
POST /tabs/:tabId/forward
POST /tabs/:tabId/refresh
```

### Screenshot
```bash
GET /tabs/:tabId/screenshot?userId=agent1
```
Returns base64 PNG screenshot.

### Close Tab
```bash
DELETE /tabs/:tabId?userId=agent1
```

## Search Macros

Use these instead of constructing URLs:

| Macro | Site |
|-------|------|
| `@google_search` | Google |
| `@youtube_search` | YouTube |
| `@amazon_search` | Amazon |
| `@reddit_search` | Reddit |
| `@wikipedia_search` | Wikipedia |
| `@twitter_search` | Twitter/X |
| `@yelp_search` | Yelp |
| `@linkedin_search` | LinkedIn |

## Cookie Import

Import cookies for authenticated browsing:

```bash
# 1. Set API key
export CAMOFOX_API_KEY="your-generated-key"

# 2. Export cookies from browser (Netscape format)
# Use extension like "cookies.txt" for Chrome/Firefox

# 3. Place cookie file
mkdir -p ~/.camofox/cookies
cp ~/Downloads/linkedin_cookies.txt ~/.camofox/cookies/linkedin.txt

# 4. Import via API
POST /sessions/:userId/cookies
Authorization: Bearer YOUR_CAMOFOX_API_KEY
{
  "cookies": [
    {"name": "foo", "value": "bar", "domain": "example.com", "path": "/"}
  ]
}
```

## Proxy + GeoIP

Route traffic through proxies with automatic locale/timezone matching:

```bash
export PROXY_HOST=166.88.179.132
export PROXY_PORT=46040
export PROXY_USERNAME=myuser
export PROXY_PASSWORD=mypass
npm start
```

Camoufox automatically sets locale, timezone, and geolocation to match the proxy's exit IP.

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `PORT` | Server port | 9377 |
| `CAMOFOX_API_KEY` | API key for cookie import | (none) |
| `CAMOFOX_COOKIES_DIR` | Cookie files directory | `~/.camofox/cookies` |
| `PROXY_HOST` | Proxy hostname | (none) |
| `PROXY_PORT` | Proxy port | (none) |
| `PROXY_USERNAME` | Proxy auth username | (none) |
| `PROXY_PASSWORD` | Proxy auth password | (none) |
| `NODE_ENV` | Environment | development |

## Advanced Features

### YouTube Transcripts
```bash
GET /youtube/transcript?videoId=VIDEO_ID
```
Extract captions without API key (requires yt-dlp).

### DOM Image Extraction
```bash
GET /tabs/:tabId/images?userId=agent1&inline=true
```
List image src/alt with optional inline data URLs.

### Download Capture
```bash
GET /tabs/:tabId/downloads?userId=agent1
```
Capture browser downloads with optional base64 content.

### Large Page Handling
Snapshots auto-truncate with offset-based pagination for very large pages.

## Workflow Example

```bash
# 1. Start server
npm start

# 2. Create tab
curl -X POST http://localhost:9377/tabs \
  -H 'Content-Type: application/json' \
  -d '{"userId": "agent1", "url": "https://google.com"}'
# Returns: {"tabId": "tab_abc123"}

# 3. Search using macro
curl -X POST http://localhost:9377/tabs/tab_abc123/navigate \
  -H 'Content-Type: application/json' \
  -d '{"userId": "agent1", "macro": "@google_search", "query": "python tutorials"}'

# 4. Get snapshot (with element refs)
curl "http://localhost:9377/tabs/tab_abc123/snapshot?userId=agent1"

# 5. Click an element
curl -X POST http://localhost:9377/tabs/tab_abc123/click \
  -H 'Content-Type: application/json' \
  -d '{"userId": "agent1", "ref": "e5"}'

# 6. Take screenshot
curl "http://localhost:9377/tabs/tab_abc123/screenshot?userId=agent1"

# 7. Close tab
curl -X DELETE "http://localhost:9377/tabs/tab_abc123?userId=agent1"
```

## Session Management

- `userId` - Isolates cookies/storage between users
- `sessionKey` - Groups tabs by task/conversation
- Sessions timeout after 30 minutes of inactivity
- Delete all user data: `DELETE /sessions/:userId`

## Deployment

### Fly.io
```bash
fly deploy
```

### Railway
Connect repo to Railway - `railway.toml` included.

### Docker Compose
```yaml
version: '3'
services:
  camofox:
    build: .
    ports:
      - "9377:9377"
    environment:
      - CAMOFOX_API_KEY=${CAMOFOX_API_KEY}
    volumes:
      - ./cookies:/home/node/.camofox/cookies:ro
```

## Testing

```bash
npm test              # E2E tests
npm run test:live     # Live Google tests
npm run test:debug    # With server output
```

## Troubleshooting

**Camoufox download fails:**
```bash
npx camoufox-js fetch
```

**Port already in use:**
```bash
PORT=8080 npm start
```

**Cookie import fails (403):**
- Ensure `CAMOFOX_API_KEY` is set
- Check cookie file is valid Netscape format
- Verify file is in `CAMOFOX_COOKIES_DIR`

## Key Advantages Over Playwright/Puppeteer

| Feature | Camofox | Standard Headless |
|---------|---------|-------------------|
| Anti-detection | C++ patches | JavaScript shims |
| Fingerprint | Spoofed at engine level | Detectable |
| Bypass Google | Yes | Often blocked |
| Element refs | Stable `e1`, `e2` | XPath/CSS fragile |
| Token efficiency | ~90% smaller snapshots | Full HTML |
| Memory idle | ~40MB | Higher |

## Architecture

- `server.js` - Express routes + browser logic
- `lib/config.js` - Environment configuration
- `lib/launcher.js` - Browser subprocess management
- `lib/snapshot.js` - Accessibility tree generation
- `lib/macros.js` - Search macro URL expansion
- `lib/cookies.js` - Cookie file I/O

## Resources

- **GitHub:** https://github.com/jo-inc/camofox-browser
- **Camoufox:** https://camoufox.com
- **NPM:** `@askjo/camofox-browser`
