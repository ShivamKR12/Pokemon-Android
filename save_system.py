import json
import os

SAVE_PATH = os.path.join(os.path.expanduser("~"), ".pokemon_rpg_save.json")


def has_save():
    return os.path.exists(SAVE_PATH)


def delete_save():
    try:
        if os.path.exists(SAVE_PATH):
            os.remove(SAVE_PATH)
    except Exception:
        pass


def save_game(game):
    """Persist player party, badges, story flags, defeated trainers, quests & position."""
    try:
        party = []
        for idx in sorted(game.player_monsters.keys()):
            m = game.player_monsters[idx]
            party.append({
                'name': m.name,
                'level': int(m.level),
                'xp': int(m.xp),
                'health': float(m.health),
                'energy': float(m.energy),
                'is_shiny': bool(getattr(m, 'is_shiny', False)),
            })

        data = {
            'version': 1,
            'party': party,
            'badges': list(game.badges),
            'story_flags': dict(game.story_flags),
            'defeated_trainers': sorted(game.defeated_trainers),
            'stats': dict(game.stats),
            'current_map': game.current_map_name,
            'player_pos': [float(game.player.rect.centerx), float(game.player.rect.centery)],
        }
        tmp_path = SAVE_PATH + ".tmp"
        with open(tmp_path, 'w', encoding='utf-8') as f:
            json.dump(data, f)
        os.replace(tmp_path, SAVE_PATH)
        return True
    except Exception as e:
        print(f"[SAVE] Failed to save game: {e}")
        return False


def load_game():
    """Return saved dict or None if missing/corrupt."""
    try:
        if not os.path.exists(SAVE_PATH):
            return None
        with open(SAVE_PATH, 'r', encoding='utf-8') as f:
            data = json.load(f)
        if not isinstance(data, dict) or not data.get('party'):
            return None
        return data
    except Exception as e:
        print(f"[SAVE] Failed to load game: {e}")
        return None
