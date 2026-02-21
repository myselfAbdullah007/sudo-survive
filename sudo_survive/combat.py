
from __future__ import annotations

import random

from .constants import DAMAGE_RANDOM_RANGE, FIREBALL_RADIUS, MIN_DAMAGE
from .entities import Enemy, Player
from .items import Item, ItemCategory


def calculate_damage(attacker_attack: int, defender_defense: int) -> int:
    base = max(MIN_DAMAGE, attacker_attack - defender_defense)
    return base + random.randint(0, DAMAGE_RANDOM_RANGE - 1)


def player_attacks_enemy(player: Player, enemy: Enemy) -> tuple[int, bool]:
    """Returns (damage_dealt, enemy_died)."""
    damage = calculate_damage(player.attack, enemy.defense)
    enemy.take_damage(damage)
    return (damage, not enemy.is_alive)


def enemy_attacks_player(enemy: Enemy, player: Player) -> int:
    """Returns damage dealt to player."""
    damage = calculate_damage(enemy.attack, player.defense)
    player.take_damage(damage)
    return damage


def use_scroll_of_fire(
    player: Player,
    enemies: list[Enemy],
    scroll: Item,
) -> list[tuple[str, int, bool]]:
    """Returns list of (enemy_name, damage, died) for each affected enemy."""
    results: list[tuple[str, int, bool]] = []

    for enemy in enemies:
        if not enemy.is_alive:
            continue
        dist = ((enemy.x - player.x) ** 2 + (enemy.y - player.y) ** 2) ** 0.5
        if dist <= FIREBALL_RADIUS:
            damage = scroll.value + random.randint(0, DAMAGE_RANDOM_RANGE - 1)
            enemy.take_damage(damage)
            results.append((enemy.name, damage, not enemy.is_alive))

    return results


def use_potion(player: Player, potion: Item) -> int:
    """Returns amount healed."""
    return player.heal(potion.value)


def equip_item(player: Player, item: Item) -> Item | None:
    """Equips an item and returns the previously equipped item, if any."""
    if item.category == ItemCategory.WEAPON:
        old = player.equipment.weapon
        player.equipment.weapon = item
        return old
    if item.category == ItemCategory.ARMOR:
        old = player.equipment.armor
        player.equipment.armor = item
        return old
    return None
