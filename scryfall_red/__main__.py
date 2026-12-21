"""Command line: python -m scryfall_red [--force]"""

import sys

from . import fetcher, ranker


def main():
    force = "--force" in sys.argv
    updated_at, downloaded = fetcher.refresh(force=force)
    status = "downloaded new data" if downloaded else "local data already current"
    print(f"Scryfall Oracle Cards updated {updated_at} ({status})\n")

    results = ranker.top_by_type(fetcher.iter_cards())
    for card_type, cards in results.items():
        print(f"== {card_type} ==")
        if not cards:
            print("  (no ranked mono-red cards)")
        for i, card in enumerate(cards, 1):
            cost = card.get("mana_cost") or (card.get("card_faces") or [{}])[0].get("mana_cost", "")
            print(f"  {i:>2}. #{card['edhrec_rank']:<6} {card['name']}  {cost}")
        print()


if __name__ == "__main__":
    main()
