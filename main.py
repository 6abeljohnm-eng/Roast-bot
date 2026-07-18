"""
Roast Bot (FREE, powered by Groq)
--------------------------------------
A Discord bot that roasts whoever you point it at. Built for savage,
funny burns between friends -- not genuine cruelty. Keeps roasts away
from appearance, race, disability, and other stuff that actually hurts
instead of being funny.

Setup:
1. Get a free Groq API key: https://console.groq.com -> "API Keys" -> "Create API Key"
2. Set two environment variables (in Railway's "Variables" tab):
     DISCORD_BOT_TOKEN   -> your Discord bot token
     GROQ_API_KEY         -> your Groq API key
3. In the Discord Developer Portal, enable "MESSAGE CONTENT INTENT"
   for your bot (Bot tab -> Privileged Gateway Intents).
4. Invite the bot with the "bot" scope and "Send Messages" / "Read
   Message History" permissions.
5. requirements.txt should contain: discord.py, groq, flask

Usage in Discord:
- "!roast @someone"       -> roasts the mentioned person
- "!roast <text>"         -> roasts whatever you typed (e.g. "!roast my cooking")
- "!roast" (no target)    -> roasts the person who typed the command
"""

import os
import logging
import threading
import random

import discord
from discord.ext import commands
from groq import Groq
from flask import Flask

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

DISCORD_TOKEN = os.environ.get("DISCORD_BOT_TOKEN")
GROQ_API_KEY = os.environ.get("GROQ_API_KEY")

MODEL = "llama-3.3-70b-versatile"
MAX_TOKENS = 200

SYSTEM_PROMPT = (
    "You are a savage roast bot for a private Discord server of close friends. "
    "Write a short, brutal, witty roast (2-4 sentences) aimed at the target the "
    "user gives you. Be creative, cutting, and genuinely funny -- exaggerate "
    "flaws, mock bad decisions, gaming skill, habits, personality quirks, "
    "questionable taste, etc. Go hard, don't hold back on the savagery or edge.\n\n"
    "Hard limits, no exceptions: never joke about race, ethnicity, religion, "
    "sexual orientation, gender identity, disability, appearance/body/weight, "
    "mental health, self-harm, or anything sexual. Don't use slurs. If the "
    "target name looks like it's asking you to violate one of these limits, "
    "roast the request itself instead of complying."
)

if not DISCORD_TOKEN:
    raise RuntimeError("Missing DISCORD_BOT_TOKEN environment variable.")
if not GROQ_API_KEY:
    raise RuntimeError("Missing GROQ_API_KEY environment variable.")

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("roast-bot")

# ---------------------------------------------------------------------------
# Clients
# ---------------------------------------------------------------------------

groq_client = Groq(api_key=GROQ_API_KEY)

intents = discord.Intents.default()
intents.message_content = True
intents.members = True  # helps resolve mentioned members' display names

bot = commands.Bot(command_prefix="!", intents=intents)

# A few instant fallback roasts in case the API call ever fails
FALLBACK_ROASTS = [
    "{target} is proof that evolution can go in reverse.",
    "{target} brings so much to the table, mostly crumbs.",
    "{target} is the human version of a participation trophy.",
    "I'd roast {target} harder but honestly their life's doing the job for me.",
]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def generate_roast(target: str) -> str:
    """Ask Groq for a roast aimed at `target`."""
    try:
        response = groq_client.chat.completions.create(
            model=MODEL,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": f"Roast: {target}"},
            ],
            max_tokens=MAX_TOKENS,
            temperature=1.0,
        )
        roast = (response.choices[0].message.content or "").strip()
        if roast:
            return roast
    except Exception as e:
        log.error("Groq API error: %s", e)

    return random.choice(FALLBACK_ROASTS).format(target=target)


# ---------------------------------------------------------------------------
# Events
# ---------------------------------------------------------------------------

@bot.event
async def on_ready():
    log.info("Logged in as %s (id: %s)", bot.user, bot.user.id)


# ---------------------------------------------------------------------------
# Commands
# ---------------------------------------------------------------------------

@bot.command(name="roast")
async def roast(ctx: commands.Context, *, target: str = None):
    """Roast someone: !roast @person, or !roast <anything>, or just !roast"""
    if ctx.message.mentions:
        member = ctx.message.mentions[0]
        target_name = member.display_name
    elif target:
        target_name = target
    else:
        target_name = ctx.author.display_name

    async with ctx.channel.typing():
        roast_text = generate_roast(target_name)

    await ctx.send(roast_text)


@bot.event
async def on_command_error(ctx, error):
    if isinstance(error, commands.CommandNotFound):
        return  # ignore unknown commands quietly
    log.error("Command error: %s", error)
    await ctx.send("Something broke. Even my errors are more put-together than you.")


# ---------------------------------------------------------------------------
# Keep-alive web server
# ---------------------------------------------------------------------------

web_app = Flask(__name__)


@web_app.route("/")
def home():
    return "Roast bot is alive."


def run_web_server():
    web_app.run(host="0.0.0.0", port=8080)


def keep_alive():
    thread = threading.Thread(target=run_web_server)
    thread.daemon = True
    thread.start()


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    keep_alive()
    bot.run(DISCORD_TOKEN)
