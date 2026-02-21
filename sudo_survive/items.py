from __future__ import annotations

import random
from dataclasses import dataclass, field

from .constants import ITEM_TYPES, ItemCategory, ScrollEffect


@dataclass
class Item:
    name: str
    category: ItemCategory
    symbol: str
    value: int
    x: int = 0
    y: int = 0
    scroll_effect: ScrollEffect | None = None

    @property
    def description(self) -> str:
        if self.category == ItemCategory.POTION:
            return f"{self.name} (heals {self.value} HP)"
        if self.category == ItemCategory.WEAPON:
            return f"{self.name} (+{self.value} ATK)"
        if self.category == ItemCategory.ARMOR:
            return f"{self.name} (+{self.value} DEF)"
        if self.category == ItemCategory.SCROLL:
            if self.value > 0:
                return f"{self.name} ({self.value} dmg)"
            return f"{self.name} (teleport)"
        return self.name


@dataclass
class Equipment:
    weapon: Item | None = None
    armor: Item | None = None

    @property
    def attack_bonus(self) -> int:
        if self.weapon is None:
            return 0
        return self.weapon.value

    @property
    def defense_bonus(self) -> int:
        if self.armor is None:
            return 0
        return self.armor.value


@dataclass
class Inventory:
    items: list[Item] = field(default_factory=list)
    capacity: int = 10

    @property
    def is_full(self) -> bool:
        return len(self.items) >= self.capacity

    def add(self, item: Item) -> bool:
        if self.is_full:
            return False
        self.items.append(item)
        return True

    def remove(self, index: int) -> Item | None:
        if 0 <= index < len(self.items):
            return self.items.pop(index)
        return None


def create_item_for_floor(floor_number: int, x: int, y: int) -> Item:
    eligible = [
        (name, cat, sym, val, effect)
        for name, cat, sym, val, min_floor, effect in ITEM_TYPES
        if min_floor <= floor_number
    ]

    if not eligible:
        first = ITEM_TYPES[0]
        eligible = [(first[0], first[1], first[2], first[3], first[5])]

    name, category, symbol, value, scroll_effect = random.choice(eligible)
    return Item(
        name=name,
        category=category,
        symbol=symbol,
        value=value,
        x=x,
        y=y,
        scroll_effect=scroll_effect,
    )


def get_item_at(items: list[Item], x: int, y: int) -> Item | None:
    for item in items:
        if item.x == x and item.y == y:
            return item
    return None
