from dataclasses import dataclass

@dataclass
class Game:
    channel_id: int
    kill_count: int
    host_ID: int
    join_period: bool
    grid_size: list
    default_font: str