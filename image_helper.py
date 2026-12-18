from PIL import Image, ImageDraw, ImageFont, ImageStat
from pathlib import Path
import json

class ImageHelper:
    def __init__(self, grid_dimensions):
        self.grid_dimensions = grid_dimensions
        width, height = grid_dimensions[0] * 210, grid_dimensions[1] * 210
        self.background_image = Image.open("background.png")
        self.background_image = self.background_image.resize((width, height))

        self.font_name = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
        self.fonts = json.loads(Path("fonts.json").read_text())
        self.image = Image.new("RGB", (width, height), color=(200, 200, 200))
        x = (self.image.width - width) // 2
        y = (self.image.height - height) // 2
        self.image.paste(self.background_image, (x, y))
        self.draw = ImageDraw.Draw(self.image)

        font = ImageFont.truetype(self.font_name, 35)
        for y in range(1, grid_dimensions[1] + 1):
            x_value = y * 210
            self.draw.line([(x_value, 0), (x_value, height)], 
                           fill=(0, 0, 0), 
                           width=10
                           )
            if (y - 1 == 0):
                self.draw.text((x_value - 200, 0), str(y - 1), fill=(0, 0, 0), font=font)
            else:
                self.draw.text((x_value - 200, 0), str(y - 1), fill=(0, 0, 0), font=font)

        for x in range(1, grid_dimensions[0] + 1):
            y_value = x * 210
            self.draw.line([(0, y_value), (height, y_value)], 
                           fill=(0, 0, 0), 
                           width=10
                           )
            if (not (x - 1 == 0)):
                self.draw.text((0, y_value - 200), str(x - 1), fill=(0, 0, 0), font=font)

    def reset_image(self, grid_dimensions = None):
        if (grid_dimensions == None):
            self.__init__(self.grid_dimensions)
        else:
            self.__init__(grid_dimensions)          

    def add_image(self, path, position):
        adjusted_pos = self.get_position(position)
        self.nation_image = Image.open(path)
        self.nation_image = self.nation_image.resize((200, 200))
        self.image.paste(self.nation_image, adjusted_pos[0])

    def get_position(self, position):
        x = position[0]
        y = position[1]
        left = 210 * x + (0 if x == 0 else 6)
        top = 210 * y + (0 if y == 0 else 6)
        right = left + 200
        bottom = top + 200
        
        return ((left, top), (right, bottom))
    
    def color_square(self, position, color):
        self.draw.rectangle(self.get_position(position), fill=color)

    def get_points_radius(self, center, radius):
        cx, cy = center
        r_squared = radius ** 2

        # Find every grid cell within the radius
        return [
            (x, y)
            for x in range(self.grid_dimensions[0])
            for y in range(self.grid_dimensions[1])
            if (x - cx) ** 2 + (y - cy) ** 2 <= r_squared
        ]

    def color_radius(self, center, radius):
        points = self.get_points_radius(center, radius)

        for point in points:
            self.color_square(point, (255, 208, 0))

    def add_players(self, nations, show_names=False):
        if (show_names):
            for nation in nations:
                self.add_image(nation.path, nation.position)
                position = self.get_position(nation.position)
                text_pos = (position[0][0], position[1][1] - 45)
                font = ImageFont.truetype(nation.font_name, 45)
                self.draw.text(text_pos, nation.name, fill=nation.name_color, font=font)
        else:
            for nation in nations:
                self.add_image(nation.path, nation.position)

    def export(self, path):
        self.image.save(path)