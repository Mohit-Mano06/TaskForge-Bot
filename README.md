# TaskForge-Bot 🤖

![License: Proprietary](https://img.shields.io/badge/License-Proprietary-red.svg)

**TaskForge** is a high-performance, AI-powered Discord bot built with `discord.py`. It blends smart automation, server management, leaderboard tracking, music, and a rich economy system into one cohesive bot experience.

---

## 🌟 Key Features

### 🧠 AI & Assistant Experience

- **AI Chat Assistant**: Talk to TaskForge with `$chat` using the built-in Mistral integration.
- **AI Roast & Personality Modes**: Add fun bot interactions with `$roast` and AI-driven conversation replies.
- **Bot Identity & Context**: Uses a stored identity profile for engaging and consistent responses.
- **Server Intelligence**: Built to analyze activity and conversation trends for future AI-driven insights.

### 🎵 High-Fidelity Music Experience

- **Crystal Clear Audio**: YouTube streaming powered by `yt-dlp` and `FFmpeg` processing for zero-lag playback.
- **Intelligent Queueing**: Full support for adding, skipping, pausing, and clearing track queues.
- **Voice Stats**: Monitor your voice connection quality in real-time with `$vcstat`.

### 📊 Server Leaderboards

- **Message, Voice, & Command Stats**: Track engagement across the server.
- **Channel Analysis**: See which channels are most active.
- **Leaderboard Commands**: Built to support quick ranking and historical syncs.

### 💰 Economy System

- **Wallet, Bank, XP, and Leveling**: Maintain user profiles and progression.
- **Daily Rewards**: Claim streak-based rewards with `$daily`.
- **Shop Catalog**: Browse items with paging, search, and filter support.
- **Item Types**: Support for collectibles and cosmetics.
- **Inventory Management**: View inventory and buy/sell game items.
- **Passive Economy Growth**: Add coins and XP through activity-based rewards.

### 🎁 Weekly Giveaway System

- **Entry Flow via Reaction**: Users join by reacting with 🎉 to the giveaway message.
- **IST Time Handling**: Timing is managed with Asia/Kolkata timezone awareness.
- **Reminder Before Close**: A reminder is sent before the entry window ends.
- **Winner Selection**: A random winner is chosen from the current participants.
- **Reward Handling**: Coins and item bonuses are awarded to the winner.
- **Profile-Aware Reward Delivery**: If a winner does not yet have an economy profile, the reward is held until they create one.

### 🛡️ Moderation & Server Control

- **Moderation Tools**: Purge, kick, ban, warn, lock, and unlock commands.
- **Maintenance Mode**: Quickly switch the bot into testing/maintenance mode.
- **Admin Access Control**: Permission checks are centralized for consistent owner/admin behavior.

---

## ℹ️ Bot Information

- **Library**: `discord.py`
- **Language**: Python 3.14+
- **AI Provider**: Mistral AI
- **Voice Engine**: FFmpeg + YouTube streaming support
- **Database**: PostgreSQL-ready economy and leaderboard storage

---

## 🛠️ Commands

All commands use the `$` prefix.

### 🤖 AI Assistant

- `$chat <message>`: Chat with the TaskForge AI assistant.
- `$talk <message>`: Short informal chat or quick witty response.
- `$roast [target or message]`: Roast someone or yourself.
- `$resetchat`: Clear your chat memory.
- `$reloadidentity`: Reload the bot identity from `data/identity.md` (Owner/admin only).

### 🎧 Music

- `$dj <request>`: Generate and queue a themed playlist.
- `$play <search/url>`: Play or queue a track.
- `$pause` / `$resume`: Control playback.
- `$skip`: Move to the next track.
- `$queue`: Show the queue.
- `$clear` / `$stop`: Clear or stop playback.

Playback uses `yt-dlp` and FFmpeg. To use YouTube cookies, put `cookies.txt` in `data/`.

### 💰 Economy

- `$balance [member]` / `$bal`: View wallet, bank, level, and XP.
- `$deposit <amount>` / `$dep`: Move coins from wallet to bank.
- `$withdraw <amount>` / `$with`: Move coins from bank to wallet.
- `$inventory [member]` / `$inv`: View a user's inventory.
- `$shop [page|search|category]`: Browse items with pagination and search.
- `$buy <item_id> [quantity]`: Purchase an item.
- `$sell <item_id> [quantity]`: Sell an item.
- `$daily`: Claim your daily reward.
- `$work`: Complete a cooldowned job for coins and XP.
- `$gamble <amount>` / `$bet`: Risk wallet coins on a 50/50 double-or-lose bet.
- `$rob @user`: Attempt to steal wallet coins with a cooldown and failure penalty.
- `$pets`: View owned pets.
- `$pets adopt <pet>`: Adopt a pet using wallet coins.
- `$pets equip <pet>`: Equip an owned pet.
- `$event`: Trigger a cooldowned random server event.
- `$reset_economy`: (Admin only) Reset economy data.

### 🎁 Giveaway

- `$giveaway start`: Start a giveaway in the current channel.
- `$giveaway status`: View current entries and timing details.
- `$giveaway reset`: Reset the active giveaway state.

> The giveaway system is designed for weekly usage and uses IST timing by default for scheduling and reminders.

### 🛡️ Moderation

- `$purge <amount>`: Delete a number of messages.
- `$kick <member> [reason]`: Kick a member.
- `$ban <member> [reason]`: Ban a member.
- `$warn <member> [reason]`: Warn a member.
- `$lock`: Lock the current channel.
- `$unlock`: Unlock the current channel.
- `$maintenance on [message]`: Enable maintenance mode.
- `$maintenance off`: Disable maintenance mode.
- `$maintenance status`: Show the status of maintenance mode.

### 📣 Announcements

- `$announce <what changed>`: Draft a release. The bot suggests the release type and next semantic version; approve the preview to publish and save it.
- `$notice <message>`: Draft a versionless announcement for downtime, maintenance, bot news, upcoming changes, or other updates. Approve the preview to post it without changing release history.
- `$latest`: View the latest saved release (service notices are not included).

### ⏰ Productivity & Utilities

- `$reminder <time> <message>`: Set a reminder.
- `$vcmembers`: View members in the current voice channel.
- `$ping`: Check latency.
- `$stats`: Show system stats.
- `$roll`: Roll a die.
- `$vcstat`: Show voice connection information.
- `$setupguide`: Show setup instructions.
- `$help`: Show command help.

### 📊 Leaderboards

- `$leaderboard messages` / `$lb msg`: Top message senders.
- `$leaderboard vc`: Top voice activity users.
- `$leaderboard commands` / `$lb cmds`: Most active command users.
- `$leaderboard channels`: Most active channels.
- `$leaderboard sync [limit]`: Pull in leaderboard history.

### 🎮 Game Activity

- `$games report [@member] [days]`: Time per game and recent sessions (default 7 days). Viewing someone else needs Manage Server. `/games report` does the same without pinging anyone, and only you see the reply (run `$sync` once to register it).
- Requires **Presence Intent** (Developer Portal → your app → Bot → Privileged Gateway Intents). The bot will not start without it.

### 📩 Social

- `$confession <message>` / `$confess`: Send an anonymous confession.

### ℹ️ Information

- `$about` / `$botinfo`: Show bot info.
- `$me` / `$profile` / `$whoami`: View user profile details.
- `$server` / `$serverinfo` / `$guild`: Show server stats.
- `$credits`: See project credits and contributors.

---

## ⚙️ Installation & Setup

### Docker (recommended for a home server)

Needs Docker Engine with the Compose plugin. The image includes FFmpeg, and Compose runs PostgreSQL alongside the bot.

1. Clone the repository:

   ```bash
   git clone https://github.com/Mohit-Mano06/TaskForge-Bot.git
   cd TaskForge-Bot
   ```

2. Create a `.env` file:

   ```env
   TOKEN=your_discord_bot_token
   MISTRAL_TOKEN=your_mistral_api_key
   ALLOWED_CHANNEL_ID=your_status_channel_id
   POSTGRES_PASSWORD=letters_and_numbers_only
   ```

   Compose builds `DATABASE_URL` from `POSTGRES_PASSWORD`, so avoid characters that need URL encoding.

3. Start it:

   ```bash
   docker compose up -d --build
   docker compose logs -f bot
   ```

The bot restarts after crashes and reboots (keep the Docker service enabled with `sudo systemctl enable docker`). If your host user is not UID 1000, add `PUID` and `PGID` (from `id -u` and `id -g`) to `.env`.

On a laptop, set `HandleLidSwitch=ignore` in `/etc/systemd/logind.conf` so closing the lid does not suspend it.

**Data:** bot state lives in `./data`, the database in the `postgres_data` volume. `docker compose down -v` deletes the database.

**Moving an existing database:** dump it on the old server, copy the file over, and restore it before starting the bot:

```bash
# old server
pg_dump --no-owner --no-privileges "$DATABASE_URL" > taskforge.sql
# new server
docker compose up -d db
docker compose exec -T db psql -U taskforge -d taskforge < taskforge.sql
docker compose up -d --build
```

Also copy the old `data/` folder, and `cogs/admin/warnings.json` to `data/warnings.json` if it exists.

**Updating:** `git pull && docker compose up -d --build`. When YouTube playback breaks, update yt-dlp with `uv lock --upgrade-package yt-dlp --upgrade-package yt-dlp-ejs`, then rebuild.

### Without Docker

1. Install Python 3.14+, [uv](https://docs.astral.sh/uv/), FFmpeg and [Deno](https://deno.com/) (yt-dlp needs it for YouTube), with `ffmpeg` and `deno` on `PATH`.
2. Run `uv sync`.
3. Create `.env` as above, with `DATABASE_URL=postgresql://user:password@127.0.0.1:5432/taskforge` in place of `POSTGRES_PASSWORD`.
4. Run `uv run python main.py`.

---

## 🧩 Notes

- The economy system uses a PostgreSQL-backed profile model.
- Shop items are driven by `data/economy_config.json` and are easy to extend.
- Giveaway values and timing can be edited centrally in the giveaway module.
- Owner/admin access checks are centralized for easier maintenance.

---

_Developed with ❤️ by [Mohit](https://github.com/Mohit-Mano06)_
