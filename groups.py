from settings import * 
from support import import_image
from entities import Entity
from sprites import AnimatedSprite
from debug import global_profiler


_BUCKET_SIZE = 512


class AllSprites(pygame.sprite.Group):
	"""
	Spatially-bucketed overworld sprite group.
	Instead of iterating/sorting all ~1,700 world sprites every frame, only
	sprites inside the 2-4 512x512 cells overlapping the camera (plus the small
	set of dynamic Entity sprites) are updated, sorted, and drawn.
	"""

	def __init__(self, zoom = 1.0):
		super().__init__()
		
		self.display_surface = pygame.display.get_surface()
		self.offset = vector()
		self.zoom = zoom
		
		self.shadow_surf = import_image('graphics', 'other', 'shadow', fast_ck=False)
		self.notice_surf = import_image('graphics', 'ui', 'notice')
		
		self.camera_rect = self.display_surface.get_rect()
		
		self.shadow_cache = {}
		self.notice_cache = {}
		
		self.rendered_sprite_count = 0

		# Spatial index & chunked terrain background
		self._buckets = {}       # (bx, by) -> {'water': [], 'bg': [], 'main': [], 'top': []}
		self._sprite_keys = {}   # sprite -> list of (bx, by, layer_name)
		self._pending = []       # sprites added before rect/z were assigned in __init__
		self._dynamic = []       # Entity sprites (Player + NPCs)
		self._bg_chunks = []     # list of (rect, surface) for terrain chunks
		self._world_bounds = None  # optional (w, h) clamp so camera never exposes void

	def set_bg_chunks(self, chunks):
		self._bg_chunks = chunks

	def set_world_bounds(self, bounds):
		self._world_bounds = bounds

	def empty(self):
		super().empty()
		self._buckets.clear()
		self._sprite_keys.clear()
		self._pending.clear()
		self._dynamic.clear()
		self._bg_chunks = []

	def _layer_name(self, z):
		if z < WORLD_LAYERS['bg']:
			return 'water'
		if z < WORLD_LAYERS['main']:
			return 'bg'
		if z == WORLD_LAYERS['main']:
			return 'main'
		return 'top'

	def _index_sprite(self, sprite):
		if isinstance(sprite, Entity):
			if sprite not in self._dynamic:
				self._dynamic.append(sprite)
			return
		r = sprite.rect
		bx0 = r.left // _BUCKET_SIZE
		bx1 = max(bx0, (r.right - 1) // _BUCKET_SIZE)
		by0 = r.top // _BUCKET_SIZE
		by1 = max(by0, (r.bottom - 1) // _BUCKET_SIZE)
		lname = self._layer_name(sprite.z)
		keys = []
		for bx in range(bx0, bx1 + 1):
			for by in range(by0, by1 + 1):
				bucket = self._buckets.get((bx, by))
				if bucket is None:
					bucket = {'water': [], 'bg': [], 'main': [], 'top': []}
					self._buckets[(bx, by)] = bucket
				bucket[lname].append(sprite)
				keys.append((bx, by, lname))
		self._sprite_keys[sprite] = keys

	def _flush_pending(self):
		if not self._pending:
			return
		still_pending = []
		for sprite in self._pending:
			if sprite not in self._sprite_keys and sprite not in self._dynamic:
				if getattr(sprite, 'rect', None) is not None and hasattr(sprite, 'z'):
					self._index_sprite(sprite)
				else:
					still_pending.append(sprite)
		self._pending = still_pending

	def add_internal(self, sprite, layer=None):
		super().add_internal(sprite, layer)
		if getattr(sprite, 'rect', None) is not None and hasattr(sprite, 'z'):
			self._index_sprite(sprite)
		else:
			self._pending.append(sprite)

	def remove_internal(self, sprite):
		super().remove_internal(sprite)
		if sprite in self._pending:
			self._pending.remove(sprite)
		if sprite in self._dynamic:
			self._dynamic.remove(sprite)
			return
		keys = self._sprite_keys.pop(sprite, None)
		if keys:
			for bx, by, lname in keys:
				bucket = self._buckets.get((bx, by))
				if bucket:
					lst = bucket[lname]
					if sprite in lst:
						lst.remove(sprite)

	def _visible_bucket_coords(self, ox, oy):
		view_w = self.display_surface.get_width() / self.zoom
		view_h = self.display_surface.get_height() / self.zoom
		bx0 = int(ox // _BUCKET_SIZE)
		bx1 = int((ox + view_w) // _BUCKET_SIZE)
		by0 = int(oy // _BUCKET_SIZE)
		by1 = int((oy + view_h) // _BUCKET_SIZE)
		return bx0, bx1, by0, by1, view_w, view_h

	def update_visible(self, delta_time, input_state, player):
		"""Update dynamic entities and only visible animated tiles."""
		self._flush_pending()
		for entity in self._dynamic:
			entity.update(delta_time, input_state)
		dw, dh = self.display_surface.get_size()
		ox = player.rect.centerx - dw * 0.5 / self.zoom
		oy = player.rect.centery - dh * 0.5 / self.zoom
		bx0, bx1, by0, by1, _, _ = self._visible_bucket_coords(ox, oy)
		seen = set()
		for bx in range(bx0, bx1 + 1):
			for by in range(by0, by1 + 1):
				bucket = self._buckets.get((bx, by))
				if not bucket:
					continue
				for lname in ('water', 'bg'):
					for sp in bucket[lname]:
						if isinstance(sp, AnimatedSprite):
							sid = id(sp)
							if sid not in seen:
								seen.add(sid)
								sp.animate(delta_time)

	def draw(self, player):
		self._flush_pending()
		self.rendered_sprite_count = 0
		zoom = self.zoom
		dw, dh = self.display_surface.get_size()
		view_w_cur = dw / zoom
		view_h_cur = dh / zoom
		ox = player.rect.centerx - view_w_cur * 0.5
		oy = player.rect.centery - view_h_cur * 0.5
		if self._world_bounds is not None:
			bw, bh = self._world_bounds
			if bw > view_w_cur:
				ox = max(0.0, min(float(bw - view_w_cur), ox))
			else:
				ox = (bw - view_w_cur) * 0.5
			if bh > view_h_cur:
				oy = max(0.0, min(float(bh - view_h_cur), oy))
			else:
				oy = (bh - view_h_cur) * 0.5
		self.offset.x = ox
		self.offset.y = oy
		shadow_off_x = 40 * zoom
		shadow_off_y = 110 * zoom

		bx0, bx1, by0, by1, view_w, view_h = self._visible_bucket_coords(ox, oy)
		ox_i = int(ox)
		oy_i = int(oy)
		view_right = ox + view_w
		view_bottom = oy + view_h

		disp = self.display_surface
		water_list = []
		bg_list = []
		main_list = []
		top_list = []
		seen = set()

		for bx in range(bx0, bx1 + 1):
			for by in range(by0, by1 + 1):
				bucket = self._buckets.get((bx, by))
				if not bucket:
					continue
				for sp in bucket['water']:
					sid = id(sp)
					if sid not in seen:
						seen.add(sid)
						water_list.append(sp)
				for sp in bucket['bg']:
					sid = id(sp)
					if sid not in seen:
						seen.add(sid)
						bg_list.append(sp)
				for sp in bucket['main']:
					sid = id(sp)
					if sid not in seen:
						seen.add(sid)
						main_list.append(sp)
				for sp in bucket['top']:
					sid = id(sp)
					if sid not in seen:
						seen.add(sid)
						top_list.append(sp)

		for entity in self._dynamic:
			main_list.append(entity)

		# 1. Water layer
		for sp in water_list:
			r = sp.rect
			if r.right < ox or r.left > view_right or r.bottom < oy or r.top > view_bottom:
				continue
			self.rendered_sprite_count += 1
			img = sp.image if zoom == 1.0 else sp.get_scaled_image(zoom)
			disp.blit(img, (r.x - ox_i, r.y - oy_i) if zoom == 1.0 else img.get_rect(center=((r.centerx - ox) * zoom, (r.centery - oy) * zoom)))

		# 2. Chunked terrain background
		for chunk_rect, chunk_surf in self._bg_chunks:
			if chunk_rect.right < ox or chunk_rect.left > view_right or chunk_rect.bottom < oy or chunk_rect.top > view_bottom:
				continue
			self.rendered_sprite_count += 1
			if zoom == 1.0:
				disp.blit(chunk_surf, (chunk_rect.x - ox_i, chunk_rect.y - oy_i))
			else:
				sw = max(1, int(chunk_surf.get_width() * zoom))
				sh = max(1, int(chunk_surf.get_height() * zoom))
				disp.blit(pygame.transform.scale(chunk_surf, (sw, sh)), ((chunk_rect.x - ox) * zoom, (chunk_rect.y - oy) * zoom))

		# 3. Coast / bg sprites (drawn over terrain)
		for sp in bg_list:
			r = sp.rect
			if r.right < ox or r.left > view_right or r.bottom < oy or r.top > view_bottom:
				continue
			self.rendered_sprite_count += 1
			img = sp.image if zoom == 1.0 else sp.get_scaled_image(zoom)
			disp.blit(img, (r.x - ox_i, r.y - oy_i) if zoom == 1.0 else img.get_rect(center=((r.centerx - ox) * zoom, (r.centery - oy) * zoom)))

		# 4. Main y-sorted layer (objects, patches, player, NPCs)
		main_visible = [
			sp for sp in main_list
			if sp.rect.right >= ox and sp.rect.left <= view_right and sp.rect.bottom >= oy and sp.rect.top <= view_bottom
		]
		main_visible.sort(key=lambda sp: sp.y_sort)

		scaled_shadow = self.shadow_cache.get(zoom)
		scaled_notice = self.notice_cache.get(zoom)

		for sp in main_visible:
			r = sp.rect
			self.rendered_sprite_count += 1
			img = sp.image if zoom == 1.0 else sp.get_scaled_image(zoom)
			if zoom == 1.0:
				dx = r.x - ox_i
				dy = r.y - oy_i
			else:
				sr = img.get_rect(center=((r.centerx - ox) * zoom, (r.centery - oy) * zoom))
				dx, dy = sr.x, sr.y

			if isinstance(sp, Entity):
				if scaled_shadow is None:
					sz = (int(self.shadow_surf.get_width() * zoom), int(self.shadow_surf.get_height() * zoom))
					scaled_shadow = self.shadow_surf if zoom == 1.0 else pygame.transform.scale(self.shadow_surf, sz)
					self.shadow_cache[zoom] = scaled_shadow
				disp.blit(scaled_shadow, (dx + shadow_off_x, dy + shadow_off_y))

			disp.blit(img, (dx, dy))

			if sp is player and player.noticed:
				if scaled_notice is None:
					sz = (int(self.notice_surf.get_width() * zoom), int(self.notice_surf.get_height() * zoom))
					scaled_notice = self.notice_surf if zoom == 1.0 else pygame.transform.scale(self.notice_surf, sz)
					self.notice_cache[zoom] = scaled_notice
				disp.blit(scaled_notice, scaled_notice.get_rect(midbottom=(dx + img.get_width() // 2, dy)))

		# 5. Top layer (canopies/roofs)
		for sp in top_list:
			r = sp.rect
			if r.right < ox or r.left > view_right or r.bottom < oy or r.top > view_bottom:
				continue
			self.rendered_sprite_count += 1
			img = sp.image if zoom == 1.0 else sp.get_scaled_image(zoom)
			disp.blit(img, (r.x - ox_i, r.y - oy_i) if zoom == 1.0 else img.get_rect(center=((r.centerx - ox) * zoom, (r.centery - oy) * zoom)))

class BattleSprites(pygame.sprite.Group):
	@global_profiler.profile_func()
	def __init__(self):
		super().__init__()
		self.display_surface = pygame.display.get_surface()

	@global_profiler.profile_func()
	def draw(self, current_monster_sprite, side, mode, target_index, player_sprites, opponent_sprites):
		# get available positions 
		sprite_group = opponent_sprites if side == 'opponent' else player_sprites
		sprites = {sprite.pos_index: sprite for sprite in sprite_group}
		monster_sprite = sprites[list(sprites.keys())[target_index]] if sprites else None

		for sprite in sorted(self, key = lambda sprite: sprite.z):
			# outline condition
			if sprite.z == BATTLE_LAYERS['outline']:
				
				if sprite.monster_sprite == current_monster_sprite and not (mode == 'target' and side == 'player') or\
				   sprite.monster_sprite == monster_sprite and sprite.monster_sprite.entity == side and mode and mode == 'target':
					self.display_surface.blit(sprite.image, sprite.rect)
			
			else:
				self.display_surface.blit(sprite.image, sprite.rect)
