
from __future__ import annotations

import curses
from collections import deque

from .constants import (
    ColorPair,
    MESSAGE_LOG_HEIGHT,
    SYMBOL_ARMOR,
    SYMBOL_PLAYER,
    SYMBOL_POTION,
    SYMBOL_SCROLL,
    SYMBOL_WEAPON,
    TILE_DOOR,
    TILE_EMPTY,
    TILE_FLOOR,
    TILE_STAIRS_DOWN,
    TILE_WALL,
    ItemCategory,
)
from .dungeon import DungeonFloor
from .entities import Enemy, Player
from .items import Item


class MessageLog:
    def __init__(self, capacity: int = 50) -> None:
        self.messages: deque[tuple[str, int]] = deque(maxlen=capacity)

    def add(self, text: str, color_pair: int = ColorPair.MESSAGE) -> None:
        self.messages.append((text, color_pair))

    def recent(self, count: int) -> list[tuple[str, int]]:
        return list(self.messages)[-count:]


def render_game(
    stdscr: curses.window,
    dungeon: DungeonFloor,
    player: Player,
    enemies: list[Enemy],
    floor_items: list[Item],
    message_log: MessageLog,
) -> None:
    stdscr.erase()
    max_y, max_x = stdscr.getmaxyx()

    viewport_height = max_y - MESSAGE_LOG_HEIGHT - 1
    hud_x = max_x - 28 if max_x > 50 else 0
    map_draw_width = hud_x if hud_x > 0 else max_x

    cam_x, cam_y = _camera_offset(player, map_draw_width, viewport_height, dungeon)

    _draw_map(stdscr, dungeon, cam_x, cam_y, map_draw_width, viewport_height)
    _draw_items(stdscr, floor_items, cam_x, cam_y, map_draw_width, viewport_height)
    _draw_enemies(stdscr, enemies, cam_x, cam_y, map_draw_width, viewport_height)
    _draw_player(stdscr, player, cam_x, cam_y, map_draw_width, viewport_height)

    if hud_x > 0:
        _draw_hud(stdscr, player, hud_x, viewport_height)

    _draw_messages(stdscr, message_log, viewport_height, max_x)

    stdscr.noutrefresh()
    curses.doupdate()


def render_inventory(
    stdscr: curses.window,
    player: Player,
) -> int | None:
    """Shows inventory screen, returns index of selected item or None."""
    stdscr.erase()
    max_y, max_x = stdscr.getmaxyx()

    title = "=== INVENTORY ==="
    _safe_addstr(stdscr, 1, max(0, (max_x - len(title)) // 2), title, curses.color_pair(ColorPair.TITLE) | curses.A_BOLD)

    if player.equipment.weapon:
        weapon_text = f"  Weapon: {player.equipment.weapon.name} (+{player.equipment.weapon.value} ATK)"
        _safe_addstr(stdscr, 3, 2, weapon_text, curses.color_pair(ColorPair.ITEM_WEAPON))
    else:
        _safe_addstr(stdscr, 3, 2, "  Weapon: (none)", curses.color_pair(ColorPair.DEFAULT))

    if player.equipment.armor:
        armor_text = f"  Armor:  {player.equipment.armor.name} (+{player.equipment.armor.value} DEF)"
        _safe_addstr(stdscr, 4, 2, armor_text, curses.color_pair(ColorPair.ITEM_ARMOR))
    else:
        _safe_addstr(stdscr, 4, 2, "  Armor:  (none)", curses.color_pair(ColorPair.DEFAULT))

    _safe_addstr(stdscr, 6, 2, "Backpack:", curses.color_pair(ColorPair.HUD_LABEL) | curses.A_BOLD)

    if not player.inventory.items:
        _safe_addstr(stdscr, 7, 4, "(empty)", curses.color_pair(ColorPair.DEFAULT))
    else:
        for idx, item in enumerate(player.inventory.items):
            letter = chr(ord("a") + idx)
            color = _item_color(item)
            line = f"  {letter}) {item.description}"
            row = 7 + idx
            if row < max_y - 2:
                _safe_addstr(stdscr, row, 2, line, curses.color_pair(color))

    footer = "[a-j] Use/Equip | [ESC] Close"
    _safe_addstr(stdscr, max_y - 2, 2, footer, curses.color_pair(ColorPair.DEFAULT))

    stdscr.refresh()
    curses.raw()

    while True:
        key = stdscr.getch()
        if key == 27:  # ESC
            stdscr.nodelay(True)
            next_key = stdscr.getch()
            stdscr.nodelay(False)
            if next_key == -1:
                curses.cbreak()
                return None
        index = key - ord("a")
        if 0 <= index < len(player.inventory.items):
            curses.cbreak()
            return index


def render_help(stdscr: curses.window) -> None:
    stdscr.erase()
    max_y, max_x = stdscr.getmaxyx()

    title = "=== HELP ==="
    _safe_addstr(stdscr, 1, max(0, (max_x - len(title)) // 2), title, curses.color_pair(ColorPair.TITLE) | curses.A_BOLD)

    help_lines = [
        ("Movement", "Arrow keys / WASD"),
        ("Pick up item", "G"),
        ("Inventory", "I"),
        ("Descend stairs", "> (when on stairs)"),
        ("Help", "?"),
        ("Quit", "Q"),
        ("", ""),
        ("Combat", "Walk into enemies to attack"),
        ("", ""),
        ("Symbols", ""),
        ("  @ = You", ""),
        ("  . = Floor", "# = Wall"),
        ("  + = Door", "> = Stairs down"),
        ("  ! = Potion", "? = Scroll"),
        ("  / = Weapon", "[ = Armor"),
        ("  Letters = Enemies", ""),
    ]

    for idx, (left, right) in enumerate(help_lines):
        row = 3 + idx
        if row < max_y - 2:
            _safe_addstr(stdscr, row, 4, left, curses.color_pair(ColorPair.HUD_LABEL))
            if right:
                _safe_addstr(stdscr, row, 30, right, curses.color_pair(ColorPair.HUD_VALUE))

    _safe_addstr(stdscr, max_y - 2, 4, "Press any key to close...", curses.color_pair(ColorPair.DEFAULT))
    stdscr.refresh()
    stdscr.getch()


def render_game_over(stdscr: curses.window, player: Player) -> None:
    stdscr.erase()
    max_y, max_x = stdscr.getmaxyx()

    lines = [
        " _  _____ _     _     _____ ____  ",
        "| |/ /_ _| |   | |   | ____|  _ \\ ",
        "| ' / | || |   | |   |  _| | | | |",
        "| . \\ | || |___| |___| |___| |_| |",
        "|_|\\_\\___|_____|_____|_____|____/ ",
    ]

    start_y = max(0, max_y // 2 - 5)
    for idx, line in enumerate(lines):
        row = start_y + idx
        col = max(0, (max_x - len(line)) // 2)
        if row < max_y:
            _safe_addstr(stdscr, row, col, line, curses.color_pair(ColorPair.DAMAGE) | curses.A_BOLD)

    info = f"$ sudo survive --floor {player.floor} --level {player.level}"
    _safe_addstr(stdscr, start_y + 7, max(0, (max_x - len(info)) // 2), info, curses.color_pair(ColorPair.HUD_LABEL))

    error = "error: process terminated (signal: KILLED)"
    _safe_addstr(stdscr, start_y + 8, max(0, (max_x - len(error)) // 2), error, curses.color_pair(ColorPair.DAMAGE))

    prompt = "Press any key to exit..."
    _safe_addstr(stdscr, start_y + 11, max(0, (max_x - len(prompt)) // 2), prompt, curses.color_pair(ColorPair.DEFAULT))

    stdscr.refresh()
    stdscr.getch()


def render_title_screen(stdscr: curses.window) -> None:
    stdscr.erase()
    max_y, max_x = stdscr.getmaxyx()

    title_art = [
        " ____            _         ____                  _           ",
        "/ ___| _   _  __| | ___   / ___| _   _ _ ____  _(_)_   _____ ",
        "\\___ \\| | | |/ _` |/ _ \\  \\___ \\| | | | '__\\ \\/ / \\ \\ / / _ \\",
        " ___) | |_| | (_| | (_) |  ___) | |_| | |   \\  /| |\\ V /  __/",
        "|____/ \\__,_|\\__,_|\\___/  |____/ \\__,_|_|   /_/ |_| \\_/ \\___|",
    ]

    start_y = max(0, max_y // 2 - 6)
    for idx, line in enumerate(title_art):
        row = start_y + idx
        col = max(0, (max_x - len(line)) // 2)
        if row < max_y:
            _safe_addstr(stdscr, row, col, line, curses.color_pair(ColorPair.TITLE) | curses.A_BOLD)

    subtitle = "You don't have permission to die. Or do you?"
    _safe_addstr(stdscr, start_y + 7, max(0, (max_x - len(subtitle)) // 2), subtitle, curses.color_pair(ColorPair.DEFAULT))

    prompt = "Press any key to begin..."
    _safe_addstr(stdscr, start_y + 9, max(0, (max_x - len(prompt)) // 2), prompt, curses.color_pair(ColorPair.HUD_LABEL))

    stdscr.refresh()
    stdscr.getch()


def _camera_offset(
    player: Player,
    view_width: int,
    view_height: int,
    dungeon: DungeonFloor,
) -> tuple[int, int]:
    map_h = len(dungeon.tiles)
    map_w = len(dungeon.tiles[0]) if dungeon.tiles else 0

    cam_x = player.x - view_width // 2
    cam_y = player.y - view_height // 2

    cam_x = max(0, min(cam_x, map_w - view_width))
    cam_y = max(0, min(cam_y, map_h - view_height))

    return cam_x, cam_y


def _draw_map(
    stdscr: curses.window,
    dungeon: DungeonFloor,
    cam_x: int,
    cam_y: int,
    width: int,
    height: int,
) -> None:
    for screen_y in range(height):
        map_y = cam_y + screen_y
        if map_y < 0 or map_y >= len(dungeon.tiles):
            continue
        for screen_x in range(width):
            map_x = cam_x + screen_x
            if map_x < 0 or map_x >= len(dungeon.tiles[map_y]):
                continue

            tile = dungeon.tiles[map_y][map_x]
            char, color = _tile_appearance(tile)
            _safe_addstr(stdscr, screen_y, screen_x, char, curses.color_pair(color))


def _tile_appearance(tile: str) -> tuple[str, int]:
    if tile == TILE_WALL:
        return (TILE_WALL, ColorPair.WALL)
    if tile == TILE_FLOOR:
        return (TILE_FLOOR, ColorPair.FLOOR)
    if tile == TILE_DOOR:
        return (TILE_DOOR, ColorPair.DOOR)
    if tile == TILE_STAIRS_DOWN:
        return (TILE_STAIRS_DOWN, ColorPair.STAIRS)
    if tile == TILE_EMPTY:
        return (" ", ColorPair.DEFAULT)
    return (tile, ColorPair.DEFAULT)


def _draw_items(
    stdscr: curses.window,
    items: list[Item],
    cam_x: int,
    cam_y: int,
    width: int,
    height: int,
) -> None:
    for item in items:
        sx = item.x - cam_x
        sy = item.y - cam_y
        if 0 <= sx < width and 0 <= sy < height:
            color = _item_color(item)
            _safe_addstr(stdscr, sy, sx, item.symbol, curses.color_pair(color))


def _draw_enemies(
    stdscr: curses.window,
    enemies: list[Enemy],
    cam_x: int,
    cam_y: int,
    width: int,
    height: int,
) -> None:
    for enemy in enemies:
        if not enemy.is_alive:
            continue
        sx = enemy.x - cam_x
        sy = enemy.y - cam_y
        if 0 <= sx < width and 0 <= sy < height:
            color = ColorPair.BOSS if enemy.symbol in ("D", "W") else ColorPair.ENEMY
            _safe_addstr(stdscr, sy, sx, enemy.symbol, curses.color_pair(color) | curses.A_BOLD)


def _draw_player(
    stdscr: curses.window,
    player: Player,
    cam_x: int,
    cam_y: int,
    width: int,
    height: int,
) -> None:
    sx = player.x - cam_x
    sy = player.y - cam_y
    if 0 <= sx < width and 0 <= sy < height:
        _safe_addstr(stdscr, sy, sx, SYMBOL_PLAYER, curses.color_pair(ColorPair.PLAYER) | curses.A_BOLD)


def _draw_hud(
    stdscr: curses.window,
    player: Player,
    hud_x: int,
    viewport_height: int,
) -> None:
    col = hud_x + 1

    _safe_addstr(stdscr, 1, col, "SUDO SURVIVE", curses.color_pair(ColorPair.TITLE) | curses.A_BOLD)

    _safe_addstr(stdscr, 3, col, f"Floor: {player.floor}", curses.color_pair(ColorPair.HUD_LABEL))
    _safe_addstr(stdscr, 4, col, f"Level: {player.level}  XP: {player.xp}/{player.xp_to_next}", curses.color_pair(ColorPair.HUD_LABEL))

    hp_color = ColorPair.HEAL if player.hp > player.max_hp // 3 else ColorPair.DAMAGE
    _safe_addstr(stdscr, 6, col, "HP: ", curses.color_pair(ColorPair.HUD_LABEL))
    _safe_addstr(stdscr, 6, col + 4, f"{player.hp}/{player.max_hp}", curses.color_pair(hp_color))

    hp_bar_width = 20
    filled = max(0, int(hp_bar_width * player.hp / player.max_hp))
    bar = "#" * filled + "-" * (hp_bar_width - filled)
    _safe_addstr(stdscr, 7, col, f"[{bar}]", curses.color_pair(hp_color))

    _safe_addstr(stdscr, 9, col, f"ATK: {player.attack}", curses.color_pair(ColorPair.HUD_LABEL))
    _safe_addstr(stdscr, 10, col, f"DEF: {player.defense}", curses.color_pair(ColorPair.HUD_LABEL))

    _safe_addstr(stdscr, 12, col, "Equipment:", curses.color_pair(ColorPair.HUD_LABEL) | curses.A_BOLD)
    weapon_name = player.equipment.weapon.name if player.equipment.weapon else "(none)"
    armor_name = player.equipment.armor.name if player.equipment.armor else "(none)"
    _safe_addstr(stdscr, 13, col, f"  W: {weapon_name}", curses.color_pair(ColorPair.ITEM_WEAPON))
    _safe_addstr(stdscr, 14, col, f"  A: {armor_name}", curses.color_pair(ColorPair.ITEM_ARMOR))

    _safe_addstr(stdscr, 16, col, f"Items: {len(player.inventory.items)}/{player.inventory.capacity}", curses.color_pair(ColorPair.HUD_LABEL))

    _safe_addstr(stdscr, 18, col, "Controls:", curses.color_pair(ColorPair.HUD_LABEL) | curses.A_BOLD)
    controls = [
        "WASD/Arrows: Move",
        "G: Pick up",
        "I: Inventory",
        ">: Descend",
        "?: Help  Q: Quit",
    ]
    for idx, line in enumerate(controls):
        row = 19 + idx
        if row < viewport_height:
            _safe_addstr(stdscr, row, col, line, curses.color_pair(ColorPair.DEFAULT))


def _draw_messages(
    stdscr: curses.window,
    message_log: MessageLog,
    viewport_height: int,
    max_x: int,
) -> None:
    separator_y = viewport_height
    _safe_addstr(stdscr, separator_y, 0, "-" * max_x, curses.color_pair(ColorPair.DEFAULT))

    recent = message_log.recent(MESSAGE_LOG_HEIGHT)
    for idx, (text, color) in enumerate(recent):
        row = separator_y + 1 + idx
        _safe_addstr(stdscr, row, 1, text[:max_x - 2], curses.color_pair(color))


def _item_color(item: Item) -> int:
    if item.category == ItemCategory.POTION:
        return ColorPair.ITEM_POTION
    if item.category == ItemCategory.SCROLL:
        return ColorPair.ITEM_SCROLL
    if item.category == ItemCategory.WEAPON:
        return ColorPair.ITEM_WEAPON
    if item.category == ItemCategory.ARMOR:
        return ColorPair.ITEM_ARMOR
    return ColorPair.DEFAULT


def _safe_addstr(
    window: curses.window,
    y: int,
    x: int,
    text: str,
    attr: int = 0,
) -> None:
    max_y, max_x = window.getmaxyx()
    if y < 0 or y >= max_y or x < 0 or x >= max_x:
        return
    available = max_x - x
    if available <= 0:
        return
    try:
        window.addnstr(y, x, text, available, attr)
    except curses.error:
        pass
