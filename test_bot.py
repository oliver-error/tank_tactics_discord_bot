from discord.ext import commands
from image_helper import ImageHelper
import discord
import pathlib
import asyncio
import os

path = pathlib.Path(r"C:\Users\tyler\OneDrive\Documents\discordBotToken.txt") # replace with your path
token = path.read_text()
image_helper = ImageHelper([5, 5])

class Bot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        intents.members = True
        
        super().__init__(command_prefix="!", intents=intents)

    async def setup_hook(self):
        # This syncs your commands globally across all servers your bot is in
        # Note: Global sync can take up to an hour to propagate through Discord
        print("Syncing slash commands globally...")
        
        print("Sync completed!")

    async def on_ready(self):
        print(f"Logged in as {self.user} (ID: {self.user.id})")
        print("------")

bot = Bot()

@bot.event
async def on_message(message):
    if message.author == bot.user:
        return

    if message.guild is None:
        image_helper.reset_image()

        if (message.content.startswith("!show")):
            image_helper.export("sent_images/map.png")
            file = discord.File("sent_images/map.png")
            os.remove("sent_images/map.png")
            await message.channel.send("Here is your file:", file=file)

        elif (message.content.startswith("!addImage")):
            if len(message.attachments) > 1:
                await message.channel.send("more than one image is prohibited")
                return
            
            attachment = message.attachments[0]

            raw_coords = message.content.removeprefix("!addImage").strip()
            parts = raw_coords.split(",")

            if (not len(parts) == 2):
                await message.channel.send("since this is a 2d map, only provide 2 cords")
                return
            
            position = (int(parts[0].strip()), int(parts[1].strip()))

            # verify the attachment is an image
            if attachment.content_type and attachment.content_type.startswith("image/"):
                file_path = f"saved_images/{attachment.filename}"
                await attachment.save(file_path)
                image_helper.add_image(file_path, position)
            else:
                await message.channel.send("this is not an image, bro")
                return
            
            image_helper.export("sent_images/map.png")
            file = discord.File("sent_images/map.png")
            os.remove("sent_images/map.png")
            await message.channel.send("Here is your file:", file=file)



bot.run(token)