import asyncio
import os
import traceback

import discord
import yt_dlp
from discord.ext import commands


# cookies.txt (optional): data/ first so Docker picks it up from the mounted volume
current_dir = os.path.dirname(os.path.abspath(__file__))
_project_root = os.path.dirname(os.path.dirname(current_dir))
COOKIES_PATH = next(
    (
        path
        for path in (
            os.path.join(_project_root, "data", "cookies.txt"),
            os.path.join(_project_root, "cookies.txt"),
            os.path.join(current_dir, "cookies.txt"),
        )
        if os.path.isfile(path)
    ),
    None,
)

# YTDL Configuration
ytdl_format_options = {
    'format': 'bestaudio/best',
    'default_search': 'auto',
    'outtmpl': '%(extractor)s-%(id)s-%(title)s.%(ext)s',
    'restrictfilenames': True,
    'noplaylist': True,
    'nocheckcertificate': True,
    'ignoreerrors': False,
    'quiet': True,
    'no_warnings': True,
}

if COOKIES_PATH:
    ytdl_format_options['cookiefile'] = COOKIES_PATH

ffmpeg_options = {
    'before_options': '-reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 5',
    'options': '-vn -ar 48000 -ac 2',
}


ytdl = yt_dlp.YoutubeDL(ytdl_format_options)


class YTDLSource(discord.PCMVolumeTransformer):
    def __init__(self, source, *, data, volume=0.5):
        super().__init__(source, volume)
        self.data = data
        self.title = data.get('title')
        self.url = data.get('url')

    @classmethod
    async def from_url(cls, url, *, loop=None, stream=False):
        loop = loop or asyncio.get_event_loop()
        # Use lambda to ensure extract_info is run in the executor thread
        data = await loop.run_in_executor(None, lambda: ytdl.extract_info(url, download=not stream))

        if 'entries' in data:
            # take first item from a playlist or search result
            data = data['entries'][0]

        filename = data['url'] if stream else ytdl.prepare_filename(data)

        # FFmpeg comes from PATH (installed by the Docker image)
        return cls(discord.FFmpegPCMAudio(filename, **ffmpeg_options), data=data)


class GuildPlayer:
    """A class which is assigned to each guild using the bot for Music."""
    __slots__ = ('bot', '_guild', '_channel', '_cog', 'queue', 'next', 'current', 'vc', 'task')

    def __init__(self, ctx, cog):
        self.bot = ctx.bot
        self._guild = ctx.guild
        self._channel = ctx.channel
        self._cog = cog

        self.queue = asyncio.Queue()
        self.next = asyncio.Event()

        self.vc = None
        self.current = None

        self.task = ctx.bot.loop.create_task(self.player_loop())

    async def player_loop(self):
        """Main player loop."""
        await self.bot.wait_until_ready()

        try:
            while not self.bot.is_closed():
                self.next.clear()

                try:
                    # Wait for the next song. If we timeout cancel the player and leave...
                    source = await asyncio.wait_for(self.queue.get(), timeout=300)  # 5 minutes idle timeout
                except asyncio.TimeoutError:
                    return self.destroy(self._guild)

                self.current = source
                print(f"[Player] Got source: {source.title}")

                # Wait up to 300 seconds (5 minutes) for the VC connection to finalize/reconnect
                wait_time = 0
                while wait_time < 300 and self.vc and not self.vc.is_connected():
                    if wait_time == 5:
                        print("[Player] Connection dropped natively. Waiting for discord.py to reconnect...")
                    await asyncio.sleep(1)
                    wait_time += 1

                if not self.vc or not self.vc.is_connected():
                    print("[Player] Not connected to VC after 5 minutes, destroying player.")
                    return self.destroy(self._guild)

                try:
                    def after_play(error):
                        if error:
                            print(f"[Player Error] Playback error: {error}")
                        # Always unblock the loop — even on error, or queue hangs forever
                        self.bot.loop.call_soon_threadsafe(self.next.set)

                    self.vc.play(source, after=after_play)
                except Exception as e:
                    print(f"[Player Exception when calling play()] {e}")
                    traceback.print_exc()
                    self.next.set()  # unblock even on exception

                await self._channel.send(f"🎵 **Now playing:** `{source.title}`")

                await self.next.wait()

                source.cleanup()
                self.current = None
        except Exception as e:
            print(f"[Player Fatal Error] {e}")
            traceback.print_exc()
            self.destroy(self._guild)

    def destroy(self, guild):
        """Disconnect and cleanup the player."""
        return self.bot.loop.create_task(self._cog.cleanup_player(guild))


class MusicPlayer(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.players = {}

    def get_player(self, ctx):
        """Retrieve the guild player, or generate one."""
        try:
            player = self.players[ctx.guild.id]
        except KeyError:
            # Pass self, since ctx.cog is AIDJ when $dj invokes $play
            player = GuildPlayer(ctx, self)
            self.players[ctx.guild.id] = player
        return player

    async def cleanup_player(self, guild):
        """Cleanup a single guild's player."""
        player = self.players.pop(guild.id, None)
        if player is None:
            return
        # Stop the loop, or its idle timeout later disconnects the next session
        player.task.cancel()
        if player.vc:
            await player.vc.disconnect()

    @commands.command(name='play', help='Plays a song from YouTube')
    async def play(self, ctx, *, search: str):
        """Streams from a query (YouTube search or URL)."""
        if not ctx.author.voice:
            return await ctx.send("❌ You must be in a voice channel to play music!")

        player = self.get_player(ctx)

        try:
            if ctx.voice_client:
                if not ctx.voice_client.is_connected():
                    # Zombie connection detected, force disconnect first
                    await ctx.voice_client.disconnect(force=True)
                    player.vc = await ctx.author.voice.channel.connect(timeout=60.0)
                else:
                    player.vc = ctx.voice_client
            else:
                player.vc = await ctx.author.voice.channel.connect(timeout=60.0)
        except Exception as e:
            # Catches discord.errors.ClientException and TimeoutError
            print(f"[Player Error] VC Connect Exception: {e}")
            return await ctx.send(f"❌ Failed to join the voice channel: `{str(e)}`")

        async with ctx.typing():
            try:
                source = await YTDLSource.from_url(search, loop=self.bot.loop, stream=True)
                await player.queue.put(source)
            except Exception as e:
                return await ctx.send(f"❌ An error occurred: {str(e)}")

        if player.vc.is_playing() or not player.queue.empty():
            if player.current != source:
                await ctx.send(f"✅ Added to queue: `{source.title}`")

    @commands.command(name='pause', help='Pauses the current song')
    async def pause(self, ctx):
        player = self.get_player(ctx)
        if player.vc and player.vc.is_playing():
            player.vc.pause()
            await ctx.send("⏸️ Paused.")

    @commands.command(name='resume', help='Resumes the current song')
    async def resume(self, ctx):
        player = self.get_player(ctx)
        if player.vc and player.vc.is_paused():
            player.vc.resume()
            await ctx.send("▶️ Resumed.")

    @commands.command(name='skip', help='Skips the current song')
    async def skip(self, ctx):
        player = self.get_player(ctx)
        if player.vc and player.vc.is_playing():
            player.vc.stop()
            await ctx.send("⏭️ Skipped.")

    @commands.command(name='stop', help='Stops music and leaves the VC')
    async def stop(self, ctx):
        player = self.get_player(ctx)
        if player.vc:
            await self.cleanup_player(ctx.guild)
            await ctx.send("⏹️ Stopped and disconnected.")

    @commands.command(name='disconnect', aliases=['leave'], help='Leaves the voice channel')
    async def disconnect(self, ctx):
        if ctx.voice_client:
            await self.cleanup_player(ctx.guild)
            if ctx.voice_client:
                await ctx.voice_client.disconnect()
            await ctx.send("👋 Disconnected from the voice channel.")

    @commands.command(name='queue', help='Shows the current music queue')
    async def queue_info(self, ctx):
        player = self.get_player(ctx)

        if not player.current and player.queue.empty():
            return await ctx.send("🎧 The queue is currently empty.")

        upcoming = list(player.queue._queue)

        msg = "╭─ 🎵 MUSIC QUEUE\n"
        msg += f"│ Now Playing: {player.current.title}\n" if player.current else "│ Now Playing: Nothing\n"
        msg += "│\n"

        if not upcoming:
            msg += "│ No upcoming songs.\n"
        else:
            msg += "│ Upcoming:\n"
            for i, song in enumerate(upcoming, 1):
                msg += f"│ {i}. {song.title}\n"

        msg += "╰────────────────────"
        await ctx.send(f"```\n{msg}\n```")

    @commands.command(name="clear", help="Clears the music queue")
    async def clear(self, ctx):
        player = self.get_player(ctx)
        if player.queue.empty():
            return await ctx.send("Queue is already empty.")
        player.queue = asyncio.Queue()
        await ctx.send("🧹 Queue cleared.")

    @commands.command(name="volume", help="Sets playback volume from 0 to 100")
    async def volume(self, ctx, value: int):
        if not 0 <= value <= 100:
            return await ctx.send("❌ Volume must be between 0 and 100.")
        player = self.get_player(ctx)
        if player.vc and player.vc.source:
            player.vc.source.volume = value / 100
            await ctx.send(f"🔊 Volume set to `{value}%`.")
        else:
            await ctx.send("❌ Nothing is currently playing.")

    @commands.command(name="nowplaying", aliases=["np"], help="Shows the current track")
    async def nowplaying(self, ctx):
        player = self.get_player(ctx)
        if player.current:
            return await ctx.send(f"🎵 **Now playing:** `{player.current.title}`")
        await ctx.send("❌ Nothing is currently playing.")

    @commands.Cog.listener()
    async def on_voice_state_update(self, member, before, after):
        """Handle voice state updates to cleanup players if bot is disconnected."""
        if member == self.bot.user and after.channel is None:
            await self.cleanup_player(member.guild)


async def setup(bot):
    await bot.add_cog(MusicPlayer(bot))
