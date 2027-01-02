from settings import *
from support import draw_bar, get_shiny_icon, get_shiny_monster_frames
from game_data import MONSTER_DATA, ATTACK_DATA, BADGE_ORDER, BADGE_DATA
from debug import global_profiler


def _move_rect(rect, **kwargs):
    for _k, _v in kwargs.items():
        setattr(rect, _k, _v)
    return rect


class MonsterIndex:
    @global_profiler.profile_func()
    def __init__(self, monsters, fonts, monster_frames, badge_surfs=None, get_badges=None, safe_insets=(0, 0, 0, 0)):
        self.display_surface = pygame.display.get_surface()
        self.fonts = fonts
        self.monsters = monsters
        self.frame_index = 0
        self.badge_surfs = badge_surfs or {}
        self.get_badges = get_badges or (lambda: set())
        self.safe_insets = tuple(safe_insets) if safe_insets else (0, 0, 0, 0)

        self.icon_frames = monster_frames['icons']
        self.monster_frames_all = monster_frames
        self.monster_frames = monster_frames['monsters']
        self.ui_frames = monster_frames['ui']

        self._layout_for_surface()

        # List scrolling state (touch drag + tap to select/swap!)
        self.visible_items = 6
        self.index = 0
        self.selected_index = None
        self.scroll_y = 0.0
        self.drag_finger_id = None
        self.drag_start_y = 0.0
        self.drag_last_y = 0.0
        self.drag_moved = False

        self.close_font = pygame.font.Font(None, 30)
        self.hint_font = pygame.font.Font(None, 20)

        self.ability_surfs = []
        self.current_monster_id = -1

        self.max_stats = {}
        for data in MONSTER_DATA.values():
            for stat, value in data['stats'].items():
                if stat != 'element':
                    if stat not in self.max_stats:
                        self.max_stats[stat] = value
                    else:
                        self.max_stats[stat] = max(self.max_stats[stat], value)
        self.max_stats['health'] = self.max_stats.pop('max_health')
        self.max_stats['energy'] = self.max_stats.pop('max_energy')

        self.stats_text_surf = self.fonts['regular'].render('Stats', False, '#243C32')
        self.ability_text_surf = self.fonts['regular'].render('Ability', False, '#243C32')

    def _layout_for_surface(self):
        dw, dh = self.display_surface.get_size()
        sl, st, sr, sb = self.safe_insets
        self.tint_surf = pygame.Surface((dw, dh), pygame.SRCALPHA, 32).convert_alpha()
        self.tint_surf.fill((236, 246, 232, 185))
        pw = min(820, dw - sl - sr - 80)
        ph = min(440, dh - st - sb - 60)
        cx = sl + (dw - sl - sr) / 2
        cy = st + (dh - st - sb) / 2 + 8
        self.main_rect = _move_rect(pygame.Rect(0, 0, pw, ph), center=(cx, cy))
        self.visible_items = 6
        self.list_width = int(self.main_rect.width * 0.34)
        self.item_height = self.main_rect.height / self.visible_items
        close_sz = 36
        self.close_rect = pygame.Rect(
            self.main_rect.right - close_sz - 10,
            self.main_rect.top + 10,
            close_sz, close_sz
        )
        self.shadow_surf = pygame.Surface((4, int(self.main_rect.height)), pygame.SRCALPHA, 32).convert_alpha()
        self.shadow_surf.fill((120, 152, 128, 70))

    def set_display(self, display_surface, safe_insets=(0, 0, 0, 0)):
        self.display_surface = display_surface
        self.safe_insets = tuple(safe_insets) if safe_insets else (0, 0, 0, 0)
        self._layout_for_surface()

    def _list_rect(self):
        return pygame.Rect(self.main_rect.left, self.main_rect.top, self.list_width, self.main_rect.height)

    def _max_scroll(self):
        total_h = len(self.monsters) * self.item_height
        return max(0.0, total_h - self.main_rect.height)

    def _clamp_scroll(self):
        self.scroll_y = max(0.0, min(self._max_scroll(), self.scroll_y))

    def _ensure_index_visible(self):
        top = self.index * self.item_height
        bottom = top + self.item_height
        if top < self.scroll_y:
            self.scroll_y = top
        elif bottom > self.scroll_y + self.main_rect.height:
            self.scroll_y = bottom - self.main_rect.height
        self._clamp_scroll()

    def _toggle_or_swap(self, target_idx):
        if target_idx not in self.monsters:
            return
        if self.selected_index is not None:
            if self.selected_index != target_idx:
                selected_monster = self.monsters[self.selected_index]
                current_monster = self.monsters[target_idx]
                self.monsters[target_idx] = selected_monster
                self.monsters[self.selected_index] = current_monster
                self.current_monster_id = -1
            self.selected_index = None
        else:
            self.selected_index = target_idx
        self.index = target_idx

    def handle_touch(self, event):
        """
        Mobile-friendly click-and-drag scrolling on the monster list + tap to
        select/swap + X button to close. Returns 'close' if dismissed.
        """
        dw, dh = self.display_surface.get_size()
        px = event.x * dw
        py = event.y * dh
        fid = getattr(event, 'finger_id', 0)
        list_rect = self._list_rect()

        if event.type == pygame.FINGERDOWN:
            # Top-right X button closes immediately
            if self.close_rect.inflate(18, 18).collidepoint(px, py):
                self.selected_index = None
                self.drag_finger_id = None
                return 'close'
            # Tap outside the Dex panel also closes it
            if not self.main_rect.inflate(10, 10).collidepoint(px, py):
                self.selected_index = None
                self.drag_finger_id = None
                return 'close'
            # Begin drag/tap inside monster list
            if list_rect.collidepoint(px, py) and self.drag_finger_id is None:
                self.drag_finger_id = fid
                self.drag_start_y = py
                self.drag_last_y = py
                self.drag_moved = False
                return 'consumed'

        elif event.type == pygame.FINGERMOTION:
            if fid == self.drag_finger_id:
                dy = py - self.drag_last_y
                self.drag_last_y = py
                if abs(py - self.drag_start_y) > 10:
                    self.drag_moved = True
                if self.drag_moved:
                    self.scroll_y -= dy
                    self._clamp_scroll()
                return 'consumed'

        elif event.type == pygame.FINGERUP:
            if fid == self.drag_finger_id:
                was_drag = self.drag_moved
                self.drag_finger_id = None
                self.drag_moved = False
                if not was_drag and list_rect.collidepoint(px, py):
                    local_y = py - self.main_rect.top + self.scroll_y
                    tapped = int(local_y // self.item_height)
                    if 0 <= tapped < len(self.monsters):
                        if tapped == self.index:
                            self._toggle_or_swap(tapped)
                        else:
                            if self.selected_index is not None:
                                self._toggle_or_swap(tapped)
                            else:
                                self.index = tapped
                return 'consumed'

        return None

    @global_profiler.profile_func()
    def input(self, just_pressed):
        """Returns 'close' when B is pressed to dismiss the Dex."""
        if not self.monsters:
            return 'close' if just_pressed.get('B') else None

        if just_pressed.get('B'):
            if self.selected_index is not None:
                self.selected_index = None
                return None
            return 'close'

        moved = False
        if just_pressed.get('up'):
            self.index = (self.index - 1) % len(self.monsters)
            moved = True
        if just_pressed.get('down'):
            self.index = (self.index + 1) % len(self.monsters)
            moved = True
        if moved:
            self._ensure_index_visible()

        if just_pressed.get('A'):
            self._toggle_or_swap(self.index)

        return None

    @global_profiler.profile_func()
    def display_list(self):
        list_rect = self._list_rect()
        pygame.draw.rect(self.display_surface, '#EBF3E6', list_rect, 0, 0, 12, 0, 12, 0)

        prev_clip = self.display_surface.get_clip()
        self.display_surface.set_clip(list_rect)

        for index, monster in self.monsters.items():
            bg_color = '#EBF3E6' if self.index != index else '#CBE6D0'
            text_color = '#264034' if self.selected_index != index else '#2C7250'

            top = self.main_rect.top + index * self.item_height - self.scroll_y
            item_rect = pygame.Rect(self.main_rect.left, top, self.list_width, self.item_height)

            if item_rect.bottom < self.main_rect.top or item_rect.top > self.main_rect.bottom:
                continue

            pygame.draw.rect(self.display_surface, bg_color, item_rect)

            icon_surf = get_shiny_icon(self.monster_frames_all, monster.name) if getattr(monster, 'is_shiny', False) else self.icon_frames[monster.name]
            icon_rect = icon_surf.get_rect(center=(item_rect.left + 38, item_rect.centery))
            self.display_surface.blit(icon_surf, icon_rect)

            label_txt = monster.display_name if hasattr(monster, 'display_name') else monster.name
            label_col = '#2C6E8F' if getattr(monster, 'is_shiny', False) else ('#D94B43' if self.selected_index == index else text_color)
            text_surf = self.fonts['regular'].render(label_txt, False, label_col)
            text_rect = text_surf.get_rect(midleft=(item_rect.left + 76, item_rect.centery))
            self.display_surface.blit(text_surf, text_rect)

            pygame.draw.line(
                self.display_surface, '#C6D9C4',
                (item_rect.left, item_rect.bottom), (item_rect.right, item_rect.bottom)
            )

        self.display_surface.set_clip(prev_clip)

        max_sc = self._max_scroll()
        if max_sc > 0:
            track_h = self.main_rect.height - 16
            thumb_h = max(32, int(track_h * (self.main_rect.height / (self.main_rect.height + max_sc))))
            thumb_y = self.main_rect.top + 8 + int((track_h - thumb_h) * (self.scroll_y / max_sc))
            pygame.draw.rect(
                self.display_surface, '#6CA080',
                (list_rect.right - 8, thumb_y, 5, thumb_h), 0, 3
            )

        self.display_surface.blit(self.shadow_surf, (self.main_rect.left + self.list_width - 4, self.main_rect.top))

    @global_profiler.profile_func()
    def display_main(self, dt):
        monster = self.monsters[self.index]

        if self.index != self.current_monster_id:
            self.ability_surfs.clear()
            for ability in monster.get_abilities():
                element = ATTACK_DATA[ability]['element']
                text_surf = self.fonts['regular'].render(ability, False, '#FFFFFF' if element != 'normal' else '#243C32')
                bg_surf = pygame.Surface(vector(text_surf.get_size()) + vector(12, 10), pygame.SRCALPHA, 32)
                pill_col = '#E2ECE0' if element == 'normal' else COLORS[element]
                pygame.draw.rect(bg_surf, pill_col, bg_surf.get_rect(), 0, 6)
                bg_surf.blit(text_surf, (6, 5))
                self.ability_surfs.append(bg_surf)
            self.current_monster_id = self.index

        main_panel_rect = pygame.Rect(
            self.main_rect.left + self.list_width,
            self.main_rect.top,
            self.main_rect.width - self.list_width,
            self.main_rect.height
        )
        pygame.draw.rect(self.display_surface, '#FAFDF5', main_panel_rect, 0, 0, 0, 12, 0, 12)

        monster_display_rect = pygame.Rect(
            main_panel_rect.topleft, (main_panel_rect.width, main_panel_rect.height * 0.40)
        )
        pygame.draw.rect(self.display_surface, COLORS[monster.element], monster_display_rect, 0, 0, 0, 12)

        self.frame_index += ANIMATION_SPEED * dt
        is_shiny = bool(getattr(monster, 'is_shiny', False))
        frames = (get_shiny_monster_frames(self.monster_frames_all, monster.name) if is_shiny else self.monster_frames[monster.name])['idle']
        monster_surf = frames[int(self.frame_index) % len(frames)]
        monster_rect = monster_surf.get_rect(center=monster_display_rect.center)
        self.display_surface.blit(monster_surf, monster_rect)

        name_label = monster.display_name if hasattr(monster, 'display_name') else monster.name
        name_surf = self.fonts['bold'].render(name_label, False, '#FFFFFF')
        self.display_surface.blit(name_surf, monster_display_rect.topleft + vector(12, 10))

        level_surf = self.fonts['regular'].render(f'Lvl: {monster.level}', False, COLORS['white'])
        level_rect = level_surf.get_rect(bottomleft=monster_display_rect.bottomleft + vector(12, -16))
        self.display_surface.blit(level_surf, level_rect)

        draw_bar(
            surface=self.display_surface,
            rect=pygame.Rect(level_rect.bottomleft, (100, 4)),
            value=monster.xp,
            max_value=monster.level_up,
            color=COLORS['white'],
            bg_color='#4E7062'
        )

        element_surf = self.fonts['regular'].render(monster.element, False, COLORS['white'])
        element_rect = element_surf.get_rect(bottomright=monster_display_rect.bottomright + vector(-12, -10))
        self.display_surface.blit(element_surf, element_rect)

        ui_bar_data = {
            'width': main_panel_rect.width * 0.45,
            'height': 28,
            'top': monster_display_rect.bottom + main_panel_rect.width * 0.025,
            'left_side': main_panel_rect.left + main_panel_rect.width / 4,
            'right_side': main_panel_rect.left + main_panel_rect.width * 3 / 4
        }

        healthbar_rect = _move_rect(
            pygame.Rect((0, 0), (ui_bar_data['width'], ui_bar_data['height'])),
            midtop=(ui_bar_data['left_side'], ui_bar_data['top'])
        )
        draw_bar(self.display_surface, healthbar_rect, monster.health, monster.get_stat('max_health'), '#E05B52', '#DCE6DA', 6)
        hp_text = self.fonts['regular'].render(f"HP: {int(monster.health)}/{int(monster.get_stat('max_health'))}", False, '#243C32')
        self.display_surface.blit(hp_text, hp_text.get_rect(midleft=healthbar_rect.midleft + vector(10, 0)))

        energybar_rect = _move_rect(
            pygame.Rect((0, 0), (ui_bar_data['width'], ui_bar_data['height'])),
            midtop=(ui_bar_data['right_side'], ui_bar_data['top'])
        )
        draw_bar(self.display_surface, energybar_rect, monster.energy, monster.get_stat('max_energy'), '#4E9EC2', '#DCE6DA', 6)
        ep_text = self.fonts['regular'].render(f"EP: {int(monster.energy)}/{int(monster.get_stat('max_energy'))}", False, '#243C32')
        self.display_surface.blit(ep_text, ep_text.get_rect(midleft=energybar_rect.midleft + vector(10, 0)))

        info_panel_sides = {'left': healthbar_rect.left, 'right': energybar_rect.left}
        info_height = main_panel_rect.bottom - healthbar_rect.bottom

        stats_rect = pygame.Rect(info_panel_sides['left'], healthbar_rect.bottom, healthbar_rect.width, info_height).inflate(0, -48).move(0, 12)
        self.display_surface.blit(self.stats_text_surf, self.stats_text_surf.get_rect(bottomleft=stats_rect.topleft))

        monster_stats = monster.get_stats()
        stat_height = stats_rect.height / len(monster_stats)
        stat_colors = {
            'health': '#E05B52',
            'energy': '#4E9EC2',
            'attack': '#EE9242',
            'defense': '#4CA86B',
            'speed': '#6882DC',
            'recovery': '#7AC258',
        }
        for idx, (stat, value) in enumerate(monster_stats.items()):
            single_stat_rect = pygame.Rect(stats_rect.left, stats_rect.top + idx * stat_height, stats_rect.width, stat_height)
            dot_c = stat_colors.get(stat, '#4CA86B')
            cx_d = single_stat_rect.left + 12
            cy_d = single_stat_rect.centery
            pygame.draw.circle(self.display_surface, dot_c, (cx_d, cy_d), 9)
            pygame.draw.circle(self.display_surface, '#FFFFFF', (cx_d, cy_d), 9, 2)
            text_surf = self.fonts['regular'].render(stat, False, '#243C32')
            text_rect = text_surf.get_rect(topleft=(cx_d + 16, cy_d - 11))
            self.display_surface.blit(text_surf, text_rect)
            bar_rect = pygame.Rect((text_rect.left, text_rect.bottom + 2), (single_stat_rect.width - (text_rect.left - single_stat_rect.left), 5))
            draw_bar(self.display_surface, bar_rect, value, self.max_stats[stat] * monster.level, dot_c, '#DCE6DA', 3)

        ability_rect = _move_rect(stats_rect.copy(), left=info_panel_sides['right'])
        self.display_surface.blit(self.ability_text_surf, self.ability_text_surf.get_rect(bottomleft=ability_rect.topleft))
        for idx, surf in enumerate(self.ability_surfs):
            x = ability_rect.left + (idx % 2) * (ability_rect.width / 2)
            y = 18 + ability_rect.top + int(idx / 2) * (surf.get_height() + 10)
            self.display_surface.blit(surf, (x, y))

        hint = "Drag list to scroll • Tap to swap" if self.selected_index is None else "Tap another to swap • B cancel"
        h_surf = self.hint_font.render(hint, True, '#5B7E6C')
        self.display_surface.blit(h_surf, h_surf.get_rect(bottomright=(main_panel_rect.right - 12, main_panel_rect.bottom - 8)))

        # Crisp light Badge Case strip along top of the Dex card
        earned = self.get_badges()
        badge_x0 = self.close_rect.left - 18 - len(BADGE_ORDER) * 38
        badge_y = self.main_rect.top + 10
        for i, bid in enumerate(BADGE_ORDER):
            slot = pygame.Rect(badge_x0 + i * 38, badge_y, 34, 34)
            pygame.draw.rect(self.display_surface, '#FAFDF5', slot, 0, 8)
            pygame.draw.rect(self.display_surface, '#4CA86B' if bid in earned else '#C5D4C2', slot, 2, 8)
            bsurf = self.badge_surfs.get(bid)
            if bsurf is not None:
                small = pygame.transform.scale(bsurf, (26, 26))
                if bid not in earned:
                    dim = small.copy()
                    dim.set_alpha(55)
                    self.display_surface.blit(dim, dim.get_rect(center=slot.center))
                else:
                    self.display_surface.blit(small, small.get_rect(center=slot.center))

        # Crisp outer panel frame
        pygame.draw.rect(self.display_surface, '#4E8A6E', self.main_rect, 3, 12)

        # Crisp top-right Close (X) button
        pygame.draw.circle(self.display_surface, '#E05B52', self.close_rect.center, self.close_rect.width // 2)
        pygame.draw.circle(self.display_surface, '#FFFFFF', self.close_rect.center, self.close_rect.width // 2, 2)
        x_surf = self.close_font.render('X', True, COLORS['white'])
        self.display_surface.blit(x_surf, x_surf.get_rect(center=self.close_rect.center))

    @global_profiler.profile_func()
    def update(self, dt, just_pressed):
        """Updates input and renders the Dex. Returns 'close' if dismissed."""
        if not self.monsters:
            return 'close'
        res = self.input(just_pressed)
        self.display_surface.blit(self.tint_surf, (0, 0))
        self.display_list()
        self.display_main(dt)
        return res
