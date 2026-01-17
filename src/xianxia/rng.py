"""
Unified RNG Module for Xianxia World Engine

This module provides deterministic random number generation seeded by the game state.
All randomness must go through this module to ensure cross-machine reproducibility.

Key Rules:
- Never use Python's built-in hash() for seeding (not deterministic across runs)
- Never use random without explicit seed
- Always use seeded_rng() for game logic
"""

import hashlib
import random
from typing import Optional


def deterministic_hash(data: str) -> int:
    """
    Generate a deterministic hash from a string.

    Uses BLAKE2b which is:
    - Cryptographically secure
    - Deterministic across runs and machines
    - Fast

    Args:
        data: Input string to hash

    Returns:
        Integer hash value (positive)
    """
    # Use BLAKE2b for deterministic hashing
    # digest_size=8 gives us 64 bits = up to 18 quintillion
    hash_bytes = hashlib.blake2b(data.encode("utf-8"), digest_size=8).digest()
    # Convert to integer (ensure positive)
    return int.from_bytes(hash_bytes, byteorder="big", signed=True)


def seeded_rng(seed: int) -> random.Random:
    """
    Create a seeded Random instance.

    Args:
        seed: Integer seed value

    Returns:
        Seeded random.Random instance
    """
    return random.Random(seed)


def seeded_rng_from_string(seed_str: str) -> random.Random:
    """
    Create a Random instance seeded from a string.

    This is useful when you need deterministic RNG based on
    a combination of game state values.

    Args:
        seed_str: String to hash and use as seed

    Returns:
        Seeded random.Random instance
    """
    seed = deterministic_hash(seed_str)
    return random.Random(seed)


def seeded_rng_from_state(
    world_seed: int,
    turn: int,
    entity_id: str,
    extra: Optional[str] = None
) -> random.Random:
    """
    Create a Random instance seeded from game state.

    This is the recommended way to create RNG for game events.
    The seed combines world_seed, turn, entity_id, and optional extra data.

    Args:
        world_seed: The game world seed
        turn: Current turn number
        entity_id: Entity performing the action
        extra: Optional additional context (e.g., event_type, choice_id)

    Returns:
        Seeded random.Random instance

    Examples:
        >>> rng = seeded_rng_from_state(12345, 5, "player", "tribulation")
        >>> damage = rng.randint(10000, 20000)
    """
    parts = [str(world_seed), str(turn), entity_id]
    if extra:
        parts.append(extra)
    seed_str = "|".join(parts)
    return seeded_rng_from_string(seed_str)


def sample_weighted_ppm(
    rng: random.Random,
    items: list,
    weights_ppm: list[int],
    total_ppm: int = 1000000
) -> int:
    """
    Sample an item index using weights in ppm (parts per million).

    This ensures deterministic selection even with floating-point weights
    converted to integers.

    Args:
        rng: Seeded Random instance
        items: List of items to choose from
        weights_ppm: List of weights in ppm (must sum to total_ppm)
        total_ppm: Expected sum of weights (default 1,000,000)

    Returns:
        Index of selected item

    Raises:
        ValueError: If weights don't sum to total_ppm
    """
    if len(items) != len(weights_ppm):
        raise ValueError("Items and weights must have same length")

    actual_sum = sum(weights_ppm)
    if actual_sum != total_ppm:
        raise ValueError(f"Weights sum to {actual_sum}, expected {total_ppm}")

    # Use integer arithmetic for determinism
    roll = rng.randint(1, total_ppm)

    cumulative = 0
    for i, weight in enumerate(weights_ppm):
        cumulative += weight
        if roll <= cumulative:
            return i

    # Fallback (shouldn't reach here if weights sum correctly)
    return len(items) - 1


def normalize_ppm_vector(weights: list[float]) -> list[int]:
    """
    Normalize floating-point weights to ppm integers.

    Ensures the sum is exactly 1,000,000 using the largest remainder method.

    Args:
        weights: List of non-negative floats

    Returns:
        List of integers summing to 1,000,000
    """
    if not weights:
        return []

    total = sum(weights)
    if total == 0:
        # Equal distribution
        equal_ppm = 1000000 // len(weights)
        result = [equal_ppm] * len(weights)
        # Add remainder to first item
        result[0] += 1000000 - sum(result)
        return result

    # Initial allocation (floor division)
    scaled = [int((w / total) * 1000000) for w in weights]
    remainder = 1000000 - sum(scaled)

    # Distribute remainder to items with largest fractional parts
    fractional_parts = [
        ((w / total) * 1000000) - scaled[i]
        for i, w in enumerate(weights)
    ]

    # Sort indices by fractional part (descending)
    indices_by_fraction = sorted(
        range(len(fractional_parts)),
        key=lambda i: fractional_parts[i],
        reverse=True
    )

    # Add 1 to the items with largest fractional parts
    for i in indices_by_fraction[:remainder]:
        scaled[i] += 1

    return scaled
