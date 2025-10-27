import discord
import logging
import os
import random
import time
import datetime

from datetime import timedelta
from discord.ext import commands, tasks
from dotenv import load_dotenv

load_dotenv()
token = os.getenv('DISCORD_TOKEN')
CHANNEL_ID = int(os.getenv("CHANNEL_ID"))

handler = logging.FileHandler(filename='discord.log', encoding='utf-8', mode='w')
intents = discord.Intents.default()
intents.message_content = True
intents.members = True

bot = commands.Bot(command_prefix='!', intents=intents)

#Track how many landmines exist
active_landmines = 0

#Track user cooldowns: {user_id: timestamp_of_last_plant}
user_cooldowns = {}

#CD duration in seconds (10min)
COOLDOWN = 10 * 60

@bot.event
async def on_ready():
    print(f"We are ready to go in, {bot.user.name}")
    periodic_landmine_report.start()

@bot.event
async def on_message(message):
    global active_landmines

    #ignore bot own messages
    if message.author == bot.user:
        return
    
    #only operate in this channel 
    if message.channel.id != CHANNEL_ID:
        return
    
    #1 in 100 chance of triggering
    if random.randint(1, 100) == 1:
        try:
            duration = 10 * 60 #10min in secs
            await message.author.timeout(
                discord.utils.utcnow() + datetime.timedelta(seconds=duration),
                reason="Stepped on a landmine 💥"
            )
            active_landmines -= 1
            await message.channel.send(
                f"💥{message.author.mention} stepped on a landmine and is timed out for 10 minutes! ({active_landmines} landmine(s) remaining)"
            )
        except discord.Forbidden:
            await message.channel.send("I don't have permission to timeout members!")
        except Exception as e:
            await message.channel.send(f"Something went wrong: {e}")

    await bot.process_commands(message)
    
@bot.command(name="plantmine")
async def plant_mine(ctx):
    global active_landmines

    if ctx.channel.id != CHANNEL_ID:
        return await ctx.send("You can only plant mines in the designated channel!")
    
    now = time.time()
    user_id = ctx.author.id
    last_plant = user_cooldowns.get(user_id)

    #Check CD
    if last_plant and (now - last_plant) < COOLDOWN:
        remaining = COOLDOWN - (now - last_plant)
        minutes = int(remaining // 60)
        seconds = int(remaining % 60)
        return await ctx.send(
            f"⏳ {ctx.author.mention}, you must wait **{minutes}m {seconds}s** before planting another mine!"
        )
    
    active_landmines += 1
    user_cooldowns[user_id] = now
    await ctx.send(f"🌱 {ctx.author.mention} planted a new landmine... tread carefully! "
                   f"There are now **{active_landmines}** landmines in the channel...")

#Periodic report how many landmines every 30min
@tasks.loop(minutes=30)
async def periodic_landmine_report():
    channel = bot.get_channel(CHANNEL_ID)
    if channel and active_landmines > 0:
        await channel.send(f"💣There are currently **{active_landmines}** landmines hidden in this channel...")


bot.run(token, log_handler=handler, log_level=logging.DEBUG)