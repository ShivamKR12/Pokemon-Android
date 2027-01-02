import math
from settings import *
from debug import global_profiler


class Button(pygame.sprite.Sprite):
    @global_profiler.profile_func()
    def __init__(self, pos, surf, groups, key):
        super().__init__(groups)
        self.image = surf
        self.pressed_image = surf.copy()
        self.pressed_image.set_alpha(255)
        self.key = key
        self.rect = self.image.get_rect(center=pos)
        self.pressed = False


class JoyPad:
    """
    Dual-mode, left/right-mirrored, cutout-safe light meadow touch controls:
      - control_mode: 'joystick' (floating analog stick) OR 'dpad' (classic 4-arrow keys)
      - control_side: 'left' (move left, A/B right) OR 'right' (move right, A/B left)
      - safe_insets: (left, top, right, bottom) from Android DisplayCutout API
    Harmonized in frosted cream & sage green to blend with bright overworld art!
    """

    @global_profiler.profile_func()
    def __init__(self, font, control_mode='joystick', control_side='left', safe_insets=(0, 0, 0, 0)):
        self.display_surface = pygame.display.get_surface()
        self.font = font
        self.control_mode = control_mode if control_mode in ('joystick', 'dpad') else 'joystick'
        self.control_side = control_side if control_side in ('left', 'right') else 'left'
        self.safe_insets = tuple(safe_insets) if safe_insets else (0, 0, 0, 0)

        self.input_state = {
            'up': False, 'down': False, 'left': False, 'right': False,
            'A': False, 'B': False, 'start': False, 'pause': False,
        }
        self.just_pressed = self.input_state.copy()

        # Multi-touch tracking
        self.joy_finger_id = None
        self.button_fingers = {}
        self.last_touch_pos = None

        # Layout metrics scaled safely inside logical height
        self.btn_r = max(34, int(WINDOW_HEIGHT * 0.082))
        self.btn_d = self.btn_r * 2
        self.joy_base_r = max(58, int(WINDOW_HEIGHT * 0.145))
        self.joy_knob_r = max(24, int(self.joy_base_r * 0.42))

        self.buttons = pygame.sprite.Group()
        self.dpad_buttons = pygame.sprite.Group()
        self._build_surfaces()
        self._build_buttons()

    def set_display(self, display_surface, safe_insets=(0, 0, 0, 0)):
        self.display_surface = display_surface
        self.safe_insets = tuple(safe_insets) if safe_insets else (0, 0, 0, 0)
        self.release_all()
        self._build_buttons()

    def _canvas_size(self):
        return self.display_surface.get_size()

    def _build_surfaces(self):
        bd = self.joy_base_r * 2 + 6
        self.joy_base_idle = pygame.Surface((bd, bd), pygame.SRCALPHA, 32).convert_alpha()
        pygame.draw.circle(self.joy_base_idle, (248, 253, 242, 118), (bd // 2, bd // 2), self.joy_base_r)
        pygame.draw.circle(self.joy_base_idle, (78, 134, 98, 165), (bd // 2, bd // 2), self.joy_base_r, 3)

        self.joy_base_active = pygame.Surface((bd, bd), pygame.SRCALPHA, 32).convert_alpha()
        pygame.draw.circle(self.joy_base_active, (248, 253, 242, 168), (bd // 2, bd // 2), self.joy_base_r)
        pygame.draw.circle(self.joy_base_active, (64, 152, 96, 225), (bd // 2, bd // 2), self.joy_base_r, 3)

        kd = self.joy_knob_r * 2 + 4
        self.joy_knob_idle = pygame.Surface((kd, kd), pygame.SRCALPHA, 32).convert_alpha()
        pygame.draw.circle(self.joy_knob_idle, (255, 255, 252, 185), (kd // 2, kd // 2), self.joy_knob_r)
        pygame.draw.circle(self.joy_knob_idle, (78, 138, 102, 200), (kd // 2, kd // 2), self.joy_knob_r, 2)

        self.joy_knob_active = pygame.Surface((kd, kd), pygame.SRCALPHA, 32).convert_alpha()
        pygame.draw.circle(self.joy_knob_active, (78, 174, 110, 225), (kd // 2, kd // 2), self.joy_knob_r)
        pygame.draw.circle(self.joy_knob_active, (255, 255, 255, 245), (kd // 2, kd // 2), self.joy_knob_r, 2)

    def _build_buttons(self):
        self.buttons.empty()
        self.dpad_buttons.empty()

        dw, dh = self._canvas_size()
        sl, st, sr, sb = self.safe_insets
        r = self.btn_r
        d = self.btn_d
        move_left = (self.control_side == 'left')
        btn_font = pygame.font.Font(None, max(26, int(r * 0.86)))
        small_font = pygame.font.Font(None, max(21, int(r * 0.58)))

        step = int(r * 1.44)
        edge_l = 30 + sl
        edge_r = 30 + sr
        edge_b = 24 + sb
        edge_t = 28 + st

        # Idle joystick / D-pad / A-B mirror cleanly respecting Android DisplayCutout safe insets
        if move_left:
            self.joy_idle_center = (self.joy_base_r + edge_l, dh - self.joy_base_r - edge_b)
            a_pos = (dw - r - edge_r, dh - r - edge_b)
            b_pos = (dw - r - edge_r - int(r * 2.15), dh - r - edge_b - int(r * 1.05))
            mcx = r + step + edge_l - 4
        else:
            self.joy_idle_center = (dw - self.joy_base_r - edge_r, dh - self.joy_base_r - edge_b)
            a_pos = (r + edge_l, dh - r - edge_b)
            b_pos = (r + edge_l + int(r * 2.15), dh - r - edge_b - int(r * 1.05))
            mcx = dw - r - step - edge_r + 4

        self.joy_anchor = self.joy_idle_center
        self.joy_knob = self.joy_idle_center
        self.joy_active = False

        # Top utility pills (safe from top notch AND left/right punch-hole!)
        start_pos = (dw // 2, edge_t + 6)
        pause_pos = (edge_l + 22, edge_t + 6)

        def make_circle_btn(label, fill_rgb, border_rgb, alpha=192):
            surf = pygame.Surface((d, d), pygame.SRCALPHA, 32).convert_alpha()
            pygame.draw.circle(surf, (*fill_rgb, alpha), (r, r), r)
            pygame.draw.circle(surf, (*border_rgb, min(255, alpha + 50)), (r, r), r, 3)
            txt = btn_font.render(label, True, (255, 255, 255))
            surf.blit(txt, txt.get_rect(center=(r, r)))
            return surf

        def make_pill_btn(label):
            txt = small_font.render(label, True, (42, 74, 58))
            pad_x = 16
            pw = txt.get_width() + pad_x * 2
            ph = max(34, int(r * 0.78))
            surf = pygame.Surface((pw, ph), pygame.SRCALPHA, 32).convert_alpha()
            pygame.draw.rect(surf, (250, 253, 244, 212), (0, 0, pw, ph), 0, ph // 2)
            pygame.draw.rect(surf, (78, 138, 102, 220), (0, 0, pw, ph), 2, ph // 2)
            surf.blit(txt, txt.get_rect(center=(pw // 2, ph // 2)))
            return surf

        Button(a_pos, make_circle_btn('A', (72, 168, 104), (255, 255, 255)), self.buttons, 'A')
        Button(b_pos, make_circle_btn('B', (224, 96, 86), (255, 255, 255)), self.buttons, 'B')
        Button(start_pos, make_pill_btn('DEX'), self.buttons, 'start')
        Button(pause_pos, make_pill_btn('II'), self.buttons, 'pause')

        # Classic 4-arrow D-pad (frosted cream discs + crisp sage arrows!)
        mcy = dh - r - step - edge_b
        sz = max(12, int(r * 0.36))
        for key, pos, pts in (
            ('up', (mcx, mcy - step), [(r, r - sz), (r - sz, r + sz // 2), (r + sz, r + sz // 2)]),
            ('down', (mcx, mcy + step), [(r, r + sz), (r - sz, r - sz // 2), (r + sz, r - sz // 2)]),
            ('left', (mcx - step, mcy), [(r - sz, r), (r + sz // 2, r - sz), (r + sz // 2, r + sz)]),
            ('right', (mcx + step, mcy), [(r + sz, r), (r - sz // 2, r - sz), (r - sz // 2, r + sz)]),
        ):
            surf = pygame.Surface((d, d), pygame.SRCALPHA, 32).convert_alpha()
            pygame.draw.circle(surf, (248, 253, 242, 190), (r, r), r)
            pygame.draw.circle(surf, (78, 138, 102, 215), (r, r), r, 3)
            pygame.draw.polygon(surf, (42, 82, 62, 240), pts)
            Button(pos, surf, self.dpad_buttons, key)

    def set_control_mode(self, mode):
        if mode in ('joystick', 'dpad') and mode != self.control_mode:
            self.control_mode = mode
            self.release_all()

    def set_control_side(self, side):
        if side in ('left', 'right') and side != self.control_side:
            self.control_side = side
            self.release_all()
            self._build_buttons()

    def release_all(self):
        self.joy_finger_id = None
        self.joy_active = False
        self.joy_anchor = self.joy_idle_center
        self.joy_knob = self.joy_idle_center
        self.button_fingers.clear()
        for b in self.buttons:
            b.pressed = False
        for b in self.dpad_buttons:
            b.pressed = False
        for k in self.input_state:
            self.input_state[k] = False
        self.last_touch_pos = None

    def _update_joystick_vector(self, px, py):
        ax, ay = self.joy_anchor
        dx = px - ax
        dy = py - ay
        dist = math.hypot(dx, dy)
        max_r = float(self.joy_base_r)
        if dist > max_r:
            scale = max_r / dist
            kx, ky = ax + dx * scale, ay + dy * scale
        else:
            kx, ky = px, py
        self.joy_knob = (int(kx), int(ky))

        deadzone = max_r * 0.22
        nx = dx / max_r if dist > deadzone else 0.0
        ny = dy / max_r if dist > deadzone else 0.0

        prev_up, prev_down = self.input_state['up'], self.input_state['down']
        prev_left, prev_right = self.input_state['left'], self.input_state['right']

        up = ny < -0.32
        down = ny > 0.32
        left = nx < -0.32
        right = nx > 0.32

        self.input_state['up'] = up
        self.input_state['down'] = down
        self.input_state['left'] = left
        self.input_state['right'] = right

        if up and not prev_up: self.just_pressed['up'] = True
        if down and not prev_down: self.just_pressed['down'] = True
        if left and not prev_left: self.just_pressed['left'] = True
        if right and not prev_right: self.just_pressed['right'] = True

    def _hit_button_groups(self, touch_pos, include_dpad, include_actions=True):
        for btn in self.buttons:
            if not include_actions and btn.key in ('A', 'B', 'start'):
                continue
            if btn.rect.inflate(16, 16).collidepoint(touch_pos):
                return btn
        if include_dpad:
            for btn in self.dpad_buttons:
                if btn.rect.inflate(14, 14).collidepoint(touch_pos):
                    return btn
        return None

    @global_profiler.profile_func()
    def process_input(self, event, allow_movement=True):
        dw, dh = self._canvas_size()
        sl, st, sr, sb = self.safe_insets
        px = event.x * dw
        py = event.y * dh
        fid = getattr(event, 'finger_id', 0)

        if event.type == pygame.FINGERDOWN:
            self.last_touch_pos = (px, py)
            hit = self._hit_button_groups(
                (px, py),
                include_dpad=(allow_movement and self.control_mode == 'dpad'),
                include_actions=allow_movement,
            )
            if hit is not None:
                self.button_fingers[fid] = hit.key
                hit.pressed = True
                if not self.input_state[hit.key]:
                    self.just_pressed[hit.key] = True
                self.input_state[hit.key] = True
                return

            if allow_movement and self.control_mode == 'joystick' and self.joy_finger_id is None and event.y > 0.14:
                in_zone = (event.x < 0.52) if self.control_side == 'left' else (event.x > 0.48)
                if in_zone:
                    self.joy_finger_id = fid
                    self.joy_active = True
                    pad = self.joy_base_r + 10
                    if self.control_side == 'left':
                        ax = max(pad + sl, min(dw * 0.46, px))
                    else:
                        ax = max(dw * 0.54, min(dw - pad - sr, px))
                    ay = max(pad + 44 + st, min(dh - pad - sb, py))
                    self.joy_anchor = (int(ax), int(ay))
                    self.joy_knob = (int(ax), int(ay))
                    self._update_joystick_vector(px, py)

        elif event.type == pygame.FINGERMOTION:
            self.last_touch_pos = (px, py)
            if allow_movement and self.control_mode == 'joystick' and fid == self.joy_finger_id:
                self._update_joystick_vector(px, py)
            elif allow_movement and self.control_mode == 'dpad' and fid in self.button_fingers:
                old_key = self.button_fingers[fid]
                if old_key in ('up', 'down', 'left', 'right'):
                    new_hit = self._hit_button_groups((px, py), include_dpad=True)
                    if new_hit is not None and new_hit.key != old_key and new_hit.key in ('up', 'down', 'left', 'right'):
                        self.input_state[old_key] = False
                        for b in self.dpad_buttons:
                            if b.key == old_key: b.pressed = False
                        self.button_fingers[fid] = new_hit.key
                        new_hit.pressed = True
                        self.input_state[new_hit.key] = True
                        self.just_pressed[new_hit.key] = True

        elif event.type == pygame.FINGERUP:
            if fid == self.joy_finger_id:
                self.joy_finger_id = None
                self.joy_active = False
                self.joy_anchor = self.joy_idle_center
                self.joy_knob = self.joy_idle_center
                for k in ('up', 'down', 'left', 'right'):
                    self.input_state[k] = False
            elif fid in self.button_fingers:
                key = self.button_fingers.pop(fid)
                still_held = key in self.button_fingers.values()
                if not still_held:
                    self.input_state[key] = False
                for grp in (self.buttons, self.dpad_buttons):
                    for b in grp:
                        if b.key == key and not still_held:
                            b.pressed = False
            self.last_touch_pos = None

    @global_profiler.profile_func()
    def reset_just_pressed(self):
        for key in self.just_pressed:
            self.just_pressed[key] = False

    @global_profiler.profile_func()
    def draw(self, show_controls=True, show_pills=True):
        for button in self.buttons:
            if button.key in ('A', 'B') and not show_controls:
                continue
            if button.key == 'start' and not show_controls:
                continue
            if button.key == 'pause' and not show_pills:
                continue
            if button.pressed:
                self.display_surface.blit(button.pressed_image, (button.rect.left + 2, button.rect.top + 2))
            else:
                self.display_surface.blit(button.image, button.rect)

        if not show_controls:
            return

        if self.control_mode == 'joystick':
            base = self.joy_base_active if self.joy_active else self.joy_base_idle
            knob = self.joy_knob_active if self.joy_active else self.joy_knob_idle
            self.display_surface.blit(base, base.get_rect(center=self.joy_anchor))
            self.display_surface.blit(knob, knob.get_rect(center=self.joy_knob))
        else:
            for button in self.dpad_buttons:
                if button.pressed:
                    self.display_surface.blit(button.pressed_image, (button.rect.left + 2, button.rect.top + 2))
                else:
                    self.display_surface.blit(button.image, button.rect)

    @global_profiler.profile_func()
    def update(self, event):
        self.process_input(event)
        self.draw()
