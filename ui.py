from settings import *
from debug import global_profiler


class Button(pygame.sprite.Sprite):
    @global_profiler.profile_func()
    def __init__(self, pos, surf, groups, key):
        super().__init__(groups)
        
        # sprite setup
        self.image = surf
        self.pressed_image = surf.copy()
        self.pressed_image.set_alpha(255)
        self.key = key
        self.rect = self.image.get_rect(center = pos)
        self.pressed = False

class JoyPad:
    @global_profiler.profile_func()
    def __init__(self, font):
        self.display_surface = pygame.display.get_surface()
        self.buttons = pygame.sprite.Group()
        self.font = font

        # button data (scaled proportionally with safe margins so nothing clips on edge-to-edge screens)
        btn_r = max(36, int(min(WINDOW_WIDTH, WINDOW_HEIGHT) * 0.088))
        btn_d = btn_r * 2
        dpad_step = int(btn_r * 1.48)
        right_cx = WINDOW_WIDTH - btn_r - dpad_step - 24
        bottom_cy = WINDOW_HEIGHT - btn_r - dpad_step - 20
        button_data = {
            'up': {'pos': (right_cx, bottom_cy - dpad_step)},
            'down': {'pos': (right_cx, bottom_cy + dpad_step)},
            'left': {'pos': (right_cx - dpad_step, bottom_cy)},
            'right': {'pos': (right_cx + dpad_step, bottom_cy)},
            'A': {'pos': (btn_r + int(btn_r * 2.1), WINDOW_HEIGHT - btn_r - 24)},
            'B': {'pos': (btn_r + 28, WINDOW_HEIGHT - btn_r - int(btn_r * 2.0))},
            'start': {'pos': (WINDOW_WIDTH // 2, 34)},
        }

        self.last_touch_pos = None
        
        # button graphics
        btn_font = pygame.font.Font(None, max(24, int(btn_r * 0.8)))
        arrow_surf = btn_font.render('v', True, COLORS['white'])
        button_surfs = {
            'up': pygame.transform.rotate(arrow_surf, 180),
            'down': pygame.transform.rotate(arrow_surf, 0),
            'left': pygame.transform.rotate(arrow_surf, -90),
            'right': pygame.transform.rotate(arrow_surf, 90),
            'A': btn_font.render('A', True, COLORS['white']),
            'B': btn_font.render('B', True, COLORS['white']),
            'start': pygame.font.Font(None, max(22, int(btn_r * 0.62))).render('Menu', True, COLORS['white']),
        }

        # create buttons
        for key, data in button_data.items():
            text_surf = button_surfs[key]

            if key == 'start':
                # rectangular start button
                padding = 18
                width = text_surf.get_width() + padding * 2
                height = max(38, int(btn_r * 0.85))
                
                surf = pygame.Surface((width, height), pygame.SRCALPHA, 32).convert_alpha()
                pygame.draw.rect(surf, (*pygame.Color(COLORS['dark'])[:3], 135), (0, 0, width, height), 0, height // 2)
                text_rect = text_surf.get_rect(center = (width / 2, height / 2))
            
            else: 
                # circular buttons
                surf = pygame.Surface((btn_d, btn_d), pygame.SRCALPHA, 32).convert_alpha()
                pygame.draw.circle(surf, (*pygame.Color(COLORS['dark'])[:3], 135), (btn_r, btn_r), btn_r)
                text_rect = text_surf.get_rect(center = (btn_r, btn_r))
            
            surf.blit(text_surf, text_rect)
            button_surf = surf
            Button(data['pos'], button_surf, self.buttons, key)

        # input state
        self.input_state = {
            'up': False, 'down': False, 'left': False, 'right': False,
            'A': False, 'B': False, 'start': False,
        }
        self.just_pressed = self.input_state.copy()

    @global_profiler.profile_func()
    def process_input(self, event):
        if event.type in (pygame.FINGERDOWN, pygame.FINGERMOTION):
            touch_pos = (event.x * WINDOW_WIDTH, event.y * WINDOW_HEIGHT)
            
            # check buttons
            self.last_touch_pos = touch_pos
            for button in self.buttons:
                if button.rect.collidepoint(touch_pos):
                    if not button.pressed:
                        button.pressed = True
                        self.input_state[button.key] = True
                        self.just_pressed[button.key] = True

        if event.type == pygame.FINGERUP:
            # reset all buttons
            for button in self.buttons:
                button.pressed = False
                self.input_state[button.key] = False
            self.last_touch_pos = None

    @global_profiler.profile_func()
    def reset_just_pressed(self):
        for key in self.just_pressed:
            self.just_pressed[key] = False

    @global_profiler.profile_func()
    def draw(self):
        for button in self.buttons:
            # pressed state
            if button.pressed:
                pos = button.rect.topleft + vector(2, 2)
                self.display_surface.blit(button.pressed_image, pos)
            else:
                self.display_surface.blit(button.image, button.rect)

    @global_profiler.profile_func()
    def update(self, event):
        self.process_input(event)
        self.draw()
