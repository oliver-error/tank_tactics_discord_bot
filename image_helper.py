from PIL import Image, ImageDraw, ImageFont, ImageStat

class ImageHelper:
    def __init__(self, grid_dimensions):
        self.grid_dimensions = grid_dimensions
        width, height = grid_dimensions[0] * 210 - 6, grid_dimensions[1] * 210 - 6
        self.image = Image.new("RGB", (width, height), color=(200, 200, 200))
        self.draw = ImageDraw.Draw(self.image)

        for y in range(1, grid_dimensions[1] + 1):
            x_value = y * 210
            self.draw.line([(x_value, 0), (x_value, height)], fill=(0, 0, 0), width=10)

        for x in range(1, grid_dimensions[0] + 1):
            y_value = x * 210
            self.draw.line([(0, y_value), (height, y_value)], fill=(0, 0, 0), width=10)

    def reset_image(self, grid_dimensions = None):
        if (grid_dimensions == None):
            self.__init__(self.grid_dimensions)
        else:
            self.__init__(grid_dimensions)

    def add_image(self, path, position):
        adjusted_pos = (210 * position[0] + 6, 210 * position[1] + 6)
        overlay = Image.open(path)
        overlay = overlay.resize((200, 200))
        self.image.paste(overlay, adjusted_pos)

    def get_position(self, position):
        left = 210 * position[0] + 6
        top = 210 * position[1] + 6
        right = left + 200
        bottom = top + 200
        
        return ((left, top), (right, bottom))
    
    def color_square(self, position, color):
        self.draw.rectangle(self.get_position(position), fill=color)

    def add_players(self, nations, show_names=False):
        if (show_names):
            for nation in nations:
                self.add_image(nation["path"], nation["position"])
                position = self.get_position(nation["position"])
                text_pos = (position[0][0], position[1][1] - 30)
                font = ImageFont.truetype("arial.ttf", 30)
                self.draw.text(text_pos, nation["name"], fill=(0, 0, 0), font=font)
        else:
            for nation in nations:
                self.add_image(nation["path"], nation["position"])

    def export(self, path):
        self.image.save(path)

    def add_text(self):
        self.draw.text((145, 70), "Hello, Python!", fill="white")