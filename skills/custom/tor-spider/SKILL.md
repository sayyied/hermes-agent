---
name: tor-spider
description: "Dark web crawler and scraper using Tor anonymity network. Crawl .onion sites with automatic IP rotation, queue management, and structured data extraction."
version: 1.1.0
author: Adapted from absingh31/Tor_Spider
license: MIT
metadata:
  hermes:
    tags: [tor, dark-web, onion, crawler, scraper, osint, anonymity, security]
    related_skills: [web_tools, domain-intel]
    source: github/absingh31/Tor_Spider
    tested: true
    tested_date: 2026-03-30
    python_version: "3.11"
---

# Tor Spider Skill

Dark web crawler and scraper that routes all traffic through the Tor anonymity network. Built for ethical OSINT, cybersecurity research, and dark web intelligence gathering.

## When to Use

**Use this skill when:**
- Crawling .onion sites on the dark web
- Need anonymous web scraping via Tor
- Gathering OSINT from hidden services
- Researching cybersecurity threats on dark web
- Need automatic IP rotation via Tor circuit renewal
- Want structured crawling with queue management

**Don't use when:**
- Accessing sites without authorization
- Violating terms of service or laws
- Need real-time/low-latency scraping (Tor is slower)
- Scraping clearnet sites (use regular crawlers)

## Quick Start

### Prerequisites

Install Tor service:
```bash
# Ubuntu/Debian
sudo apt update
sudo apt install -y tor python3 python3-pip

# macOS
brew install tor

# Start Tor service
sudo service tor start
# or
sudo systemctl start tor
```

### Installation

```bash
# Run setup script
~/.hermes/skills/custom/tor-spider/scripts/setup.sh

# Or manually
git clone https://github.com/absingh31/Tor_Spider.git ~/.tor-spider/Tor_Spider
cd ~/.tor-spider/Tor_Spider
pip3 install -r requirements.txt

# IMPORTANT: Upgrade PySocks for Python 3.11+ compatibility
pip3 install --upgrade pysocks
```

### Verify Tor Works

```bash
# Test Tor connection
curl --socks5-hostname 127.0.0.1:9050 https://check.torproject.org/api/ip
# Should return: {"IsTor":true,"IP":"..."}
```

### Configure Tor Control Port

```bash
# Generate password hash
tor --hash-password "your_password"
# Output: 16:AB12CD34EF56...

# Edit Tor config
sudo nano /etc/tor/torrc

# Add these lines:
ControlPort 9051
HashedControlPassword 16:AB12CD34EF56...

# Restart Tor
sudo systemctl restart tor
```

## Core Usage

### Basic Crawl

```bash
# Create onion links file
echo "http://3g2upl4pq6kufc4m.onion" > onions.txt

# Run crawler
cd ~/.tor-spider/Tor_Spider
python3 crawl_bot.py
```

### Multi-Process Scraping

```bash
# Add links to links.txt
echo "http://3g2upl4pq6kufc4m.onion" > links.txt

# Run multi-process scraper
python3 TorScrapper.py
```

### Python API

```python
from tor_spider_cli import TorSpider

# Initialize spider
spider = TorSpider(
    folder_name="my_crawl",
    start_link="http://3g2upl4pq6kufc4m.onion",
    domain_name="3g2upl4pq6kufc4m.onion",
    tor_password="your_password"
)

# Start crawling
spider.crawl()

# Renew Tor circuit (get new IP)
spider.renew_tor_circuit()
```

## Features

| Feature | Description |
|---------|-------------|
| **Tor SOCKS5 Proxy** | Routes all traffic through Tor (127.0.0.1:9050) |
| **Circuit Renewal** | Automatic IP rotation via Stem controller |
| **Queue Management** | Tracks queued/crawled URLs in text files |
| **Multi-Processing** | Parallel crawling with process pools |
| **HTML Extraction** | Saves page content for analysis |
| **Domain Filtering** | Extracts and organizes by domain |
| **Recursive Crawling** | Follows links within same domain |

## File Structure

```
project_folder/
├── queue.txt          # URLs to crawl
├── crawled.txt        # Already crawled URLs
├── domain_name/       # Saved HTML content
└── ...
```

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `TOR_PASSWORD` | Tor control port password | - |
| `TOR_CONTROL_PORT` | Tor controller port | 9051 |
| `TOR_SOCKS_PORT` | Tor SOCKS proxy port | 9050 |
| `SPIDER_OUTPUT_DIR` | Default output directory | `./output` |

## Architecture

- `crawl_bot.py` - Main crawler with Tor integration
- `TorScrapper.py` - Multi-process scraper launcher
- `get_domains.py` - Domain extraction utilities
- `file_manage.py` - Queue/crawled file operations
- `link_finder.py` - HTML link extraction

## Security & Ethics

**⚠️ Important:**
- Only crawl sites you have permission to access
- Respect robots.txt where applicable
- Use for legal OSINT and security research only
- Be aware of local laws regarding dark web access
- Tor provides anonymity, not invulnerability

## Tor Setup Verification

```bash
# Check Tor service
systemctl status tor@default.service

# Test SOCKS proxy
ss -aln | grep 9050

# Test Tor connectivity
curl --socks5-hostname 127.0.0.1:9050 https://check.torproject.org/api/ip
```

## Troubleshooting

**Quick diagnostic:**
```bash
# Check all components
python3 ~/.hermes/skills/custom/tor-spider/scripts/tor_spider_cli.py check
curl --socks5-hostname 127.0.0.1:9050 https://check.torproject.org/api/ip
```

**Common issues:**
- **PySocks ImportError**: Upgrade with `pip3 install --upgrade pysocks`
- **Authentication failed**: Configure ControlPort with password (see setup)
- **SOCKS error**: Verify Tor is running: `sudo systemctl start tor`
- **Permission denied**: Check torrc has `CookieAuthentication 0`

**Full troubleshooting guide:**
See `references/troubleshooting.md` for detailed solutions to:
- Python 3.11+ compatibility issues
- Tor ControlPort configuration
- Authentication problems
- Circuit renewal errors
- Complete setup checklist

## Use Cases

1. **Threat Intelligence** - Monitor dark web markets/forums
2. **Security Research** - Analyze hidden service patterns
3. **OSINT Gathering** - Collect intelligence anonymously
4. **Academic Research** - Study dark web structure/content
5. **Penetration Testing** - Assess dark web presence

## Resources

- **GitHub:** https://github.com/absingh31/Tor_Spider
- **Tor Project:** https://www.torproject.org/
- **Stem Docs:** https://stem.torproject.org/

## Related Skills

- **domain-intel** - Passive reconnaissance on domains
- **web_tools** - General web scraping utilities
- **camofox-browser** - Anti-detection clearnet browser
