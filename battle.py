from settings import * 
from sprites import *
from groups import BattleSprites
from game_data import ATTACK_DATA
from support import draw_bar, get_shiny_monster_frames, draw_tactile_btn
from timer import Timer # type: ignore
from random import choice
from itertools import chain
from debug import global_profiler

def _move_rect(rect, **kwargs):
    for _k, _v in kwargs.items():
        setattr(rect, _k, _v)
    return rect



class Battle:
	# main
	@global_profiler.profile_func()
	def __init__(self, player_monsters, opponent_monsters, monster_frames, bg_surf, fonts, end_battle, opponent_character, sounds, get_input_state, on_catch=None, safe_insets=(0, 0, 0, 0)):
		# general
		self.display_surface = pygame.display.get_surface()
		self.dw, self.dh = self.display_surface.get_size()
		self.safe_insets = tuple(safe_insets) if safe_insets else (0, 0, 0, 0)
		self.bg_surf = pygame.transform.scale(bg_surf, (self.dw, self.dh)).convert() if bg_surf.get_size() != (self.dw, self.dh) else bg_surf
		self.monster_frames = monster_frames
		self.fonts = fonts
		self.monster_data = {'player': player_monsters.copy(), 'opponent': opponent_monsters.copy()}
		self.get_input_state = get_input_state
		self.battle_over = False
		self.end_battle = end_battle
		self.opponent_character = opponent_character
		self.sounds = sounds
		self.on_catch = on_catch
		self.scale = 1.0
		self._shiny_played = False

		# timers 
		self.timers = {
			'opponent delay': Timer(600, func = self.opponent_attack)
		}

		# groups
		self.battle_sprites   = BattleSprites()
		self.player_sprites   = pygame.sprite.Group()
		self.opponent_sprites = pygame.sprite.Group()

		# control
		self.current_monster = None
		self.selection_mode  = None
		self.selected_attack = None
		self.selection_side  = 'player'
		self.indexes = {
			'general': 0,
			'monster': 0,
			'attacks': 0,
			'switch' : 0,
			'target' : 0,
		}

		# Dynamic battle positions respecting DisplayCutout safe area!
		sl, _st, sr, sb = self.safe_insets
		ox = (self.dw - WINDOW_WIDTH) * 0.5
		self.battle_positions = {
			'left': {
				'top': (max(120 + sl, WINDOW_WIDTH * 0.28 + ox), self.dh * 0.36),
				'center': (max(105 + sl, WINDOW_WIDTH * 0.15 + ox), self.dh * 0.55),
				'bottom': (max(135 + sl, WINDOW_WIDTH * 0.32 + ox), self.dh * 0.72),
			},
			'right': {
				'top': (min(self.dw - 130 - sr, WINDOW_WIDTH * 0.70 + ox), self.dh * 0.36),
				'center': (min(self.dw - 105 - sr, WINDOW_WIDTH * 0.87 + ox), self.dh * 0.54),
				'bottom': (min(self.dw - 130 - sr, WINDOW_WIDTH * 0.70 + ox), self.dh * 0.76),
			},
		}

		# ui rects for direct touch input (populated cleanly at start of every draw_ui!)
		self.ui_rects = {}
		self.back_rect = pygame.Rect(24 + sl, self.dh - 64 - sb, 118, 44)
		self.available_monsters = {}
		self._pending_touch_action = None

		self.setup()

	@global_profiler.profile_func()
	def setup(self):
		for entity_type, monster_party in self.monster_data.items():
			if entity_type == 'player':
				healthy_monsters = {monster_id:monster_object for monster_id,monster_object in monster_party.items() if monster_object.health > 0}
				for position_index, (monster_id, monster_object) in enumerate(healthy_monsters.items()):
					if position_index <= 2:
						self.create_monster(monster_object, monster_id, position_index, entity_type)
			else:
				for monster_id, monster_object in {monster_id:monster_object for monster_id,monster_object in monster_party.items() if monster_id <= 2}.items():
					self.create_monster(monster_object, monster_id, monster_id, entity_type)
			# remove opponent monster data 
			for i in range(len(self.opponent_sprites)):
				del self.monster_data['opponent'][i]

	@global_profiler.profile_func()
	def create_monster(self, monster_object, monster_id, position_index, entity_type):
		# flip frames (swap in hue-shifted shiny palette when monster is shiny!)
		monster_object.paused = False
		is_shiny = bool(getattr(monster_object, 'is_shiny', False))
		base_frames = get_shiny_monster_frames(self.monster_frames, monster_object.name) if is_shiny else self.monster_frames['monsters'][monster_object.name]
		if is_shiny and not self._shiny_played and 'pearl' in self.sounds:
			self._shiny_played = True
			try:
				self.sounds['pearl'].play()
			except Exception:
				pass

		if entity_type == 'player':
			animation_frames = {state: [pygame.transform.flip(frame, True, False) for frame in frame_list] for state, frame_list in base_frames.items()}
			outline_frames = {state: [pygame.transform.flip(frame, True, False) for frame in frame_list] for state, frame_list in self.monster_frames['outlines'][monster_object.name].items()}
			position = list(self.battle_positions['left'].values())[position_index]
			groups = (self.battle_sprites, self.player_sprites)
		else:
			# original frames
			animation_frames = base_frames
			outline_frames = self.monster_frames['outlines'][monster_object.name]
			position = list(self.battle_positions['right'].values())[position_index]
			groups = (self.battle_sprites, self.opponent_sprites)

		monster_sprite = MonsterSprite(position, animation_frames, groups, monster_object, monster_id, position_index, entity_type, self.apply_attack, self.create_monster)
		MonsterOutlineSprite(monster_sprite, self.battle_sprites, outline_frames)

		# ui sprites
		name_pos_offset = vector(16, -70) * self.scale if entity_type == 'player' else vector(-40, -70) * self.scale
		name_pos = monster_sprite.rect.midleft + name_pos_offset if entity_type == 'player' else monster_sprite.rect.midright + name_pos_offset
		name_sprite = MonsterNameSprite(name_pos, monster_sprite, self.battle_sprites, self.fonts['regular'])
		level_pos = name_sprite.rect.bottomleft if entity_type == 'player' else name_sprite.rect.bottomright 
		MonsterLevelSprite(entity_type, level_pos, monster_sprite, self.battle_sprites, self.fonts['small'])
		stats_pos = monster_sprite.rect.midbottom + vector(0, 20) * self.scale
		stats_size = (150, 48)
		MonsterStatsSprite(stats_pos, monster_sprite, stats_size, self.battle_sprites, self.fonts['small'])

	def _play_click(self):
		snd = self.sounds.get('click')
		if snd:
			try:
				snd.play()
			except Exception:
				pass

	def _confirm_current_selection(self):
		"""Execute the currently indexed selection (shared by keyboard A AND direct touch!)."""
		if not self.selection_mode or not self.current_monster:
			return
		# switch selection
		if self.selection_mode == 'switch' and self.available_monsters:
			items = list(self.available_monsters.items())
			if 0 <= self.indexes['switch'] < len(items):
				new_monster_id, new_monster_object = items[self.indexes['switch']]
				self.current_monster.kill()
				self.create_monster(new_monster_object, new_monster_id, self.current_monster.pos_index, 'player')
				self.selection_mode = None
				self.current_monster = None
				self.update_all_monsters('resume')
		# target selection
		elif self.selection_mode == 'target':
			sprite_group = self.opponent_sprites if self.selection_side == 'opponent' else self.player_sprites
			targetable_sprites = {sprite.pos_index: sprite for sprite in sprite_group}
			if not targetable_sprites:
				return
			keys = list(targetable_sprites.keys())
			idx = max(0, min(self.indexes['target'], len(keys) - 1))
			monster_sprite = targetable_sprites[keys[idx]]
			if self.selected_attack:
				self.current_monster.activate_attack(monster_sprite, self.selected_attack)
				self.selected_attack, self.current_monster, self.selection_mode = None, None, None
			else:
				if not self.opponent_character and monster_sprite.monster.health < monster_sprite.monster.get_stat('max_health') * 0.9:
					self.monster_data['player'][len(self.monster_data['player'])] = monster_sprite.monster
					if self.on_catch:
						self.on_catch(monster_sprite.monster)
					monster_sprite.delayed_kill(None)
					self.update_all_monsters('resume')
				else:
					TimedSprite(monster_sprite.rect.center, self.monster_frames['ui']['cross'], self.battle_sprites, 1000)
		# attack selection
		elif self.selection_mode == 'attacks':
			abilities = self.current_monster.monster.get_abilities(include_all=False)
			if abilities:
				idx = max(0, min(self.indexes['attacks'], len(abilities) - 1))
				self.selection_mode = 'target'
				self.selected_attack = abilities[idx]
				self.selection_side = ATTACK_DATA[self.selected_attack]['target']
		# general selection
		elif self.selection_mode == 'general':
			if self.indexes['general'] == 0:
				abilities = self.current_monster.monster.get_abilities(include_all=False)
				if abilities:
					self.selection_mode = 'attacks'
			elif self.indexes['general'] == 1:
				self.current_monster.monster.defending = True
				# Tactical EP recovery on Defend prevents energy soft-locks in long battles!
				m_obj = self.current_monster.monster
				m_obj.energy = min(m_obj.get_stat('max_energy'), m_obj.energy + m_obj.get_stat('max_energy') * 0.25)
				self.update_all_monsters('resume')
				self.current_monster, self.selection_mode = None, None
				self.indexes['general'] = 0
			elif self.indexes['general'] == 2:
				active_monsters = [(ms.index, ms.monster) for ms in self.player_sprites]
				self.available_monsters = {
					idx: m for idx, m in self.monster_data['player'].items()
					if (idx, m) not in active_monsters and m.health > 0
				}
				if self.available_monsters:
					self.selection_mode = 'switch'
			elif self.opponent_character:
				if self.indexes['general'] == 3:
					self.end_battle(self.opponent_character, was_wild_battle=False, forfeited=True)
			else:
				if self.indexes['general'] == 3:
					self.selection_mode = 'target'
					self.selection_side = 'opponent'
				elif self.indexes['general'] == 4:
					self.end_battle(None, was_wild_battle=True, forfeited=True)
		self.indexes = {key: 0 for key in self.indexes}

	def handle_touch(self, event):
		"""Direct touch support for EVERY battle phase (buttons, attacks, switch, targets, BACK!)."""
		if not self.selection_mode or not self.current_monster:
			return False
		if event.type not in (pygame.FINGERUP, pygame.MOUSEBUTTONUP):
			return False
		px = event.x * self.dw if hasattr(event, 'x') else event.pos[0]
		py = event.y * self.dh if hasattr(event, 'y') else event.pos[1]

		# BACK pill in sub-menus
		if self.selection_mode in ('attacks', 'switch', 'target') and self.back_rect.inflate(14, 14).collidepoint(px, py):
			self._play_click()
			self.selection_mode = 'general'
			self.selected_attack = None
			return True

		# Direct tap on monster sprite in target mode!
		if self.selection_mode == 'target':
			sprite_group = self.opponent_sprites if self.selection_side == 'opponent' else self.player_sprites
			for idx, sp in enumerate(sprite_group.sprites()):
				if sp.rect.inflate(24, 24).collidepoint(px, py):
					self._play_click()
					self.indexes['target'] = idx
					self._confirm_current_selection()
					return True
			return False

		# Direct tap on general icons, attack rows, or switch monster cards
		for button_index, button_rect in list(self.ui_rects.items()):
			if button_rect.inflate(12, 8).collidepoint(px, py):
				self._play_click()
				self.indexes[self.selection_mode] = button_index
				self._confirm_current_selection()
				return True
		return False

	@global_profiler.profile_func()
	def input(self, joypad_input):
		if self.selection_mode and self.current_monster:
			input_state, just_pressed = self.get_input_state()

			menu_item_count = 0
			if self.selection_mode == 'general':
				menu_item_count = len(BATTLE_CHOICES['limited']) if self.opponent_character else len(BATTLE_CHOICES['full'])
			elif self.selection_mode == 'attacks':
				menu_item_count = len(self.current_monster.monster.get_abilities(include_all=False))
			elif self.selection_mode == 'switch':
				menu_item_count = len(self.available_monsters) if self.available_monsters else 0
			elif self.selection_mode == 'target':
				menu_item_count = len(self.opponent_sprites) if self.selection_side == 'opponent' else len(self.player_sprites)

			# Keyboard/arrow controls remain 100% supported alongside touch!
			if just_pressed['down'] and menu_item_count > 0:
				self._play_click()
				self.indexes[self.selection_mode] = (self.indexes[self.selection_mode] + 1) % menu_item_count
			if just_pressed['up'] and menu_item_count > 0:
				self._play_click()
				self.indexes[self.selection_mode] = (self.indexes[self.selection_mode] - 1) % menu_item_count

			if just_pressed['A']:
				self._play_click()
				self._confirm_current_selection()

			if just_pressed['B']:
				self._play_click()
				if self.selection_mode in ('attacks', 'switch', 'target'):
					self.selection_mode = 'general'
					self.selected_attack = None
				else:
					self.end_battle(self.opponent_character, was_wild_battle=self.opponent_character is None, forfeited=True)

	def update_timers(self):
		for timer in self.timers.values():
			timer.update()

	@global_profiler.profile_func()
	# battle system
	def check_active(self):
		for monster_sprite in chain(self.player_sprites, self.opponent_sprites):
			if monster_sprite.timers['kill'].active:
				continue

			# check initiative
			if monster_sprite.monster.initiative >= 100:
				monster_sprite.monster.defending = False
				self.update_all_monsters('pause')
				monster_sprite.monster.initiative = 0
				monster_sprite.set_highlight(True)
				self.current_monster = monster_sprite
				if self.player_sprites in monster_sprite.groups():
					# player turn
					self.selection_mode = 'general'
				else:
					# opponent turn
					self.timers['opponent delay'].activate()

	def update_all_monsters(self, option):
		for monster_sprite in chain(self.player_sprites, self.opponent_sprites):
			monster_sprite.monster.paused = True if option == 'pause' else False

	@global_profiler.profile_func()
	def apply_attack(self, target_monster_sprite, attack_name, base_damage):
		AttackSprite(target_monster_sprite.rect.center, self.monster_frames['attacks'][ATTACK_DATA[attack_name]['animation']], self.battle_sprites)
		self.sounds[ATTACK_DATA[attack_name]['animation']].play()

		# damage calculation
		attack_element = ATTACK_DATA[attack_name]['element']
		target_element = target_monster_sprite.monster.element

		# elemental multipliers
		if attack_element in TYPE_MULTIPLIERS and target_element in TYPE_MULTIPLIERS[attack_element]:
			base_damage *= TYPE_MULTIPLIERS[attack_element][target_element]

		# defense calculation
		target_defense = 1 - target_monster_sprite.monster.get_stat('defense') / DEFENSE_DIVISOR
		if target_monster_sprite.monster.defending:
			target_defense -= DEFENDING_DAMAGE_REDUCTION
		target_defense = max(0, min(1, target_defense))

		# update the monster health 
		target_monster_sprite.monster.health -= base_damage * target_defense
		self.check_death()

		# resume 
		self.update_all_monsters('resume')

	@global_profiler.profile_func()
	def check_death(self):
		for monster_sprite in chain(self.opponent_sprites, self.player_sprites):
			if monster_sprite.monster.health <= 0:
				# player monster
				if self.player_sprites in monster_sprite.groups():
					active_monsters = tuple((sprite.index, sprite.monster) for sprite in self.player_sprites.sprites())
					available_monsters = list((monster_id, monster_object) for monster_id, monster_object in self.monster_data['player'].items() if monster_object.health > 0 and (monster_id, monster_object) not in active_monsters)
					if available_monsters:
						# get replacement
						replacement_monster_data = (available_monsters[0][1], available_monsters[0][0], monster_sprite.pos_index, 'player')
					else:
						replacement_monster_data = None
				else:
					# opponent monster
					replacement_monster_data = (list(self.monster_data['opponent'].values())[0], monster_sprite.index, monster_sprite.pos_index, 'opponent') if self.monster_data['opponent'] else None
					if self.monster_data['opponent']:
						del self.monster_data['opponent'][min(self.monster_data['opponent'])]
					# xp
					xp_amount = monster_sprite.monster.level * 100 / len(self.player_sprites)
					for player_sprite in self.player_sprites:
						player_sprite.monster.update_xp(xp_amount)

				monster_sprite.delayed_kill(replacement_monster_data)

	@global_profiler.profile_func()
	def opponent_attack(self):
		if not self.current_monster:
			return

		# check for health
		if self.current_monster.monster.health <= 0:
			return

		target_sprites = self.opponent_sprites.sprites() if ATTACK_DATA[self.current_monster.monster.get_abilities()[0]]['target'] == 'player' else self.player_sprites.sprites()
		if not target_sprites:
			return

		available_abilities = self.current_monster.monster.get_abilities()
		if not available_abilities:
			return

		attack_name = choice(available_abilities)
		# select target
		if ATTACK_DATA[attack_name]['target'] == 'player':
			random_target = choice(self.opponent_sprites.sprites())
		else:
			random_target = choice(self.player_sprites.sprites())
		self.current_monster.activate_attack(random_target, attack_name)

	@global_profiler.profile_func()
	def check_end_battle(self):
		# opponents have been defeated 
		if len(self.opponent_sprites) == 0 and not self.battle_over:
			self.battle_over = True
			self.end_battle(self.opponent_character, was_wild_battle=self.opponent_character is None, player_won=True)
			for monster in self. monster_data['player'].values():
				monster.initiative = 0

		# player has been defeated 
		if len(self.player_sprites) == 0 and not self.battle_over:
			self.battle_over = True
			self.end_battle(self.opponent_character, was_wild_battle=self.opponent_character is None, player_won=False)

	# ui 
	@global_profiler.profile_func()
	def draw_ui(self):
		# MUST clear at START of draw_ui (previously cleared at end, breaking ALL battle touch!)
		self.ui_rects.clear()
		if self.current_monster:
			if self.selection_mode == 'general':
				self.draw_general()
			elif self.selection_mode == 'attacks':
				self.draw_attacks()
			elif self.selection_mode == 'switch':
				self.draw_switch()
			if self.selection_mode in ('attacks', 'switch', 'target'):
				draw_tactile_btn(self.display_surface, self.back_rect, 'BACK', self.fonts['bold'], bg='#FAFDF5', border='#4E8A6E', text_color='#243C32', elevation=3, radius=10)
			if self.selection_mode == 'target':
				hint = self.fonts['regular'].render('Tap target to confirm!', True, '#243C32')
				hbg = pygame.Rect(0, 0, hint.get_width() + 28, 34)
				hbg.midtop = (self.dw // 2, 16 + self.safe_insets[1])
				pygame.draw.rect(self.display_surface, '#FAFDF5', hbg, 0, 12)
				pygame.draw.rect(self.display_surface, '#4CA86B', hbg, 2, 12)
				self.display_surface.blit(hint, hint.get_rect(center=hbg.center))

	@global_profiler.profile_func()
	def draw_general(self):
		choices = BATTLE_CHOICES['limited'] if self.opponent_character else BATTLE_CHOICES['full']
		for index, (choice_name, choice_data) in enumerate(choices.items()):
			
			# highlight
			if index == self.indexes['general']:
				icon_surf = self.monster_frames['scaled_ui'][f"{choice_data['icon']}_highlight"]
			else:
				original_icon_surf = self.monster_frames['scaled_ui'][choice_data['icon']]
				icon_surf = original_icon_surf.copy()
				icon_surf.set_alpha(155)
			
			icon_rect = icon_surf.get_rect(center = self.current_monster.rect.midright + choice_data['pos'] * self.scale)
			self.display_surface.blit(icon_surf, icon_rect)
			self.ui_rects[index] = icon_rect

	@global_profiler.profile_func()
	def draw_attacks(self):
		# data
		available_abilities = self.current_monster.monster.get_abilities(include_all = False)
		width, height = 150 * self.scale, 200 * self.scale

		if not hasattr(self, 'attack_surfs'):
			self.attack_surfs = {}

		visible_attacks = 4
		item_height = height / visible_attacks
		v_offset = 0 if self.indexes['attacks'] < visible_attacks else -(self.indexes['attacks'] - visible_attacks + 1) * item_height

		# bg
		bg_rect = _move_rect(pygame.Rect((0,0), (width,height)), midleft = self.current_monster.rect.midright + vector(20,0) * self.scale)
		pygame.draw.rect(self.display_surface, COLORS['white'], bg_rect, 0, 5)

		for index, ability_name in enumerate(available_abilities):
			is_selected = index == self.indexes['attacks']

			# text 
			if is_selected:
				# selected color
				element = ATTACK_DATA[ability_name]['element']
				text_color = COLORS[element] if element!= 'normal' else COLORS['black']
			else:
				text_color = COLORS['light']
			
			# Caching font rendering
			if (ability_name, is_selected) not in self.attack_surfs:
				self.attack_surfs[(ability_name, is_selected)] = self.fonts['regular'].render(ability_name, False, text_color)
			text_surf = self.attack_surfs[(ability_name, is_selected)]
			
			# rect 
			text_rect = text_surf.get_rect(center = bg_rect.midtop + vector(0, item_height / 2 + index * item_height + v_offset))
			text_bg_rect = _move_rect(pygame.Rect((0,0), (width, item_height)), center = text_rect.center)

			# clipping
			if bg_rect.collidepoint(text_rect.center):
				if is_selected:
					if text_bg_rect.collidepoint(bg_rect.topleft):
						pygame.draw.rect(self.display_surface, COLORS['dark white'], text_bg_rect,0,0,5,5)
					elif text_bg_rect.collidepoint(bg_rect.midbottom + vector(0,-1)):
						pygame.draw.rect(self.display_surface, COLORS['dark white'], text_bg_rect,0,0,0,0,5,5)
					else:
						pygame.draw.rect(self.display_surface, COLORS['dark white'], text_bg_rect)

				# draw
				self.display_surface.blit(text_surf, text_rect)
				self.ui_rects[index] = text_bg_rect

	@global_profiler.profile_func()
	def draw_switch(self):
		# data 
		width, height = 300 * self.scale, 320 * self.scale
		visible_monsters = 4
		item_height = height / visible_monsters
		v_offset = 0 if self.indexes['switch'] < visible_monsters else -(self.indexes['switch'] - visible_monsters + 1) * item_height
		
		# background
		bg_rect = _move_rect(pygame.Rect((0,0), (width, height)), midleft = self.current_monster.rect.midright + vector(20,0) * self.scale)
		pygame.draw.rect(self.display_surface, COLORS['white'], bg_rect, 0, 5)

		# monsters 
		for index, monster_object in enumerate(self.available_monsters.values()):
			is_selected = index == self.indexes['switch']
			item_bg_rect = _move_rect(pygame.Rect((0,0), (width, item_height)), midleft = (bg_rect.left, bg_rect.top + item_height / 2 + index * item_height + v_offset))

			# text
			icon_surf = self.monster_frames['scaled_icons'][monster_object.name]
			icon_rect = icon_surf.get_rect(midleft = bg_rect.topleft + vector(10, item_height / 2 + index * item_height + v_offset))
			text_surf = self.fonts['regular'].render(f'{monster_object.name} ({monster_object.level})', False, COLORS['red'] if is_selected else COLORS['black'])
			text_rect = text_surf.get_rect(topleft = (icon_rect.right + 10, icon_rect.top))

			# selection bg
			if is_selected:
				if item_bg_rect.collidepoint(bg_rect.topleft):
					pygame.draw.rect(self.display_surface, COLORS['dark white'], item_bg_rect, 0, 0, 5, 5)
				elif item_bg_rect.collidepoint(bg_rect.midbottom + vector(0,-1)):
					pygame.draw.rect(self.display_surface, COLORS['dark white'], item_bg_rect, 0, 0, 0, 0, 5, 5)
				else:
					pygame.draw.rect(self.display_surface, COLORS['dark white'], item_bg_rect)

			# clipping
			if bg_rect.collidepoint(item_bg_rect.center):
				for item_surf, item_rect in ((icon_surf, icon_rect), (text_surf, text_rect)):
					self.display_surface.blit(item_surf, item_rect)
				health_rect = pygame.Rect((text_rect.bottomleft + vector(0,4)), (100 * self.scale, 4 * self.scale))
				energy_rect = pygame.Rect((health_rect.bottomleft + vector(0,2)), (80 * self.scale, 4 * self.scale))
				draw_bar(self.display_surface, health_rect, monster_object.health, monster_object.get_stat('max_health'), COLORS['red'], COLORS['black'])
				draw_bar(self.display_surface, energy_rect, monster_object.energy, monster_object.get_stat('max_energy'), COLORS['blue'], COLORS['black'])
				self.ui_rects[index] = item_bg_rect

	@global_profiler.profile_func()
	def update(self, delta_time, joypad_input):
		self.check_end_battle()
		
		# updates
		self.input(joypad_input)
		self.update_timers()
		self.battle_sprites.update(delta_time)
		self.check_active()

		# drawing
		self.display_surface.blit(self.bg_surf, (0,0))
		self.battle_sprites.draw(self.current_monster, self.selection_side, self.selection_mode, self.indexes['target'], self.player_sprites, self.opponent_sprites)
		self.draw_ui()
