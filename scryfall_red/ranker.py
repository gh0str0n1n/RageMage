"""Filter to mono-red color identity and rank by EDHREC rank within each card type."""

CARD_TYPES = [
    "Creature",
    "Instant",
    "Sorcery",
    "Artifact",
    "Enchantment",
    "Planeswalker",
    "Battle",
    "Land",
]

EXCLUDED_LAYOUTS = {
    "token",
    "double_faced_token",
    "emblem",
    "art_series",
    "vanguard",
    "scheme",
    "planar",
    "reversible_card",
}


def front_types(card):
    """Card types on the front face, e.g. {'Artifact', 'Creature'}."""
    type_line = card.get("type_line") or ""
    front = type_line.split(" // ")[0]
    left_of_dash = front.split(" — ")[0]
    words = set(left_of_dash.split())
    return [t for t in CARD_TYPES if t in words]


def is_eligible(card):
    return (
        card.get("color_identity") == ["R"]
        and card.get("edhrec_rank") is not None
        and card.get("layout") not in EXCLUDED_LAYOUTS
        and "paper" in card.get("games", [])
    )


def top_by_type(cards, limit=10):
    """Return {card_type: [card, ...]} with the `limit` lowest EDHREC ranks per type.

    A card with several types (e.g. Artifact Creature) is counted in each list.
    """
    buckets = {t: [] for t in CARD_TYPES}
    for card in cards:
        if not is_eligible(card):
            continue
        for t in front_types(card):
            buckets[t].append(card)
    return {
        t: sorted(group, key=lambda c: c["edhrec_rank"])[:limit]
        for t, group in buckets.items()
    }
