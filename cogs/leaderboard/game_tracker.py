import asyncio
from datetime import datetime, timedelta, timezone

import discord
from discord.ext import commands, tasks

import database


def games_of(member: discord.Member) -> set[str]:
    """Names of the games a member is playing (ignores Spotify, streams and custom statuses)."""
    return {a.name for a in member.activities if a.type is discord.ActivityType.playing and a.name}


def format_duration(seconds: int) -> str:
    hours, minutes = seconds // 3600, (seconds % 3600) // 60
    if hours:
        return f"{hours}h {minutes}m"
    return f"{minutes}m" if minutes else "<1m"


class GameTracker(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.lock = asyncio.Lock()  # Presence events arrive concurrently
        self.connected = False
        self.needs_resync = True

    async def cog_load(self):
        if self.bot.db_pool is None:
            return
        await database.close_stale_game_sessions(self.bot.db_pool)
        self.heartbeat.start()

    async def cog_unload(self):
        self.heartbeat.cancel()

    async def sync_all(self):
        """Record what everyone is playing right now."""
        if self.bot.db_pool is None:
            return
        async with self.lock:
            playing = {
                (str(guild.id), str(member.id)): games_of(member)
                for guild in self.bot.guilds
                for member in guild.members
                if not member.bot
            }
            await database.sync_game_sessions(
                self.bot.db_pool, playing, datetime.now(timezone.utc), stale=self.needs_resync
            )
            self.needs_resync = False

    async def sync_member(self, member: discord.Member, games: set[str]):
        if self.bot.db_pool is None or member.bot:
            return
        key = (str(member.guild.id), str(member.id))
        async with self.lock:
            await database.sync_game_sessions(
                self.bot.db_pool, {key: games}, datetime.now(timezone.utc), member=key
            )

    # Saves progress every minute, so a crash loses at most that much, and
    # corrects anything a presence event missed.
    @tasks.loop(minutes=1)
    async def heartbeat(self):
        if not self.connected:
            return
        try:
            await self.sync_all()
        except Exception as error:
            print(f"Game tracker sync failed: {error}")

    @commands.Cog.listener()
    async def on_ready(self):
        self.connected = True
        await self.sync_all()

    @commands.Cog.listener()
    async def on_resumed(self):
        self.connected = True

    @commands.Cog.listener()
    async def on_disconnect(self):
        self.connected = False
        self.needs_resync = True

    @commands.Cog.listener()
    async def on_presence_update(self, before, after):
        if games_of(before) != games_of(after):
            await self.sync_member(after, games_of(after))

    @commands.Cog.listener()
    async def on_member_remove(self, member):
        await self.sync_member(member, set())

    @commands.hybrid_group(name="games", fallback="help")
    @commands.guild_only()
    async def games_group(self, ctx):
        """Game activity tracking"""
        await ctx.send(f"Try `{ctx.prefix}games report` or `{ctx.prefix}games report @member 30`.")

    @games_group.command(name="report", usage="$games report [member] [days]")
    @commands.guild_only()
    async def games_report(self, ctx, member: discord.Member | None = None, days: int = 7):
        """Show what a member played and when (others' reports need Manage Server)"""
        # /games report: picking a member doesn't ping them, and only you see the reply.
        # `ephemeral` has no effect on the $ version.
        await ctx.defer(ephemeral=True)
        member = member or ctx.author
        if member != ctx.author and not (
            ctx.author.guild_permissions.manage_guild or await self.bot.is_owner(ctx.author)
        ):
            return await ctx.send("❌ You need **Manage Server** to view someone else's report.", ephemeral=True)
        if not 1 <= days <= 365:
            return await ctx.send("❌ Days must be between 1 and 365.", ephemeral=True)
        if self.bot.db_pool is None:
            return await ctx.send("❌ The database is unavailable.", ephemeral=True)

        await self.sync_member(member, games_of(member))  # Include time up to now
        since = datetime.now(timezone.utc) - timedelta(days=days)
        ids = (str(ctx.guild.id), str(member.id))
        totals = await database.get_game_totals(self.bot.db_pool, *ids, since)
        period = f"last {days} day{'s' if days != 1 else ''}"
        if not totals:
            return await ctx.send(f"No games recorded for **{member.display_name}** in the {period}.", ephemeral=True)

        lines = [
            f"**{discord.utils.escape_markdown(t['game_name'][:60])}**: {format_duration(t['seconds'])} "
            f"({t['sessions']} session{'s' if t['sessions'] != 1 else ''})"
            for t in totals[:15]
        ]
        embed = discord.Embed(
            title=f"🎮 {member.display_name}: games, {period}",
            description="\n".join(lines),
            color=discord.Color.green(),
        )

        recent = await database.get_recent_game_sessions(self.bot.db_pool, *ids, since, limit=8)
        history = "\n".join(
            f"<t:{int(s['started_at'].timestamp())}:f> · {discord.utils.escape_markdown(s['game_name'][:40])} · "
            f"{format_duration(s['seconds'])}{'' if s['ended_at'] else ' (playing now)'}"
            for s in recent
        )
        embed.add_field(name="Recent sessions", value=history[:1024], inline=False)
        embed.set_footer(text=f"Total: {format_duration(sum(t['seconds'] for t in totals))}")
        await ctx.send(embed=embed, ephemeral=True)


async def setup(bot):
    await bot.add_cog(GameTracker(bot))
