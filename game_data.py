BADGE_ORDER = ('leaf', 'wave', 'ember', 'gold')

BADGE_DATA = {
	'leaf': {
		'name': 'Leaf Badge',
		'leader': 'Leader Moss',
		'gym': 'Whispering Woods',
		'file': 'badge_leaf.png',
		'is_main': True,
	},
	'wave': {
		'name': 'Wave Badge',
		'leader': 'Leader Marina',
		'gym': 'Frostbite Shore',
		'file': 'badge_wave.png',
		'is_main': True,
	},
	'ember': {
		'name': 'Ember Badge',
		'leader': 'Leader Pyro',
		'gym': 'Cinder Basin',
		'file': 'badge_ember.png',
		'is_main': True,
	},
	'gold': {
		'name': 'Golden Badge',
		'leader': 'Wanderer Rhea',
		'gym': 'Secret Shore',
		'file': 'badge_gold.png',
		'is_main': False,
	},
}

# Weighted biome wild encounter tables (replaces hardcoded Atrox,Pouch in world.tmx!)
BIOME_ENCOUNTERS = {
	'forest': {
		'common': ('Larvea', 'Pouch'),
		'uncommon': ('Plumette', 'Cleaf'),
		'rare': ('Ivieron', 'Draem'),
		'levels': (6, 13),
	},
	'ice': {
		'common': ('Finsta', 'Gulfin'),
		'uncommon': ('Friolera', 'Pluma'),
		'rare': ('Finiette',),
		'levels': (12, 21),
	},
	'sand': {
		'common': ('Sparchu', 'Atrox'),
		'uncommon': ('Jacana', 'Cindrill'),
		'rare': ('Charmadillo',),
		'levels': (15, 24),
	},
}

STARTER_CHOICES = ('Sparchu', 'Finsta', 'Cleaf')

TRAINER_DATA = {
	'o1': {
		'name': 'Scout Leo',
		'monsters': {0: ('Larvea', 8), 1: ('Cleaf', 10)},
		'dialog': {
			'default': ['First time leaving the village?', 'Let me warm up your partner!'],
			'defeated': ['Nice teamwork!', 'Follow the north path for the Plant Gym.']
		},
		'directions': ['down'],
		'look_around': True,
		'defeated': False,
		'biome': 'forest'
	},
	'o2': {
		'name': 'Nomad Kai',
		'monsters': {0: ('Sparchu', 16), 1: ('Atrox', 18), 2: ('Cindrill', 17)},
		'dialog': {
			'default': ['The desert heat tests every trainer.', 'Show me your fire spirit!'],
			'defeated': ['Your bond outshines the sun.', 'Cinder Basin lies just west!']
		},
		'directions': ['left', 'down'],
		'look_around': False,
		'defeated': False,
		'biome': 'sand'
	},
	'o3': {
		'name': 'Traveler Maya',
		'monsters': {0: ('Pouch', 14), 1: ('Jacana', 15), 2: ('Draem', 14)},
		'dialog': {
			'default': ['I found rare monsters near the dunes!', 'Want to trade blows?'],
			'defeated': ['Whoa, well played!', 'Try catching a Sparchu in the sand patches.']
		},
		'directions': ['left', 'right', 'up', 'down'],
		'look_around': True,
		'defeated': False,
		'biome': 'sand'
	},
	'o4': {
		'name': 'Ranger Tobi',
		'monsters': {0: ('Plumette', 13), 1: ('Ivieron', 15), 2: ('Pouch', 14)},
		'dialog': {
			'default': ['Only sharp trainers cross Whispering Woods.', 'Ready for a match?'],
			'defeated': ['Strong form!', 'Leader Moss awaits inside the Plant Sanctuary.']
		},
		'directions': ['right'],
		'look_around': True,
		'defeated': False,
		'biome': 'forest'
	},
	'o5': {
		'name': 'Ace Juno',
		'monsters': {0: ('Plumette', 16), 1: ('Ivieron', 18), 2: ('Draem', 17)},
		'dialog': {
			'default': ['Challenging the three Gym Leaders?', 'Let me see if you are ready!'],
			'defeated': ['You definitely belong in the Grand Arena!']
		},
		'directions': ['up', 'right'],
		'look_around': True,
		'defeated': False,
		'biome': 'forest'
	},
	'o6': {
		'name': 'Angler Finn',
		'monsters': {0: ('Finsta', 14), 1: ('Gulfin', 16), 2: ('Finsta', 15)},
		'dialog': {
			'default': ['The Frostbite waters are teeming with Fins!', 'Battle time!'],
			'defeated': ['Water types shrug off Fire moves.', 'Keep that in mind at Cinder Basin!']
		},
		'directions': ['down'],
		'look_around': False,
		'defeated': False,
		'biome': 'ice'
	},
	'o7': {
		'name': 'Skier Nora',
		'monsters': {0: ('Friolera', 19), 1: ('Gulfin', 18), 2: ('Finiette', 21)},
		'dialog': {
			'default': ['Snowflakes hide the toughest monsters!', 'Let us battle!'],
			'defeated': ['Brr, I am beat!', 'Collector Mira in the north clinic seeks Friolera.']
		},
		'directions': ['right'],
		'look_around': False,
		'defeated': False,
		'biome': 'ice'
	},
	'p1': {
		'name': 'Gardener Rin',
		'monsters': {0: ('Larvea', 12), 1: ('Plumette', 13)},
		'dialog': {
			'default': ['Every leaf here hides a lesson!', 'Begin!'],
			'defeated': ['Your roots run deep.']
		},
		'directions': ['right'],
		'look_around': True,
		'defeated': False,
		'biome': 'forest'
	},
	'p2': {
		'name': 'Botanist Eli',
		'monsters': {0: ('Ivieron', 15), 1: ('Cleaf', 14)},
		'dialog': {
			'default': ['Fire burns bright, but patience grows taller!'],
			'defeated': ['Well trimmed! Keep moving north.']
		},
		'directions': ['right'],
		'look_around': True,
		'defeated': False,
		'biome': 'forest'
	},
	'p3': {
		'name': 'Keeper Sora',
		'monsters': {0: ('Pluma', 17)},
		'dialog': {
			'default': ['None pass the canopy unchallenged!'],
			'defeated': ['Leader Moss is waiting ahead.']
		},
		'directions': ['right'],
		'look_around': True,
		'defeated': False,
		'biome': 'forest'
	},
	'p4': {
		'name': 'Herbalist Luz',
		'monsters': {0: ('Plumette', 14), 1: ('Ivieron', 16), 2: ('Cleaf', 15)},
		'dialog': {
			'default': ['Nature recovers quickly in battle!'],
			'defeated': ['Splendid! Go claim the Leaf Badge!']
		},
		'directions': ['right'],
		'look_around': True,
		'defeated': False,
		'biome': 'forest'
	},
	'px': {
		'name': 'Leader Moss',
		'is_gym_leader': True,
		'badge': 'leaf',
		'monsters': {0: ('Cleaf', 16), 1: ('Ivieron', 18), 2: ('Pluma', 20)},
		'rematch_monsters': {0: ('Cleaf', 32), 1: ('Ivieron', 34), 2: ('Pluma', 36)},
		'dialog': {
			'default': ['Welcome to Whispering Woods Sanctuary!', 'I am Moss. Defeat me for the Leaf Badge!'],
			'defeated': ['Splendid! You earned the Leaf Badge.', 'Head northwest to Frostbite Shore next!']
		},
		'directions': ['down'],
		'look_around': False,
		'defeated': False,
		'biome': 'forest'
	},
	'w1': {
		'name': 'Swimmer Ben',
		'monsters': {0: ('Finsta', 18), 1: ('Gulfin', 19)},
		'dialog': {
			'default': ['Hope you brought warm gear!', 'Let us dive in!'],
			'defeated': ['You thawed my defenses!']
		},
		'directions': ['left'],
		'look_around': True,
		'defeated': False,
		'biome': 'ice'
	},
	'w2': {
		'name': 'Diver Nia',
		'monsters': {0: ('Friolera', 20), 1: ('Gulfin', 19)},
		'dialog': {
			'default': ['Tides turn fast in battle. Watch closely!'],
			'defeated': ['Smooth sailing for you!']
		},
		'directions': ['right'],
		'look_around': True,
		'defeated': False,
		'biome': 'ice'
	},
	'w3': {
		'name': 'Sailor Kip',
		'monsters': {0: ('Finsta', 21), 1: ('Draem', 20)},
		'dialog': {
			'default': ['No ship weathers a Water rush!'],
			'defeated': ['Whoa, steady helm there!']
		},
		'directions': ['right'],
		'look_around': True,
		'defeated': False,
		'biome': 'ice'
	},
	'w4': {
		'name': 'Scout Ivo',
		'monsters': {0: ('Gulfin', 21), 1: ('Finiette', 22)},
		'dialog': {
			'default': ['Marina trusts only the calmest challengers!'],
			'defeated': ['Calm and sharp. Go on!']
		},
		'directions': ['left'],
		'look_around': True,
		'defeated': False,
		'biome': 'ice'
	},
	'w5': {
		'name': 'Frost Ava',
		'monsters': {0: ('Friolera', 22), 1: ('Finiette', 23)},
		'dialog': {
			'default': ['Ice cold precision wins the day!'],
			'defeated': ['Leader Marina is right ahead. Good luck!']
		},
		'directions': ['right'],
		'look_around': True,
		'defeated': False,
		'biome': 'ice'
	},
	'wx': {
		'name': 'Leader Marina',
		'is_gym_leader': True,
		'badge': 'wave',
		'monsters': {0: ('Gulfin', 22), 1: ('Friolera', 24), 2: ('Finiette', 26)},
		'rematch_monsters': {0: ('Gulfin', 35), 1: ('Friolera', 36), 2: ('Finiette', 38)},
		'dialog': {
			'default': ['Welcome to Frostbite Shore Sanctuary!', 'Show me your tide against my Wave Badge!'],
			'defeated': ['Remarkable poise! Take the Wave Badge.', 'Cinder Basin awaits in the southwest!']
		},
		'directions': ['down'],
		'look_around': False,
		'defeated': False,
		'biome': 'ice'
	},
	'f1': {
		'name': 'Stoker Zane',
		'monsters': {0: ('Sparchu', 22), 1: ('Cindrill', 23)},
		'dialog': {
			'default': ['Feel that heat rising? En garde!'],
			'defeated': ['Phew, you cooled me right down!']
		},
		'directions': ['right'],
		'look_around': True,
		'defeated': False,
		'biome': 'sand'
	},
	'f2': {
		'name': 'Smithy Ana',
		'monsters': {0: ('Jacana', 23), 1: ('Atrox', 24)},
		'dialog': {
			'default': ['Forged in flame, unbent in battle!'],
			'defeated': ['Strong steel!']
		},
		'directions': ['right', 'left'],
		'look_around': False,
		'defeated': False,
		'biome': 'sand'
	},
	'f3': {
		'name': 'Ember Eli',
		'monsters': {0: ('Cindrill', 24), 1: ('Draem', 23)},
		'dialog': {
			'default': ['Only blaze-masters reach Leader Pyro!'],
			'defeated': ['You really shine under pressure!']
		},
		'directions': ['right', 'left'],
		'look_around': True,
		'defeated': False,
		'biome': 'sand'
	},
	'f4': {
		'name': 'Pyro Tess',
		'monsters': {0: ('Jacana', 25), 1: ('Charmadillo', 25)},
		'dialog': {
			'default': ['Careful—sparks fly fast in this hall!'],
			'defeated': ['What a blaze!']
		},
		'directions': ['up', 'right'],
		'look_around': True,
		'defeated': False,
		'biome': 'sand'
	},
	'f5': {
		'name': 'Asher Cole',
		'monsters': {0: ('Atrox', 25), 1: ('Cindrill', 26)},
		'dialog': {
			'default': ['Ready to face the volcano itself?'],
			'defeated': ['Impressive!']
		},
		'directions': ['left'],
		'look_around': True,
		'defeated': False,
		'biome': 'sand'
	},
	'f6': {
		'name': 'Blaze Mia',
		'monsters': {0: ('Jacana', 26), 1: ('Charmadillo', 27)},
		'dialog': {
			'default': ['One last spark before Leader Pyro!'],
			'defeated': ['Go claim that Ember Badge!']
		},
		'directions': ['right'],
		'look_around': True,
		'defeated': False,
		'biome': 'sand'
	},
	'fx': {
		'name': 'Leader Pyro',
		'is_gym_leader': True,
		'badge': 'ember',
		'monsters': {0: ('Cindrill', 26), 1: ('Jacana', 28), 2: ('Charmadillo', 30)},
		'rematch_monsters': {0: ('Cindrill', 37), 1: ('Jacana', 38), 2: ('Charmadillo', 40)},
		'dialog': {
			'default': ['You conquered Forest and Shore...', 'Now face my blazing Ember Sanctuary!'],
			'defeated': ['Magnificent fire! The Ember Badge is yours.', 'The Grand Arena awaits you back near Home Village!']
		},
		'directions': ['down'],
		'look_around': False,
		'defeated': False,
		'biome': 'sand'
	},
	'golden_trainer': {
		'name': 'Wanderer Rhea',
		'is_gym_leader': True,
		'badge': 'gold',
		'monsters': {0: ('Finiette', 32, True), 1: ('Pluma', 33), 2: ('Charmadillo', 34)},
		'rematch_monsters': {0: ('Finiette', 40, True), 1: ('Pluma', 41), 2: ('Charmadillo', 42)},
		'dialog': {
			'default': ['You found my secret clearing!', 'Beat my team for the Golden Badge & Shiny Charm!'],
			'defeated': ['True legends shine gold!', 'Your Shiny Charm boosts wild shiny odds!']
		},
		'directions': ['down'],
		'look_around': False,
		'defeated': False,
		'biome': 'sand'
	},
	'champion': {
		'name': 'Champion Vance',
		'is_champion': True,
		'monsters': {0: ('Pluma', 30), 1: ('Finiette', 32), 2: ('Jacana', 33), 3: ('Charmadillo', 35, True)},
		'dialog': {
			'default': ['All three badges gleam on your case!', 'Show the Archipelago a new Champion!'],
			'defeated': ['Unbelievable... A new Champion is born!']
		},
		'directions': ['down'],
		'look_around': False,
		'defeated': False,
		'biome': 'sand'
	},
	'alder': {
		'name': 'Prof. Alder',
		'is_npc': True,
		'dialog': {'default': ['Welcome, trainer!'], 'defeated': None},
		'directions': ['down'],
		'look_around': False,
		'defeated': False,
		'biome': None
	},
	'herald': {
		'name': 'Arena Herald',
		'is_npc': True,
		'dialog': {'default': ['Earn all 3 badges to enter the Grand Arena!'], 'defeated': None},
		'directions': ['down'],
		'look_around': False,
		'defeated': False,
		'biome': None
	},
	'collector': {
		'name': 'Collector Mira',
		'is_npc': True,
		'dialog': {'default': ['I am searching for a Friolera from Frostbite Shore!'], 'defeated': None},
		'directions': ['left'],
		'look_around': False,
		'defeated': False,
		'biome': None
	},
	'Nurse': {
		'name': 'Nurse Joy',
		'direction': 'down',
		'radius': 0,
		'look_around': False,
		'dialog': {
			'default': ['Welcome to the healing center!'],
			'defeated': None
		},
		'directions': ['down'],
		'defeated': False,
		'biome': None
	}
}

MONSTER_DATA = {
	'Plumette': {
		'stats': {
			'element': 'plant', 
			'max_health': 15, 
			'max_energy': 17, 
			'attack': 4, 
			'defense': 8, 
			'recovery': 1, 
			'speed': 1
		},
		'abilities': {
			0: 'scratch', 
			5: 'spark'
		},
		'evolve': ('Ivieron', 15)
	},
	'Ivieron': {
		'stats': {
			'element': 'plant', 
			'max_health': 18, 
			'max_energy': 20, 
			'attack': 5, 
			'defense': 10, 
			'recovery': 1.2, 
			'speed': 1.2
		},
		'abilities': {
			0: 'scratch', 
			5: 'spark'
		},
		'evolve': ('Pluma', 32)
	},
	'Pluma': {
		'stats': {
			'element': 'plant', 
			'max_health': 23, 
			'max_energy': 26, 
			'attack': 6, 
			'defense': 12, 
			'recovery': 1.8, 
			'speed': 1.8
		},
		'abilities': {
			0: 'scratch', 
			5: 'spark'
		},
		'evolve': None
	},
	'Sparchu': {
		'stats': {
			'element': 'fire', 
			'max_health': 15, 
			'max_energy': 7, 
			'attack': 3, 
			'defense': 8, 
			'recovery': 1.1, 
			'speed': 1
		},
		'abilities': {
			0: 'scratch', 
			5: 'fire', 
			15: 'battlecry', 
			26:'explosion'
		},
		'evolve': ('Cindrill', 15)
	},
	'Cindrill': {
		'stats': {
			'element': 'fire', 
			'max_health': 18, 
			'max_energy': 10, 
			'attack': 3.5, 
			'defense': 10, 
			'recovery': 1.2, 
			'speed': 1.1
		},
		'abilities': {
			0: 'scratch', 
			5: 'fire', 
			15: 'battlecry', 
			26:'explosion'
		},
		'evolve': ('Charmadillo', 33)
	},
	'Charmadillo': {
		'stats': {
			'element': 'fire', 
			'max_health': 29, 
			'max_energy': 12, 
			'attack': 4, 
			'defense': 17, 
			'recovery': 1.35, 
			'speed': 1.1
		},
		'abilities': {
			0: 'scratch', 
			5: 'fire', 
			15: 'battlecry', 
			26:'explosion', 
			45: 'annihilate'
		},
		'evolve': None
	},
	'Finsta': {
		'stats': {
			'element': 'water', 
			'max_health': 13, 
			'max_energy': 17, 
			'attack': 2, 
			'defense': 8, 
			'recovery': 1.5, 
			'speed': 1.8
		},
		'abilities': {
			0: 'scratch', 
			5: 'spark', 
			15: 'splash', 
			20: 'ice', 
			25: 'heal'
		},
		'evolve': ('Gulfin', 34)
	},
	'Gulfin': {
		'stats': {
			'element': 'water', 
			'max_health': 18, 
			'max_energy': 20, 
			'attack': 3, 
			'defense': 10, 
			'recovery': 1.8, 
			'speed': 2
		},
		'abilities': {
			0: 'scratch', 
			5: 'spark', 
			15: 'splash', 
			20: 'ice', 
			25: 'heal'
		},
		'evolve': ('Finiette', 45)
	},
	'Finiette': {
		'stats': {
			'element': 'water', 
			'max_health': 27, 
			'max_energy': 23, 
			'attack': 4, 
			'defense': 17, 
			'recovery': 2, 
			'speed': 2.5
		},
		'abilities': {
			0: 'scratch', 
			5: 'spark', 
			15: 'splash', 
			20: 'ice', 
			25: 'heal'
		},
		'evolve': None
	},
	'Atrox': {
		'stats': {
			'element': 'fire', 
			'max_health': 18, 
			'max_energy': 20, 
			'attack': 3, 
			'defense': 10, 
			'recovery': 1.3, 
			'speed': 1.9
		},
		'abilities': {
			0: 'scratch', 
			5: 'spark', 
			30: 'fire'
		},
		'evolve': None
	},
	'Pouch': {
		'stats': {
			'element': 'plant', 
			'max_health': 23, 
			'max_energy': 25, 
			'attack': 4, 
			'defense': 12, 
			'recovery': 1, 
			'speed': 1.5
		},
		'abilities': {
			0: 'scratch', 
			5: 'spark', 
			25: 'heal'
		},
		'evolve': None
	},
	'Draem': {
		'stats': {
			'element': 'plant', 
			'max_health': 23, 
			'max_energy': 25, 
			'attack': 4, 
			'defense': 12, 
			'recovery': 1.2, 
			'speed': 1.4
		},
		'abilities': {
			0: 'scratch', 
			5: 'heal', 
			20: 'explosion', 
			25: 'splash'
		},
		'evolve': None
	},
	'Larvea': {
		'stats': {
			'element': 'plant', 
			'max_health': 15, 
			'max_energy': 17, 
			'attack': 1, 
			'defense': 8, 
			'recovery': 1, 
			'speed': 1
		},
		'abilities': {
			0: 'scratch', 
			5: 'spark'
		},
		'evolve': ('Cleaf', 4)
	},
	'Cleaf': {
		'stats': {
			'element': 'plant', 
			'max_health': 18, 
			'max_energy': 20, 
			'attack': 3, 
			'defense': 10, 
			'recovery': 1.7, 
			'speed': 1.6
		},
		'abilities': {
			0: 'scratch', 
			5: 'heal'
		},
		'evolve': None
	},
	'Jacana': {
		'stats': {
			'element': 'fire', 
			'max_health': 12, 
			'max_energy': 19, 
			'attack': 3, 
			'defense': 10, 
			'recovery': 2.1, 
			'speed': 2.6
		},
		'abilities': {
			0: 'scratch', 
			5: 'spark', 
			15: 'burn', 
			20: 'explosion', 
			25: 'heal'
		},
		'evolve': None
	},
	'Friolera': {
		'stats': {
			'element': 'water', 
			'max_health': 13, 
			'max_energy': 20, 
			'attack': 4, 
			'defense': 6, 
			'recovery': 1.3, 
			'speed': 2
		},
		'abilities': {
			0: 'scratch', 
			5: 'spark', 
			15: 'splash', 
			20: 'ice', 
			25: 'heal'
		},
		'evolve': None
	},
}

ATTACK_DATA = {
	'burn': {
		'target': 'opponent', 
		'amount': 2,    
		'cost': 15, 
		'element': 'fire',   
		'animation': 'fire'
	},
	'heal': {
		'target': 'player',   
		'amount': -1.2, 
		'cost': 25, 
		'element': 'plant',  
		'animation': 'green'
	},
	'battlecry': {
		'target': 'player',   
		'amount': -1.4, 
		'cost': 20, 
		'element': 'normal', 
		'animation': 'green'
	},
	'spark': {
		'target': 'opponent', 
		'amount': 1.1,  
		'cost': 20, 
		'element': 'fire',   
		'animation': 'fire'
	},
	'scratch': {
		'target': 'opponent', 
		'amount': 1.2,  
		'cost': 20, 
		'element': 'normal', 
		'animation': 'scratch'
	},
	'splash': {
		'target': 'opponent', 
		'amount': 2,    
		'cost': 15, 
		'element': 'water',  
		'animation': 'splash'
	},
	'fire': {
		'target': 'opponent', 
		'amount': 2,    
		'cost': 15, 
		'element': 'fire',   
		'animation': 'fire'
	},
	'explosion': {
		'target': 'opponent', 
		'amount': 2,    
		'cost': 90, 
		'element': 'fire',   
		'animation': 'explosion'
	},
	'annihilate': {
		'target': 'opponent', 
		'amount': 3,    
		'cost': 30, 
		'element': 'fire',   
		'animation': 'explosion'
	},
	'ice': {
		'target': 'opponent', 
		'amount': 2,    
		'cost': 15, 
		'element': 'water',  
		'animation': 'ice'
	},
}
