
from __future__ import annotations

import curses
import random

from .combat import (
    enemy_attacks_player,
    equip_item,
    player_attacks_enemy,
    use_potion,
    use_scroll_of_fire,
)
from .constants import (
    ColorPair,
    KEY_DESCEND,
    KEY_DOWN,
    KEY_HELP,
    KEY_INVENTORY,
    KEY_LEFT,
    KEY_PICKUP,
    KEY_QUIT,
    KEY_RIGHT,
    KEY_UP,
    MAP_HEIGHT,
    MAP_WIDTH,
    MAX_ENEMIES_PER_FLOOR,
    MAX_ITEMS_PER_FLOOR,
    MIN_ENEMIES_PER_FLOOR,
    MIN_ITEMS_PER_FLOOR,
    TILE_DOOR,
    TILE_FLOOR,
    TILE_STAIRS_DOWN,
    ItemCategory,
    ScrollEffect,
)
from .dungeon import DungeonFloor, generate_floor, get_room_floor_positions
from .entities import (
    Enemy,
    Player,
    create_enemy_for_floor,
    get_enemy_at,
    move_enemy,
)
from .items import Item, create_item_for_floor, get_item_at
from .renderer import (
    MessageLog,
    render_game,
    render_game_over,
    render_help,
    render_inventory,
    render_title_screen,
)


class GameState:
    def __init__(self) -> None:
        self.dungeon: DungeonFloor = DungeonFloor()
        self.player: Player = Player(x=0, y=0)
        self.enemies: list[Enemy] = []
        self.floor_items: list[Item] = []
        self.message_log: MessageLog = MessageLog()
        self.running: bool = True
        self.current_floor: int = 1

    def initialize_floor(self, floor_number: int) -> None:
        self.current_floor = floor_number
        self.player.floor = floor_number
        self.dungeon = generate_floor(floor_number)
        self.enemies = _spawn_enemies(self.dungeon, floor_number)
        self.floor_items = _spawn_items(self.dungeon, floor_number)

        spawn_x, spawn_y = self.dungeon.spawn_position
        self.player.x = spawn_x
        self.player.y = spawn_y


def run_game(stdscr: curses.window) -> None:
    render_title_screen(stdscr)

    state = GameState()
    state.initialize_floor(1)
    state.message_log.add("Welcome to Sudo Survive! You don't have permission to die.", ColorPair.TITLE)
    state.message_log.add("Use WASD or arrow keys to move. ? for help.", ColorPair.DEFAULT)

    while state.running:
        render_game(
            stdscr,
            state.dungeon,
            state.player,
            state.enemies,
            state.floor_items,
            state.message_log,
        )

        key = stdscr.getch()
        _process_input(stdscr, state, key)

        if not state.player.is_alive:
            render_game_over(stdscr, state.player)
            state.running = False


def _process_input(stdscr: curses.window, state: GameState, key: int) -> None:
    if key in KEY_QUIT:
        state.running = False
        return

    if key in KEY_HELP:
        render_help(stdscr)
        return

    if key in KEY_INVENTORY:
        _handle_inventory(stdscr, state)
        return

    if key in KEY_PICKUP:
        _handle_pickup(state)
        _process_enemy_turns(state)
        return

    if key in KEY_DESCEND:
        _handle_descend(state)
        return

    direction = _key_to_direction(key)
    if direction is not None:
        _handle_movement(state, direction)
        _process_enemy_turns(state)


def _key_to_direction(key: int) -> tuple[int, int] | None:
    if key in KEY_UP:
        return (0, -1)
    if key in KEY_DOWN:
        return (0, 1)
    if key in KEY_LEFT:
        return (-1, 0)
    if key in KEY_RIGHT:
        return (1, 0)
    return None


def _handle_movement(state: GameState, direction: tuple[int, int]) -> None:
    dx, dy = direction
    new_x = state.player.x + dx
    new_y = state.player.y + dy

    if not _in_bounds(new_x, new_y):
        return

    enemy = get_enemy_at(state.enemies, new_x, new_y)
    if enemy is not None:
        _handle_player_attack(state, enemy)
        return

    tile = state.dungeon.tiles[new_y][new_x]
    if tile in (TILE_FLOOR, TILE_DOOR, TILE_STAIRS_DOWN):
        state.player.x = new_x
        state.player.y = new_y

        if tile == TILE_STAIRS_DOWN:
            state.message_log.add("You see stairs leading down. Press > to descend.", ColorPair.STAIRS)


def _handle_player_attack(state: GameState, enemy: Enemy) -> None:
    damage, died = player_attacks_enemy(state.player, enemy)
    state.message_log.add(
        f"You hit the {enemy.name} for {damage} damage!",
        ColorPair.DAMAGE,
    )
    if died:
        state.message_log.add(
            f"The {enemy.name} is defeated! (+{enemy.xp} XP)",
            ColorPair.HEAL,
        )
        leveled = state.player.gain_xp(enemy.xp)
        if leveled:
            state.message_log.add(
                f"LEVEL UP! You are now level {state.player.level}!",
                ColorPair.TITLE,
            )
        _remove_dead_enemies(state)


def _handle_pickup(state: GameState) -> None:
    item = get_item_at(state.floor_items, state.player.x, state.player.y)
    if item is None:
        state.message_log.add("Nothing to pick up here.", ColorPair.DEFAULT)
        return

    if state.player.inventory.is_full:
        state.message_log.add("Inventory is full!", ColorPair.DAMAGE)
        return

    state.floor_items.remove(item)
    state.player.inventory.add(item)
    state.message_log.add(f"Picked up {item.name}.", ColorPair.HEAL)


def _handle_descend(state: GameState) -> None:
    px, py = state.player.x, state.player.y
    if state.dungeon.tiles[py][px] != TILE_STAIRS_DOWN:
        state.message_log.add("There are no stairs here.", ColorPair.DEFAULT)
        return

    next_floor = state.current_floor + 1
    state.message_log.add(f"sudo descend --floor {next_floor}...", ColorPair.TITLE)
    state.initialize_floor(next_floor)
    state.message_log.add(f"Floor {next_floor}. Privilege escalation required.", ColorPair.TITLE)


def _handle_inventory(stdscr: curses.window, state: GameState) -> None:
    selected = render_inventory(stdscr, state.player)
    if selected is None:
        return

    item = state.player.inventory.remove(selected)
    if item is None:
        return

    if item.category == ItemCategory.POTION:
        healed = use_potion(state.player, item)
        state.message_log.add(f"You drink {item.name}. Healed {healed} HP.", ColorPair.HEAL)

    elif item.category == ItemCategory.WEAPON or item.category == ItemCategory.ARMOR:
        old_item = equip_item(state.player, item)
        state.message_log.add(f"Equipped {item.name}.", ColorPair.ITEM_WEAPON)
        if old_item is not None:
            state.player.inventory.add(old_item)
            state.message_log.add(f"Unequipped {old_item.name} (moved to backpack).", ColorPair.DEFAULT)

    elif item.category == ItemCategory.SCROLL:
        if item.scroll_effect == ScrollEffect.FIRE:
            results = use_scroll_of_fire(state.player, state.enemies, item)
            if results:
                for enemy_name, dmg, died in results:
                    state.message_log.add(f"Fire hits {enemy_name} for {dmg}!", ColorPair.DAMAGE)
                    if died:
                        state.message_log.add(f"{enemy_name} burns to ash!", ColorPair.HEAL)
                _remove_dead_enemies(state)
            else:
                state.message_log.add("The fire scroll fizzles... no enemies nearby.", ColorPair.DEFAULT)

        elif item.scroll_effect == ScrollEffect.WARP:
            _teleport_player(state)
            state.message_log.add("You teleport to a random location!", ColorPair.ITEM_SCROLL)


def _remove_dead_enemies(state: GameState) -> None:
    state.enemies = [e for e in state.enemies if e.is_alive]


def _teleport_player(state: GameState) -> None:
    walkable = [
        (x, y)
        for y, row in enumerate(state.dungeon.tiles)
        for x, tile in enumerate(row)
        if tile in (TILE_FLOOR, TILE_DOOR)
        and get_enemy_at(state.enemies, x, y) is None
    ]
    if walkable:
        state.player.x, state.player.y = random.choice(walkable)


def _process_enemy_turns(state: GameState) -> None:
    for enemy in state.enemies:
        if not enemy.is_alive:
            continue

        bump = move_enemy(enemy, state.player, state.dungeon.tiles, state.enemies)
        if bump is not None:
            damage = enemy_attacks_player(enemy, state.player)
            state.message_log.add(
                f"The {enemy.name} hits you for {damage} damage!",
                ColorPair.DAMAGE,
            )
            if not state.player.is_alive:
                state.message_log.add("Process terminated. You have been killed.", ColorPair.DAMAGE)
                return


def _spawn_enemies(dungeon: DungeonFloor, floor_number: int) -> list[Enemy]:
    enemies: list[Enemy] = []
    count = random.randint(MIN_ENEMIES_PER_FLOOR, MAX_ENEMIES_PER_FLOOR)

    occupied: set[tuple[int, int]] = {dungeon.spawn_position, dungeon.stairs_position}

    for room in dungeon.rooms[1:]:
        positions = get_room_floor_positions(room)
        available = [p for p in positions if p not in occupied]

        if not available:
            continue

        room_enemy_count = min(len(available), max(1, count // max(1, len(dungeon.rooms) - 1)))
        chosen = random.sample(available, min(room_enemy_count, len(available)))

        for x, y in chosen:
            if len(enemies) >= count:
                break
            enemy = create_enemy_for_floor(floor_number, x, y)
            enemies.append(enemy)
            occupied.add((x, y))

    return enemies


def _spawn_items(dungeon: DungeonFloor, floor_number: int) -> list[Item]:
    items: list[Item] = []
    count = random.randint(MIN_ITEMS_PER_FLOOR, MAX_ITEMS_PER_FLOOR)

    occupied: set[tuple[int, int]] = {dungeon.spawn_position, dungeon.stairs_position}

    for room in dungeon.rooms:
        positions = get_room_floor_positions(room)
        available = [p for p in positions if p not in occupied]

        if not available:
            continue

        room_item_count = min(len(available), max(1, count // max(1, len(dungeon.rooms))))
        chosen = random.sample(available, min(room_item_count, len(available)))

        for x, y in chosen:
            if len(items) >= count:
                break
            item = create_item_for_floor(floor_number, x, y)
            items.append(item)
            occupied.add((x, y))

    return items


def _in_bounds(x: int, y: int) -> bool:
    return 0 <= x < MAP_WIDTH and 0 <= y < MAP_HEIGHT
