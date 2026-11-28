import json
import os
import re

import discord
from discord.ext import commands
from mistralai.client import Mistral

from cogs.admin.config import ANNOUNCEMENT_CHANNEL_ID, DEV_GUILD_ID
import database


RELEASE_TYPES = {
    "major": "🔥 Major Release",
    "feature": "✨ New Feature",
    "patch": "🔧 Patch Update",
    "hotfix": "⚡ Hotfix",
}


def next_version(current: str | None, release_type: str) -> str:
    """Return the next semantic version, accepting older two-part versions."""
    match = re.fullmatch(r"v?(\d+)\.(\d+)(?:\.(\d+))?", current or "")
    major, minor, patch = (map(int, match.groups(default="0")) if match else (0, 0, 0))
    if release_type == "major":
        return f"{major + 1}.0.0"
    if release_type == "feature":
        return f"{major}.{minor + 1}.0"
    return f"{major}.{minor}.{patch + 1}"


class AnnouncementReview(discord.ui.View):
    """Hold a draft for explicit owner approval before publishing."""

    def __init__(self, cog: "Announcement", ctx: commands.Context, draft: dict):
        super().__init__(timeout=180)
        self.cog = cog
        self.ctx = ctx
        self.draft = draft
        self.review_message: discord.Message | None = None

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.ctx.author.id:
            await interaction.response.send_message("Only the person who started this draft can review it.", ephemeral=True)
            return False
        return True

    @discord.ui.button(label="Publish", style=discord.ButtonStyle.success, emoji="📣")
    async def publish(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer(ephemeral=True)
        try:
            if self.draft["kind"] == "release":
                latest = await database.get_latest_release(getattr(self.cog.bot, "db_pool", None))
                current_version = latest.get("version") if latest else "0.0.0"
                expected_version = next_version(current_version, self.draft["release_type"])
                if expected_version != self.draft["release_data"]["version"]:
                    return await interaction.followup.send(
                        f"Release history changed while this draft was open. The next version is now v{expected_version}; create a fresh draft to review it.",
                        ephemeral=True,
                    )
            channel = self.cog.bot.get_channel(ANNOUNCEMENT_CHANNEL_ID) or await self.cog.bot.fetch_channel(ANNOUNCEMENT_CHANNEL_ID)
            published = await channel.send(self.draft["text"])
            if self.draft["kind"] == "release":
                await published.add_reaction("🔥")
                await database.save_release(getattr(self.cog.bot, "db_pool", None), self.draft["release_data"])
            for item in self.children:
                item.disabled = True
            if self.review_message:
                await self.review_message.edit(view=self)
            await interaction.followup.send("Announcement published.", ephemeral=True)
        except Exception as exc:
            await interaction.followup.send(f"Could not publish: {exc}", ephemeral=True)

    @discord.ui.button(label="Cancel", style=discord.ButtonStyle.secondary)
    async def cancel(self, interaction: discord.Interaction, button: discord.ui.Button):
        for item in self.children:
            item.disabled = True
        await interaction.response.edit_message(content="Draft cancelled.", view=self)

    async def on_timeout(self):
        for item in self.children:
            item.disabled = True
        if self.review_message:
            try:
                await self.review_message.edit(view=self)
            except discord.HTTPException:
                pass


class Announcement(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        token = os.getenv("MISTRAL_TOKEN")
        self.client = Mistral(api_key=token) if token else None

    async def _review(self, ctx: commands.Context, draft: dict):
        view = AnnouncementReview(self, ctx, draft)
        view.review_message = await ctx.send(draft["preview"], view=view)

    async def _release_draft(self, message: str) -> dict:
        latest = await database.get_latest_release(getattr(self.bot, "db_pool", None))
        previous_version = latest.get("version") if latest else "0.0.0"
        release_type = "patch"
        description = message
        ai_generated = False

        if self.client:
            prompt = (
                "Classify this shipped bot update as exactly one of major, feature, patch, hotfix. "
                "major means a broad breaking change or milestone; feature means a user-facing capability; "
                "patch means a small improvement; hotfix means an urgent repair to a live issue. "
                "Write a friendly, accurate announcement body in at most 60 words. Do not invent details. "
                'Return only JSON with keys "type" and "description".\nDeveloper note: ' + message
            )
            try:
                response = await self.client.chat.complete_async(
                    model="open-mistral-7b",
                    messages=[{"role": "user", "content": prompt}],
                )
                content = response.choices[0].message.content.strip()
                content = re.sub(r"^```(?:json)?\s*|\s*```$", "", content)
                result = json.loads(content)
                if result.get("type") in RELEASE_TYPES and result.get("description"):
                    release_type = result["type"]
                    description = result["description"].strip()
                    ai_generated = True
            except Exception as exc:
                print(f"[Announce] AI suggestion failed; using patch suggestion and raw note. Error: {exc}")

        version = next_version(previous_version, release_type)
        label = RELEASE_TYPES[release_type]
        announcement_text = (
            f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            f"🚀 **TaskForge v{version}** — {label}\n"
            f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
            f"{description}"
        )
        if ai_generated:
            announcement_text += "\n\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n🤖 *AI-crafted by TaskForge*"
        release_data = {
            "version": version,
            "type": label,
            "message": message,
            "ai_description": description,
            "timestamp": str(discord.utils.utcnow()),
        }
        return {
            "kind": "release",
            "release_type": release_type,
            "preview": f"**Release preview** (previous: v{previous_version})\n\n{announcement_text}",
            "text": announcement_text,
            "release_data": release_data,
        }

    @commands.command(name="announce")
    @commands.is_owner()
    async def announce(self, ctx: commands.Context, *, message: str = None):
        """Draft a release announcement; use `$notice` for a versionless announcement."""
        if not ctx.guild or ctx.guild.id != DEV_GUILD_ID:
            return await ctx.send("You can only draft announcements in the developer server.", delete_after=7)
        if not message:
            return await ctx.send("Give me a short note about what changed. Use `$notice <message>` for a non-release announcement.", delete_after=10)
        async with ctx.typing():
            draft = await self._release_draft(message)
        await self._review(ctx, draft)

    @commands.command(name="notice")
    @commands.is_owner()
    async def notice(self, ctx: commands.Context, *, message: str = None):
        """Draft a versionless announcement that does not enter release history."""
        if not ctx.guild or ctx.guild.id != DEV_GUILD_ID:
            return await ctx.send("You can only draft announcements in the developer server.", delete_after=7)
        if not message:
            return await ctx.send("Give me the notice to post, such as downtime, maintenance, news, or an upcoming change.", delete_after=7)
        draft = {
            "kind": "notice",
            "text": f"📢 **TaskForge Update**\n\n{message}",
            "preview": f"**Notice preview**\n\n📢 **TaskForge Update**\n\n{message}",
        }
        await self._review(ctx, draft)

    @commands.command(name="latest")
    async def latest(self, ctx: commands.Context):
        latest_release = await database.get_latest_release(getattr(self.bot, "db_pool", None))
        if not latest_release:
            return await ctx.send("❌ No release data found or it's corrupted.", delete_after=5)

        description = latest_release.get("ai_description", latest_release["message"])
        embed = discord.Embed(
            title=f"🚀 TaskForge v{latest_release['version']}",
            description=description,
            color=discord.Color.green(),
            timestamp=discord.utils.utcnow(),
        )
        embed.add_field(name="Release Type", value=latest_release["type"], inline=False)
        embed.add_field(name="Released on", value=latest_release["timestamp"], inline=False)
        await ctx.send(embed=embed)


async def setup(bot: commands.Bot):
    await bot.add_cog(Announcement(bot))
