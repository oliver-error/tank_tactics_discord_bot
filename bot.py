from discord.ext import commands, tasks

from datetime import time as datetime_time
from zoneinfo import ZoneInfo
from image_helper import ImageHelper
from nation import Nation
from game import Game
from PIL import Image, ImageStat
import discord
import pathlib
import asyncio
import json
import random
import uuid

path = pathlib.Path(r"/home/smoliv/Desktop/token.txt") # replace with your path
token = path.read_text()
fonts = json.loads(pathlib.Path("fonts.json").read_text())

nation_data_path = pathlib.Path("nation_data.json")
game_data_path = pathlib.Path("game_data.json")

raw_data = json.loads(game_data_path.read_text())
game_data = Game(**raw_data)

raw_nations = json.loads(nation_data_path.read_text())
nations = [Nation(**n) for n in raw_nations]

image_helper = ImageHelper(game_data.grid_size)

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
    global game_data, nations
    
    if (game_data.join_period):
        print(f"join period is still running, {len(nations)} nations have joined!")
        return

    for nation in nations:
        nation.AP += 1

    print(f"Daily AP granted to {len(nations)} nations!")

    if (game_data.channel_id != 0):
        image_helper.add_players(nations, True)
        
        image_helper.export("sent_images/map.png")
        file = discord.File("sent_images/map.png")

        channel = bot.get_channel(game_data.channel_id)
        await channel.send(f"Here is the map after today's events! @everyone", file=file)
        if (not game_data.kill_count == 0):
            await channel.send(f"{game_data.kill_count} nations fell today.")
        await channel.send(f"Daily AP granted to all {len(nations)} nations!")

        game_data.kill_count = 0

    nation_data_path.write_text(json.dumps(nations, default=vars, indent=4))
    game_data_path.write_text(json.dumps(game_data, default=vars, indent=4))


@daily_ap_grant.before_loop
async def before_daily_ap_grant():
    await bot.wait_until_ready()

@bot.event
async def on_message(message):
    global image_helper, game_data, nations, nation_data_path, fonts

    command = message.content.lower()
    if message.author == bot.user:
        return

    if message.guild is None:
        image_helper.reset_image()

        # helper actions
        if (command.startswith("!help")):
            send_str = pathlib.Path("legend.txt").read_text()
            await message.channel.send(send_str)

        elif (command.startswith("!startgame")):
            if not game_data.host_ID == None:
                await message.channel.send("game has already been started")
                return

            payload = command.removeprefix("!startGame ").strip()
            parts = [item.strip() for item in payload.split(",")]

            game_data.channel_id = int(parts[0])
            if len(parts) == 3:
                game_data.grid_size = [int(parts[1]), int(parts[2])] 
            
            if len(game_data.grid_size) != 2:
                image_helper = ImageHelper([15, 15])
                game_data.grid_size = [15, 15]
            else:
                image_helper = ImageHelper(game_data.grid_size)

            await message.channel.send("game has begun!")

            if game_data.channel_id != 0:
                image_helper.export("sent_images/map.png")
                file = discord.File("sent_images/map.png")
                channel = bot.get_channel(game_data.channel_id)
                await channel.send("the game has begun!", file=file)
                await channel.send("DM me !help to learn about all commands")
                game_data.join_period = True

            game_data.host_ID = message.author.id

            game_data_path.write_text(json.dumps(game_data, default=vars, indent=4))

        elif (command.startswith("!") and game_data.host_ID == None):
            await message.channel.send("game has not been started yet")
            return

        elif (command.startswith("!endjoinper")):
            if game_data.host_ID != message.author.id:
                await message.channel.send("you are not the host of the game")
                return
            
            game_data.join_period = False
            channel = bot.get_channel(game_data.channel_id)
            await channel.send("The period to join the game has finished, the game begins!")
            image_helper.add_players(nations, True)
            
            image_helper.export("sent_images/map.png")
            file = discord.File("sent_images/map.png")
            await channel.send("Here is the currrent map:", file=file)

            game_data_path.write_text(json.dumps(game_data, default=vars, indent=4))
            await message.channel.send("join period ended!")

        elif (command.startswith("!endgame")):
            if game_data.host_ID != message.author.id:
                await message.channel.send("you are not the host of the game")
                return
            nation_data_path.write_text(json.dumps([]))
            channel = bot.get_channel(game_data.channel_id)
            winners = [n.name for n in nations]
            if len(winners) == 1:
                await channel.send(f"the game has ended. the winner is {str(winners)[1:-1]}!")
            else:
                await channel.send(f"the game has ended. the winners are {str(winners)[1:-1]}!")

            game_data = Game(0, 0, None, False, [15, 15])

            nations.clear()

            nation_data_path.write_text(json.dumps(nations, default=vars, indent=4))
            game_data_path.write_text(json.dumps(game_data, default=vars, indent=4))
            await message.channel.send("game ended!")

        elif (command.startswith("!join")):
            if not game_data.join_period:
                await message.channel.send("the period to join has passed")
                return
        
            if (any(nation.ID == message.author.id for nation in nations)):
                await message.channel.send("you have been already created a nation")
                return
            
            if (len(message.attachments) > 1):
                await message.channel.send("more than one image is prohibited")
                return
            
            elif (len(message.attachments) == 0):
                await message.channel.send("add your nation image to your message")
                return
            
            attachment = message.attachments[0]

            size = attachment.size / (1024 * 1024)

            nation_name = command.removeprefix("!join ")

            if (size > 8):
                await message.channel.send("the filesize is too large, please reduce the size of your image")
                return

            if (not attachment.content_type and attachment.content_type.startswith("image/")):
                await message.channel.send("this is not an image, bro")
                return

            if (any(nation.name == nation_name for nation in nations)):
                await message.channel.send("this nation name is aready taken.")
                return
            
            if (len(nation_name) > 30):
                await message.channel.send("names over 30 chars aren't allowed")
                return

            nation_path = f"nation_images/{uuid.uuid4()}"
            await attachment.save(nation_path)
            try:
                with Image.open(nation_path) as img:
                    img = img.resize((200, 200))
                    img.save(f"{nation_path}.png")
            except:
                await message.channel.send("no clue how you got past basic detection but this is not an image")
                return

            stat = ImageStat.Stat(Image.open(nation_path).convert("RGB"))
            avg_color = tuple(round(c) for c in stat.mean)
            r, g, b = avg_color
            color = (0, 0, 0) if 0.299*r + 0.587*g + 0.114*b > 128 else (255, 255, 255)

            failed = True
            while failed:
                failed = False
                nation_position = (random.randint(0, game_data.grid_size[0] - 1), random.randint(0, game_data.grid_size[1] - 1))
                for nation in nations:
                    if nation.position == nation_position:
                        failed = True
                        break

            nations.append(Nation(nation_path, nation_position, message.author.id, nation_name, color, game_data.default_font))
            image_helper.add_players(nations, True)

            image_helper.export("sent_images/map.png")
            file = discord.File("sent_images/map.png")
            await message.channel.send("Welcome to the game!")
            await message.channel.send("Here is the map in its current state:", file=file)
            print(f"nation {nation_name} joined! there are now {len(nations)} nations.")
            nation_data_path.write_text(json.dumps(nations, default=vars, indent=4))

        elif (command.startswith("!changenamecolor")):
            if (not any(nation.ID == message.author.id for nation in nations)):
                await message.channel.send("you have not created a nation, run !addNation")
                return

            color_data = command.removeprefix("!changenamecolor ").strip().split(",")

            if (len(color_data) != 3):
                await message.channel.send("please provide a 3 integer RGB value.")
                return

            color = []
            for item in color_data:
                try:
                    color.append(int(item))
                except Exception as e:
                    await message.channel.send("something went wrong with the conversion, please put it in the format !changenamecolor r, g, b")
                    return
            color = tuple(color)

            nation = next((n for n in nations if n.ID == message.author.id), None)

            nation.name_color = color

            nation_data_path.write_text(json.dumps(nations, default=vars, indent=4))
            await message.channel.send(f"name color changed to {color_data}!")

        elif (command.startswith("!changename")):
            if (not any(nation.ID == message.author.id for nation in nations)):
                await message.channel.send("you have not created a nation, run !addNation")
                return

            nation_name = command.removeprefix("!changeName ")

            if (any(nation.name == nation_name for nation in nations)):
                await message.channel.send("this nation name is aready taken.")
                return
                        
            if (len(nation_name) > 30):
                await message.channel.send("names over 30 chars aren't allowed")
                return

            nation = next((n for n in nations if n.ID == message.author.id), None)

            nation.name = nation_name

            nation_data_path.write_text(json.dumps(nations, default=vars, indent=4))
            await message.channel.send(f"nation name changed to {nation_name}!")

        elif (command.startswith("!listfonts")):
            send_str = ""
            for font in fonts.keys():
                send_str += f"{font}\n"
            await message.channel.send(f"here are all fonts:\n{send_str}")

        elif (command.startswith("!changefont")):
            if (not any(nation.ID == message.author.id for nation in nations)):
                await message.channel.send("you have not created a nation, run !addNation")
                return
            
            target_font = command.removeprefix("!changefont ")

            try:
                font = fonts[target_font]
            except KeyError:
                await message.channel.send("this font does not exist, run !listfonts")
                return

            nation = next((n for n in nations if n.ID == message.author.id), None)

            nation.font_name = font
            nation_data_path.write_text(json.dumps(nations, default=vars, indent=4))
            await message.channel.send(f"changed font successfully to {target_font}!")

        elif (command.startswith("!rules")):
            await message.channel.send("rules: https://docs.google.com/presentation/d/1PGgPkk_rpWyN8VMRFu5Jn6UKue31fjpixosyH84MsTE/edit?usp=sharing")
            
        elif (command.startswith("!showrange")):
            if (not any(nation.ID == message.author.id for nation in nations)):
                await message.channel.send("you have not created a nation, run !addNation")
                return

            nation = next((n for n in nations if n.ID == message.author.id), None)
            image_helper.color_radius(nation.position, nation.range)
            image_helper.add_players(nations, True)

            image_helper.export("sent_images/map.png")
            file = discord.File("sent_images/map.png")
            await message.channel.send("Here is the updated map:", file=file)

        elif (command.startswith("!getinfo")):
            if (not any(nation.ID == message.author.id for nation in nations)):
                await message.channel.send("you have not created a nation, run !addNation")
                return

            nation = next((n for n in nations if n.ID == message.author.id), None)
            sent_message = f"position: {nation.position}\nnation name: {nation.name}\naction points: {nation.AP}\nhealth: {nation.health}\nrange: {nation.range}"
            await message.channel.send(sent_message)

        elif (command.startswith("!show")):
            image_helper.add_players(nations, True)
            image_helper.export("sent_images/map.png")
            file = discord.File("sent_images/map.png")
            await message.channel.send("Here is your file:", file=file)



        # actions
        elif (command.startswith("!move")):
            if (not any(nation.ID == message.author.id for nation in nations)):
                await message.channel.send("you have not created a nation, run !addNation")
                return

            nation = next((n for n in nations if n.ID == message.author.id), None)

            if nation.AP < 1:
                await message.channel.send("you do not have enough APs for this")
                return

            directions = command.removeprefix("!move").strip().split(",")
            if (len(directions) > nation.AP):
                await message.channel.send("you cannot move this far, you do not have suffcient APs")
                return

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

                x, y = nation.position
                target = (x + x_offset, y + y_offset)

                # check for board boundaries
                if not (0 <= target[0] < game_data.grid_size[0] and
                        0 <= target[1] < game_data.grid_size[1]):
                    await message.channel.send("you cannot move outside the board")
                    return

                # check for occupied positions
                if any(n.position == target for n in nations if n != nation):
                    await message.channel.send("this position is already occupied")
                    return

                # update
                nation.position = target
                nation.AP -= 1

            image_helper.add_players(nations, True)
            
            image_helper.export("sent_images/map.png")
            file = discord.File("sent_images/map.png")
            await message.channel.send("Here is the updated map:", file=file)
            nation_data_path.write_text(json.dumps(nations, default=vars, indent=4))

        elif(command.startswith("!giveap")):
            if (not any(nation.ID == message.author.id for nation in nations)):
                await message.channel.send("you have not created a nation, run !addNation")
                return

            nation = next((n for n in nations if n.ID == message.author.id), None)

            if nation.AP < 1:
                await message.channel.send("you do not have enough APs for this")
                return

            data = command.removeprefix("!giveap").strip()
            target = data.split(",")

            if len(target) != 2:
                await message.channel.send("this is a 2d grid, give cords in the format (0, 5)")
                return
            
            target = (int(target[0]), int(target[1]))

            if not target in image_helper.get_points_radius(nation.position, nation.range):
                await message.channel.send("this target is not in range")
                return
            
            if not any(n.position == target for n in nations if n != nation):
                await message.channel.send("this space does not have a player")
                return

            target_nation = next((n for n in nations if n.position == target), None)

            nation.AP -= 1

            target_nation.AP += 1

            await message.channel.send(f"you gave nation {target_nation.name} 1 AP!")
            nation_data_path.write_text(json.dumps(nations, default=vars, indent=4))

        elif(command.startswith("!attack")):
            if (not any(nation.ID == message.author.id for nation in nations)):
                await message.channel.send("you have not created a nation, run !addNation")
                return

            nation = next((n for n in nations if n.ID == message.author.id), None)

            if nation.AP < 1:
                await message.channel.send("you do not have enough APs for this")
                return

            data = command.removeprefix("!attack").strip()
            target = data.split(",")
            target = (int(target[0]), int(target[1]))

            if len(target) != 2:
                await message.channel.send("this is a 2d grid, give cords in the format (0, 5)")
                return

            if not target in image_helper.get_points_radius(nation.position, nation.range):
                print(image_helper.get_points_radius(nation.position, nation.range))
                print(target)
                await message.channel.send("this target is not in range")
                return
            
            if not any(n.position == target for n in nations if n != nation):
                await message.channel.send("this space does not have a player")
                return

            target_nation = next((n for n in nations if n.position == target), None)

            nation.AP -= 1
            target_nation.health -= 1

            if (target_nation.health == 0):
                await message.channel.send(f"you destroyed nation {target_nation.name}!")
                user = await bot.fetch_user(target_nation.ID)
                await user.send(f"your nation, {target_nation.name} was destroyed by nation {nation.name}")
                nations.remove(target_nation)
                game_data.kill_count += 1
            else:
                await message.channel.send(f"you attacked nation {target_nation.name}!")
                user = await bot.fetch_user(target_nation.ID)
                await user.send(f"your nation, {target_nation.name} was attacked by nation {nation.name}")
            nation_data_path.write_text(json.dumps(nations, default=vars, indent=4))
            game_data_path.write_text(json.dumps(game_data, default=vars, indent=4))

        elif(command.startswith("!extendrange")):
            if (not any(nation.ID == message.author.id for nation in nations)):
                await message.channel.send("you have not created a nation, run !addNation")
                return

            nation = next((n for n in nations if n.ID == message.author.id), None)

            if nation.AP < 2:
                await message.channel.send("you do not have enough APs for this")
                return

            nation.AP -= 2
            nation.range += 1

            await message.channel.send("you extended your range!")
            nation_data_path.write_text(json.dumps(nations, default=vars, indent=4))

        else:
            await message.channel.send("this is not a recognized command, check your spelling or run !help for commands")



bot.run(token)