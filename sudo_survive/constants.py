

import curses
from enum import Enum, IntEnum

# --- Map Dimensions ---
MAP_WIDTH = 80
MAP_HEIGHT = 40
HUD_WIDTH = 30
VIEWPORT_WIDTH = MAP_WIDTH
VIEWPORT_HEIGHT = 24
MESSAGE_LOG_HEIGHT = 5

# --- Dungeon Generation ---
MIN_ROOM_SIZE = 5
MAX_ROOM_SIZE = 12
MAX_ROOMS = 15
MIN_ROOMS = 6

# --- Tile Symbols ---
TILE_FLOOR = "."
TILE_WALL = "#"
TILE_DOOR = "+"
TILE_STAIRS_DOWN = ">"
TILE_EMPTY = " "

# --- Entity Symbols ---
SYMBOL_PLAYER = "@"
SYMBOL_POTION = "!"
SYMBOL_SCROLL = "?"
SYMBOL_WEAPON = "/"
SYMBOL_ARMOR = "["


class ColorPair(IntEnum):
    DEFAULT = 1
    PLAYER = 2
    ENEMY = 3
    ITEM_POTION = 4
    ITEM_SCROLL = 5
    ITEM_WEAPON = 6
    ITEM_ARMOR = 7
    WALL = 8
    FLOOR = 9
    STAIRS = 10
    HUD_LABEL = 11
    HUD_VALUE = 12
    MESSAGE = 13
    DAMAGE = 14
    HEAL = 15
    TITLE = 16
    DOOR = 17
    BOSS = 18


def init_colors() -> None:
    curses.start_color()
    curses.use_default_colors()
    curses.init_pair(ColorPair.DEFAULT, curses.COLOR_WHITE, -1)
    curses.init_pair(ColorPair.PLAYER, curses.COLOR_YELLOW, -1)
    curses.init_pair(ColorPair.ENEMY, curses.COLOR_RED, -1)
    curses.init_pair(ColorPair.ITEM_POTION, curses.COLOR_GREEN, -1)
    curses.init_pair(ColorPair.ITEM_SCROLL, curses.COLOR_MAGENTA, -1)
    curses.init_pair(ColorPair.ITEM_WEAPON, curses.COLOR_CYAN, -1)
    curses.init_pair(ColorPair.ITEM_ARMOR, curses.COLOR_BLUE, -1)
    curses.init_pair(ColorPair.WALL, curses.COLOR_WHITE, -1)
    curses.init_pair(ColorPair.FLOOR, curses.COLOR_WHITE, -1)
    curses.init_pair(ColorPair.STAIRS, curses.COLOR_WHITE, curses.COLOR_BLUE)
    curses.init_pair(ColorPair.HUD_LABEL, curses.COLOR_CYAN, -1)
    curses.init_pair(ColorPair.HUD_VALUE, curses.COLOR_WHITE, -1)
    curses.init_pair(ColorPair.MESSAGE, curses.COLOR_WHITE, -1)
    curses.init_pair(ColorPair.DAMAGE, curses.COLOR_RED, -1)
    curses.init_pair(ColorPair.HEAL, curses.COLOR_GREEN, -1)
    curses.init_pair(ColorPair.TITLE, curses.COLOR_YELLOW, -1)
    curses.init_pair(ColorPair.DOOR, curses.COLOR_YELLOW, -1)
    curses.init_pair(ColorPair.BOSS, curses.COLOR_MAGENTA, -1)


# --- Player Base Stats ---
PLAYER_BASE_HP = 30
PLAYER_BASE_ATTACK = 5
PLAYER_BASE_DEFENSE = 2

# --- Enemy Definitions ---
# (name, symbol, hp, attack, defense, xp, min_floor)
ENEMY_TYPES: list[tuple[str, str, int, int, int, int, int]] = [
    ("Rat",      "r", 5,  2, 0, 3,  1),
    ("Goblin",   "G", 10, 4, 1, 8,  1),
    ("Skeleton", "S", 15, 6, 2, 15, 3),
    ("Orc",      "O", 20, 8, 3, 25, 3),
    ("Demon",    "D", 30, 12, 5, 50, 5),
    ("Dragon",   "W", 50, 16, 8, 100, 5),
]

# --- Enemy AI ---
ENEMY_CHASE_RADIUS = 8
ENEMY_WANDER_CHANCE = 0.3

# --- Item Definitions ---

class ItemCategory(Enum):
    POTION = "potion"
    WEAPON = "weapon"
    ARMOR = "armor"
    SCROLL = "scroll"


class ScrollEffect(Enum):
    FIRE = "fire"
    WARP = "warp"


# (name, category, symbol, value, min_floor, scroll_effect)
# value = heal amount for potions, attack bonus for weapons,
#         defense bonus for armor, damage for scrolls
ITEM_TYPES: list[tuple[str, ItemCategory, str, int, int, ScrollEffect | None]] = [
    ("Minor Potion",   ItemCategory.POTION, SYMBOL_POTION, 10, 1, None),
    ("Major Potion",   ItemCategory.POTION, SYMBOL_POTION, 25, 3, None),
    ("Dagger",         ItemCategory.WEAPON, SYMBOL_WEAPON, 2,  1, None),
    ("Sword",          ItemCategory.WEAPON, SYMBOL_WEAPON, 5,  2, None),
    ("Battleaxe",      ItemCategory.WEAPON, SYMBOL_WEAPON, 9,  4, None),
    ("Leather Armor",  ItemCategory.ARMOR,  SYMBOL_ARMOR,  2,  1, None),
    ("Chain Mail",     ItemCategory.ARMOR,  SYMBOL_ARMOR,  4,  3, None),
    ("Plate Armor",    ItemCategory.ARMOR,  SYMBOL_ARMOR,  7,  5, None),
    ("Scroll of Fire", ItemCategory.SCROLL, SYMBOL_SCROLL, 15, 2, ScrollEffect.FIRE),
    ("Scroll of Warp", ItemCategory.SCROLL, SYMBOL_SCROLL, 0,  1, ScrollEffect.WARP),
]

FIREBALL_RADIUS = 3

# --- Items Per Floor ---
MIN_ITEMS_PER_FLOOR = 2
MAX_ITEMS_PER_FLOOR = 5
MIN_ENEMIES_PER_FLOOR = 3
MAX_ENEMIES_PER_FLOOR = 8

# --- Leveling ---
XP_PER_LEVEL = 30
HP_PER_LEVEL = 8
ATTACK_PER_LEVEL = 1
DEFENSE_PER_LEVEL = 1

# --- Damage Formula ---
MIN_DAMAGE = 1
DAMAGE_RANDOM_RANGE = 3

# --- Directions ---
DIRECTIONS: dict[str, tuple[int, int]] = {
    "up": (0, -1),
    "down": (0, 1),
    "left": (-1, 0),
    "right": (1, 0),
}

# --- Input Keys ---
KEY_UP = {curses.KEY_UP, ord("w"), ord("W")}
KEY_DOWN = {curses.KEY_DOWN, ord("s"), ord("S")}
KEY_LEFT = {curses.KEY_LEFT, ord("a"), ord("A")}
KEY_RIGHT = {curses.KEY_RIGHT, ord("d"), ord("D")}
KEY_PICKUP = {ord("g"), ord("G")}
KEY_INVENTORY = {ord("i"), ord("I")}
KEY_DESCEND = {ord(">")}
KEY_QUIT = {ord("q"), ord("Q")}
KEY_HELP = {ord("?")}
