from os.path import join, dirname, abspath
from random import randint
try:
    from java import jclass
except ImportError:
    jclass = None

from settings import *
from game_data import *
from sprites import *
from entities import Player, Character
from groups import AllSprites
from dialog import DialogTree
from monster_index import MonsterIndex
from battle import Battle
from timer import Timer # type: ignore
from evolution import Evolution
from ui import JoyPad
from support import *
from debug import debug, global_profiler
from monster import Monster
from android_lifecycle import LifecycleManager, is_back_event, is_edge_touch, open_url
import json
import os


BASE_DIR = dirname(abspath(__file__))

class Game:
	# general
	@global_profiler.profile_func()
	def __init__(self):
		pygame.init()
		self.display_surface = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SCALED | pygame.FULLSCREEN)
		self.clock = pygame.time.Clock()
		self.lifecycle = LifecycleManager(
			has_audio=True,
			on_pause=lambda: global_profiler.save_report(directory = BASE_DIR),
			on_volume_scale=self._apply_audio_duck,
		)

		# timers
		self.dialog_cooldown = Timer(500)
		self.encounter_timer = Timer(2000, func = self.monster_encounter)

		# player monsters 
		self.player_monsters = {
			0: Monster('Ivieron', 32),
			1: Monster('Atrox', 15),
			2: Monster('Cindrill', 16),
			3: Monster('Atrox', 10),
			4: Monster('Sparchu', 11),
			5: Monster('Gulfin', 9),
			6: Monster('Jacana', 10),
		}

		# randomize xp
		for monster in self.player_monsters.values():
			monster.xp += randint(0,monster.level * 100)
		self.test_monsters = {
			0: Monster('Finsta', 15),
			1: Monster('Pouch', 13),
			2: Monster('Larvea', 12),
		}

		# groups 
		self.all_sprites = AllSprites(zoom = 1.0)
		self.collision_sprites = pygame.sprite.Group()
		self.character_sprites = pygame.sprite.Group()
		self.transition_sprites = pygame.sprite.Group()
		self.monster_sprites = pygame.sprite.Group()
		
		# transition / tint
		self.transition_target = None
		self.tint_surf = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT))
		self.tint_mode = 'untint'
		self.tint_progress = 0
		self.tint_direction = -1
		self.tint_speed = 600

		# unified input
		self.input_state = {
			'up': False, 'down': False, 'left': False, 'right': False,
			'A': False, 'B': False, 'start': False, 'escape': False, 'pause': False
		}
		self.just_pressed = self.input_state.copy()

		# persistent settings (debug OFF by default, floating left joystick + right A/B by default!)
		self.settings_path = join(os.path.expanduser("~"), ".pokemon_rpg_settings.json")
		self.game_settings = self._load_settings()

		# initial setup
		self.import_assets()
		self.setup(self.tmx_maps['world'], 'house')
		if self.game_settings['audio_enabled']:
			self.audio['overworld'].play(-1)

		# overlays & top-level screen state ('MENU', 'SETTINGS', 'PLAYING', 'PAUSED')
		self.screen_state = 'MENU'
		self._settings_return_state = 'MENU'
		self.dialog_tree = None
		self.monster_index = MonsterIndex(self.player_monsters, self.fonts, self.monster_frames)
		self.index_open = False
		self.battle = None
		self.evolution = None
		self.game_over = False
		self.joypad = JoyPad(self.fonts['big'], control_mode=self.game_settings['control_mode'])
		self._menu_anim = 0.0
		self._menu_buttons = {}
		self._social_icons = {}
		for _k in ('itch', 'github'):
			try:
				_s = pygame.image.load(join(BASE_DIR, 'assets', 'social', f'{_k}.png')).convert_alpha()
				_s = pygame.transform.scale(_s, (48, 48))
				self._social_icons[_k] = to_fast_colorkey(_s)
			except Exception:
				pass
		self._dim_menu = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA, 32).convert_alpha()
		self._dim_menu.fill((12, 34, 28, 195))
		self._dim_settings = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA, 32).convert_alpha()
		self._dim_settings.fill((12, 30, 26, 215))
		self._dim_pause = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA, 32).convert_alpha()
		self._dim_pause.fill((10, 24, 20, 205))
		print(f"[SURF] driver={pygame.display.get_driver()} bits={self.display_surface.get_bitsize()} masks={self.display_surface.get_masks()} flags={self.display_surface.get_flags()}")
		self._perf_timer = 0
		self._perf_frames = 0
		self._perf_upd = 0.0
		self._perf_draw = 0.0
		self._perf_flip = 0.0
		self._apply_audio_setting()

	def _load_settings(self):
		defaults = {'control_mode': 'joystick', 'debug': False, 'audio_enabled': True}
		try:
			if os.path.exists(self.settings_path):
				with open(self.settings_path, 'r', encoding='utf-8') as f:
					loaded = json.load(f)
					for k in defaults:
						if k in loaded:
							defaults[k] = loaded[k]
		except Exception:
			pass
		return defaults

	def _save_settings(self):
		try:
			with open(self.settings_path, 'w', encoding='utf-8') as f:
				json.dump(self.game_settings, f)
		except Exception:
			pass

	def _apply_audio_setting(self):
		if not hasattr(self, 'audio'):
			return
		base = 1.0 if self.game_settings.get('audio_enabled', True) else 0.0
		duck = self.lifecycle.volume_scale if hasattr(self, 'lifecycle') else 1.0
		vol = max(0.0, min(1.0, base * duck))
		for snd in self.audio.values():
			try:
				snd.set_volume(vol)
			except Exception:
				pass

	@global_profiler.profile_func()
	def import_assets(self):
		self.tmx_maps = tmx_importer('data', 'maps')

		self.overworld_frames = {
			'water': import_folder('graphics', 'tilesets', 'water'),
			'coast': coast_importer(24, 12, 'graphics', 'tilesets', 'coast'),
			'characters': all_character_import('graphics', 'characters')
		}

		self.monster_frames = {
			'icons': import_folder_dict('graphics', 'icons'),
			'monsters': monster_importer(4,2,'graphics', 'monsters'),
			'ui': import_folder_dict('graphics', 'ui'),
			'attacks': attack_importer('graphics', 'attacks')
		}
		self.monster_frames['outlines'] = outline_creator(self.monster_frames['monsters'], 4)
		self.monster_frames['white'] = {}
		
		for monster, data in self.monster_frames['monsters'].items():
			self.monster_frames['white'][monster] = {}
			
			for state, frames in data.items():
				self.monster_frames['white'][monster][state] = []
				
				for frame in frames:
					white_surf = pygame.mask.from_surface(frame).to_surface()
					white_surf.set_colorkey('black')
					self.monster_frames['white'][monster][state].append(white_surf)

		self.fonts = {
			'dialog': pygame.font.Font(join(BASE_DIR, 'graphics', 'fonts', 'PixeloidSans.ttf'), 30),
			'regular': pygame.font.Font(join(BASE_DIR, 'graphics', 'fonts', 'PixeloidSans.ttf'), 18),
			'small': pygame.font.Font(join(BASE_DIR, 'graphics', 'fonts', 'PixeloidSans.ttf'), 14),
            'big': pygame.font.Font(join(BASE_DIR, 'graphics', 'fonts', 'PixeloidSans.ttf'), 60),
			'bold': pygame.font.Font(join(BASE_DIR, 'graphics', 'fonts', 'dogicapixelbold.otf'), 20),
		}
		
		self.bg_frames = import_folder_dict('graphics', 'backgrounds')
		self.start_animation_frames = import_folder('graphics', 'other', 'star animation')

		# scale battle backgrounds (opaque .convert() for <1ms blit!)
		for key, surf in self.bg_frames.items():
			self.bg_frames[key] = pygame.transform.scale(surf, (WINDOW_WIDTH, WINDOW_HEIGHT)).convert()

		# Pre-scale battle UI (avoid pygame-ce-only transform.scale_by)
		self.monster_frames['scaled_ui'] = {key: surf.copy() for key, surf in self.monster_frames['ui'].items()}
		self.monster_frames['scaled_icons'] = {key: surf.copy() for key, surf in self.monster_frames['icons'].items()}
	
		self.audio = audio_importer('audio')

	@global_profiler.profile_func()
	def setup(self, tmx_map, player_start_pos):
		# clear the map
		for group in (self.all_sprites, self.collision_sprites, self.transition_sprites, self.character_sprites):
			group.empty()

		# chunked map terrain background (avoids allocating a giant 5504x5504 ~120MB surface!)
		chunk_tiles = 8
		chunk_px = chunk_tiles * TILE_SIZE
		chunk_map = {}
		for layer in ['Terrain', 'Terrain Top']:
			for x, y, tile_surf in tmx_map.get_layer_by_name(layer).tiles():
				cx, cy = x // chunk_tiles, y // chunk_tiles
				csurf = chunk_map.get((cx, cy))
				if csurf is None:
					csurf = pygame.Surface((chunk_px, chunk_px)).convert()
					chunk_map[(cx, cy)] = csurf
				csurf.blit(tile_surf, ((x - cx * chunk_tiles) * TILE_SIZE, (y - cy * chunk_tiles) * TILE_SIZE))
		bg_chunks = [
			(pygame.Rect(cx * chunk_px, cy * chunk_px, chunk_px, chunk_px), csurf)
			for (cx, cy), csurf in chunk_map.items()
		]
		self.all_sprites.set_bg_chunks(bg_chunks)

		# water 
		for water_obj in tmx_map.get_layer_by_name('Water'):
			for x in range(int(water_obj.x), int(water_obj.x + water_obj.width), TILE_SIZE):
				for y in range(int(water_obj.y), int(water_obj.y + water_obj.height), TILE_SIZE):
					AnimatedSprite((x,y), self.overworld_frames['water'], self.all_sprites, WORLD_LAYERS['water'])

		# coast
		for coast_obj in tmx_map.get_layer_by_name('Coast'):
			terrain_type = coast_obj.properties['terrain']
			side = coast_obj.properties['side']
			AnimatedSprite((coast_obj.x, coast_obj.y), self.overworld_frames['coast'][terrain_type][side], self.all_sprites, WORLD_LAYERS['bg'])
		
		# objects (convert pytmx SRCALPHA tile images to RLE colorkey for ~100x faster ARM64 blits)
		for map_object in tmx_map.get_layer_by_name('Objects'):
			obj_img = to_fast_colorkey(map_object.image)
			if map_object.name == 'top':
				Sprite((map_object.x, map_object.y), obj_img, self.all_sprites, WORLD_LAYERS['top'])
			else:
				CollidableSprite((map_object.x, map_object.y), obj_img, (self.all_sprites, self.collision_sprites))

		# transition objects
		for transition_obj in tmx_map.get_layer_by_name('Transition'):
			TransitionSprite((transition_obj.x, transition_obj.y), (transition_obj.width, transition_obj.height), (transition_obj.properties['target'], transition_obj.properties['pos']), self.transition_sprites)

		# collision objects 
		for collision_obj in tmx_map.get_layer_by_name('Collisions'):
			BorderSprite((collision_obj.x, collision_obj.y), pygame.Surface((collision_obj.width, collision_obj.height)), self.collision_sprites)

		# grass patches 
		for monster_patch in tmx_map.get_layer_by_name('Monsters'):
			MonsterPatchSprite((monster_patch.x, monster_patch.y), to_fast_colorkey(monster_patch.image), (self.all_sprites, self.monster_sprites), monster_patch.properties['biome'], monster_patch.properties['monsters'], monster_patch.properties['level'])

		# entities 
		for entity_obj in tmx_map.get_layer_by_name('Entities'):
			if entity_obj.name == 'Player':
				if entity_obj.properties['pos'] == player_start_pos:
					
					self.player = Player(
						position = (entity_obj.x + entity_obj.width / 2, entity_obj.y - entity_obj.height / 2), 
						animation_frames = self.overworld_frames['characters']['player'], 
						groups = self.all_sprites,
						facing_direction = entity_obj.properties['direction'], 
						collision_sprites = self.collision_sprites)
			
			else:
				Character(
					position = (entity_obj.x + entity_obj.width / 2, entity_obj.y - entity_obj.height / 2), 
					animation_frames = self.overworld_frames['characters'][entity_obj.properties['graphic']], 
					groups = (self.all_sprites, self.collision_sprites, self.character_sprites),
					facing_direction = entity_obj.properties.get('direction', 'down'),
					character_data = TRAINER_DATA[entity_obj.properties['character_id']],
					player = self.player,
					create_dialog = self.create_dialog,
					collision_sprites = self.collision_sprites,
					notice_radius = entity_obj.properties.get('radius', 100),
					is_nurse = entity_obj.properties['character_id'] == 'Nurse',
					notice_sound = self.audio['notice'])

	def input(self):
		# overworld input (blocked while Dex, Dialog, Battle, or Evolution is open)
		if not self.dialog_tree and not self.battle and not self.index_open and not self.evolution and not self.dialog_cooldown.active:
			if self.just_pressed['A']:
				for character in self.character_sprites:
					if check_connections(100, self.player, character):
						self.player.block()
						character.change_facing_direction(self.player.rect.center)
						self.create_dialog(character)
						character.can_rotate = False

	def _draw_rpg_panel_btn(self, label, rect, bg='#1F3E36', border='#E8C15A', text_color='#FFFFFF'):
		pygame.draw.rect(self.display_surface, bg, rect, 0, 12)
		pygame.draw.rect(self.display_surface, border, rect, 3, 12)
		surf = self.fonts['bold'].render(label, True, text_color)
		self.display_surface.blit(surf, surf.get_rect(center=rect.center))
		self._menu_buttons[label] = rect

	def _draw_main_menu(self, dt):
		# Live dimmed overworld behind the RPG title frame (unique Pokemon look!)
		self.all_sprites.draw(self.player)
		self.display_surface.blit(self._dim_menu, (0, 0))

		cx = WINDOW_WIDTH // 2
		self._menu_anim += ANIMATION_SPEED * dt

		# Subtle showcase sprites (Sparchu, Player, Cleaf)
		for name, ox in (('Sparchu', -235), ('Cleaf', 235)):
			frames = self.monster_frames['monsters'].get(name, {}).get('idle', [])
			if frames:
				spr = frames[int(self._menu_anim) % len(frames)]
				self.display_surface.blit(spr, spr.get_rect(center=(cx + ox, int(WINDOW_HEIGHT * 0.56))))

		# Title banner
		title_surf = self.fonts['big'].render("POKEMON RPG", True, '#F7D26A')
		shadow_surf = self.fonts['big'].render("POKEMON RPG", True, '#0D1E1A')
		t_rect = title_surf.get_rect(center=(cx, int(WINDOW_HEIGHT * 0.19)))
		self.display_surface.blit(shadow_surf, t_rect.move(3, 3))
		self.display_surface.blit(title_surf, t_rect)

		sub_surf = self.fonts['regular'].render("EXPLORE • COLLECT • BATTLE", True, '#CFE6D8')
		self.display_surface.blit(sub_surf, sub_surf.get_rect(center=(cx, int(WINDOW_HEIGHT * 0.27))))

		# RPG menu buttons
		self._menu_buttons.clear()
		bw, bh = 250, 56
		gap = 72
		y0 = int(WINDOW_HEIGHT * 0.42)
		self._draw_rpg_panel_btn("PLAY", pygame.Rect(cx - bw // 2, y0, bw, bh), bg='#276B53', border='#F7D26A')
		self._draw_rpg_panel_btn("SETTINGS", pygame.Rect(cx - bw // 2, y0 + gap, bw, bh), bg='#203F4B', border='#9AD1D4')
		self._draw_rpg_panel_btn("QUIT", pygame.Rect(cx - bw // 2, y0 + gap * 2, bw, bh), bg='#5A2727', border='#E89A90')

		# Bespoke pixel-art itch.io & GitHub cross-promo badges (bottom corners)
		if 'itch' in self._social_icons:
			_ir = self._social_icons['itch'].get_rect(bottomleft=(26, WINDOW_HEIGHT - 22))
			self.display_surface.blit(self._social_icons['itch'], _ir)
			self._menu_buttons['__ITCH__'] = _ir.inflate(12, 12)
		if 'github' in self._social_icons:
			_gr = self._social_icons['github'].get_rect(bottomright=(WINDOW_WIDTH - 26, WINDOW_HEIGHT - 22))
			self.display_surface.blit(self._social_icons['github'], _gr)
			self._menu_buttons['__GITHUB__'] = _gr.inflate(12, 12)

	def _draw_settings_menu(self):
		self.all_sprites.draw(self.player)
		self.display_surface.blit(self._dim_settings, (0, 0))

		cx = WINDOW_WIDTH // 2
		panel = pygame.Rect(cx - 260, 46, 520, WINDOW_HEIGHT - 92)
		pygame.draw.rect(self.display_surface, '#182C28', panel, 0, 16)
		pygame.draw.rect(self.display_surface, '#E8C15A', panel, 3, 16)

		title = self.fonts['big'].render("SETTINGS", True, '#F7D26A')
		self.display_surface.blit(title, title.get_rect(center=(cx, 92)))

		self._menu_buttons.clear()
		bw, bh = 420, 56
		ctrl_label = f"CONTROLS: {'JOYSTICK' if self.game_settings['control_mode'] == 'joystick' else 'D-PAD'}"
		dbg_label = f"DEBUG INFO: {'ON' if self.game_settings['debug'] else 'OFF'}"
		aud_label = f"AUDIO: {'ON' if self.game_settings['audio_enabled'] else 'OFF'}"

		self._draw_rpg_panel_btn(ctrl_label, pygame.Rect(cx - bw // 2, 146, bw, bh), bg='#21463E', border='#8FD8B5')
		self._draw_rpg_panel_btn(dbg_label, pygame.Rect(cx - bw // 2, 222, bw, bh), bg='#21463E', border='#8FD8B5')
		self._draw_rpg_panel_btn(aud_label, pygame.Rect(cx - bw // 2, 298, bw, bh), bg='#21463E', border='#8FD8B5')
		self._draw_rpg_panel_btn("BACK", pygame.Rect(cx - 120, 396, 240, 52), bg='#3A4A46', border='#E8C15A')

	def _draw_pause_menu(self):
		self.all_sprites.draw(self.player)
		self.display_surface.blit(self._dim_pause, (0, 0))

		cx = WINDOW_WIDTH // 2
		panel = pygame.Rect(cx - 190, 58, 380, WINDOW_HEIGHT - 116)
		pygame.draw.rect(self.display_surface, '#182C28', panel, 0, 16)
		pygame.draw.rect(self.display_surface, '#E8C15A', panel, 3, 16)

		title = self.fonts['big'].render("PAUSED", True, '#F7D26A')
		self.display_surface.blit(title, title.get_rect(center=(cx, 108)))

		self._menu_buttons.clear()
		bw, bh = 280, 52
		y0, gap = 160, 68
		self._draw_rpg_panel_btn("RESUME", pygame.Rect(cx - bw // 2, y0, bw, bh), bg='#276B53', border='#F7D26A')
		self._draw_rpg_panel_btn("SETTINGS", pygame.Rect(cx - bw // 2, y0 + gap, bw, bh), bg='#203F4B', border='#9AD1D4')
		self._draw_rpg_panel_btn("MAIN MENU", pygame.Rect(cx - bw // 2, y0 + gap * 2, bw, bh), bg='#3A4A46', border='#E8C15A')
		self._draw_rpg_panel_btn("QUIT", pygame.Rect(cx - bw // 2, y0 + gap * 3, bw, bh), bg='#5A2727', border='#E89A90')

	@global_profiler.profile_func()
	def create_dialog(self, character):
		if not self.dialog_tree:
			self.dialog_tree = DialogTree(character, self.player, self.all_sprites, self.fonts['dialog'], self.end_dialog, lambda: self.just_pressed)

	@global_profiler.profile_func()
	def end_dialog(self, character):
		self.dialog_tree = None
		self.dialog_cooldown.activate()
		
		# nurse behavior
		if character.is_nurse:
			for monster in self.player_monsters.values():
				monster.health = monster.get_stat('max_health')
				monster.energy = monster.get_stat('max_energy')

			self.player.unblock()
		
		# trainer battle
		elif not character.character_data['defeated']:
			pygame.mixer.pause()
			self.audio['battle'].stop()
			self.audio['battle'].play(-1)
			
			self.transition_target = Battle(
				player_monsters = self.player_monsters, 
				opponent_monsters = character.monsters, 
				monster_frames = self.monster_frames, 
				bg_surf = self.bg_frames[character.character_data['biome']], 
				fonts = self.fonts, 
				end_battle = self.end_battle, 
				get_input_state = lambda: (self.input_state, self.just_pressed),
				opponent_character = character, 
				sounds = self.audio)
			self.tint_mode = 'tint'
		
		# after defeat
		else:
			self.player.unblock()
			self.check_evolution()

	# transition system
	@global_profiler.profile_func()
	def transition_check(self):
		colliding_transition_sprites = [sprite for sprite in self.transition_sprites if sprite.rect.colliderect(self.player.hitbox)]
		if colliding_transition_sprites:
			self.player.block()
			self.transition_target = colliding_transition_sprites[0].target
			self.tint_mode = 'tint'

	@global_profiler.profile_func()
	def tint_screen(self, delta_time):
		if self.tint_progress == 0 and self.tint_mode == 'untint':
			return

		if self.tint_mode == 'untint':
			self.tint_progress -= self.tint_speed * delta_time

		if self.tint_mode == 'tint':
			self.tint_progress += self.tint_speed * delta_time
			
			# state change
			if self.tint_progress >= 255:
				if type(self.transition_target) == Battle:
					self.battle = self.transition_target
				
				elif self.transition_target == 'level':
					self.battle = None
				
				else:
					self.setup(self.tmx_maps[self.transition_target[0]], self.transition_target[1])
				
				self.tint_mode = 'untint'
				self.transition_target = None

		# apply tint
		self.tint_progress = max(0, min(self.tint_progress, 255))
		self.tint_surf.set_alpha(self.tint_progress)
		self.display_surface.blit(self.tint_surf, (0,0))
	
	@global_profiler.profile_func()
	def end_battle(self, opponent_character, was_wild_battle, forfeited=False, player_won=True):
		self.audio['battle'].stop()
		self.transition_target = 'level'
		self.tint_mode = 'tint'
		
		# game over
		if not player_won:
			self.game_over = True
		
		# forfeited
		elif forfeited:
			self.player.unblock()
			self.check_evolution()
		
		# won against trainer
		elif opponent_character:
			opponent_character.character_data['defeated'] = True
			self.create_dialog(opponent_character)
		
		# won against wild
		elif was_wild_battle:
			self.player.unblock()
			self.check_evolution()

	@global_profiler.profile_func()
	def draw_game_over(self):
		
		# background tint
		self.tint_surf.set_alpha(200)
		self.display_surface.blit(self.tint_surf, (0,0))

		# text
		game_over_text = self.fonts['bold'].render('Game Over', False, COLORS['white'])
		prompt_text = self.fonts['regular'].render('Press SPACE to close', False, COLORS['white'])
		game_over_rect = game_over_text.get_rect(center = (WINDOW_WIDTH / 2, WINDOW_HEIGHT / 2 - 30))
		prompt_rect = prompt_text.get_rect(center = (WINDOW_WIDTH / 2, WINDOW_HEIGHT / 2 + 30))

		self.display_surface.blit(game_over_text, game_over_rect)
		self.display_surface.blit(prompt_text, prompt_rect)

	@global_profiler.profile_func()
	def check_evolution(self):
		if self.evolution: # prevent multiple evolutions
			return

		for index, monster in self.player_monsters.items():
			if monster.evolution:
				if monster.level == monster.evolution[1]:
					
					self.audio['evolution'].play()
					self.player.block()
					self.evolution = Evolution(self.monster_frames, monster.name, monster.evolution[0], self.fonts['bold'], self.end_evolution, self.start_animation_frames)
					self.player_monsters[index] = Monster(monster.evolution[0], monster.level)
					return # one evolution at a time
		
		pygame.mixer.unpause() # Unpause only if no evolutions were found/started

	@global_profiler.profile_func()
	def end_evolution(self):
		self.evolution = None
		self.player.unblock()
		self.audio['evolution'].stop()
		self.check_evolution()

	# monster encounters 
	@global_profiler.profile_func()
	def check_monster(self):
		collided_sprite = pygame.sprite.spritecollideany(self.player, self.monster_sprites, collided=lambda p, s: p.hitbox.colliderect(s.rect))
		if collided_sprite and not self.battle and self.player.direction:
			if not self.encounter_timer.active:
				self.encounter_timer.activate()

	@global_profiler.profile_func()
	def monster_encounter(self):
		collided_sprite = pygame.sprite.spritecollideany(self.player, self.monster_sprites, collided=lambda p, s: p.hitbox.colliderect(s.rect))

		if not collided_sprite:
			return

		# start battle
		if collided_sprite and self.player.direction:
			self.encounter_timer.duration = randint(800, 2500)
			self.player.block()
			pygame.mixer.pause()
			self.audio['battle'].stop()
			self.audio['battle'].play(-1)
			
			self.transition_target = Battle(
				player_monsters = self.player_monsters, 
				opponent_monsters = {index:Monster(monster, collided_sprite.level + randint(-3,3)) for index, monster in enumerate(collided_sprite.monsters)}, 
				monster_frames = self.monster_frames, 
				bg_surf = self.bg_frames[collided_sprite.biome], 
				fonts = self.fonts, 
				end_battle = self.end_battle, 
				get_input_state = lambda: (self.input_state, self.just_pressed),
				opponent_character = None,
				sounds = self.audio)
			
			self.tint_mode = 'tint'

	def _apply_audio_duck(self, scale):
		self._apply_audio_setting()

	def _close_dex(self):
		self.index_open = False
		self.player.blocked = False
		self.monster_index.selected_index = None
		self.monster_index.drag_finger_id = None

	def _handle_menu_tap(self, pos):
		for label, rect in list(self._menu_buttons.items()):
			if rect.collidepoint(pos):
				if self.screen_state == 'MENU':
					if label == 'PLAY':
						self.screen_state = 'PLAYING'
						self.joypad.release_all()
					elif label == 'SETTINGS':
						self._settings_return_state = 'MENU'
						self.screen_state = 'SETTINGS'
					elif label == 'QUIT':
						self._clean_exit()
					elif label == '__ITCH__':
						open_url('https://shivamkr12.itch.io/')
					elif label == '__GITHUB__':
						open_url('https://github.com/ShivamKR12/Pokemon-Android')
				elif self.screen_state == 'SETTINGS':
					if label.startswith('CONTROLS:'):
						nxt = 'dpad' if self.game_settings['control_mode'] == 'joystick' else 'joystick'
						self.game_settings['control_mode'] = nxt
						self.joypad.set_control_mode(nxt)
						self._save_settings()
					elif label.startswith('DEBUG INFO:'):
						self.game_settings['debug'] = not self.game_settings['debug']
						self._save_settings()
					elif label.startswith('AUDIO:'):
						self.game_settings['audio_enabled'] = not self.game_settings['audio_enabled']
						self._apply_audio_setting()
						self._save_settings()
					elif label == 'BACK':
						self.screen_state = self._settings_return_state
				elif self.screen_state == 'PAUSED':
					if label == 'RESUME':
						self.screen_state = 'PLAYING'
						self.joypad.release_all()
					elif label == 'SETTINGS':
						self._settings_return_state = 'PAUSED'
						self.screen_state = 'SETTINGS'
					elif label == 'MAIN MENU':
						self._close_dex()
						self.screen_state = 'MENU'
						self.joypad.release_all()
					elif label == 'QUIT':
						self._clean_exit()
					elif label == '__ITCH__':
						open_url('https://shivamkr12.itch.io/')
					elif label == '__GITHUB__':
						open_url('https://github.com/ShivamKR12/Pokemon-Android')
				return True
		return False

	def _clean_exit(self):
		self._save_settings()
		self.lifecycle.shutdown()
		global_profiler.save_report(directory = BASE_DIR)
		pygame.quit()
		exit()

	@global_profiler.profile_func()
	def run(self):
		while True:
			res = self.lifecycle.wait_if_paused(self.display_surface, self.clock)
			if res == 'quit':
				self._clean_exit()
			delta_time = min(0.05, self.clock.tick(60) / 1000)
			global_profiler.start_frame()
			self.display_surface.fill('black')

			# reset per-frame input
			for key in self.just_pressed:
				self.just_pressed[key] = False
			self.joypad.reset_just_pressed()

			# event loop
			for event in pygame.event.get():
				if self.lifecycle.handle_event(event):
					continue
				if event.type == pygame.QUIT:
					self._clean_exit()

				if self.screen_state in ('MENU', 'SETTINGS', 'PAUSED'):
					if is_back_event(event):
						if self.screen_state == 'SETTINGS':
							self.screen_state = self._settings_return_state
						elif self.screen_state == 'PAUSED':
							self.screen_state = 'PLAYING'
						else:
							self._clean_exit()
					elif event.type == pygame.FINGERUP:
						if not is_edge_touch(event, bottom_margin=0.04, top_margin=0.02):
							self._handle_menu_tap((event.x * WINDOW_WIDTH, event.y * WINDOW_HEIGHT))
					elif event.type == pygame.MOUSEBUTTONUP and not getattr(event, 'touch', False):
						self._handle_menu_tap(event.pos)
					continue

				# In active gameplay: route Dex touch drags/close first when Dex is open
				if self.index_open:
					if is_back_event(event):
						self._close_dex()
						continue
					if event.type in (pygame.FINGERDOWN, pygame.FINGERMOTION, pygame.FINGERUP):
						dex_res = self.monster_index.handle_touch(event)
						if dex_res == 'close':
							self._close_dex()
							continue
						if dex_res == 'consumed':
							continue

				if event.type in (pygame.FINGERDOWN, pygame.FINGERMOTION, pygame.FINGERUP):
					self.joypad.process_input(event)

			if self.screen_state == 'MENU':
				self._draw_main_menu(delta_time)
				pygame.display.flip()
				continue
			if self.screen_state == 'SETTINGS':
				self._draw_settings_menu()
				pygame.display.flip()
				continue
			if self.screen_state == 'PAUSED':
				self._draw_pause_menu()
				pygame.display.flip()
				continue

			# unified input processing
			keys = pygame.key.get_pressed()
			def _key_down(code):
				try:
					return bool(keys[code])
				except (IndexError, ValueError):
					return False

			cur_keys = {
				'up': _key_down(pygame.K_UP),
				'down': _key_down(pygame.K_DOWN),
				'left': _key_down(pygame.K_LEFT),
				'right': _key_down(pygame.K_RIGHT),
				'A': _key_down(pygame.K_SPACE),
				'B': _key_down(pygame.K_ESCAPE) or _key_down(pygame.K_AC_BACK),
				'start': _key_down(pygame.K_RETURN),
				'pause': False,
			}
			prev_keys = getattr(self, '_prev_keys', {})

			for key, pressed in cur_keys.items():
				self.input_state[key] = pressed or self.joypad.input_state[key]
				if (pressed and not prev_keys.get(key, False)) or self.joypad.just_pressed.get(key, False):
					self.just_pressed[key] = True
			self._prev_keys = cur_keys

			# Toggle Monster Index on DEX pill (works for both opening AND closing!)
			if self.just_pressed['start'] and not self.dialog_tree and not self.battle and not self.evolution:
				if self.index_open:
					self._close_dex()
				else:
					self.index_open = True
					self.player.blocked = True
					self.joypad.release_all()
				self.just_pressed['start'] = False

			# Pause menu on II pill or B / Back when no overlay is open
			is_overlay_active = self.dialog_tree or self.battle or self.index_open or self.evolution
			if self.just_pressed['pause'] and not self.battle:
				self.screen_state = 'PAUSED'
				self.joypad.release_all()
				continue
			if self.just_pressed['B'] and not is_overlay_active:
				self.screen_state = 'PAUSED'
				self.joypad.release_all()
				continue

			if self.game_over and self.just_pressed['A']:
				self.screen_state = 'MENU'
				self.game_over = False
				continue

			# update 
			_t0 = pygame.time.get_ticks()
			with global_profiler.measure("Game_Update"):
				self.dialog_cooldown.update()
				
				# overworld updates
				if not self.battle:
					self.encounter_timer.update()
					self.input()
					self.transition_check()
					if not self.index_open:
						self.all_sprites.update_visible(delta_time, self.input_state, self.player)
						self.check_monster()
			_t1 = pygame.time.get_ticks()

			# drawing
			with global_profiler.measure("Game_Draw"):
				if not self.battle:
					self.all_sprites.draw(self.player)
			_t1b = pygame.time.get_ticks()
			
			# overlays
			with global_profiler.measure("Overlays"):
				if self.dialog_tree:
					self.dialog_tree.update()
				if self.index_open:
					dex_ret = self.monster_index.update(delta_time, self.just_pressed)
					if dex_ret == 'close':
						self._close_dex()
				if self.battle:
					self.battle.update(delta_time, self.joypad)
				if self.evolution:
					self.evolution.update(delta_time)
				if self.game_over:
					self.draw_game_over()
				self.joypad.draw(show_controls=not self.index_open)

			# debug info — hidden unless toggled ON in Settings!
			if self.game_settings.get('debug', False):
				with global_profiler.measure("Debug_Draw"):
					debug(f'FPS: {int(self.clock.get_fps())}', x = 24, y = 62)
					debug(f'Rendered Sprites: {self.all_sprites.rendered_sprite_count}', x = 24, y = 94)

			self.tint_screen(delta_time)
			_t2 = pygame.time.get_ticks()
			global_profiler.end_frame()
			pygame.display.flip()
			_t3 = pygame.time.get_ticks()

			self._perf_frames += 1
			self._perf_upd += (_t1 - _t0)
			self._perf_world = getattr(self, '_perf_world', 0.0) + (_t1b - _t1)
			self._perf_draw += (_t2 - _t1b)
			self._perf_flip += (_t3 - _t2)
			if _t3 - self._perf_timer >= 2000:
				n = max(1, self._perf_frames)
				print(f"[PERF] fps={self.clock.get_fps():.1f} upd={self._perf_upd/n:.1f}ms world={self._perf_world/n:.1f}ms ovl={self._perf_draw/n:.1f}ms flip={self._perf_flip/n:.1f}ms spr={self.all_sprites.rendered_sprite_count}")
				self._perf_timer = _t3
				self._perf_frames = 0
				self._perf_upd = self._perf_world = self._perf_draw = self._perf_flip = 0.0


if __name__ == '__main__':
	game = Game()
	game.run()
