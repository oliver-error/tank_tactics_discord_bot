from dataclasses import dataclass

@dataclass
class Nation:
    path: str
    position: tuple
    ID: int
    name: str
    AP: int = 0
    health: int = 3
    range: int = 3