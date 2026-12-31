# alpine-package-monitor

Monitor packages maintained by a specific maintainer in the Alpine Linux `aports` repository and check for new upstream versions using [release-monitoring.org](https://release-monitoring.org/).

## Features

- **Automatic repository updates**: Clones or updates the Alpine Linux `aports` repository via git.
- **Maintainer filtering**: Finds packages maintained by a specific maintainer.
- **Alpine-specific version comparison**: Correctly handles `pkgrel` (e.g. `1.2.3-r0`) and upstream suffixes such as `_p1`, `alpha`, `beta`, `rc`.
- **Alternative name matching**: Supports `_pkgreal` (Perl packages) and `_pkgname` (Python packages) to handle name mismatches.
- **Categorized results**: Organizes output into:
  - Upgrade Available
  - Up-to-Date
  - No Version Found
  - Downgrade Detected
  - Invalid Version Format
- **Check intervals**: Skips packages checked recently (configurable via `check_interval_days`).
- **Telegram notifications**: Optional async notifications via a Telegram bot.
- **Multiple output formats**: Console, JSON, and CSV.
- **Dry-run mode**: Runs everything without sending notifications or saving history.
- **CLI subcommands**: `check` (default package check) and `serve` (starts a FastAPI web server with `--host`, `--port`, `--reload`).
- **Web dashboard**: Browser-based dashboard (`GET /`), health endpoint (`/api/status`), on-demand check trigger (`/api/run`) and sanitized config endpoint (`/api/config`).
- **Optional web dependencies**: install with `pip install -e .[web]` for FastAPI, Uvicorn and Jinja2.
- **Installable package**: Distributed as a Python package with a console entry point.

## Prerequisites

- Python 3.9+
- `git` (to clone and update aports)
- A valid API key from [release-monitoring.org](https://release-monitoring.org/)

Python dependencies: `aiohttp`, `packaging`, `pyyaml`, `requests`.

Optional web dependencies (for the `serve` command): `fastapi`, `uvicorn`, `jinja2`. Install with `pip install -e .[web]`.

## Installation

### From source

```bash
git clone https://github.com/fcolista/alpine-package-monitor.git
cd alpine-package-monitor
pip install -e .
```

### With Docker

```bash
docker-compose up
```

## Configuration

Copy `config.yaml.example` to `config.yaml` (or to `~/.config/alpine-package-monitor/config.yaml`) and edit the values:

```yaml
aports_repo_url: "https://gitlab.alpinelinux.org/alpine/aports.git"
aports_dir: "./aports"
maintainer: "Your Name <your.email@example.com>"
release_monitoring_api_url: "https://release-monitoring.org/api/v2/projects/"
api_key: "your_api_key_here"
distribution: "alpine"
check_interval_days: 0  # 0 = always check

# Optional: Telegram notifications
# telegram_bot_token: "your_telegram_bot_token"
# telegram_chat_id: "your_telegram_chat_id"
```

Every key can be overridden via environment variables with the `APM_` prefix (e.g. `APM_API_KEY`, `APM_MAINTAINER`).

## Usage

```bash
# Basic run (console output)
alpine-package-monitor --config config.yaml

# Custom configuration file
alpine-package-monitor --config /path/to/config.yaml

# JSON or CSV output
alpine-package-monitor --format json
alpine-package-monitor --format csv

# Dry-run (no notifications, no history saved)
alpine-package-monitor --dry-run

# Start the web dashboard
alpine-package-monitor serve --host 127.0.0.1 --port 8080 --reload

# Disable Telegram even if configured
alpine-package-monitor --no-telegram

# Increase verbosity
alpine-package-monitor -v
# or
alpine-package-monitor -vv
```

### Example console output

```
=== Upgrade Available ===
🚀 Upgrade available for raft: 0.18.1 -> 1.7.2

=== Up-to-Date ===
✅ xmlstarlet is up to date (1.6.1)

=== No Version Found ===
❌ some-pkg: No version information found in release-monitoring.org
```

## Development

```bash
# Install development dependencies
make dev-install

# Run the test suite
make test

# Run the linter
make lint

# Format the code
make format
```

## Project structure

```
alpine-package-monitor/
├── alpine_package_monitor/   # Python package
│   ├── __init__.py
│   ├── cli.py                # Command-line interface
│   ├── config.py             # Configuration loading
│   ├── main.py               # Main orchestration logic
│   ├── aports.py             # APKBUILD parsing and git handling
│   ├── api.py                # release-monitoring.org API client
│   ├── versions.py           # Alpine-specific version comparison
│   ├── notifier.py           # Notifications (Telegram, console)
│   ├── history.py            # Version check history
│   └── report.py             # Output formatting (console, JSON, CSV)
│   └── web/                  # FastAPI web server & dashboard
│       ├── __init__.py       # FastAPI app entry point
│       ├── main.py           # Routes: /, /api/status, /api/run, /api/config
│       ├── static/           # CSS and JS assets
│       └── templates/        # Jinja2 dashboard template
├── tests/                    # Unit tests
├── config.yaml.example       # Configuration example
├── .gitignore                # Git ignore rules
├── Dockerfile                # Docker image
├── docker-compose.yml        # Docker Compose file
├── Makefile                  # Convenience commands
├── pyproject.toml            # Package metadata and build config
├── requirements.txt          # Production dependencies
└── README.md
```

## License

MIT. See `LICENSE`.