from __future__ import annotations

import random
from dataclasses import dataclass, field

from .constants import (
    MAP_HEIGHT,
    MAP_WIDTH,
    MAX_ROOM_SIZE,
    MAX_ROOMS,
    MIN_ROOM_SIZE,
    MIN_ROOMS,
    TILE_DOOR,
    TILE_EMPTY,
    TILE_FLOOR,
    TILE_STAIRS_DOWN,
    TILE_WALL,
)


@dataclass
class Room:
    x: int
    y: int
    width: int
    height: int

    @property
    def center(self) -> tuple[int, int]:
        return (self.x + self.width // 2, self.y + self.height // 2)

    @property
    def x2(self) -> int:
        return self.x + self.width

    @property
    def y2(self) -> int:
        return self.y + self.height

    def intersects(self, other: Room, padding: int = 1) -> bool:
        return (
            self.x - padding < other.x2
            and self.x2 + padding > other.x
            and self.y - padding < other.y2
            and self.y2 + padding > other.y
        )


@dataclass
class DungeonFloor:
    tiles: list[list[str]] = field(default_factory=list)
    rooms: list[Room] = field(default_factory=list)
    stairs_position: tuple[int, int] = (0, 0)
    spawn_position: tuple[int, int] = (0, 0)


MAX_GENERATION_ATTEMPTS = 20


def generate_floor(floor_number: int) -> DungeonFloor:
    for _ in range(MAX_GENERATION_ATTEMPTS):
        dungeon = _try_generate_floor()
        if len(dungeon.rooms) >= 2:
            return dungeon

    return _try_generate_floor()


def _try_generate_floor() -> DungeonFloor:
    tiles = [[TILE_EMPTY for _ in range(MAP_WIDTH)] for _ in range(MAP_HEIGHT)]
    rooms: list[Room] = []

    target_room_count = random.randint(MIN_ROOMS, MAX_ROOMS)

    for _ in range(target_room_count * 10):
        if len(rooms) >= target_room_count:
            break

        width = random.randint(MIN_ROOM_SIZE, MAX_ROOM_SIZE)
        height = random.randint(MIN_ROOM_SIZE, MAX_ROOM_SIZE)
        x = random.randint(1, MAP_WIDTH - width - 1)
        y = random.randint(1, MAP_HEIGHT - height - 1)

        candidate = Room(x, y, width, height)

        if not _room_collides(candidate, rooms):
            _carve_room(tiles, candidate)
            rooms.append(candidate)

    for i in range(1, len(rooms)):
        _carve_corridor(tiles, rooms[i - 1].center, rooms[i].center)

    _place_walls(tiles)
    _place_doors(tiles, rooms)

    dungeon = DungeonFloor(tiles=tiles, rooms=rooms)

    if len(rooms) >= 2:
        dungeon.spawn_position = rooms[0].center
        stairs_room = rooms[-1]
        dungeon.stairs_position = stairs_room.center
        sx, sy = stairs_room.center
        tiles[sy][sx] = TILE_STAIRS_DOWN
    elif len(rooms) == 1:
        dungeon.spawn_position = rooms[0].center
        cx, cy = rooms[0].center
        dungeon.stairs_position = (cx + 1, cy)
        tiles[cy][cx + 1] = TILE_STAIRS_DOWN

    return dungeon


def get_walkable_positions(dungeon: DungeonFloor) -> list[tuple[int, int]]:
    positions: list[tuple[int, int]] = []
    for y, row in enumerate(dungeon.tiles):
        for x, tile in enumerate(row):
            if tile == TILE_FLOOR:
                positions.append((x, y))
    return positions


def get_room_floor_positions(room: Room) -> list[tuple[int, int]]:
    positions: list[tuple[int, int]] = []
    for y in range(room.y + 1, room.y2 - 1):
        for x in range(room.x + 1, room.x2 - 1):
            positions.append((x, y))
    return positions


def _room_collides(candidate: Room, existing: list[Room]) -> bool:
    return any(candidate.intersects(room) for room in existing)


def _carve_room(tiles: list[list[str]], room: Room) -> None:
    for y in range(room.y + 1, room.y2 - 1):
        for x in range(room.x + 1, room.x2 - 1):
            tiles[y][x] = TILE_FLOOR


def _carve_corridor(
    tiles: list[list[str]],
    start: tuple[int, int],
    end: tuple[int, int],
) -> None:
    x1, y1 = start
    x2, y2 = end

    if random.random() < 0.5:
        _carve_horizontal(tiles, x1, x2, y1)
        _carve_vertical(tiles, y1, y2, x2)
    else:
        _carve_vertical(tiles, y1, y2, x1)
        _carve_horizontal(tiles, x1, x2, y2)


def _carve_horizontal(tiles: list[list[str]], x1: int, x2: int, y: int) -> None:
    for x in range(min(x1, x2), max(x1, x2) + 1):
        if 0 <= y < MAP_HEIGHT and 0 <= x < MAP_WIDTH:
            tiles[y][x] = TILE_FLOOR


def _carve_vertical(tiles: list[list[str]], y1: int, y2: int, x: int) -> None:
    for y in range(min(y1, y2), max(y1, y2) + 1):
        if 0 <= y < MAP_HEIGHT and 0 <= x < MAP_WIDTH:
            tiles[y][x] = TILE_FLOOR


def _place_walls(tiles: list[list[str]]) -> None:
    for y in range(MAP_HEIGHT):
        for x in range(MAP_WIDTH):
            if tiles[y][x] != TILE_FLOOR:
                if _adjacent_to_floor(tiles, x, y):
                    tiles[y][x] = TILE_WALL


def _adjacent_to_floor(tiles: list[list[str]], x: int, y: int) -> bool:
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            if dx == 0 and dy == 0:
                continue
            nx, ny = x + dx, y + dy
            if 0 <= nx < MAP_WIDTH and 0 <= ny < MAP_HEIGHT:
                if tiles[ny][nx] == TILE_FLOOR:
                    return True
    return False


def _place_doors(tiles: list[list[str]], rooms: list[Room]) -> None:
    for y in range(1, MAP_HEIGHT - 1):
        for x in range(1, MAP_WIDTH - 1):
            if _is_valid_door_position(tiles, x, y, rooms):
                tiles[y][x] = TILE_DOOR


def _is_valid_door_position(
    tiles: list[list[str]],
    x: int,
    y: int,
    rooms: list[Room],
) -> bool:
    if tiles[y][x] != TILE_FLOOR:
        return False

    north = tiles[y - 1][x]
    south = tiles[y + 1][x]
    east = tiles[y][x + 1]
    west = tiles[y][x - 1]

    horizontal_passage = (
        north == TILE_WALL
        and south == TILE_WALL
        and east in (TILE_FLOOR, TILE_DOOR)
        and west in (TILE_FLOOR, TILE_DOOR)
    )
    vertical_passage = (
        east == TILE_WALL
        and west == TILE_WALL
        and north in (TILE_FLOOR, TILE_DOOR)
        and south in (TILE_FLOOR, TILE_DOOR)
    )

    if not (horizontal_passage or vertical_passage):
        return False

    return _is_near_room_edge(x, y, rooms)


def _is_near_room_edge(x: int, y: int, rooms: list[Room]) -> bool:
    for room in rooms:
        on_left_edge = x == room.x and room.y < y < room.y2
        on_right_edge = x == room.x2 - 1 and room.y < y < room.y2
        on_top_edge = y == room.y and room.x < x < room.x2
        on_bottom_edge = y == room.y2 - 1 and room.x < x < room.x2

        near_left = x == room.x + 1 and room.y < y < room.y2
        near_right = x == room.x2 - 2 and room.y < y < room.y2
        near_top = y == room.y + 1 and room.x < x < room.x2
        near_bottom = y == room.y2 - 2 and room.x < x < room.x2

        if on_left_edge or on_right_edge or on_top_edge or on_bottom_edge:
            return True
        if near_left or near_right or near_top or near_bottom:
            return True
    return False
