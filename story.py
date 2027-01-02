from random import random, randint, choice
import pygame
from settings import WINDOW_WIDTH, WINDOW_HEIGHT, COLORS
from game_data import BADGE_DATA, BADGE_ORDER, BIOME_ENCOUNTERS, TRAINER_DATA
from monster import Monster
from support import draw_tactile_btn, get_shiny_icon


def main_badge_count(badges):
    return sum(1 for b in badges if BADGE_DATA.get(b, {}).get('is_main'))


def missing_main_badges(badges):
    return [BADGE_DATA[b]['gym'] for b in BADGE_ORDER if BADGE_DATA[b]['is_main'] and b not in badges]


def roll_wild_monsters(biome, badges_count=0, has_shiny_charm=False):
    """Return 1-2 biome-unique wild Monster instances with distance/badge scaling & shiny roll."""
    table = BIOME_ENCOUNTERS.get(biome, BIOME_ENCOUNTERS['forest'])
    lo, hi = table['levels']
    bonus = min(8, badges_count * 2)
    count = 1 if random() < 0.72 else 2
    shiny_odds = 1 / 20.0 if has_shiny_charm else 1 / 64.0
    result = {}
    for i in range(count):
        r = random()
        if r < 0.60:
            name = choice(table['common'])
        elif r < 0.90:
            name = choice(table['uncommon'])
        else:
            name = choice(table['rare'])
        lvl = max(3, randint(lo, hi) + bonus + randint(-1, 2))
        is_shiny = random() < shiny_odds
        result[i] = Monster(name, lvl, is_shiny=is_shiny)
    return result


# Verified clear spawn injections (keeps story NPCs cleanly placed!)
EXTRA_NPCS = {
    'house': [
        {'character_id': 'alder', 'graphic': 'straw', 'pos': (288, 320), 'direction': 'down', 'radius': 0},
    ],
    'hospital2': [
        {'character_id': 'collector', 'graphic': 'young_girl', 'pos': (420, 560), 'direction': 'left', 'radius': 0},
    ],
    'world': [
        {'character_id': 'herald', 'graphic': 'blond', 'pos': (4224, 3820), 'direction': 'down', 'radius': 0},
        {'character_id': 'golden_trainer', 'graphic': 'hat_girl', 'pos': (3100, 4700), 'direction': 'down', 'radius': 0},
    ],
}

# Perimeter bounds for arena.tmx (which ships with 0 collision objects)
ARENA_WALLS = [
    (290, 620, 60, 1400),
    (1060, 620, 60, 1400),
    (290, 620, 830, 60),
    (290, 1990, 355, 60),
    (760, 1990, 360, 60),
]


def build_dialog_nodes(game, character):
    """Build branching RPG dialogue nodes for key story NPCs, Nurse, Gym Leaders & Champion."""
    cid = getattr(character, 'character_id', '')
    badges = game.badges
    m_cnt = main_badge_count(badges)
    flags = game.story_flags

    # 1. Professor Alder (house.tmx) — Starter Choice + Progress + Ending pointer
    if cid == 'alder':
        if not flags.get('starter_chosen'):
            return {
                'start': {
                    'speaker': 'Prof. Alder',
                    'text': [
                        'Welcome to the Verdant Archipelago!',
                        'Defeat all 3 Sanctuary Leaders to enter the Grand Arena. Choose your first partner:',
                    ],
                    'choices': [
                        {'label': 'Sparchu (Fire)', 'action': 'pick_starter:Sparchu', 'next': 'after_pick'},
                        {'label': 'Finsta (Water)', 'action': 'pick_starter:Finsta', 'next': 'after_pick'},
                        {'label': 'Cleaf (Plant)', 'action': 'pick_starter:Cleaf', 'next': 'after_pick'},
                    ],
                },
                'after_pick': {
                    'speaker': 'Prof. Alder',
                    'text': [
                        'A wonderful choice! Step outside to meet Scout Leo on the west path.',
                        'Whispering Woods Sanctuary lies north. Good luck, trainer!',
                    ],
                },
            }
        if m_cnt < 3:
            left = ', '.join(missing_main_badges(badges))
            return {
                'start': {
                    'speaker': 'Prof. Alder',
                    'text': [f'Welcome back! You hold {m_cnt}/3 main badges.', f'Remaining: {left}.'],
                    'choices': [
                        {'label': 'Where to go?', 'next': 'tips'},
                        {'label': 'Heal my team', 'action': 'heal_party', 'next': 'healed'},
                        {'label': 'Goodbye', 'is_cancel': True},
                    ],
                },
                'tips': {
                    'speaker': 'Prof. Alder',
                    'text': [
                        'Order: Whispering Woods (Plant) -> Frostbite Shore (Water) -> Cinder Basin (Fire).',
                        'Remember: Defending in battle also restores energy!',
                    ],
                },
                'healed': {
                    'speaker': 'Prof. Alder',
                    'text': ['All rested and ready to battle!'],
                },
            }
        return {
            'start': {
                'speaker': 'Prof. Alder',
                'text': ['You collected all 3 badges! The Grand Arena awaits your challenge!'],
                'choices': [
                    {'label': 'Enter Grand Arena', 'action': 'warp_arena'},
                    {'label': 'Heal my team', 'action': 'heal_party', 'next': 'healed'},
                    {'label': 'Later', 'is_cancel': True},
                ],
            },
            'healed': {'speaker': 'Prof. Alder', 'text': ['Your team is at full strength!']},
        }

    # 2. Caregiver Sage (house2.tmx — Home Village West Green Cottage)
    if cid == 'caregiver':
        return {
            'start': {
                'speaker': 'Caregiver Sage',
                'text': ['Welcome to our cottage! Want a warm cup of tea and a quick battle tip?'],
                'choices': [
                    {'label': 'Rest & Heal team', 'action': 'heal_party', 'next': 'healed'},
                    {'label': 'Type Matchups', 'next': 'types'},
                    {'label': 'See you later', 'is_cancel': True},
                ],
            },
            'healed': {
                'speaker': 'Caregiver Sage',
                'text': ['All freshened up! Have a wonderful adventure!'],
            },
            'types': {
                'speaker': 'Caregiver Sage',
                'text': [
                    'Fire beats Plant, Plant beats Water, and Water beats Fire (2x damage!).',
                    'Defend anytime to guard damage AND recover 25% of your monster energy.',
                ],
            },
        }

    # 3. Researcher Bryn (house3.tmx — Snow Village Alpine Lodge)
    if cid == 'researcher':
        return {
            'start': {
                'speaker': 'Researcher Bryn',
                'text': ['Brr! Welcome to Alpine Lodge overlooking Frostbite Shore.'],
                'choices': [
                    {'label': 'Warm up & Heal', 'action': 'heal_party', 'next': 'healed'},
                    {'label': 'Shiny & Rare tips', 'next': 'shiny'},
                    {'label': 'Goodbye', 'is_cancel': True},
                ],
            },
            'healed': {
                'speaker': 'Researcher Bryn',
                'text': ['Warm cocoa did the trick—your party is back to 100%!'],
            },
            'shiny': {
                'speaker': 'Researcher Bryn',
                'text': [
                    'Rare gleaming Shiny monsters have +10% bonus stats!',
                    'Find Wanderer Rhea in the southern dunes to earn the Shiny Charm.',
                ],
            },
        }

    # 4. Arena Herald (outside house.tmx)
    if cid == 'herald':
        if m_cnt < 3:
            left = ', '.join(missing_main_badges(badges))
            return {
                'start': {
                    'speaker': 'Arena Herald',
                    'text': [f'The Grand Arena opens only to holders of all 3 badges ({m_cnt}/3).'],
                    'choices': [
                        {'label': 'Missing badges?', 'next': 'list'},
                        {'label': 'Any secrets?', 'next': 'secret'},
                        {'label': 'Leave', 'is_cancel': True},
                    ],
                },
                'list': {'speaker': 'Arena Herald', 'text': [f'Visit: {left}.']},
                'secret': {
                    'speaker': 'Arena Herald',
                    'text': ['Rumors speak of a stray trainer in the southern clearing holding a Golden Badge...'],
                },
            }
        return {
            'start': {
                'speaker': 'Arena Herald',
                'text': ['All 3 badges gleam bright! Champion Vance awaits inside the Grand Arena!'],
                'choices': [
                    {'label': 'Enter Grand Arena!', 'action': 'warp_arena'},
                    {'label': 'Not yet', 'is_cancel': True},
                ],
            },
        }

    # 5. Nurse Joy (hospital.tmx & hospital2.tmx)
    if character.is_nurse:
        return {
            'start': {
                'speaker': 'Nurse Joy',
                'text': ['Welcome to the Healing Center! How can I help you today?'],
                'choices': [
                    {'label': 'Heal my team', 'action': 'heal_party', 'next': 'healed'},
                    {'label': 'Badge progress', 'next': 'progress'},
                    {'label': 'Goodbye', 'is_cancel': True},
                ],
            },
            'healed': {
                'speaker': 'Nurse Joy',
                'text': ['Your partners are healthy and energized! Safe travels.'],
            },
            'progress': {
                'speaker': 'Nurse Joy',
                'text': [f'You have {m_cnt}/3 main badges' + (' + the Golden Badge!' if 'gold' in badges else '.')],
            },
        }

    # 6. Collector Mira (hospital2.tmx) — Side Quest #2 (Friolera -> Shiny Draem!)
    if cid == 'collector':
        if flags.get('collector_done'):
            return {
                'start': {
                    'speaker': 'Collector Mira',
                    'text': ['Hope your Shiny Draem is winning battles across the Archipelago!'],
                }
            }
        has_friolera = any(m.name == 'Friolera' for m in game.player_monsters.values())
        choices = []
        if has_friolera:
            choices.append({'label': 'Show Friolera!', 'action': 'complete_collector', 'next': 'reward'})
        choices.append({'label': 'Where is Friolera?', 'next': 'hint'})
        choices.append({'label': 'Goodbye', 'is_cancel': True})
        return {
            'start': {
                'speaker': 'Collector Mira',
                'text': [
                    'I am researching ice-region monsters! If you catch a Friolera and show me,',
                    'I will gift you a rare Shiny Draem!',
                ],
                'choices': choices,
            },
            'hint': {
                'speaker': 'Collector Mira',
                'text': ['Search the snowy ice grass patches around Frostbite Shore!'],
            },
            'reward': {
                'speaker': 'Collector Mira',
                'text': ['Oh, what a splendid Friolera! Take this Shiny Draem as my thanks!'],
            },
        }

    # 7. Gym Leaders & Secret Golden Badge Trainer (rematch branching after defeat!)
    if cid in ('px', 'wx', 'fx', 'golden_trainer') and character.character_data.get('defeated'):
        name = character.character_data.get('name', 'Leader')
        b_id = character.character_data.get('badge')
        b_name = BADGE_DATA[b_id]['name'] if b_id in BADGE_DATA else 'Badge'
        return {
            'start': {
                'speaker': name,
                'text': [f'Good to see you again! Proud owner of the {b_name}.'],
                'choices': [
                    {'label': 'Challenge Rematch!', 'action': 'start_rematch'},
                    {'label': 'Just chatting', 'next': 'chat'},
                    {'label': 'Goodbye', 'is_cancel': True},
                ],
            },
            'chat': {
                'speaker': name,
                'text': ['Keep training hard! Stronger teams reveal their true spark.'],
            },
        }

    return None


def draw_badge_banner(surface, badge_id, badge_surfs, fonts, elapsed_ms):
    """Draw a warm cream & sage celebratory badge earned banner overlay (no dark green/gold!)."""
    bdata = BADGE_DATA.get(badge_id)
    if not bdata:
        return
    dw, dh = surface.get_size()
    cx, cy = dw // 2, dh // 2 - 20
    panel = pygame.Rect(0, 0, 440, 180)
    panel.center = (cx, cy)
    pygame.draw.rect(surface, (164, 194, 170), panel.move(0, 6), 0, 18)
    pygame.draw.rect(surface, '#FAFDF5', panel, 0, 18)
    pygame.draw.rect(surface, '#4CA86B', panel, 4, 18)

    bsurf = badge_surfs.get(badge_id)
    if bsurf is not None:
        big = pygame.transform.scale(bsurf, (84, 84))
        surface.blit(big, big.get_rect(midleft=(panel.left + 32, panel.centery)))

    tx = panel.left + 138
    hdr = fonts['small'].render('BADGE EARNED!', True, '#D94B43')
    nm = fonts['bold'].render(bdata['name'], True, '#243C32')
    sub = fonts['regular'].render(bdata['gym'], True, '#4E7A66')
    surface.blit(hdr, (tx, panel.top + 38))
    surface.blit(nm, (tx, panel.top + 66))
    surface.blit(sub, (tx, panel.top + 104))
    hint = fonts['small'].render('Tap to continue', True, '#5B8898')
    surface.blit(hint, hint.get_rect(bottomright=(panel.right - 20, panel.bottom - 16)))


def draw_ending_screen(surface, game, fonts, scroll_y):
    """Draw airy warm-cream Hall of Fame summary + earned badges + credits."""
    surface.fill('#EFF6E8')
    dw, dh = surface.get_size()
    cx = dw // 2

    title = fonts['big'].render('CHAMPION!', True, '#D94B43')
    t_sh = fonts['big'].render('CHAMPION!', True, '#FFFFFF')
    t_rect = title.get_rect(center=(cx, 66))
    surface.blit(t_sh, t_rect.move(3, 3))
    surface.blit(title, t_rect)

    sub = fonts['regular'].render('Verdant Archipelago Hall of Fame', True, '#3D6B56')
    surface.blit(sub, sub.get_rect(center=(cx, 114)))

    # Earned Badges row
    row_w = len(BADGE_ORDER) * 92
    x0 = cx - row_w // 2 + 46
    for i, bid in enumerate(BADGE_ORDER):
        earned = bid in game.badges
        slot = pygame.Rect(0, 0, 72, 72)
        slot.center = (x0 + i * 92, 178)
        pygame.draw.rect(surface, '#FAFDF5', slot, 0, 12)
        pygame.draw.rect(surface, '#4CA86B' if earned else '#C5D4C2', slot, 3, 12)
        bsurf = game.badge_surfs.get(bid)
        if bsurf is not None:
            spr = pygame.transform.scale(bsurf, (52, 52))
            if not earned:
                dim = spr.copy()
                dim.set_alpha(55)
                surface.blit(dim, dim.get_rect(center=slot.center))
            else:
                surface.blit(spr, spr.get_rect(center=slot.center))

    # Team strip (up to 6 monsters)
    team = list(game.player_monsters.values())[:6]
    card_w = 122
    gap = 12
    tw = max(1, len(team)) * (card_w + gap) - gap
    tx0 = cx - tw // 2 + card_w // 2
    for i, m in enumerate(team):
        box = pygame.Rect(0, 0, card_w, 112)
        box.center = (tx0 + i * (card_w + gap), 288)
        is_sh = bool(getattr(m, 'is_shiny', False))
        pygame.draw.rect(surface, '#FAFDF5', box, 0, 12)
        pygame.draw.rect(surface, '#4E9EC2' if is_sh else '#6AA182', box, 2, 12)
        icon = get_shiny_icon(game.monster_frames, m.name) if is_sh else game.monster_frames['icons'].get(m.name)
        if icon is not None:
            spr = pygame.transform.scale(icon, (50, 50))
            surface.blit(spr, spr.get_rect(center=(box.centerx, box.top + 38)))
        nm_txt = m.display_name if is_sh else m.name
        nm = fonts['small'].render(nm_txt, True, '#2C6E8F' if is_sh else '#243C32')
        lv = fonts['small'].render(f'Lv {m.level}', True, '#4E7A66')
        surface.blit(nm, nm.get_rect(center=(box.centerx, box.bottom - 30)))
        surface.blit(lv, lv.get_rect(center=(box.centerx, box.bottom - 13)))

    st = game.stats
    stats_line = (
        f"Badges: {len(game.badges)}/4    •    Battles Won: {st.get('battles_won', 0)}    •    "
        f"Caught: {st.get('monsters_caught', 0)}    •    Shinies: {st.get('shinies_caught', 0)}"
    )
    ssurf = fonts['regular'].render(stats_line, True, '#2D5944')
    surface.blit(ssurf, ssurf.get_rect(center=(cx, 376)))

    credits = fonts['small'].render('Created by ShivamKR12  •  Built with Python & Pygame-CE', True, '#5B8898')
    surface.blit(credits, credits.get_rect(center=(cx, 414)))

    btn_rect = pygame.Rect(cx - 140, 444, 280, 54)
    draw_tactile_btn(surface, btn_rect, 'MAIN MENU', fonts['bold'], bg='#4CA86B', border='#327A4B')
    return btn_rect
