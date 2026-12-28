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
    Mobile-first Pokemon RPG controls supporting two live-switchable schemas:
      - 'joystick': Floating left-side analog-style virtual joystick (semi-transparent
                    when idle; anchors where your thumb lands on the left half and
                    keeps the ring fixed while only the thumb knob moves!) + right-side A/B.
      - 'dpad':     Classic left-side 4-way D-pad + right-side A/B.
    True multi-touch tracks joystick finger separately from action buttons.
    """

    @global_profiler.profile_func()
    def __init__(self, font, control_mode='joystick'):
        self.display_surface = pygame.display.get_surface()
        self.font = font
        self.control_mode = control_mode if control_mode in ('joystick', 'dpad') else 'joystick'

        self.input_state = {
            'up': False, 'down': False, 'left': False, 'right': False,
            'A': False, 'B': False, 'start': False, 'pause': False,
        }
        self.just_pressed = self.input_state.copy()

        # Multi-touch tracking
        self.joy_finger_id = None
        self.button_fingers = {}  # finger_id -> key
        self.last_touch_pos = None

        # Layout metrics scaled safely inside 960x540 (edge-to-edge safe margins)
        self.btn_r = max(34, int(min(WINDOW_WIDTH, WINDOW_HEIGHT) * 0.082))
        self.btn_d = self.btn_r * 2
        self.joy_base_r = max(58, int(min(WINDOW_WIDTH, WINDOW_HEIGHT) * 0.145))
        self.joy_knob_r = max(24, int(self.joy_base_r * 0.42))
        self.joy_idle_center = (self.joy_base_r + 36, WINDOW_HEIGHT - self.joy_base_r - 26)
        self.joy_anchor = self.joy_idle_center
        self.joy_knob = self.joy_idle_center
        self.joy_active = False

        self.buttons = pygame.sprite.Group()
        self.dpad_buttons = pygame.sprite.Group()
        self._build_surfaces()
        self._build_buttons()

    def _build_surfaces(self):
        # Pre-render floating joystick base & knob surfaces once
        bd = self.joy_base_r * 2 + 6
        self.joy_base_idle = pygame.Surface((bd, bd), pygame.SRCALPHA, 32).convert_alpha()
        pygame.draw.circle(self.joy_base_idle, (18, 28, 26, 72), (bd // 2, bd // 2), self.joy_base_r)
        pygame.draw.circle(self.joy_base_idle, (235, 245, 240, 110), (bd // 2, bd // 2), self.joy_base_r, 3)

        self.joy_base_active = pygame.Surface((bd, bd), pygame.SRCALPHA, 32).convert_alpha()
        pygame.draw.circle(self.joy_base_active, (18, 28, 26, 125), (bd // 2, bd // 2), self.joy_base_r)
        pygame.draw.circle(self.joy_base_active, (255, 215, 110, 200), (bd // 2, bd // 2), self.joy_base_r, 3)

        kd = self.joy_knob_r * 2 + 4
        self.joy_knob_idle = pygame.Surface((kd, kd), pygame.SRCALPHA, 32).convert_alpha()
        pygame.draw.circle(self.joy_knob_idle, (220, 235, 230, 110), (kd // 2, kd // 2), self.joy_knob_r)
        pygame.draw.circle(self.joy_knob_idle, (255, 255, 255, 140), (kd // 2, kd // 2), self.joy_knob_r, 2)

        self.joy_knob_active = pygame.Surface((kd, kd), pygame.SRCALPHA, 32).convert_alpha()
        pygame.draw.circle(self.joy_knob_active, (245, 210, 105, 225), (kd // 2, kd // 2), self.joy_knob_r)
        pygame.draw.circle(self.joy_knob_active, (255, 255, 255, 245), (kd // 2, kd // 2), self.joy_knob_r, 2)

    def _build_buttons(self):
        self.buttons.empty()
        self.dpad_buttons.empty()

        r = self.btn_r
        d = self.btn_d
        btn_font = pygame.font.Font(None, max(24, int(r * 0.82)))
        small_font = pygame.font.Font(None, max(21, int(r * 0.58)))

        # Action buttons A & B on the RIGHT side (mobile thumb-arc ergonomics!)
        a_pos = (WINDOW_WIDTH - r - 34, WINDOW_HEIGHT - r - 28)
        b_pos = (WINDOW_WIDTH - r - 34 - int(r * 2.15), WINDOW_HEIGHT - r - 28 - int(r * 1.10))

        # Top HUD utility pills (Menu for Monster Dex, II for Pause/Settings)
        start_pos = (WINDOW_WIDTH // 2, 32)
        pause_pos = (48, 32)

        def make_circle_btn(label, fill_rgb, border_rgb, alpha=165):
            surf = pygame.Surface((d, d), pygame.SRCALPHA, 32).convert_alpha()
            pygame.draw.circle(surf, (*fill_rgb, alpha), (r, r), r)
            pygame.draw.circle(surf, (*border_rgb, min(255, alpha + 55)), (r, r), r, 3)
            txt = btn_font.render(label, True, COLORS['white'])
            surf.blit(txt, txt.get_rect(center=(r, r)))
            return surf

        def make_pill_btn(label, fill_rgb=(24, 34, 32)):
            txt = small_font.render(label, True, COLORS['white'])
            pad_x = 16
            pw = txt.get_width() + pad_x * 2
            ph = max(34, int(r * 0.78))
            surf = pygame.Surface((pw, ph), pygame.SRCALPHA, 32).convert_alpha()
            pygame.draw.rect(surf, (*fill_rgb, 170), (0, 0, pw, ph), 0, ph // 2)
            pygame.draw.rect(surf, (240, 210, 120, 170), (0, 0, pw, ph), 2, ph // 2)
            surf.blit(txt, txt.get_rect(center=(pw // 2, ph // 2)))
            return surf

        Button(a_pos, make_circle_btn('A', (38, 120, 82), (170, 240, 195)), self.buttons, 'A')
        Button(b_pos, make_circle_btn('B', (158, 52, 48), (245, 180, 170)), self.buttons, 'B')
        Button(start_pos, make_pill_btn('DEX'), self.buttons, 'start')
        Button(pause_pos, make_pill_btn('II'), self.buttons, 'pause')

        # Left-side D-pad buttons (used when control_mode == 'dpad')
        step = int(r * 1.44)
        lcx = r + step + 26
        lcy = WINDOW_HEIGHT - r - step - 22
        arrow_surf = btn_font.render('v', True, COLORS['white'])
        for key, pos, rot in (
            ('up', (lcx, lcy - step), 180),
            ('down', (lcx, lcy + step), 0),
            ('left', (lcx - step, lcy), -90),
            ('right', (lcx + step, lcy), 90),
        ):
            surf = pygame.Surface((d, d), pygame.SRCALPHA, 32).convert_alpha()
            pygame.draw.circle(surf, (28, 36, 36, 150), (r, r), r)
            pygame.draw.circle(surf, (220, 235, 230, 140), (r, r), r, 2)
            a_img = pygame.transform.rotate(arrow_surf, rot)
            surf.blit(a_img, a_img.get_rect(center=(r, r)))
            Button(pos, surf, self.dpad_buttons, key)

    def set_control_mode(self, mode):
        if mode in ('joystick', 'dpad') and mode != self.control_mode:
            self.control_mode = mode
            self.release_all()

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

    def _hit_button_groups(self, touch_pos, include_dpad):
        for btn in self.buttons:
            if btn.rect.inflate(16, 16).collidepoint(touch_pos):
                return btn
        if include_dpad:
            for btn in self.dpad_buttons:
                if btn.rect.inflate(14, 14).collidepoint(touch_pos):
                    return btn
        return None

    @global_profiler.profile_func()
    def process_input(self, event):
        px = event.x * WINDOW_WIDTH
        py = event.y * WINDOW_HEIGHT
        fid = getattr(event, 'finger_id', 0)

        if event.type == pygame.FINGERDOWN:
            self.last_touch_pos = (px, py)
            hit = self._hit_button_groups((px, py), include_dpad=(self.control_mode == 'dpad'))
            if hit is not None:
                self.button_fingers[fid] = hit.key
                hit.pressed = True
                if not self.input_state[hit.key]:
                    self.just_pressed[hit.key] = True
                self.input_state[hit.key] = True
                return

            # Floating left-side virtual joystick: anchors right where thumb lands!
            if self.control_mode == 'joystick' and self.joy_finger_id is None and event.x < 0.52 and event.y > 0.14:
                self.joy_finger_id = fid
                self.joy_active = True
                pad = self.joy_base_r + 10
                ax = max(pad, min(WINDOW_WIDTH * 0.46, px))
                ay = max(pad + 44, min(WINDOW_HEIGHT - pad, py))
                self.joy_anchor = (int(ax), int(ay))
                self.joy_knob = (int(ax), int(ay))
                self._update_joystick_vector(px, py)

        elif event.type == pygame.FINGERMOTION:
            self.last_touch_pos = (px, py)
            if self.control_mode == 'joystick' and fid == self.joy_finger_id:
                self._update_joystick_vector(px, py)
            elif self.control_mode == 'dpad' and fid in self.button_fingers:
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
    def draw(self, show_controls=True):
        # Action buttons & top pills
        for button in self.buttons:
            if not show_controls and button.key in ('A', 'B'):
                continue
            if button.pressed:
                pos = (button.rect.left + 2, button.rect.top + 2)
                self.display_surface.blit(button.pressed_image, pos)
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
                    pos = (button.rect.left + 2, button.rect.top + 2)
                    self.display_surface.blit(button.pressed_image, pos)
                else:
                    self.display_surface.blit(button.image, button.rect)

    @global_profiler.profile_func()
    def update(self, event):
        self.process_input(event)
        self.draw()
