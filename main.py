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
from android_lifecycle import (
	LifecycleManager, is_back_event, is_edge_touch, open_url,
	get_safe_insets, enable_android_cutout_mode,
)
from save_system import save_game, load_game, has_save, delete_save
from story import (
	EXTRA_NPCS, ARENA_WALLS, build_dialog_nodes, roll_wild_monsters,
	main_badge_count, draw_badge_banner, draw_ending_screen,
)
import json
import os


BASE_DIR = dirname(abspath(__file__))

class Game:
	# general
	@global_profiler.profile_func()
	def __init__(self):
		pygame.init()
		_info = pygame.display.Info()
		_pw = _info.current_w if _info.current_w > 0 else 2340
		_ph = _info.current_h if _info.current_h > 0 else 1080
		self._full_h = WINDOW_HEIGHT
		self._full_w = max(WINDOW_WIDTH, int(round(WINDOW_HEIGHT * (_pw / max(1.0, float(_ph)))))) if _pw >= _ph else WINDOW_WIDTH
		self._window_surf = pygame.display.set_mode((self._full_w, self._full_h), pygame.SCALED | pygame.FULLSCREEN)
		enable_android_cutout_mode()

		# persistent settings (debug OFF, floating left joystick + right A/B, true edge-to-edge IMMERSIVE!)
		self.settings_path = join(os.path.expanduser("~"), ".pokemon_rpg_settings.json")
		self.game_settings = self._load_settings()

		self._configure_display_surface()
		self._window_surf.fill((255, 255, 255))
		self.clock = pygame.time.Clock()

		# Immediate seamless #FFFFFF boot splash (matches graphics/presplash.png)
		# so the user NEVER sees a black frame between Android splash and Main Menu!
		self._boot_icon = None
		try:
			_raw_icon = pygame.image.load(join(BASE_DIR, 'graphics', 'icons', 'player.png')).convert_alpha()
			_target_h = int(WINDOW_HEIGHT * 0.42)
			_scale = _target_h / max(1, _raw_icon.get_height())
			_iw = max(1, int(_raw_icon.get_width() * _scale))
			_ih = max(1, int(_raw_icon.get_height() * _scale))
			self._boot_icon = pygame.transform.scale(_raw_icon, (_iw, _ih))
		except Exception:
			pass
		self._boot_font = None
		try:
			self._boot_font = pygame.font.Font(None, 22)
		except Exception:
			pass
		self._draw_boot_splash(0.05, 'Starting...')

		self.lifecycle = LifecycleManager(
			has_audio=True,
			on_pause=lambda: global_profiler.save_report(directory = BASE_DIR),
			on_resume=lambda: self._paint_outer_wings(),
			on_volume_scale=self._apply_audio_duck,
		)

		# timers
		self.dialog_cooldown = Timer(500)
		self.encounter_timer = Timer(2000, func = self.monster_encounter)

		# story & progression state
		self.badges = set()
		self.defeated_trainers = set()
		self.story_flags = {'starter_chosen': False, 'game_cleared': False, 'shiny_charm': False, 'collector_done': False}
		self.stats = {'battles_won': 0, 'monsters_caught': 0, 'shinies_caught': 0}
		self.current_map_name = 'world'
		self._pending_badge_banner = None
		self._badge_banner_at = 0
		self._ending_btn_rect = None
		self._ending_scroll = 0.0
		self._has_save = has_save()
		self._pressed_btn = None

		# player monsters (New Game resets to starter choice inside house.tmx)
		self.player_monsters = {
			0: Monster('Sparchu', 10),
		}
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
		self.tint_surf = pygame.Surface((self._view_w, WINDOW_HEIGHT))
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

		# initial setup (world.tmx only; interiors lazy-load on doorway entry!)
		self._tmx_paths = {}
		self._tmx_lru = []
		self.tmx_maps = {}
		self.import_assets()
		self._draw_boot_splash(0.90, 'Building world...')
		self.setup(self._get_tmx('world'), 'house', map_name='world')
		if self.game_settings['audio_enabled']:
			self.audio['overworld'].play(-1)

		# overlays & top-level screen state ('MENU', 'SETTINGS', 'PLAYING', 'PAUSED', 'ENDING')
		self.screen_state = 'MENU'
		self._settings_return_state = 'MENU'
		self.dialog_tree = None
		self.monster_index = MonsterIndex(
			self.player_monsters, self.fonts, self.monster_frames,
			badge_surfs=self.badge_surfs, get_badges=lambda: self.badges,
			safe_insets=self._safe_insets,
		)
		self.index_open = False
		self.battle = None
		self.evolution = None
		self.game_over = False
		self.joypad = JoyPad(
			self.fonts['big'],
			control_mode=self.game_settings['control_mode'],
			control_side=self.game_settings['control_side'],
			safe_insets=self._safe_insets,
		)
		self._menu_anim = 0.0
		self._menu_buttons = {}
		self._social_icons = {}
		for _k in ('itch', 'github'):
			try:
				_s = pygame.image.load(join(BASE_DIR, 'assets', 'social', f'{_k}.png')).convert_alpha()
				self._social_icons[_k] = pygame.transform.smoothscale(_s, (52, 52))
			except Exception:
				pass
		self._rebuild_overlay_surfaces()
		self._menu_backdrop_cache = {}
		self._draw_boot_splash(1.0, 'Ready!')
		self._paint_outer_wings()
		print(f"[SURF] driver={pygame.display.get_driver()} full={self._full_w}x{self._full_h} view={self._view_w}x{WINDOW_HEIGHT} mode={self.game_settings['display_mode']} safe={self._safe_insets}")
		self._perf_timer = 0
		self._perf_frames = 0
		self._perf_upd = 0.0
		self._perf_draw = 0.0
		self._perf_flip = 0.0
		self._apply_audio_setting()

	def _configure_display_surface(self):
		mode = self.game_settings.get('display_mode', 'immersive')
		if mode == 'immersive':
			self._view_ox = 0
			self._view_w = self._full_w
			self.display_surface = self._window_surf
			self._safe_insets = get_safe_insets(self._view_w, WINDOW_HEIGHT, self._full_w, self._full_h)
		else:
			self._view_ox = (self._full_w - WINDOW_WIDTH) // 2
			self._view_w = WINDOW_WIDTH
			self.display_surface = self._window_surf.subsurface((self._view_ox, 0, WINDOW_WIDTH, WINDOW_HEIGHT))
			# In FIT mode side wings already absorb any side punch-hole; keep top/bottom insets
			sl, st, sr, sb = get_safe_insets(self._full_w, WINDOW_HEIGHT, self._full_w, self._full_h)
			self._safe_insets = (max(0, sl - self._view_ox), st, max(0, sr - self._view_ox), sb)
		_inner_ref = self.display_surface
		pygame.display.get_surface = lambda: _inner_ref

	def _rebuild_overlay_surfaces(self):
		dw = self._view_w
		self._dim_menu = pygame.Surface((dw, WINDOW_HEIGHT), pygame.SRCALPHA, 32).convert_alpha()
		self._dim_menu.fill((242, 249, 236, 148))
		self._dim_settings = pygame.Surface((dw, WINDOW_HEIGHT), pygame.SRCALPHA, 32).convert_alpha()
		self._dim_settings.fill((236, 246, 232, 186))
		self._dim_pause = pygame.Surface((dw, WINDOW_HEIGHT), pygame.SRCALPHA, 32).convert_alpha()
		self._dim_pause.fill((234, 245, 234, 178))
		self.tint_surf = pygame.Surface((dw, WINDOW_HEIGHT)).convert()
		self.tint_surf.fill((242, 248, 238))

	def _apply_display_mode(self):
		self._configure_display_surface()
		self._rebuild_overlay_surfaces()
		self.all_sprites.display_surface = self.display_surface
		self.joypad.set_display(self.display_surface, self._safe_insets)
		self.monster_index.set_display(self.display_surface, self._safe_insets)
		if self.battle is not None:
			self.battle.display_surface = self.display_surface
			self.battle.dw, self.battle.dh = self.display_surface.get_size()
			self.battle.bg_surf = pygame.transform.scale(self.battle.bg_surf, (self.battle.dw, self.battle.dh)).convert()
		self._invalidate_menu_backdrop()
		self._paint_outer_wings()

	def _load_settings(self):
		defaults = {
			'control_mode': 'joystick',
			'control_side': 'left',
			'display_mode': 'immersive',
			'debug': False,
			'audio_enabled': True,
		}
		try:
			if os.path.exists(self.settings_path):
				with open(self.settings_path, 'r', encoding='utf-8') as f:
					loaded = json.load(f)
					for k in defaults:
						if k in loaded:
							defaults[k] = loaded[k]
		except Exception:
			pass
		if defaults['display_mode'] not in ('fit', 'immersive'):
			defaults['display_mode'] = 'immersive'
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

	def _paint_outer_wings(self):
		if self._view_ox <= 0:
			return
		# Soft sunlit meadow-sage side wings matching bright world palette (NO dark green, NO gold divider!)
		pygame.draw.rect(self._window_surf, (214, 232, 198), (0, 0, self._view_ox, self._full_h))
		rx = self._view_ox + self._view_w
		pygame.draw.rect(self._window_surf, (214, 232, 198), (rx, 0, self._full_w - rx, self._full_h))
		pygame.draw.line(self._window_surf, (132, 174, 128), (self._view_ox - 1, 0), (self._view_ox - 1, self._full_h), 2)
		pygame.draw.line(self._window_surf, (132, 174, 128), (rx, 0), (rx, self._full_h), 2)

	def _remap_event(self, event):
		if self._view_ox > 0:
			if event.type in (pygame.FINGERDOWN, pygame.FINGERMOTION, pygame.FINGERUP):
				nx = (event.x * self._full_w - self._view_ox) / float(self._view_w)
				return pygame.event.Event(event.type, x=nx, y=event.y, finger_id=getattr(event, 'finger_id', 0))
			if event.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP):
				return pygame.event.Event(event.type, pos=(event.pos[0] - self._view_ox, event.pos[1]), button=getattr(event, 'button', 1), touch=getattr(event, 'touch', False))
		return event

	def _draw_boot_splash(self, progress, status_text=''):
		self._window_surf.fill((255, 255, 255))
		self.display_surface.fill((255, 255, 255))
		cx, cy = self._view_w // 2, WINDOW_HEIGHT // 2
		if self._boot_icon is not None:
			self.display_surface.blit(self._boot_icon, self._boot_icon.get_rect(center=(cx, cy - 10)))

		# Subtle meadow-green loading bar near bottom of white screen (NO gold!)
		bw, bh = 320, 10
		bx = cx - bw // 2
		by = WINDOW_HEIGHT - 68
		track = pygame.Rect(bx, by, bw, bh)
		pygame.draw.rect(self.display_surface, (232, 240, 232), track, 0, 5)
		fill_w = max(0, min(bw, int(bw * max(0.0, min(1.0, progress)))))
		if fill_w > 0:
			pygame.draw.rect(self.display_surface, (76, 168, 107), (bx, by, fill_w, bh), 0, 5)
		pygame.draw.rect(self.display_surface, (152, 198, 162), track, 1, 5)

		if status_text and self._boot_font is not None:
			txt = self._boot_font.render(status_text, True, (96, 126, 108))
			self.display_surface.blit(txt, txt.get_rect(center=(cx, by + 24)))

		pygame.display.flip()
		pygame.event.pump()

	def _get_tmx(self, map_name):
		if map_name in self.tmx_maps:
			if map_name != 'world' and map_name in self._tmx_lru:
				self._tmx_lru.remove(map_name)
				self._tmx_lru.append(map_name)
			return self.tmx_maps[map_name]
		path = self._tmx_paths.get(map_name)
		if not path:
			raise KeyError(f"Unknown TMX map: {map_name}")
		tmx_obj = load_tmx_map(path)
		self.tmx_maps[map_name] = tmx_obj
		if map_name != 'world':
			self._tmx_lru.append(map_name)
			while len(self._tmx_lru) > 2:
				evict = self._tmx_lru.pop(0)
				self.tmx_maps.pop(evict, None)
		return tmx_obj

	def _invalidate_menu_backdrop(self):
		self._menu_backdrop_cache.clear()

	def _get_menu_backdrop(self, mode):
		cached = self._menu_backdrop_cache.get(mode)
		if cached is not None:
			return cached
		# Render overworld + light sunlit mist dim ONCE into an opaque display-matched snapshot!
		bg_col = (182, 224, 238) if self.current_map_name == 'world' else (0, 0, 0)
		self.display_surface.fill(bg_col)
		self.all_sprites.draw(self.player)
		dim_surf = {
			'MENU': self._dim_menu,
			'SETTINGS': self._dim_settings,
			'PAUSED': self._dim_pause,
		}[mode]
		self.display_surface.blit(dim_surf, (0, 0))
		snap = self.display_surface.copy().convert()
		self._menu_backdrop_cache[mode] = snap
		return snap

	@global_profiler.profile_func()
	def import_assets(self):
		self._draw_boot_splash(0.18, 'Loading world map...')
		self._tmx_paths = tmx_map_paths('data', 'maps')
		# Only load world.tmx at startup; interiors (house, hospital, hospital2,
		# plant, water, fire, arena) lazy-load on doorway entry!
		self.tmx_maps = {'world': load_tmx_map(self._tmx_paths['world'])}

		self._draw_boot_splash(0.36, 'Loading tiles & characters...')
		self.overworld_frames = {
			'water': import_folder('graphics', 'tilesets', 'water'),
			'coast': coast_importer(24, 12, 'graphics', 'tilesets', 'coast'),
			'characters': all_character_import('graphics', 'characters')
		}

		self._draw_boot_splash(0.54, 'Loading monsters...')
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

		self._draw_boot_splash(0.72, 'Loading interface & effects...')
		self.fonts = {
			'dialog': pygame.font.Font(join(BASE_DIR, 'graphics', 'fonts', 'PixeloidSans.ttf'), 30),
			'regular': pygame.font.Font(join(BASE_DIR, 'graphics', 'fonts', 'PixeloidSans.ttf'), 18),
			'small': pygame.font.Font(join(BASE_DIR, 'graphics', 'fonts', 'PixeloidSans.ttf'), 14),
            'big': pygame.font.Font(join(BASE_DIR, 'graphics', 'fonts', 'PixeloidSans.ttf'), 60),
			'bold': pygame.font.Font(join(BASE_DIR, 'graphics', 'fonts', 'dogicapixelbold.otf'), 20),
		}
		
		self.bg_frames = import_folder_dict('graphics', 'backgrounds')
		self.start_animation_frames = import_folder('graphics', 'other', 'star animation')

		# pixel-art gym badge sprites (keep convert_alpha for crisp scaling & dimming)
		self.badge_surfs = {}
		for bid, bdata in BADGE_DATA.items():
			bp = join(BASE_DIR, 'graphics', 'badges', bdata['file'])
			try:
				self.badge_surfs[bid] = pygame.image.load(bp).convert_alpha()
			except Exception as e:
				print(f"[BADGE] Failed to load {bp}: {e}")

		# scale battle backgrounds (opaque .convert() for <1ms blit!)
		for key, surf in self.bg_frames.items():
			self.bg_frames[key] = pygame.transform.scale(surf, (WINDOW_WIDTH, WINDOW_HEIGHT)).convert()

		# Pre-scale battle UI (avoid pygame-ce-only transform.scale_by)
		self.monster_frames['scaled_ui'] = {key: surf.copy() for key, surf in self.monster_frames['ui'].items()}
		self.monster_frames['scaled_icons'] = {key: surf.copy() for key, surf in self.monster_frames['icons'].items()}

		self._draw_boot_splash(0.84, 'Loading audio...')
		self.audio = audio_importer('audio')

	@global_profiler.profile_func()
	def setup(self, tmx_map, player_start_pos, map_name='world'):
		self.current_map_name = map_name
		# clear the map (including monster_sprites so interiors never trigger grass encounters!)
		for group in (self.all_sprites, self.collision_sprites, self.transition_sprites, self.character_sprites, self.monster_sprites):
			group.empty()

		# chunked map terrain background with COLORKEY TRANSPARENCY so near-shore Water sprites show cleanly!
		chunk_tiles = 8
		chunk_px = chunk_tiles * TILE_SIZE
		chunk_ck = (254, 0, 253)
		chunk_map = {}
		for layer in ['Terrain', 'Terrain Top']:
			if layer not in tmx_map.layernames:
				continue
			for x, y, tile_surf in tmx_map.get_layer_by_name(layer).tiles():
				cx, cy = x // chunk_tiles, y // chunk_tiles
				csurf = chunk_map.get((cx, cy))
				if csurf is None:
					csurf = pygame.Surface((chunk_px, chunk_px)).convert()
					csurf.fill(chunk_ck)
					csurf.set_colorkey(chunk_ck, pygame.RLEACCEL)
					chunk_map[(cx, cy)] = csurf
				csurf.blit(tile_surf, ((x - cx * chunk_tiles) * TILE_SIZE, (y - cy * chunk_tiles) * TILE_SIZE))
		bg_chunks = [
			(pygame.Rect(cx * chunk_px, cy * chunk_px, chunk_px, chunk_px), csurf)
			for (cx, cy), csurf in chunk_map.items()
		]
		self.all_sprites.set_bg_chunks(bg_chunks)
		if map_name == 'world':
			self.all_sprites.set_world_bounds((tmx_map.width * TILE_SIZE, tmx_map.height * TILE_SIZE))
		else:
			self.all_sprites.set_world_bounds(None)

		# water 
		if 'Water' in tmx_map.layernames:
			for water_obj in tmx_map.get_layer_by_name('Water'):
				for x in range(int(water_obj.x), int(water_obj.x + water_obj.width), TILE_SIZE):
					for y in range(int(water_obj.y), int(water_obj.y + water_obj.height), TILE_SIZE):
						AnimatedSprite((x,y), self.overworld_frames['water'], self.all_sprites, WORLD_LAYERS['water'])

		# coast
		if 'Coast' in tmx_map.layernames:
			for coast_obj in tmx_map.get_layer_by_name('Coast'):
				terrain_type = coast_obj.properties['terrain']
				side = coast_obj.properties['side']
				AnimatedSprite((coast_obj.x, coast_obj.y), self.overworld_frames['coast'][terrain_type][side], self.all_sprites, WORLD_LAYERS['bg'])
		
		# objects (convert pytmx SRCALPHA tile images to RLE colorkey for ~100x faster ARM64 blits)
		if 'Objects' in tmx_map.layernames:
			for map_object in tmx_map.get_layer_by_name('Objects'):
				obj_img = to_fast_colorkey(map_object.image)
				if map_object.name == 'top':
					Sprite((map_object.x, map_object.y), obj_img, self.all_sprites, WORLD_LAYERS['top'])
				else:
					CollidableSprite((map_object.x, map_object.y), obj_img, (self.all_sprites, self.collision_sprites))

		# transition objects (repurpose arena exit -> world house!)
		if 'Transition' in tmx_map.layernames:
			for transition_obj in tmx_map.get_layer_by_name('Transition'):
				target = ('world', 'house') if map_name == 'arena' else (transition_obj.properties['target'], transition_obj.properties['pos'])
				TransitionSprite((transition_obj.x, transition_obj.y), (transition_obj.width, transition_obj.height), target, self.transition_sprites)

		# collision objects (plus perimeter walls for arena.tmx which ships empty!)
		if 'Collisions' in tmx_map.layernames:
			for collision_obj in tmx_map.get_layer_by_name('Collisions'):
				BorderSprite((collision_obj.x, collision_obj.y), pygame.Surface((collision_obj.width, collision_obj.height)), self.collision_sprites)
		if map_name == 'arena':
			for wx, wy, ww, wh in ARENA_WALLS:
				BorderSprite((wx, wy), pygame.Surface((ww, wh)), self.collision_sprites)

		# grass patches 
		if 'Monsters' in tmx_map.layernames:
			for monster_patch in tmx_map.get_layer_by_name('Monsters'):
				MonsterPatchSprite((monster_patch.x, monster_patch.y), to_fast_colorkey(monster_patch.image), (self.all_sprites, self.monster_sprites), monster_patch.properties['biome'], monster_patch.properties['monsters'], monster_patch.properties['level'])

		# entities — spawn player first so NPCs always have a valid self.player ref
		self.player = None
		for entity_obj in tmx_map.get_layer_by_name('Entities'):
			if entity_obj.name == 'Player' and entity_obj.properties['pos'] == player_start_pos:
				self.player = Player(
					position = (entity_obj.x + entity_obj.width / 2, entity_obj.y - entity_obj.height / 2), 
					animation_frames = self.overworld_frames['characters']['player'], 
					groups = self.all_sprites,
					facing_direction = entity_obj.properties['direction'], 
					collision_sprites = self.collision_sprites)
				break
		if self.player is None:
			for entity_obj in tmx_map.get_layer_by_name('Entities'):
				if entity_obj.name == 'Player':
					self.player = Player(
						position = (entity_obj.x + entity_obj.width / 2, entity_obj.y - entity_obj.height / 2), 
						animation_frames = self.overworld_frames['characters']['player'], 
						groups = self.all_sprites,
						facing_direction = entity_obj.properties['direction'], 
						collision_sprites = self.collision_sprites)
					break

		# map characters (fix px sprite -> grass_boss; replace arena's copied trainers with Champion Vance!)
		if map_name == 'arena':
			champ_data = TRAINER_DATA['champion']
			champ_data['defeated'] = ('champion' in self.defeated_trainers)
			Character(
				position = (705, 895),
				animation_frames = self.overworld_frames['characters']['fire_boss'],
				groups = (self.all_sprites, self.collision_sprites, self.character_sprites),
				facing_direction = 'down',
				character_data = champ_data,
				player = self.player,
				create_dialog = self.create_dialog,
				collision_sprites = self.collision_sprites,
				notice_radius = 260,
				is_nurse = False,
				notice_sound = self.audio['notice'],
				character_id = 'champion')
		else:
			for entity_obj in tmx_map.get_layer_by_name('Entities'):
				if entity_obj.name == 'Player':
					continue
				cid = entity_obj.properties['character_id']
				graphic = 'grass_boss' if cid == 'px' else entity_obj.properties['graphic']
				cdata = TRAINER_DATA[cid]
				cdata['defeated'] = (cid in self.defeated_trainers)
				Character(
					position = (entity_obj.x + entity_obj.width / 2, entity_obj.y - entity_obj.height / 2), 
					animation_frames = self.overworld_frames['characters'][graphic], 
					groups = (self.all_sprites, self.collision_sprites, self.character_sprites),
					facing_direction = entity_obj.properties.get('direction', 'down'),
					character_data = cdata,
					player = self.player,
					create_dialog = self.create_dialog,
					collision_sprites = self.collision_sprites,
					notice_radius = entity_obj.properties.get('radius', 100),
					is_nurse = cid == 'Nurse',
					notice_sound = self.audio['notice'],
					character_id = cid)

		# inject story NPCs (Prof. Alder, Arena Herald, Collector Mira, Wanderer Rhea)
		for npc in EXTRA_NPCS.get(map_name, []):
			cid = npc['character_id']
			cdata = TRAINER_DATA[cid]
			cdata['defeated'] = (cid in self.defeated_trainers)
			Character(
				position = npc['pos'],
				animation_frames = self.overworld_frames['characters'][npc['graphic']],
				groups = (self.all_sprites, self.collision_sprites, self.character_sprites),
				facing_direction = npc['direction'],
				character_data = cdata,
				player = self.player,
				create_dialog = self.create_dialog,
				collision_sprites = self.collision_sprites,
				notice_radius = npc['radius'],
				is_nurse = False,
				notice_sound = self.audio['notice'],
				character_id = cid)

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

	def _draw_rpg_panel_btn(self, label, rect, bg='#4CA86B', border='#327A4B', text_color='#FFFFFF'):
		draw_tactile_btn(self.display_surface, rect, label, self.fonts['bold'], bg=bg, border=border, text_color=text_color, elevation=4, radius=12)
		self._menu_buttons[label] = rect

	def _draw_main_menu(self, dt):
		# Cached opaque light sunlit overworld snapshot (zero per-frame dark overlay!)
		self.display_surface.blit(self._get_menu_backdrop('MENU'), (0, 0))

		dw = self._view_w
		sl, st, sr, sb = self._safe_insets
		cx = sl + (dw - sl - sr) // 2
		self._menu_anim += ANIMATION_SPEED * dt

		# Subtle showcase sprites (Sparchu, Cleaf)
		for name, ox in (('Sparchu', -240), ('Cleaf', 240)):
			frames = self.monster_frames['monsters'].get(name, {}).get('idle', [])
			if frames:
				spr = frames[int(self._menu_anim) % len(frames)]
				self.display_surface.blit(spr, spr.get_rect(center=(cx + ox, int(WINDOW_HEIGHT * 0.56))))

		# Warm Pokeball-red title with crisp white outline/shadow (NO gold!)
		t_rect = self.fonts['big'].render("POKEMON RPG", True, '#D94B43').get_rect(center=(cx, int(WINDOW_HEIGHT * 0.19)))
		white_t = self.fonts['big'].render("POKEMON RPG", True, '#FFFFFF')
		for ox, oy in ((-3, 0), (3, 0), (0, -3), (0, 3), (-2, -2), (2, -2), (-2, 2), (2, 2)):
			self.display_surface.blit(white_t, t_rect.move(ox, oy))
		self.display_surface.blit(self.fonts['big'].render("POKEMON RPG", True, '#D94B43'), t_rect)

		sub_surf = self.fonts['regular'].render("EXPLORE • COLLECT • BATTLE", True, '#2F5C48')
		self.display_surface.blit(sub_surf, sub_surf.get_rect(center=(cx, int(WINDOW_HEIGHT * 0.275))))

		# Light warm RPG menu buttons (CONTINUE + NEW GAME when a save exists!)
		self._menu_buttons.clear()
		bw, bh = 264, 52
		gap = 64
		if self._has_save:
			y0 = int(WINDOW_HEIGHT * 0.365)
			self._draw_rpg_panel_btn("CONTINUE", pygame.Rect(cx - bw // 2, y0, bw, bh), bg='#4CA86B', border='#FFFFFF')
			self._draw_rpg_panel_btn("NEW GAME", pygame.Rect(cx - bw // 2, y0 + gap, bw, bh), bg='#58B09C', border='#FFFFFF')
			self._draw_rpg_panel_btn("SETTINGS", pygame.Rect(cx - bw // 2, y0 + gap * 2, bw, bh), bg='#4E9EC2', border='#FFFFFF')
			self._draw_rpg_panel_btn("QUIT", pygame.Rect(cx - bw // 2, y0 + gap * 3, bw, bh), bg='#E05B52', border='#FFFFFF')
		else:
			y0 = int(WINDOW_HEIGHT * 0.415)
			self._draw_rpg_panel_btn("PLAY", pygame.Rect(cx - bw // 2, y0, bw, bh), bg='#4CA86B', border='#FFFFFF')
			self._draw_rpg_panel_btn("SETTINGS", pygame.Rect(cx - bw // 2, y0 + gap, bw, bh), bg='#4E9EC2', border='#FFFFFF')
			self._draw_rpg_panel_btn("QUIT", pygame.Rect(cx - bw // 2, y0 + gap * 2, bw, bh), bg='#E05B52', border='#FFFFFF')

		# Clean standard itch.io (red+white) & GitHub cross-promo badges (cutout-safe corners!)
		if 'itch' in self._social_icons:
			_ir = self._social_icons['itch'].get_rect(bottomleft=(26 + sl, WINDOW_HEIGHT - 22 - sb))
			self.display_surface.blit(self._social_icons['itch'], _ir)
			self._menu_buttons['__ITCH__'] = _ir.inflate(12, 12)
		if 'github' in self._social_icons:
			_gr = self._social_icons['github'].get_rect(bottomright=(dw - 26 - sr, WINDOW_HEIGHT - 22 - sb))
			self.display_surface.blit(self._social_icons['github'], _gr)
			self._menu_buttons['__GITHUB__'] = _gr.inflate(12, 12)

	def _draw_settings_menu(self):
		self.display_surface.blit(self._get_menu_backdrop('SETTINGS'), (0, 0))

		dw = self._view_w
		sl, st, sr, sb = self._safe_insets
		cx = sl + (dw - sl - sr) // 2
		panel = pygame.Rect(cx - 270, 26, 540, WINDOW_HEIGHT - 52)
		pygame.draw.rect(self.display_surface, (164, 194, 170), panel.move(0, 5), 0, 18)
		pygame.draw.rect(self.display_surface, '#FAFDF5', panel, 0, 18)
		pygame.draw.rect(self.display_surface, '#4E8A6E', panel, 3, 18)

		title = self.fonts['big'].render("SETTINGS", True, '#2F5C48')
		self.display_surface.blit(title, title.get_rect(center=(cx, 72)))

		self._menu_buttons.clear()
		bw, bh = 460, 48
		ctrl_label = f"CONTROLS: {'JOYSTICK' if self.game_settings['control_mode'] == 'joystick' else 'ARROWS'}"
		side_label = f"CONTROL SIDE: {self.game_settings['control_side'].upper()}"
		disp_label = f"DISPLAY: {self.game_settings['display_mode'].upper()}"
		dbg_label = f"DEBUG INFO: {'ON' if self.game_settings['debug'] else 'OFF'}"
		aud_label = f"AUDIO: {'ON' if self.game_settings['audio_enabled'] else 'OFF'}"

		self._draw_rpg_panel_btn(ctrl_label, pygame.Rect(cx - bw // 2, 118, bw, bh), bg='#EAF3E4', border='#6AA182', text_color='#243C32')
		self._draw_rpg_panel_btn(side_label, pygame.Rect(cx - bw // 2, 174, bw, bh), bg='#EAF3E4', border='#6AA182', text_color='#243C32')
		self._draw_rpg_panel_btn(disp_label, pygame.Rect(cx - bw // 2, 230, bw, bh), bg='#E3F2F8', border='#4E9EC2', text_color='#244252')
		self._draw_rpg_panel_btn(dbg_label, pygame.Rect(cx - bw // 2, 286, bw, bh), bg='#EAF3E4', border='#6AA182', text_color='#243C32')
		self._draw_rpg_panel_btn(aud_label, pygame.Rect(cx - bw // 2, 342, bw, bh), bg='#EAF3E4', border='#6AA182', text_color='#243C32')
		self._draw_rpg_panel_btn("BACK", pygame.Rect(cx - 125, 418, 250, 50), bg='#4CA86B', border='#327A4B', text_color='#FFFFFF')

	def _draw_pause_menu(self):
		self.display_surface.blit(self._get_menu_backdrop('PAUSED'), (0, 0))

		dw = self._view_w
		sl, st, sr, sb = self._safe_insets
		cx = sl + (dw - sl - sr) // 2
		panel = pygame.Rect(cx - 195, 50, 390, WINDOW_HEIGHT - 100)
		pygame.draw.rect(self.display_surface, (164, 194, 170), panel.move(0, 5), 0, 18)
		pygame.draw.rect(self.display_surface, '#FAFDF5', panel, 0, 18)
		pygame.draw.rect(self.display_surface, '#4E8A6E', panel, 3, 18)

		title = self.fonts['big'].render("PAUSED", True, '#2F5C48')
		self.display_surface.blit(title, title.get_rect(center=(cx, 100)))

		self._menu_buttons.clear()
		bw, bh = 286, 50
		y0, gap = 152, 66
		self._draw_rpg_panel_btn("RESUME", pygame.Rect(cx - bw // 2, y0, bw, bh), bg='#4CA86B', border='#327A4B')
		self._draw_rpg_panel_btn("SETTINGS", pygame.Rect(cx - bw // 2, y0 + gap, bw, bh), bg='#4E9EC2', border='#357A98')
		self._draw_rpg_panel_btn("MAIN MENU", pygame.Rect(cx - bw // 2, y0 + gap * 2, bw, bh), bg='#EAF3E4', border='#6AA182', text_color='#243C32')
		self._draw_rpg_panel_btn("QUIT", pygame.Rect(cx - bw // 2, y0 + gap * 3, bw, bh), bg='#E05B52', border='#B33E36')

		# Clean light Badge Case preview along the bottom edge of Pause card
		by = panel.bottom - 52
		bx0 = cx - (len(BADGE_ORDER) * 44) // 2 + 2
		for i, bid in enumerate(BADGE_ORDER):
			slot = pygame.Rect(bx0 + i * 44, by, 38, 38)
			pygame.draw.rect(self.display_surface, '#EFF6E8', slot, 0, 8)
			pygame.draw.rect(self.display_surface, '#4CA86B' if bid in self.badges else '#C5D4C2', slot, 2, 8)
			bsurf = self.badge_surfs.get(bid)
			if bsurf is not None:
				spr = pygame.transform.scale(bsurf, (30, 30))
				if bid not in self.badges:
					dim = spr.copy()
					dim.set_alpha(55)
					self.display_surface.blit(dim, dim.get_rect(center=slot.center))
				else:
					self.display_surface.blit(spr, spr.get_rect(center=slot.center))

	def _play_sfx(self, key):
		snd = self.audio.get(key) if hasattr(self, 'audio') else None
		if snd and self.game_settings.get('audio_enabled', True):
			try:
				snd.play()
			except Exception:
				pass

	def _heal_party(self):
		for monster in self.player_monsters.values():
			monster.health = monster.get_stat('max_health')
			monster.energy = monster.get_stat('max_energy')
		self._play_sfx('success')

	def _on_dialog_action(self, action, character):
		if action.startswith('pick_starter:'):
			name = action.split(':', 1)[1]
			self.player_monsters.clear()
			self.player_monsters[0] = Monster(name, 10)
			self.story_flags['starter_chosen'] = True
			self._play_sfx('success')
			save_game(self)
			self._has_save = True
			return None
		if action == 'heal_party':
			self._heal_party()
			save_game(self)
			return None
		if action == 'warp_arena':
			self.dialog_tree = None
			self.dialog_cooldown.activate()
			self.player.block()
			self.transition_target = ('arena', 'entrance')
			self.tint_mode = 'tint'
			return 'close'
		if action == 'complete_collector':
			if not self.story_flags.get('collector_done'):
				self.story_flags['collector_done'] = True
				self.player_monsters[len(self.player_monsters)] = Monster('Draem', 25, is_shiny=True)
				self.stats['shinies_caught'] = self.stats.get('shinies_caught', 0) + 1
				self._play_sfx('pearl')
				save_game(self)
			return None
		if action == 'start_rematch':
			self.dialog_tree = None
			self.dialog_cooldown.activate()
			rematch_data = character.character_data.get('rematch_monsters') or character.character_data.get('monsters', {})
			opps = {
				i: (Monster(e[0], e[1], is_shiny=e[2]) if len(e) >= 3 else Monster(e[0], e[1]))
				for i, e in rematch_data.items()
			}
			self._start_trainer_battle(character, opps)
			return 'close'
		return None

	def _start_trainer_battle(self, character, override_monsters=None):
		pygame.mixer.pause()
		self.audio['battle'].stop()
		self.audio['battle'].play(-1)
		biome = character.character_data.get('biome') or 'forest'
		self.transition_target = Battle(
			player_monsters = self.player_monsters,
			opponent_monsters = override_monsters if override_monsters is not None else character.monsters,
			monster_frames = self.monster_frames,
			bg_surf = self.bg_frames[biome],
			fonts = self.fonts,
			end_battle = self.end_battle,
			get_input_state = lambda: (self.input_state, self.just_pressed),
			opponent_character = character,
			sounds = self.audio,
			on_catch = self._on_monster_caught,
			safe_insets = self._safe_insets,
		)
		self.tint_mode = 'tint'

	def _on_monster_caught(self, monster):
		self.stats['monsters_caught'] = self.stats.get('monsters_caught', 0) + 1
		if getattr(monster, 'is_shiny', False):
			self.stats['shinies_caught'] = self.stats.get('shinies_caught', 0) + 1
			self._play_sfx('pearl')
		save_game(self)

	def _start_new_game(self):
		delete_save()
		self.badges = set()
		self.defeated_trainers = set()
		self.story_flags = {'starter_chosen': False, 'game_cleared': False, 'shiny_charm': False, 'collector_done': False}
		self.stats = {'battles_won': 0, 'monsters_caught': 0, 'shinies_caught': 0}
		self.player_monsters.clear()
		self.player_monsters[0] = Monster('Sparchu', 10)
		self._has_save = False
		self.setup(self._get_tmx('house'), 'world', map_name='house')
		self._invalidate_menu_backdrop()
		self.screen_state = 'PLAYING'
		self.joypad.release_all()
		# Auto-open Prof. Alder's welcome & starter choice!
		for c in self.character_sprites:
			if getattr(c, 'character_id', '') == 'alder':
				self.player.block()
				self.create_dialog(c)
				break

	def _continue_game(self):
		data = load_game()
		if not data:
			self._start_new_game()
			return
		self.badges = set(data.get('badges', []))
		self.defeated_trainers = set(data.get('defeated_trainers', []))
		self.story_flags.update(data.get('story_flags', {}))
		self.stats.update(data.get('stats', {}))
		self.player_monsters.clear()
		for i, item in enumerate(data.get('party', [])):
			m = Monster(item['name'], item['level'], is_shiny=item.get('is_shiny', False))
			m.xp = int(item.get('xp', 0))
			m.health = max(1.0, min(m.get_stat('max_health'), float(item.get('health', m.get_stat('max_health')))))
			m.energy = max(0.0, min(m.get_stat('max_energy'), float(item.get('energy', m.get_stat('max_energy')))))
			self.player_monsters[i] = m
		target_map = data.get('current_map', 'world')
		if target_map not in self._tmx_paths:
			target_map = 'world'
		start_pos = 'world' if target_map in ('house', 'house2', 'house3', 'hospital', 'hospital2') else ('entrance' if target_map in ('plant', 'water', 'fire', 'arena') else 'house')
		self.setup(self._get_tmx(target_map), start_pos, map_name=target_map)
		saved_pos = data.get('player_pos')
		if saved_pos and len(saved_pos) == 2:
			self.player.rect.center = (float(saved_pos[0]), float(saved_pos[1]))
			self.player.hitbox.center = self.player.rect.center
		self._invalidate_menu_backdrop()
		self.screen_state = 'PLAYING'
		self.joypad.release_all()

	@global_profiler.profile_func()
	def create_dialog(self, character):
		if not self.dialog_tree:
			nodes = build_dialog_nodes(self, character)
			self.dialog_tree = DialogTree(
				character, self.player, self.all_sprites, self.fonts['regular'],
				self.end_dialog, lambda: self.just_pressed,
				nodes=nodes, start_node='start',
				on_action=self._on_dialog_action,
				title_font=self.fonts['bold'],
				click_sound=self.audio.get('click') if self.game_settings.get('audio_enabled', True) else None,
				safe_insets=self._safe_insets,
			)

	@global_profiler.profile_func()
	def end_dialog(self, character):
		self.dialog_tree = None
		self.dialog_cooldown.activate()
		
		# NPCs (Alder, Herald, Collector, Nurse) never launch a forced battle
		if character is None or character.is_nurse or character.character_data.get('is_npc'):
			self.player.unblock()
			return
		
		# trainer battle
		if not character.character_data.get('defeated', False):
			self._start_trainer_battle(character)
		
		# after defeat (trigger Champion ending if Champion just fell!)
		else:
			self.player.unblock()
			if getattr(character, 'character_id', '') == 'champion' and self.story_flags.get('just_beat_champion'):
				self.story_flags['just_beat_champion'] = False
				self.story_flags['game_cleared'] = True
				save_game(self)
				self._has_save = True
				self._play_sfx('success')
				self.screen_state = 'ENDING'
				return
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
					target_map, target_pos = self.transition_target
					self.setup(self._get_tmx(target_map), target_pos, map_name=target_map)
					self._invalidate_menu_backdrop()
					save_game(self)
					self._has_save = True
				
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
			cid = getattr(opponent_character, 'character_id', '')
			first_win = not opponent_character.character_data.get('defeated', False)
			opponent_character.character_data['defeated'] = True
			if cid:
				self.defeated_trainers.add(cid)
			self.stats['battles_won'] = self.stats.get('battles_won', 0) + 1
			if first_win:
				badge_id = opponent_character.character_data.get('badge')
				if badge_id and badge_id not in self.badges:
					self.badges.add(badge_id)
					if badge_id == 'gold':
						self.story_flags['shiny_charm'] = True
					self._pending_badge_banner = badge_id
					self._badge_banner_at = pygame.time.get_ticks()
					self._play_sfx('success')
				if cid == 'champion':
					self.story_flags['just_beat_champion'] = True
			save_game(self)
			self._has_save = True
			self.create_dialog(opponent_character)
		
		# won against wild
		elif was_wild_battle:
			self.stats['battles_won'] = self.stats.get('battles_won', 0) + 1
			self.player.unblock()
			save_game(self)
			self.check_evolution()

	@global_profiler.profile_func()
	def draw_game_over(self):
		# airy light mist tint + crisp cream card
		self.tint_surf.set_alpha(205)
		self.display_surface.blit(self.tint_surf, (0,0))

		cx = self._view_w / 2
		cy = WINDOW_HEIGHT / 2
		card = pygame.Rect(0, 0, 420, 180)
		card.center = (cx, cy)
		pygame.draw.rect(self.display_surface, (164, 194, 170), card.move(0, 5), 0, 18)
		pygame.draw.rect(self.display_surface, '#FAFDF5', card, 0, 18)
		pygame.draw.rect(self.display_surface, '#E05B52', card, 3, 18)

		game_over_text = self.fonts['bold'].render('Game Over', False, '#D94B43')
		prompt_text = self.fonts['regular'].render('Tap anywhere to continue', False, '#2F5C48')
		self.display_surface.blit(game_over_text, game_over_text.get_rect(center = (cx, cy - 26)))
		self.display_surface.blit(prompt_text, prompt_text.get_rect(center = (cx, cy + 28)))

	@global_profiler.profile_func()
	def check_evolution(self):
		if self.evolution: # prevent multiple evolutions
			return

		for index, monster in self.player_monsters.items():
			if monster.evolution:
				if monster.level >= monster.evolution[1]:
					
					self.audio['evolution'].play()
					self.player.block()
					self.evolution = Evolution(self.monster_frames, monster.name, monster.evolution[0], self.fonts['bold'], self.end_evolution, self.start_animation_frames)
					evolved = Monster(monster.evolution[0], monster.level, is_shiny=getattr(monster, 'is_shiny', False))
					self.player_monsters[index] = evolved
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
			
			wild_party = roll_wild_monsters(
				collided_sprite.biome,
				badges_count=main_badge_count(self.badges),
				has_shiny_charm=bool(self.story_flags.get('shiny_charm')),
			)
			self.transition_target = Battle(
				player_monsters = self.player_monsters, 
				opponent_monsters = wild_party, 
				monster_frames = self.monster_frames, 
				bg_surf = self.bg_frames[collided_sprite.biome], 
				fonts = self.fonts, 
				end_battle = self.end_battle, 
				get_input_state = lambda: (self.input_state, self.just_pressed),
				opponent_character = None,
				sounds = self.audio,
				on_catch = self._on_monster_caught,
				safe_insets = self._safe_insets)
			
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
					if label == 'CONTINUE':
						self._play_sfx('click')
						self._continue_game()
					elif label in ('PLAY', 'NEW GAME'):
						self._play_sfx('click')
						self._start_new_game()
					elif label == 'SETTINGS':
						self._play_sfx('click')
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
						self._play_sfx('click')
						nxt = 'dpad' if self.game_settings['control_mode'] == 'joystick' else 'joystick'
						self.game_settings['control_mode'] = nxt
						self.joypad.set_control_mode(nxt)
						self._save_settings()
					elif label.startswith('CONTROL SIDE:'):
						self._play_sfx('click')
						nxt = 'right' if self.game_settings['control_side'] == 'left' else 'left'
						self.game_settings['control_side'] = nxt
						self.joypad.set_control_side(nxt)
						self._save_settings()
					elif label.startswith('DISPLAY:'):
						self._play_sfx('click')
						nxt = 'fit' if self.game_settings['display_mode'] == 'immersive' else 'immersive'
						self.game_settings['display_mode'] = nxt
						self._apply_display_mode()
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
		if self.story_flags.get('starter_chosen'):
			save_game(self)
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
			self.display_surface.fill((120, 198, 224) if self.current_map_name == 'world' else (0, 0, 0))

			# reset per-frame input
			for key in self.just_pressed:
				self.just_pressed[key] = False
			self.joypad.reset_just_pressed()

			# event loop
			for raw_event in pygame.event.get():
				if self.lifecycle.handle_event(raw_event):
					continue
				if raw_event.type == pygame.QUIT:
					self._clean_exit()
				event = self._remap_event(raw_event)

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
							self._handle_menu_tap((event.x * self._view_w, event.y * WINDOW_HEIGHT))
					elif event.type == pygame.MOUSEBUTTONUP and not getattr(event, 'touch', False):
						self._handle_menu_tap(event.pos)
					continue

				if self.screen_state == 'ENDING':
					if is_back_event(event):
						self._invalidate_menu_backdrop()
						self.screen_state = 'MENU'
					elif event.type == pygame.FINGERUP and self._ending_btn_rect:
						px, py = event.x * self._view_w, event.y * WINDOW_HEIGHT
						if self._ending_btn_rect.collidepoint(px, py):
							self._play_sfx('click')
							self._invalidate_menu_backdrop()
							self.screen_state = 'MENU'
					elif event.type == pygame.MOUSEBUTTONUP and not getattr(event, 'touch', False) and self._ending_btn_rect:
						if self._ending_btn_rect.collidepoint(event.pos):
							self._play_sfx('click')
							self._invalidate_menu_backdrop()
							self.screen_state = 'MENU'
					continue

				# Dismiss celebratory badge banner on tap
				if self._pending_badge_banner:
					if event.type in (pygame.FINGERUP, pygame.MOUSEBUTTONUP):
						self._pending_badge_banner = None
					continue

				# Route touch taps directly into branching RPG dialogue box when open
				if self.dialog_tree:
					if event.type in (pygame.FINGERDOWN, pygame.FINGERUP, pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP):
						self.dialog_tree.handle_touch(event)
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

				# Dismiss game over directly on touch as well as A key
				if self.game_over and event.type in (pygame.FINGERUP, pygame.MOUSEBUTTONUP):
					self.screen_state = 'MENU'
					self.game_over = False
					continue

				# Direct touch routing during Monster Battle (hides movement pad & pills!)
				if self.battle:
					if event.type in (pygame.FINGERUP, pygame.MOUSEBUTTONUP):
						self.battle.handle_touch(event)
					continue

				if event.type in (pygame.FINGERDOWN, pygame.FINGERMOTION, pygame.FINGERUP):
					self.joypad.process_input(event, allow_movement=True)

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
			if self.screen_state == 'ENDING':
				self._ending_scroll += 24 * delta_time
				self._ending_btn_rect = draw_ending_screen(self.display_surface, self, self.fonts, self._ending_scroll)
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
				self._invalidate_menu_backdrop()
				self.screen_state = 'PAUSED'
				self.joypad.release_all()
				continue
			if self.just_pressed['B'] and not is_overlay_active:
				self._invalidate_menu_backdrop()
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
				if self._pending_badge_banner:
					draw_badge_banner(self.display_surface, self._pending_badge_banner, self.badge_surfs, self.fonts, pygame.time.get_ticks() - self._badge_banner_at)
				self.joypad.draw(
					show_controls=(not self.index_open and not self.dialog_tree and not self._pending_badge_banner and not self.battle),
					show_pills=(not self.battle),
				)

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
