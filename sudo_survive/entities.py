
from __future__ import annotations

import random
from dataclasses import dataclass, field

from .constants import (
    ATTACK_PER_LEVEL,
    DEFENSE_PER_LEVEL,
    ENEMY_CHASE_RADIUS,
    ENEMY_TYPES,
    ENEMY_WANDER_CHANCE,
    HP_PER_LEVEL,
    MAP_HEIGHT,
    MAP_WIDTH,
    PLAYER_BASE_ATTACK,
    PLAYER_BASE_DEFENSE,
    PLAYER_BASE_HP,
    SYMBOL_PLAYER,
    TILE_FLOOR,
    TILE_DOOR,
    TILE_STAIRS_DOWN,
    XP_PER_LEVEL,
)
from .items import Equipment, Inventory


@dataclass
class Player:
    x: int
    y: int
    max_hp: int = PLAYER_BASE_HP
    hp: int = PLAYER_BASE_HP
    base_attack: int = PLAYER_BASE_ATTACK
    base_defense: int = PLAYER_BASE_DEFENSE
    symbol: str = SYMBOL_PLAYER
    inventory: Inventory = field(default_factory=Inventory)
    equipment: Equipment = field(default_factory=Equipment)
    floor: int = 1
    level: int = 1
    xp: int = 0
    xp_to_next: int = XP_PER_LEVEL

    @property
    def attack(self) -> int:
        return self.base_attack + self.equipment.attack_bonus

    @property
    def defense(self) -> int:
        return self.base_defense + self.equipment.defense_bonus

    @property
    def is_alive(self) -> bool:
        return self.hp > 0

    def heal(self, amount: int) -> int:
        before = self.hp
        self.hp = min(self.max_hp, self.hp + amount)
        return self.hp - before

    def take_damage(self, amount: int) -> int:
        actual = max(0, amount)
        self.hp -= actual
        return actual

    def gain_xp(self, amount: int) -> bool:
        """Returns True if the player leveled up."""
        self.xp += amount
        if self.xp >= self.xp_to_next:
            self._level_up()
            return True
        return False

    def _level_up(self) -> None:
        self.xp -= self.xp_to_next
        self.level += 1
        self.xp_to_next = int(XP_PER_LEVEL * (1.3 ** (self.level - 1)))
        self.max_hp += HP_PER_LEVEL
        self.hp += HP_PER_LEVEL
        self.base_attack += ATTACK_PER_LEVEL
        self.base_defense += DEFENSE_PER_LEVEL


@dataclass
class Enemy:
    name: str
    symbol: str
    x: int
    y: int
    max_hp: int
    hp: int
    attack: int
    defense: int
    xp: int

    @property
    def is_alive(self) -> bool:
        return self.hp > 0

    def take_damage(self, amount: int) -> int:
        actual = max(0, amount)
        self.hp -= actual
        return actual


def create_enemy_for_floor(floor_number: int, x: int, y: int) -> Enemy:
    eligible = [
        (name, sym, hp, atk, dfn, xp)
        for name, sym, hp, atk, dfn, xp, min_floor in ENEMY_TYPES
        if min_floor <= floor_number
    ]

    if not eligible:
        first = ENEMY_TYPES[0]
        eligible = [(first[0], first[1], first[2], first[3], first[4], first[5])]

    name, sym, hp, atk, dfn, xp = random.choice(eligible)

    floor_scaling = 1.0 + (floor_number - 1) * 0.1
    scaled_hp = int(hp * floor_scaling)
    scaled_atk = int(atk * floor_scaling)

    return Enemy(
        name=name,
        symbol=sym,
        x=x,
        y=y,
        max_hp=scaled_hp,
        hp=scaled_hp,
        attack=scaled_atk,
        defense=dfn,
        xp=xp,
    )


def move_enemy(
    enemy: Enemy,
    player: Player,
    tiles: list[list[str]],
    enemies: list[Enemy],
) -> tuple[int, int] | None:
    """Returns (dx, dy) if the enemy wants to bump-attack the player, else None."""
    dist = _distance(enemy.x, enemy.y, player.x, player.y)

    if dist <= ENEMY_CHASE_RADIUS:
        return _chase_step(enemy, player, tiles, enemies)

    if random.random() < ENEMY_WANDER_CHANCE:
        return _wander_step(enemy, player, tiles, enemies)

    return None


def _distance(x1: int, y1: int, x2: int, y2: int) -> float:
    return ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** 0.5


def _chase_step(
    enemy: Enemy,
    player: Player,
    tiles: list[list[str]],
    enemies: list[Enemy],
) -> tuple[int, int] | None:
    dx = _sign(player.x - enemy.x)
    dy = _sign(player.y - enemy.y)

    candidates = []
    if dx != 0 and dy != 0:
        candidates = [(dx, dy), (dx, 0), (0, dy)]
    elif dx != 0:
        candidates = [(dx, 0), (dx, 1), (dx, -1)]
    else:
        candidates = [(0, dy), (1, dy), (-1, dy)]

    for cdx, cdy in candidates:
        nx, ny = enemy.x + cdx, enemy.y + cdy
        if nx == player.x and ny == player.y:
            return (cdx, cdy)
        if _can_walk(nx, ny, tiles, enemies, player):
            enemy.x = nx
            enemy.y = ny
            return None

    return None


def _wander_step(
    enemy: Enemy,
    player: Player,
    tiles: list[list[str]],
    enemies: list[Enemy],
) -> None:
    directions = [(0, -1), (0, 1), (-1, 0), (1, 0)]
    random.shuffle(directions)

    for dx, dy in directions:
        nx, ny = enemy.x + dx, enemy.y + dy
        if nx == player.x and ny == player.y:
            continue
        if _can_walk(nx, ny, tiles, enemies, player):
            enemy.x = nx
            enemy.y = ny
            return None
    return None


def _can_walk(
    x: int,
    y: int,
    tiles: list[list[str]],
    enemies: list[Enemy],
    player: Player,
) -> bool:
    if x < 0 or x >= MAP_WIDTH or y < 0 or y >= MAP_HEIGHT:
        return False
    tile = tiles[y][x]
    if tile not in (TILE_FLOOR, TILE_DOOR, TILE_STAIRS_DOWN):
        return False
    if x == player.x and y == player.y:
        return False
    for enemy in enemies:
        if enemy.is_alive and enemy.x == x and enemy.y == y:
            return False
    return True


def get_enemy_at(enemies: list[Enemy], x: int, y: int) -> Enemy | None:
    for enemy in enemies:
        if enemy.is_alive and enemy.x == x and enemy.y == y:
            return enemy
    return None


def _sign(n: int) -> int:
    if n > 0:
        return 1
    if n < 0:
        return -1
    return 0
