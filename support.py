from settings import *
from os.path import join, dirname, abspath
from os import walk
import colorsys
from pytmx.util_pygame import load_pygame
from debug import global_profiler


BASE_DIR = dirname(abspath(__file__))

_FAST_CK_CACHE = {}


def make_shiny_surface(surf, hue_shift=0.38):
	"""
	Generate a crisp palette-shifted shiny variant of a pixel-art surface.
	Preserves dark outlines, near-white highlights, and colorkey transparency,
	then wraps with to_fast_colorkey() for zero runtime FPS penalty!
	(Cached by name/state inside get_shiny_monster_frames / get_shiny_icon.)
	"""
	ck = surf.get_colorkey()
	w, h = surf.get_size()
	out = pygame.Surface((w, h), pygame.SRCALPHA)
	out.fill((0, 0, 0, 0))
	for y in range(h):
		for x in range(w):
			c = surf.get_at((x, y))
			if c.a < 20:
				continue
			if ck is not None and c.r == ck[0] and c.g == ck[1] and c.b == ck[2]:
				continue
			# Keep crisp dark outlines and pure bright highlights untouched
			lum = 0.299 * c.r + 0.587 * c.g + 0.114 * c.b
			if lum < 45 or lum > 235:
				out.set_at((x, y), c)
				continue
			hue, sat, val = colorsys.rgb_to_hsv(c.r / 255.0, c.g / 255.0, c.b / 255.0)
			if sat < 0.12:
				out.set_at((x, y), c)
				continue
			hue = (hue + hue_shift) % 1.0
			sat = min(1.0, sat * 1.15)
			val = min(1.0, val * 1.06)
			nr, ng, nb = colorsys.hsv_to_rgb(hue, sat, val)
			out.set_at((x, y), (int(nr * 255), int(ng * 255), int(nb * 255), c.a))
	return to_fast_colorkey(out)


def get_shiny_monster_frames(monster_frames, name):
	"""Lazily build and cache shiny animation frames for a monster."""
	cache = monster_frames.setdefault('shiny_monsters', {})
	if name in cache:
		return cache[name]
	src = monster_frames['monsters'][name]
	shiny = {state: [make_shiny_surface(fr) for fr in frames] for state, frames in src.items()}
	cache[name] = shiny
	return shiny


def get_shiny_icon(monster_frames, name):
	"""Lazily build and cache a shiny icon surface for a monster."""
	cache = monster_frames.setdefault('shiny_icons', {})
	if name in cache:
		return cache[name]
	shiny = make_shiny_surface(monster_frames['icons'][name])
	cache[name] = shiny
	return shiny


def draw_tactile_btn(surface, rect, label, font, bg='#4CA86B', border='#327A4B', text_color='#FFFFFF', elevation=4, pressed=False, radius=12):
	"""Draw a warm, light-friendly tactile 3D button with soft bevel lip and pressed sink."""
	bg_c = pygame.Color(bg) if not isinstance(bg, pygame.Color) else bg
	shadow_c = pygame.Color(max(0, bg_c.r - 34), max(0, bg_c.g - 32), max(0, bg_c.b - 28))
	if pressed:
		face_rect = rect.move(0, elevation)
		face_c = pygame.Color(min(255, bg_c.r + 18), min(255, bg_c.g + 18), min(255, bg_c.b + 16))
	else:
		lip_rect = pygame.Rect(rect.left, rect.top + elevation, rect.width, rect.height)
		pygame.draw.rect(surface, shadow_c, lip_rect, 0, radius)
		face_rect = rect
		face_c = bg_c

	pygame.draw.rect(surface, face_c, face_rect, 0, radius)
	sheen = pygame.Rect(face_rect.left + 6, face_rect.top + 3, max(1, face_rect.width - 12), max(3, face_rect.height // 4))
	sheen_c = pygame.Color(min(255, face_c.r + 22), min(255, face_c.g + 22), min(255, face_c.b + 20))
	pygame.draw.rect(surface, sheen_c, sheen, 0, max(4, radius - 4))
	pygame.draw.rect(surface, border, face_rect, 2, radius)
	txt = font.render(label, True, text_color)
	surface.blit(txt, txt.get_rect(center=face_rect.center))
	return rect

def to_fast_colorkey(surf, key=(254, 0, 253)):
	"""
	Convert a pixel-art SRCALPHA surface to a display-matched opaque colorkey
	surface with RLEACCEL. Avoids SDL2/pygame-ce's slow ARM64 software
	per-pixel alpha blitter (~200x slower per pixel on SM-A176B!).
	(Never cache by id(surf) — temporary surfaces reuse addresses!)
	"""
	if surf.get_colorkey() is not None and not (surf.get_flags() & pygame.SRCALPHA):
		return surf
	out = pygame.Surface(surf.get_size()).convert()
	out.fill(key)
	out.set_colorkey(key, pygame.RLEACCEL)
	out.blit(surf, (0, 0))
	return out

@global_profiler.profile_func()
def get_absolute_path(*path): return join(BASE_DIR, *path)

# import functions
@global_profiler.profile_func()
def import_image(*path, alpha = True, format = 'png', fast_ck = True):
	full_path = get_absolute_path(*path) + f'.{format}'
	surf = pygame.image.load(full_path).convert_alpha() if alpha else pygame.image.load(full_path).convert()
	return to_fast_colorkey(surf) if (alpha and fast_ck) else surf

@global_profiler.profile_func()
def import_folder(*path):
	frames = []
	# import all images
	for folder_path, sub_folders, image_names in walk(get_absolute_path(*path)):
		for image_name in sorted(image_names, key = lambda name: int(name.split('.')[0])):
			full_path = join(folder_path, image_name)
			surf = pygame.image.load(full_path).convert_alpha()
			frames.append(to_fast_colorkey(surf))
	return frames

@global_profiler.profile_func()
def import_folder_dict(*path):
	frames = {}
	# import all images
	for folder_path, sub_folders, image_names in walk(get_absolute_path(*path)):
		for image_name in image_names:
			full_path = join(folder_path, image_name)
			surf = pygame.image.load(full_path).convert_alpha()
			frames[image_name.split('.')[0]] = to_fast_colorkey(surf)
	return frames

@global_profiler.profile_func()
def import_sub_folders(*path):
	frames = {}
	# import all subfolders
	for _, sub_folders, __ in walk(get_absolute_path(*path)):
		if sub_folders:
			for sub_folder in sub_folders:
				frames[sub_folder] = import_folder(*path, sub_folder)
	return frames

@global_profiler.profile_func()
def import_tilemap(cols, rows, *path):
	frames = {}
	surf = import_image(*path)
	
	# slice the tilesheet
	cell_width, cell_height = surf.get_width() / cols, surf.get_height() / rows
	for col in range(cols):
		for row in range(rows):
			cutout_rect = pygame.Rect(col * cell_width, row * cell_height, cell_width, cell_height)
			cutout_surf = pygame.Surface((cell_width, cell_height)).convert()
			cutout_surf.fill('green')
			cutout_surf.set_colorkey('green', pygame.RLEACCEL)
			cutout_surf.blit(surf, (0,0), cutout_rect)
			frames[(col, row)] = cutout_surf
	return frames

@global_profiler.profile_func()
def character_importer(cols, rows, *path):
	frame_dict = import_tilemap(cols, rows, *path)
	animation_dict = {}
	
	# get animations
	for row, direction in enumerate(('down', 'left', 'right', 'up')):
		animation_dict[direction] = [frame_dict[(col, row)] for col in range(cols)]
		animation_dict[f'{direction}_idle'] = [frame_dict[(0, row)]]
	return animation_dict

@global_profiler.profile_func()
def all_character_import(*path):
	new_dict = {}
	# import all characters
	for _, __, image_names in walk(get_absolute_path(*path)):
		for image in image_names:
			image_name = image.split('.')[0]
			new_dict[image_name] = character_importer(4,4,*path, image_name)
	return new_dict

@global_profiler.profile_func()
def coast_importer(cols, rows, *path):
	frame_dict = import_tilemap(cols, rows, *path)
	new_dict = {}
	
	# terrain sides
	terrains = ['grass', 'grass_i', 'sand_i', 'sand', 'rock', 'rock_i', 'ice', 'ice_i']
	sides = {
		'topleft': (0,0), 'top': (1,0), 'topright': (2,0), 
		'left': (0,1), 'right': (2,1), 'bottomleft': (0,2), 
		'bottom': (1,2), 'bottomright': (2,2)}
	
	for index, terrain in enumerate(terrains):
		new_dict[terrain] = {}
		# get animation frames
		for key, pos in sides.items():
			new_dict[terrain][key] = [frame_dict[(pos[0] + index * 3, pos[1] + row)] for row in range(0,rows, 3)]
	return new_dict

@global_profiler.profile_func()
def tmx_importer(*path):
	tmx_dict = {}
	# import all maps
	for folder_path, sub_folders, file_names in walk(get_absolute_path(*path)):
		for file in file_names:
			if file.endswith('.tmx'):
				tmx_dict[file.split('.')[0]] = load_pygame(join(folder_path, file))
	return tmx_dict

@global_profiler.profile_func()
def tmx_map_paths(*path):
	paths = {}
	for folder_path, sub_folders, file_names in walk(get_absolute_path(*path)):
		for file in file_names:
			if file.endswith('.tmx'):
				paths[file.split('.')[0]] = join(folder_path, file)
	return paths

@global_profiler.profile_func()
def load_tmx_map(file_path):
	return load_pygame(file_path)

@global_profiler.profile_func()
def monster_importer(cols, rows, *path):
	monster_dict = {}
	# import all monsters
	for folder_path, sub_folders, image_names in walk(get_absolute_path(*path)):
		for image in image_names:
			image_name = image.split('.')[0]
			monster_dict[image_name] = {}
			frame_dict = import_tilemap(cols, rows, *path, image_name)
			for row, key in enumerate(('idle', 'attack')):
				monster_dict[image_name][key] = [frame_dict[(col,row)] for col in range(cols)]
	return monster_dict

@global_profiler.profile_func()
def outline_creator(frame_dict, width):
	outline_frame_dict = {}
	for monster, monster_frames in frame_dict.items():
		outline_frame_dict[monster] = {}
		for state, frames in monster_frames.items():
			outline_frame_dict[monster][state] = []
			for frame in frames:
				
				# create outline surface
				new_surf = pygame.Surface(vector(frame.get_size()) + vector(width * 2), pygame.SRCALPHA).convert_alpha()
				new_surf.fill((0,0,0,0))
				white_frame = pygame.mask.from_surface(frame).to_surface()
				white_frame.set_colorkey('black')

				# blit outline
				new_surf.blit(white_frame, (0,0))
				new_surf.blit(white_frame, (width,0))
				new_surf.blit(white_frame, (width * 2,0))
				new_surf.blit(white_frame, (width * 2,width))
				new_surf.blit(white_frame, (width * 2,width * 2))
				new_surf.blit(white_frame, (width,width * 2))
				new_surf.blit(white_frame, (0,width * 2))
				new_surf.blit(white_frame, (0,width))
				outline_frame_dict[monster][state].append(new_surf)
	return outline_frame_dict

@global_profiler.profile_func()
def attack_importer(*path):
	attack_dict = {}
	# import all attacks
	for folder_path, _, image_names in walk(get_absolute_path(*path)):
		for image in image_names:
			image_name = image.split('.')[0]
			attack_dict[image_name] = list(import_tilemap(4,1,folder_path, image_name).values())
	return attack_dict

@global_profiler.profile_func()
def audio_importer(*path):
	files = {}
	# import all audio
	for folder_path, _, file_names in walk(get_absolute_path(*path)):
		for file_name in file_names:
			full_path = join(folder_path, file_name)
			files[file_name.split('.')[0]] = pygame.mixer.Sound(full_path)
	return files

# game functions
@global_profiler.profile_func()
def draw_bar(surface, rect, value, max_value, color, bg_color, radius = 1):
	ratio = rect.width / max_value
	# background
	bg_rect = rect.copy()
	progress = max(0, min(rect.width,value * ratio))
	progress_rect = pygame.Rect(rect.topleft, (progress,rect.height))
	pygame.draw.rect(surface, bg_color, bg_rect, 0, radius)
	pygame.draw.rect(surface, color, progress_rect, 0, radius)

@global_profiler.profile_func()
def check_connections(radius, entity, target, tolerance = 30):
	relation = vector(target.rect.center) - vector(entity.rect.center)
	# distance check
	if relation.length_squared() < radius * radius:
		if entity.facing_direction == 'left' and relation.x < 0 and abs(relation.y) < tolerance or\
		   entity.facing_direction == 'right' and relation.x > 0 and abs(relation.y) < tolerance or\
		   entity.facing_direction == 'up' and relation.y < 0 and abs(relation.x) < tolerance or\
		   entity.facing_direction == 'down' and relation.y > 0 and abs(relation.x) < tolerance:
			return True
