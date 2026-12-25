# 📂 Project Structure Guide

This document outlines the folder structure and the purpose of each file in the **TaskForge-Bot** project.

## 📌 Root Directory

| File / Folder       | Description                                                                 |
| ------------------- | --------------------------------------------------------------------------- |
| `main.py`           | Entry point. Handles startup, extension loading, and global error handling. |
| `.env`              | **Secret**. Contains `TOKEN` and `MISTRAL_TOKEN`. Do not commit!            |
| `requirements.txt`  | Python library dependencies.                                                |
| `README.md`         | Setup instructions and feature overview.                                    |
| `start.bat`         | Windows batch script to launch the bot.                                     |
| `Dockerfile`        | Bot image with FFmpeg and Deno.                                             |
| `docker-compose.yml`| Runs the bot and PostgreSQL.                                                |

## 🧰 Utilities Directory (`/utils`)

- `bot_logger.py`: Routes terminal output through the rich UI or plain `print()`.
- `logger.py`: Sends bot events to the configured logging channel.
- `rich_terminal.py`: Rich terminal logging and extension-loading UI.

---

## ⚙️ Cogs Directory (`/cogs`)

Modular extensions grouped by functionality.

### 📁 `cogs/ai/`

AI-powered features leveraging the Mistral SDK.

- `assistant.py`: Personal AI assistant with conversation memory (`$chat`).
- `insights.py`: AI-driven server insights (`$obsessions`) and concept explanations (`$explain`).

### 📁 `cogs/music/`

High-performance audio engine.

- `player.py`: Core `yt-dlp` & `FFmpeg` playback system with queueing.
- `dj.py`: AI-powered playlist generation and auto-queueing (`$dj`).

### 📁 `cogs/admin/`

Server management and security.

- `moderation.py`: Server control (kick, ban, purge, warn, lock).
- `logging.py`: Cross-server moderation event logging.
- `config.py`: Hardcoded settings (admin roles, channel IDs).
- Member warnings are stored in `data/warnings.json`.

### 📁 `cogs/general/`

Core information and utility commands.

- `help.py`: Dynamic help menu with selection UI.
- `info.py`: Server/Bot statistics and user profiles.
- `announcement.py`: Automated AI-formatted version updates for the owner.
- `guide.py`: Setup instructions for developers (`$setupguide`).
- `status.py`: Automated bot status (presence) cycling logic.

### 📁 `cogs/utility/`

Productivity and helpful tools.

- `reminder.py`: User-facing personal reminders (`$reminder`).
- `tools.py`: General utilities (ping, roll, voice stats).

### 📁 `cogs/social/`

Interaction and fun.

- `confession.py`: Anonymous messaging system (`$confess`).

### ⚙️ System Cog (`cogs/system.py`)

- `system.py`: Real-time monitoring of CPU, RAM, and Bot Uptime.
