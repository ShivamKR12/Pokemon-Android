from settings import *
from support import draw_tactile_btn
from timer import Timer  # type: ignore
from debug import global_profiler


def _wrap_text(text, font, max_width):
    words = text.split(' ')
    lines = []
    cur = ''
    for w in words:
        cand = w if not cur else f'{cur} {w}'
        if font.size(cand)[0] <= max_width:
            cur = cand
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines or ['']


class DialogTree:
    """
    Warm light-meadow RPG dialogue panel matching the game's bright pixel art:
    - Cream parchment card with soft sage border & gentle elevation shadow
    - Crisp speaker badge pill, typewriter text reveal, and touch-friendly choices
    - Cutout-safe margins on dynamic edge-to-edge canvas widths!
    """

    @global_profiler.profile_func()
    def __init__(
        self,
        character,
        player,
        all_sprites,
        font,
        end_dialog,
        get_input,
        nodes=None,
        start_node='start',
        on_action=None,
        title_font=None,
        click_sound=None,
        safe_insets=(0, 0, 0, 0),
    ):
        self.display_surface = pygame.display.get_surface()
        self.player = player
        self.character = character
        self.font = font
        self.title_font = title_font or font
        self.all_sprites = all_sprites
        self.end_dialog = end_dialog
        self.get_input = get_input
        self.on_action = on_action
        self.click_sound = click_sound
        self.safe_insets = tuple(safe_insets) if safe_insets else (0, 0, 0, 0)

        self.speaker = character.character_data.get('name', 'Trainer') if character else ''
        self.nodes = nodes
        self.current_node_id = start_node if nodes and start_node in nodes else None
        self.pending_action = None

        dw, dh = self.display_surface.get_size()
        sl, _st, sr, sb = self.safe_insets
        box_w = min(920, dw - 84 - sl - sr)
        box_x = sl + (dw - sl - sr - box_w) // 2
        self.box_rect = pygame.Rect(box_x, dh - 166 - sb, box_w, 146)
        self.choice_rects = []
        self.choice_index = 0
        self.pressed_choice = -1

        self.dialog_timer = Timer(220, autostart=True)
        self._chars_shown = 0.0
        self._type_speed = 62.0
        self._last_tick = pygame.time.get_ticks()

        if self.current_node_id is not None:
            self._load_node(self.current_node_id)
        else:
            raw_lines = character.get_dialog() if character else ['...']
            self.dialog_lines = list(raw_lines) if raw_lines else ['...']
            self.choices = []
            self.dialog_index = 0
            self._chars_shown = 0.0

    def _play_click(self):
        if self.click_sound is not None:
            try:
                self.click_sound.play()
            except Exception:
                pass

    def _load_node(self, node_id):
        node = self.nodes[node_id]
        self.current_node_id = node_id
        self.speaker = node.get('speaker', self.speaker)
        lines = node.get('text', ['...'])
        if isinstance(lines, str):
            lines = [lines]
        self.dialog_lines = list(lines) or ['...']
        self.choices = list(node.get('choices', []))
        self.dialog_index = 0
        self.choice_index = 0
        self._chars_shown = 0.0
        self.dialog_timer.activate()

    def _on_last_line(self):
        return self.dialog_index >= len(self.dialog_lines) - 1

    def _line_fully_revealed(self):
        return int(self._chars_shown) >= len(self.dialog_lines[self.dialog_index])

    def _advance(self):
        if self.dialog_timer.active:
            return
        cur_line = self.dialog_lines[self.dialog_index]
        if not self._line_fully_revealed():
            self._chars_shown = float(len(cur_line))
            self.dialog_timer.activate()
            return

        if not self._on_last_line():
            self.dialog_index += 1
            self._chars_shown = 0.0
            self._play_click()
            self.dialog_timer.activate()
            return

        if self.choices:
            self._select_choice(self.choice_index)
            return

        self._play_click()
        node_action = self.nodes[self.current_node_id].get('action') if self.current_node_id else None
        if node_action and self.on_action:
            res = self.on_action(node_action, self.character)
            if res == 'handled':
                return
        self.end_dialog(self.character)

    def _select_choice(self, idx):
        if idx < 0 or idx >= len(self.choices):
            return
        self._play_click()
        choice = self.choices[idx]
        action = choice.get('action')
        nxt = choice.get('next')

        if action and self.on_action:
            res = self.on_action(action, self.character)
            if res == 'close':
                return
            if isinstance(res, str) and res in (self.nodes or {}):
                self._load_node(res)
                return

        if nxt and self.nodes and nxt in self.nodes:
            self._load_node(nxt)
        else:
            self.end_dialog(self.character)

    def handle_touch(self, event):
        dw, dh = self.display_surface.get_size()
        px = event.x * dw if hasattr(event, 'x') else event.pos[0]
        py = event.y * dh if hasattr(event, 'y') else event.pos[1]
        show_choices = self._on_last_line() and self._line_fully_revealed() and bool(self.choices)

        if event.type in (pygame.FINGERDOWN, pygame.MOUSEBUTTONDOWN):
            if show_choices:
                for i, rect in enumerate(self.choice_rects):
                    if rect.inflate(10, 8).collidepoint(px, py):
                        self.pressed_choice = i
                        self.choice_index = i
                        return 'consumed'
            return 'consumed'

        if event.type in (pygame.FINGERUP, pygame.MOUSEBUTTONUP):
            if show_choices:
                for i, rect in enumerate(self.choice_rects):
                    if rect.inflate(10, 8).collidepoint(px, py):
                        self.pressed_choice = -1
                        self._select_choice(i)
                        return 'consumed'
            self.pressed_choice = -1
            if not show_choices:
                self._advance()
            return 'consumed'

        return 'consumed'

    @global_profiler.profile_func()
    def input(self):
        jp = self.get_input()
        show_choices = self._on_last_line() and self._line_fully_revealed() and bool(self.choices)

        if show_choices and not self.dialog_timer.active:
            if jp.get('up'):
                self.choice_index = (self.choice_index - 1) % len(self.choices)
                self._play_click()
                self.dialog_timer.activate()
            elif jp.get('down'):
                self.choice_index = (self.choice_index + 1) % len(self.choices)
                self._play_click()
                self.dialog_timer.activate()
            elif jp.get('B'):
                for i, ch in enumerate(self.choices):
                    if ch.get('is_cancel'):
                        self._select_choice(i)
                        return
                self._select_choice(len(self.choices) - 1)
                return

        if jp.get('A') and not self.dialog_timer.active:
            self._advance()

    def draw(self):
        # 1. Warm cream RPG panel with soft sage border & gentle light shadow
        shadow_rect = self.box_rect.move(0, 5)
        pygame.draw.rect(self.display_surface, (164, 192, 168), shadow_rect, 0, 16)
        pygame.draw.rect(self.display_surface, '#FAFDF5', self.box_rect, 0, 16)
        pygame.draw.rect(self.display_surface, '#4E8A6E', self.box_rect, 3, 16)

        # 2. Fresh meadow-green speaker nameplate pill
        if self.speaker:
            sp_surf = self.title_font.render(self.speaker, True, '#FFFFFF')
            sp_rect = pygame.Rect(self.box_rect.left + 18, self.box_rect.top - 22, sp_surf.get_width() + 28, 34)
            pygame.draw.rect(self.display_surface, '#4CA86B', sp_rect, 0, 10)
            pygame.draw.rect(self.display_surface, '#FFFFFF', sp_rect, 2, 10)
            self.display_surface.blit(sp_surf, sp_surf.get_rect(center=sp_rect.center))

        # 3. Crisp dark-sage word-wrapped typewriter message
        cur_line = self.dialog_lines[self.dialog_index]
        shown_text = cur_line[:int(self._chars_shown)]
        wrapped = _wrap_text(shown_text, self.font, self.box_rect.width - 56)
        y = self.box_rect.top + 26
        for line in wrapped[:3]:
            surf = self.font.render(line, True, '#243C32')
            self.display_surface.blit(surf, (self.box_rect.left + 26, y))
            y += surf.get_height() + 6

        # 4. Continue chevron when fully revealed & no choices
        show_choices = self._on_last_line() and self._line_fully_revealed() and bool(self.choices)
        if self._line_fully_revealed() and not show_choices:
            bob = 3 if (pygame.time.get_ticks() // 280) % 2 == 0 else 0
            cx, cy = self.box_rect.right - 30, self.box_rect.bottom - 22 + bob
            pygame.draw.polygon(self.display_surface, '#4CA86B', [(cx - 8, cy - 6), (cx + 8, cy - 6), (cx, cy + 6)])

        # 5. Warm light branching choice buttons stacked neatly above the right side
        self.choice_rects = []
        if show_choices:
            bw = 320
            bh = 42
            gap = 9
            total_h = len(self.choices) * bh + max(0, len(self.choices) - 1) * gap
            start_y = self.box_rect.top - total_h - 20
            rx = self.box_rect.right - bw - 8
            for i, ch in enumerate(self.choices):
                rect = pygame.Rect(rx, start_y + i * (bh + gap), bw, bh)
                selected = (i == self.choice_index)
                bg = '#4CA86B' if selected else '#F3F9EE'
                border = '#327A4B' if selected else '#6AA182'
                tc = '#FFFFFF' if selected else '#264236'
                draw_tactile_btn(
                    self.display_surface,
                    rect,
                    ch['label'],
                    self.title_font,
                    bg=bg,
                    border=border,
                    text_color=tc,
                    elevation=3,
                    pressed=(i == self.pressed_choice),
                    radius=10,
                )
                self.choice_rects.append(rect)

    @global_profiler.profile_func()
    def update(self):
        now = pygame.time.get_ticks()
        dt = min(0.1, max(0.0, (now - self._last_tick) / 1000.0))
        self._last_tick = now
        self._chars_shown += self._type_speed * dt
        self.dialog_timer.update()
        self.input()
        self.draw()
