from discord.ext import commands, tasks

from datetime import time as datetime_time
from zoneinfo import ZoneInfo
from image_helper import ImageHelper
import discord
import pathlib
import asyncio
import random

path = pathlib.Path(r"C:\Users\tyler\OneDrive\Documents\discordBotToken.txt") # replace with your path
token = path.read_text()
image_helper = ImageHelper([15, 15])
channel_id = 0
kill_count = 0
host_ID = None
join_period = False
grid_size = [15, 15]
nations = [] # format is a list of dicts formatted like so: {"path": nation_path, "user ID": player_id, "position": nation_position, "name": nation_name, "AP": 0, "health": 3, "range": 1}

class Bot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        intents.members = True
        
        super().__init__(command_prefix="!", intents=intents)

    async def setup_hook(self):
        # This syncs your commands globally across all servers your bot is in
        # Note: Global sync can take up to an hour to propagate through Discord
        pass

    async def on_ready(self):
        if not daily_ap_grant.is_running():
            daily_ap_grant.start()
        print(f"Logged in as {self.user} (ID: {self.user.id})")
        print("------")

bot = Bot()

# Daily AP regeneration at 17:00 Pacific time
@tasks.loop(time=datetime_time(
    hour=17,
    minute=0,
    tzinfo=ZoneInfo("America/Los_Angeles") # change to your timezone if applicable
))
async def daily_ap_grant():
    global channel_id, join_period
    if (join_period):
        print(f"join period is still running, {len(nations)} nations have joined!")
        return

    for nation in nations:
        nation["AP"] += 1

    print(f"Daily AP granted to {len(nations)} nations!")

    if (channel_id != 0):
        image_helper.add_players(nations, True)
        
        image_helper.export("sent_images/map.png")
        file = discord.File("sent_images/map.png")

        channel = bot.get_channel(channel_id)
        await channel.send(f"Here is the map after today's events! @everyone", file=file)
        if (not kill_count == 0):
            await channel.send(f"{kill_count} nations fell today.")
        await channel.send(f"Daily AP granted to all {len(nations)} nations!")

        kill_count = 0


@daily_ap_grant.before_loop
async def before_daily_ap_grant():
    await bot.wait_until_ready()

@bot.event
async def on_message(message):
    global image_helper, host_ID, nations, grid_size, channel_id, join_period
    if message.author == bot.user:
        return

    if message.guild is None:
        image_helper.reset_image()

        # helper actions
        if (message.content.startswith("!help")):
            send_str = "commmands:\n!startGame - starts the game, call with !startGame announcment channel id, grid x, grid y (all but channel ID optional)\n"
            send_str += "!join - adds yourself to the game (nation image must be added as an attachment), call with !join nation name (nation name and nation image required)\n"
            send_str += "!endJoinPer - stops pepole from joining and starts the auto AP gain (game must be started), call with !endJoinPer (you must be host)\n"
            send_str += "!showRange - highlights your range (requires you to be in the game), call with !showRange\n"
            send_str += "!show - shows the current map (the game to be started), call with !show\n"
            send_str += "!getInfo - gets all info from your nation (requires you to be in the game), call with !getInfo\n"
            send_str += "!move - moves to a tile adjacent to your current position (1 AP) (requires you to be in the game), call with !move direction, direction [directon must be up down left or right, you can add as many or few directions seprated by commas]\n"
            send_str += "!giveAP - gives one AP to specified position within range (1 AP) (requires you to be in the game), call with !giveAP position [position must be x, y]\n"
            send_str += "!attack - damages one nation within range (1 AP) (requires you to be in the game), call with !attack position [position must be x, y]\n"
            send_str += "!extendRange - extends your range by 1 (2 AP) (requires you to be in the game), call with !extendRange\n"
            await message.channel.send(send_str)

        elif (message.content.startswith("!startGame")):
            if not host_ID == None:
                await message.channel.send("game has already been started")
                return
            
            host_ID = message.author.id

            payload = message.content.removeprefix("!startGame ").strip()
            parts = [item.strip() for item in payload.split(",")]

            channel_id = int(parts[0])
            if len(parts) == 3:
                grid_size = [int(parts[1]), int(parts[2])] 
            
            if len(grid_size) != 2:
                image_helper = ImageHelper([15, 15])
                grid_size = [15, 15]
            else:
                image_helper = ImageHelper(grid_size)

            await message.channel.send("game has begun!")

            if channel_id != 0:
                image_helper.export("sent_images/map.png")
                file = discord.File("sent_images/map.png")
                channel = bot.get_channel(channel_id)
                await channel.send("the game has begun!", file=file)
                await channel.send("DM me !help to learn about all commands")
                join_period = True

        elif (message.content.startswith("!") and host_ID == None):
            await message.channel.send("game has not been started yet")
            return

        elif (message.content.startswith("!endJoinPer")):
            if host_ID != message.author.id:
                await message.channel.send("you are not the host of the game")
                return
            
            join_period = False
            channel = bot.get_channel(channel_id)
            await channel.send("the period to join the game has finished, the game begins!")

        elif (message.content.startswith("!join")):
            if not join_period:
                await message.channel.send("the period to join has passed")
                return
        
            if (any(nation["user ID"] == message.author.id for nation in nations)):
                await message.channel.send("you have been already created a nation")
                return
            
            if (len(message.attachments) > 1):
                await message.channel.send("more than one image is prohibited")
                return
            
            elif (len(message.attachments) == 0):
                await message.channel.send("add your nation image to your message")
                return
            
            attachment = message.attachments[0]

            nation_name = message.content.removeprefix("!join ")

            if (not attachment.content_type and attachment.content_type.startswith("image/")):
                await message.channel.send("this is not an image, bro")
                return

            if (any(nation["name"] == nation_name for nation in nations)):
                await message.channel.send("this nation name is aready taken.")
                return
            
            if (len(nation_name) > 30):
                await message.channel.send("names over 30 chars aren't allowed")
                return
            
            chars = r'./\|!:~?<>"'

            if (any(c in nation_name for c in chars)):
                await message.channel.send("your nation name includes formatting charecters, you either are trying to brick my PC or are using punctuation (., ?, !, or :)")
                return
            
            nation_path = f"nation_images/{nation_name}.png"
            await attachment.save(nation_path)

            failed = True
            while failed:
                failed = False
                nation_position = (random.randint(0, grid_size[0] - 1), random.randint(0, grid_size[1] - 1))
                for nation in nations:
                    if nation["position"] == nation_position:
                        failed = True
                        break

            nations.append({"path": nation_path, "position": nation_position, "user ID": message.author.id, "name": nation_name, "AP": 0, "health": 3, "range": 3})
            image_helper.add_players(nations, True)

            image_helper.export("sent_images/map.png")
            file = discord.File("sent_images/map.png")
            await message.channel.send("Here is your file:", file=file)

        elif (message.content.startswith("!showRange")):
            if (not any(nation["user ID"] == message.author.id for nation in nations)):
                await message.channel.send("you have not created a nation, run !addNation")
                return

            nation = next((n for n in nations if n["user ID"] == message.author.id), None)
            image_helper.color_radius(nation["position"], nation["range"])
            image_helper.add_players(nations, True)

            image_helper.export("sent_images/map.png")
            file = discord.File("sent_images/map.png")
            await message.channel.send("Here is the updated map:", file=file)

        elif (message.content.startswith("!getInfo")):
            if (not any(nation["user ID"] == message.author.id for nation in nations)):
                await message.channel.send("you have not created a nation, run !addNation")
                return

            nation = next((n for n in nations if n["user ID"] == message.author.id), None)
            sent_message = f"position: {nation["position"]}\nnation name: {nation["name"]}\naction points: {nation["AP"]}\nhealth: {nation["health"]}\nrange: {nation["range"]}"
            await message.channel.send(sent_message)

        elif (message.content.startswith("!show")):
            image_helper.add_players(nations, True)
            image_helper.export("sent_images/map.png")
            file = discord.File("sent_images/map.png")
            await message.channel.send("Here is your file:", file=file)



        # actions
        elif (message.content.startswith("!move")):
            if (not any(nation["user ID"] == message.author.id for nation in nations)):
                await message.channel.send("you have not created a nation, run !addNation")
                return

            nation = next((n for n in nations if n["user ID"] == message.author.id), None)

            if nation["AP"] < 1:
                await message.channel.send("you do not have enough APs for this")
                return

            directions = message.content.removeprefix("!move").strip().split(",")
            if (len(directions) > nation["AP"]):
                await message.channel.send("you cannot move this far, you do not have suffcient APs")
                return
            
            nation["AP"] -= len(directions)

            for direction in directions:
                direction = direction.strip().lower()

                x_offset = 0
                y_offset = 0

                if direction == "up":
                    y_offset = -1
                elif direction == "right":
                    x_offset = 1
                elif direction == "left":
                    x_offset = -1
                elif direction == "down":
                    y_offset = 1
                else:
                    await message.channel.send(f"Invalid direction: {direction}")
                    return

                x, y = nation["position"]
                target = (x + x_offset, y + y_offset)

                # check for board boundaries
                if not (0 <= target[0] < grid_size[0] and
                        0 <= target[1] < grid_size[1]):
                    await message.channel.send("you cannot move outside the board")
                    return

                # check for occupied positions
                if any(n["position"] == target for n in nations if n != nation):
                    await message.channel.send("this position is already occupied")
                    return

                # update
                nation["position"] = target

            image_helper.add_players(nations, True)
            
            image_helper.export("sent_images/map.png")
            file = discord.File("sent_images/map.png")
            await message.channel.send("Here is the updated map:", file=file)

        elif(message.content.startswith("!giveAP")):
            if (not any(nation["user ID"] == message.author.id for nation in nations)):
                await message.channel.send("you have not created a nation, run !addNation")
                return

            nation = next((n for n in nations if n["user ID"] == message.author.id), None)

            if nation["AP"] < 1:
                await message.channel.send("you do not have enough APs for this")
                return

            data = message.content.removeprefix("!giveAP").strip()
            target = data.split(",")
            target = (int(target[0]), int(target[1]))

            if len(target) != 2:
                await message.channel.send("this is a 2d grid, give cords in the format (0, 5)")
                return

            if not target in image_helper.get_points_radius(nation["position"], nation["range"]):
                await message.channel.send("this target is not in range")
                return
            
            if not any(n["position"] == target for n in nations if n != nation):
                await message.channel.send("this space does not have a player")
                return

            target_nation = next((n for n in nations if n["position"] == target), None)

            nation["AP"] -= 1

            target_nation["AP"] += 1

            await message.channel.send(f"you gave nation {target_nation["name"]} 1 AP!")

        elif(message.content.startswith("!attack")):
            if (not any(nation["user ID"] == message.author.id for nation in nations)):
                await message.channel.send("you have not created a nation, run !addNation")
                return

            nation = next((n for n in nations if n["user ID"] == message.author.id), None)

            if nation["AP"] < 1:
                await message.channel.send("you do not have enough APs for this")
                return

            data = message.content.removeprefix("!attack").strip()
            target = data.split(",")
            target = (int(target[0]), int(target[1]))

            if len(target) != 2:
                await message.channel.send("this is a 2d grid, give cords in the format (0, 5)")
                return

            if not target in image_helper.get_points_radius(nation["position"], nation["range"]):
                print(image_helper.get_points_radius(nation["position"], nation["range"]))
                print(target)
                await message.channel.send("this target is not in range")
                return
            
            if not any(n["position"] == target for n in nations if n != nation):
                await message.channel.send("this space does not have a player")
                return

            target_nation = next((n for n in nations if n["position"] == target), None)

            nation["AP"] -= 1
            target_nation["health"] -= 1

            if (target_nation["health"] == 0):
                await message.channel.send(f"you destroyed nation {target_nation["name"]}!")
                user = await bot.fetch_user(target_nation["user ID"])
                await user.send(f"your nation, {target_nation["name"]} was destroyed by nation {nation["name"]}")
                nations.remove(target_nation)
                kill_count += 1
            else:
                await message.channel.send(f"you attacked nation {target_nation["name"]}!")
                user = await bot.fetch_user(target_nation["user ID"])
                await user.send(f"your nation, {target_nation["name"]} was attacked by nation {nation["name"]}")

        elif(message.content.startswith("!extendRange")):
            if (not any(nation["user ID"] == message.author.id for nation in nations)):
                await message.channel.send("you have not created a nation, run !addNation")
                return

            nation = next((n for n in nations if n["user ID"] == message.author.id), None)

            if nation["AP"] < 2:
                await message.channel.send("you do not have enough APs for this")
                return

            nation["AP"] -= 2
            nation["range"] += 1

            await message.channel.send("you extended your range!")



bot.run(token)