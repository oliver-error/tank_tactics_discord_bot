from PIL import Image, ImageDraw

class ImageHelper:
    def __init__(self, grid_dimensions):
        self.grid_dimensions = grid_dimensions
        width, height = grid_dimensions[0] * 210, grid_dimensions[1] * 210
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

    def export(self, path):
        self.image.save(path)

    def add_text(self):
        self.draw.text((145, 70), "Hello, Python!", fill="white")