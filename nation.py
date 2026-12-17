from dataclasses import dataclass

@dataclass
class Nation:
    path: str
    position: tuple
    ID: int
    name: str
    name_color: tuple
    font_name: str
    AP: int = 0
    health: int = 3
    range: int = 3

    def __post_init__(self):
        self.position = tuple(self.position)
        self.name_color = tuple(self.name_color)
