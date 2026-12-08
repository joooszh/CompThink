### DATABASE ###
from collections import deque
import random 
import os
import subprocess
import time
import sys
import copy

class Character: # CHARACTERS CLASS
    def __init__(self, name, classType, className, strPoint, agiPoint, wisPoint, lukPoint, vitPoint, armor = 0):
        self.name = name
        self.classType = classType
        self.className = className
        self.battleSkill = []
        self.stage = 0
        self.backpack = {}
        self.chestRegTile = {}
        self.enemyRegTile = {}
        self.tutorial = True
        self.str = strPoint
        self.agi = agiPoint
        self.wis = wisPoint
        self.luk = lukPoint
        self.vit = vitPoint
        self.level = 1
        self.xp = 0
        self.charMap = []
        self.initPosition = []
        self.finalPosition = []
        self.equipped = {}
        self.currentHp = self.maxHp
        self.currentMana = self.maxMana
        self.armor = armor

    def maxXp(self):
        return 50 * self.level
    maxXp = property(maxXp)

    def getXp(self, amount):
        lvBefore = self.level
        strBefore = self.str
        agiBefore = self.agi
        wisBefore = self.wis
        lukBefore = self.luk
        vitBefore = self.vit
        self.xp += amount
        leveledup = False
        while self.xp >= self.maxXp:
            leveledup = True
            self.xp -= self.maxXp
            self.level += 1
            self.str += 1
            self.wis += 1
            self.agi += 1
            self.luk += 1
            self.vit += 4
            match self.classType:
                case 'Warrior':
                    self.str += 3
                case 'Wizard':
                    self.wis += 3
                case 'Archer':
                    self.agi += 3
                case 'Journeyman':
                    self.luk += 3
        if leveledup:
            header(f'YOU GOT LEVELED UP!')
            print(f'LEVEL {lvBefore} >> LEVEL {self.level}'.center(100))
            print(f'STR {strBefore} >> STR {self.str}'.center(100))
            print(f'AGI {agiBefore} >> AGI {self.agi}'.center(100))
            print(f'WIS {wisBefore} >> WIS {self.wis}'.center(100))
            print(f'LUK {lukBefore} >> LUK {self.luk}'.center(100))
            print(f'VIT {vitBefore} >> VIT {self.vit}'.center(100))
            line('=')
            pressEnter()
            clsc()
            self.currentMana = self.maxMana
            self.currentHp = self.maxHp

    def chapter(self):
        return max(0, (self.stage - 1) // 5 )
    chapter = property(chapter)

    def statMulti(self, key):
        multi = 1
        for item in self.equipped.values():
            multi *= equipment[item].get(key, 1)
        return multi

    def maxHp(self):
        return (10 + self.str + 2 * self.vit) * self.statMulti('maxhpmulti')
    maxHp = property(maxHp)

    def totalWis(self):
        return self.wis * self.statMulti('wismulti')
    totalWis = property(totalWis)

    def maxMana(self):
        return 10 + self.totalWis
    maxMana = property(maxMana)

    def manaRegen(self):
        self.manaFill(1 + 0.15 * self.totalWis)

    def manaFill(self, amount):
        managap = self.maxMana - self.currentMana
        if amount >= managap:
            self.currentMana = self.maxMana
            filled = managap
        else:
            self.currentMana += amount
            filled = amount
        return filled

    def hpFill(self, amount):
        hpGap = self.maxHp - self.currentHp
        if amount >= hpGap:
            self.currentHp = self.maxHp
            filled = hpGap
        else:
            self.currentHp += amount
            filled = amount
        return filled

    def showHp(self):
        print(f'Your Current HP : {self.currentHp:.2f}/{self.maxHp:.2f}')

    def showMana(self):
        print(f'Your Current Mana : {self.currentMana:.2f}/{self.maxMana:.2f}')

    def battleheal(self):
        percentage = 0
        for item in self.equipped.values():
            percentage += equipment[item].get('battlehp', 0)
        return self.hpFill(self.maxHp * percentage)

    def basedmg(self):
        match self.classType:
            case 'Warrior':
                return self.str * 0.5
            case 'Archer':
                return self.agi * 0.5
            case 'Wizard':
                return self.totalWis * 0.5
            case 'Journeyman':
                return self.luk * 0.35 + (self.str + self.agi + self.totalWis) * 0.15
    basedmg = property(basedmg)

    def armored(self):
        totalArmor = self.armor * self.statMulti('armormulti')
        return totalArmor / (totalArmor + 20 * (self.chapter + 1))
    armored = property(armored)

    def takeDmg(self, dmg):
        dmgTaken = max(1, dmg * (1 - self.armored))
        self.currentHp -= dmgTaken
        return dmgTaken

    def attack(self, enemy, dmg = None, pierced = 0, crit = False, critbonusvalue = 0):
        critChance = self.luk / 100 + critbonusvalue
        rawDmg = self.basedmg if dmg is None else dmg
        dmgDealt = rawDmg * random.uniform(0.85, 1.15)
        crit = True if random.random() < critChance else crit
        if crit:
            dmgDealt *= 2
        return enemy.takeDmg(dmgDealt, pierced), crit

    def isDead(self):
        return self.currentHp <= 0
    isDead = property(isDead)

class Enemy: # ENEMIES CLASS
    def __init__(self, name, hp, armor, damage, xp, agi, k, drop):
        self.name = name
        self.maxHp = hp
        self.currentHp = hp
        self.damage = damage
        self.xp = xp
        self.agi = agi
        self.drop = drop
        self.armor = armor
        self.k = k

    def armored(self, pierced = 0):
        return (self.armor * (1 - pierced)) / (self.armor * (1 - pierced) + self.k)

    def showHp(self):
        print(f'{self.name} Current HP : {self.currentHp:.2f}/{self.maxHp:.2f}')

    def attack(self, player):
        return player.takeDmg(self.damage)

    def takeDmg(self, dmg, pierced = 0):
        dmgTaken = max(1, dmg * (1 - self.armored(pierced)))
        self.currentHp -= dmgTaken
        return dmgTaken

    def isDead(self):
        return self.currentHp <= 0
    isDead = property(isDead)

def line(liner):
    print(liner * 100)

def header(title):
    line('=')
    print(title.center(100))
    line('=')

def subhead(title): 
    line('-')
    print(title.center(100))
    line('-')

def opt(num, desc): 
    print()
    print(num, f'{desc}'.rjust(98))
    print()

def clsc():
    subprocess.run('cls' if os.name == 'nt' else 'clear', shell = True)

def pressEnter(): 
    input('Press Enter to continue...')

def hitWallMsg(): 
    print('Don\'t bang your head against the wall!')

runMsgPause = {',' : 0.3, '.' : 0.6, '?' : 0.6, '!' : 0.6}
def runMsg(word, delay = 0.1, gap = 0.5, end = '\n'): # RUNNING MESSAGE FUNC
    for i, char in enumerate(word):
        sys.stdout.write(char)
        sys.stdout.flush()
        time.sleep(delay)
        if char in runMsgPause and i < len(word) - 1 and word[i + 1] == ' ':
            if char == '.' and word[i - 1] == '.':
                time.sleep(0.9)
            else:
                time.sleep(runMsgPause[char])
    print(end = end)
    time.sleep(gap)

## ASCII ARTS
lobbyart = [
r'                       ______________________________________________________                       ',
r'                      /__                     ________                     __\                      ',
r'                     /________________________________________________________\                     ',
r'                     \________________________________________________________/                     ',
r'                             | |                                    | |                             ',
r'    _________________________|_|____________________________________|_|_________________________    ',
r'   [__        ____        __/   \__________________________________/   \__        ____        __]   ',
r'  /                         .___.                                  .___.                         \  ',
r' /________________________________________________________________________________________________\ ',
r' \________________________________________________________________________________________________/ ',
r'          ||___|             |___]                             [___|             |___||             ',
r'           \_  |             |  _|=============================|_  |             |  _/              ',
r'             \_|=============|_/                                 \_|=============|_/                ',
r'               |    |        |                                     |        |    |                  ',
r'               |    |        |                                     |        |    |                  ',
r'               |    |    |   |                                     |   |    |    |                  ',
r'               |    |    |   |                                     |   |    |    |                  ',
r'               |    |    |   |                                     |   |    |    |                  ',
r'               |    |    |   |                                     |   |    |    |                  ',
r'               |    |    |   |                                     |   |    |    |                  ',
r'               |    |        |                                     |        |    |                  ',
r'               |    |        |                                     |        |    |                  ',
r'               |=============|                                     |=============|                  ',
r'               |             |                                     |             |                  ',
r'               |             |                                     |             |                  ']

hangsign = [
r'[__________________________________________________________________________________________________]',
r'                 [_._._]                                                      [_._._]               ',
r'                   | |                                                          | |                 ',
r'                   |=|                                                          |=|                 ',
r'                   | |                                                          | |                 ',
r'                   |=|                                                          |=|                 ',
r'                  _|_|_                                                        _|_|_                ',
r'           ______[__*__]______________________________________________________[__*__]______         ',
r'          |                                                                                |        ',
r'          |     @       @   @@@@@@   @         @@@@     @@@       @@ @@     @@@@@@   @     |        ',
r'          | |   @       @   @        @        @        @   @     @  @  @    @        @   | |        ',
r'          | |   @       @   @@@@     @       @        @     @   @   @   @   @@@@     @   | |        ',
r'          | |   @       @   @        @       @        @     @   @       @   @        @   | |        ',
r'          | |    @  @  @    @        @        @        @   @    @       @   @            | |        ',
r'          |       @@ @@     @@@@@@   @@@@@     @@@@     @@@     @       @   @@@@@@   @     |        ',
r'          |________________________________________________________________________________|        ']

rolldice1 = [
r'                           _______________      ',
r'                          /  @        @  /\     ',
r'     ________________    /              / @\    ',
r'    /               /\  /  @        @  /    \   ',
r'   /               /  \/              /      \  ',
r'  /       @       /  @ \_@________@__/ @  @  @\ ',
r' /               /      \            \        / ',
r'/_______________/      @ \            \      /  ',
r'\               \ @      /     @       \  @ /   ',
r' \           @   \      /            @  \  /    ',
r'  \               \ @  / \_______________\/     ',
r'   \   @           \  /                         ',
r'    \_______________\/                          ']
rolldice2 = [
r'                           _______________      ',
r'                          /  @           /\     ',
r'     ________________    /              /  \    ',
r'    /               /\  /       @      /  @ \   ',
r'   /            @  /  \/              /      \  ',
r'  /               /  @ \__________@__/        \ ',
r' /  @            /      \            \ @  @  @/ ',
r'/_______________/      @ \            \      /  ',
r'\               \ @      /     @       \    /   ',
r' \ @     @     @ \      /               \ @/    ',
r'  \               \ @  / \_______________\/     ',
r'   \ @     @     @ \  /                         ',
r'    \_______________\/                          ']
rolldice3 = [
r'                           _______________      ',
r'                          /              /\     ',
r'     ________________    /              / @\    ',
r'    / @             /\  /      @       /    \   ',
r'   /               / @\/              /      \  ',
r'  /       @       /    \_____________/    @   \ ',
r' /               /      \@        @  \        / ',
r'/_____________@_/ @  @  @\            \      /  ',
r'\               \        /     @       \  @ /   ',
r' \               \      /               \  /    ',
r'  \       @       \  @ / \__@_________@__\/     ',
r'   \               \  /                         ',
r'    \_______________\/                          ']
rolldice = [rolldice1, rolldice2, rolldice3]

anvil = [
r'                   ____________________________________________________________________',
r'__________________/=/===============================================================/=/',
r'\_\______________| |                                                              /_// ',
r'  \\_    __    __| |                                                             //    ',
r'    \_           | |                                                           _//     ',
r'      \_        _| |                                                         //        ',
r'        \\_______| |                                                       _/          ',
r'                  \_\                                                    _/            ',
r'                    \\__________     ___________________     ___________/              ',
r'                      \__________________           __________________/                ',
r'                        \______                               ______/                  ',
r'                         ] _\_______________    _______________/_  [                   ',
r'                         ]  __________                 __________  [                   ',
r'                        _/__/___                             ___\__\_                  ',
r'                      _/   /                                     \   \_                ',
r'                    _/__________________             __________________\_              ',
r'                  _/__________     ________________________     _________\_            ',
r'                 /                                                         \           ',
r'                [                                                           ]          ',
r'                [___________________________________________________________]          ']

crownart = []

bossmap0 = [
r'              _.=========._              ',
r'             /             \             ',
r'  _====_    /               \    _====_  ',
r'  \     []_]                 [_[]     /  ',
r'   \_          \.__   __./          _/   ',
r'     \         /!{}   {}!\         /     ',
r'      []_                       _[]      ',
r'      $  \__                 __/  $      ',
r'      %     ]               [     %      ',
r'            #               #            ',
r'    #####    #  ./\___/\.  #    #####    ',
r'  ##..#..##  #  \*=====*/  #  ##..#..##  ',
r' #...#.#...##               ##...#.#...# ',
r'#...#...#....#             #....#...#...#',
r'#...#.A.#.....##         ##.....#.F.#...#',
r'#...#...#....#..####Z####..#....#...#...#',
r'#....#.#....#...............#....#.#....#',
r'#...#...#...#....C.....C....#...#...#...#',
r'#..#.....#...#.............#...#.....#..#',
r'#..#..........##...#.#...##..........#..#',
r'#...#...........###.B.###...........#...#',
r'#..................#.#..................#',
r'#.......................................#',
r' #.....................................# ',
r' #.....................................# ',
r'  #...................................#  ',
r'   ##...............................##   ',
r'     ####.......................####     ',
r'         ######...........######         ',
r'               #####X#####               ']
bossmap1 = [
r' #Z# ',
r'#F.A#',
r'#.B.#',
r'#...#',
r'#...#',
r' #X# ']
bossmap2 = [
r' #Z# ',
r'#F.A#',
r'#.B.#',
r'#...#',
r'#...#',
r' #X# ']
bossmap3 = [
r' #Z# ',
r'#F.A#',
r'#.B.#',
r'#...#',
r'#...#',
r' #X# ']
bossMaps = [bossmap0, bossmap1, bossmap2, bossmap3]

bossitem0 = [
r'       #####=$=#####       ',
r'    ###             ###    ',
r'  ##                   ##  ',
r' #                       # ',
r'#                         #',
r'#                         #',
r'#                         #',
r'#                         #',
r' #                       # ',
r'  ##                   ##  ',
r'    #                 #    ',
r'     ##      #      ##     ',
r'       ###  #0#  ###       ',
r'          $#0@0#$          ',
r'            #0#            ',
r'             #             ']
bossitem1 = [
r'   #$########$#                ',
r'  #$          $#               ',
r' #              #              ',
r'#        #       #             ',
r'#       #0#      #             ',
r'#      #0@0#     #             ',
r'#       #0#      #          #  ',
r'#        #       #        ## # ',
r'#                 #    ###    #',
r'#                  ####       #',
r' #                            #',
r' #                           # ',
r'  #                         #  ',
r'   ###    ##$====$##      ##   ',
r'      ####          ######     ',
r'          ##$====$##           ']
bossitem2 = []
bossitem3 = []
bossitems = [bossitem0, bossitem1, bossitem2, bossitem3]

battle0     = []
battle1     = []
battle2     = []
battle3     = []
battleAxe   = [battle0, battle1, battle2, battle3]

mimicart    = []

## CLASSES DATA
characters = []

warriorclass = [
    'Warrior',
    'Blood Berserker',
    'Death Bringer'
    ]
archerclass = [
    'Archer',
    'Beast Master',
    'Windwalker'
    ]
wizardclass = [
    'Wizard',
    'Sorcerer',
    'Manipulator'
    ]
jmanclass = [
    'Journeyman',
    'Maestro',
    'Omniman'
    ]
classes = [warriorclass, archerclass, wizardclass, jmanclass]

## SKILLS DATA
warriorskills = [
    'Double Strike',
    'Serrated Swipe',
    'Sentinel Axe']
archerskills  = [
    'Homing Arrows',
    'Boar Rush',
    'Ballista']
wizardskills  = [
    'Ice Shards',
    'Meteor Shower',
    'Flatulent Spirit']
jmanskills    = [
    'Lucky Hit',
    'Coin Toss',
    'Quad Jab']

skillinfo = {
    'Double Strike' : {
        'mana'  : 0.20,
        'multi' : 0.7,
        'hits'  : 2,
        'desc'  : 'Two quick cuts. Twice the chance to crit.'
        },
    'Serrated Swipe' : {
        'mana'  : 0.30,
        'multi' : 1.2,
        'hits'  : 1,
        'bleed' : (0.30, 3),
        'desc'  : 'A jagged blade that keeps on cutting.'
        },
    'Sentinel Axe' : {
        'mana'  : 0.40,
        'multi'  : 2.6,
        'hits'   : 1,
        'pierce' : 0.3,
        'desc'   : 'A guardian\'s blow that cleaves through armor.'
        },
    'Homing Arrows' : {
        'mana'      : 0.20,
        'multi'     : 0.45,
        'hits'      : 3,
        'critbonus' : 0.12,
        'desc'      : 'Three arrows that always find a weak spot.'
        },
    'Boar Rush' : {
        'mana'  : 0.30,
        'multi' : 1.5,
        'hits'  : 1,
        'stun'  : 0.6,
        'desc'  : 'Charge like a boar. The enemy may be knocked silly.'
        },
    'Ballista' : {
        'mana'   : 0.50,
        'multi'  : 2.6,
        'hits'   : 1,
        'pierce' : 0.5,
        'stun'   : 0.5,
        'desc'   : 'One huge bolt that tears through armor.'
        },
    'Ice Shards' : {
        'mana'   : 0.25,
        'multi'  : 0.45,
        'hits'   : 3,
        'freeze' : (0.6, 2),
        'desc'   : 'Three shards of ice. The enemy may slow down.'
        },
    'Meteor Shower' : {
        'mana'   : 0.38,
        'multi'  : 2.2,
        'hits'   : 1,
        'pierce' : 0.5,
        'desc'   : 'The sky itself falls on your enemy.'
        },
    'Flatulent Spirit' : {
        'mana'   : 0.35,
        'multi'  : 1.5,
        'hits'   : 1,
        'poison' : (0.07, 4),
        'desc'   : 'A spirit with a terrible smell. It poisons.'
        },
    'Lucky Hit' : {
        'mana'     : 0.20,
        'multi'    : 0.8,
        'hits'     : 1,
        'surecrit' : True,
        'desc'     : 'Pure luck. It always crits.'
        },
    'Coin Toss' : {
        'mana' : 0.30,
        'coin' : (3.6, 0.4),
        'hits' : 1,
        'desc' : 'Heads, a huge hit. Tails, barely a scratch.'
        },
    'Quad Jab' : {
        'mana'  : 0.45,
        'multi' : 0.65,
        'hits'  : 4,
        'stun'  : 0.4,
        'desc'  : 'Four jabs in a blink. The enemy may freeze up.'
        }}

classprogress = {
    'Warrior' : {
        'classes' : warriorclass,
        'skills'  : warriorskills
    },
    'Archer' : {
        'classes' : archerclass,
        'skills'  : archerskills
    },
    'Wizard' : {
        'classes' : wizardclass,
        'skills'  : wizardskills
    },
    'Journeyman' : {
        'classes' : jmanclass,
        'skills'  : jmanskills
    }}

## RESOURCE CHUNK DATA
resourceData = {
    0 : {
        'T' : {
            'title'       : 'A Dead Root Pokes Through the Wall..',
            'desc'        : 'Dry, brittle, and good for burning.',
            'opt'         : ('Snap it Off', 'Leave it be'),
            'item'        : 'Wood',
            'amountrange' : (1, 5),
            'result'      : ('Crack!', 'Wood is yours.')
            },
        'S' : {
            'title'       : 'A Boulder Blocks the Way..',
            'desc'        : 'Cold, damp, and heavier than it looks.',
            'opt'         : ('Chip Off a Piece', 'Walk Around'),
            'item'        : 'Stone',
            'amountrange' : (1, 3),
            'result'      : ('Rocks clatter down..', 'Stone in your bag.')
            },
        'O' : {
            'title'       : 'Something Glints in the Dark..',
            'desc'        : 'A thin line of metal runs through the rock.',
            'opt'         : ('Dig it Out', 'Not Today'),
            'item'        : 'Iron',
            'amountrange' : (1, 2),
            'result'      : ('Your pick bites deep..', 'Iron comes loose.')
            }},
    1 : {
        'T' : {
            'title'       : 'Bleached Bone Jut Out of the Snow..',
            'desc'        : 'A whale\'s rib, older than any map.',
            'opt'         : ('Saw Off a Piece', 'Pay Respects and Move On'),
            'item'        : 'Whalebone',
            'amountrange' : (1, 5),
            'result'      : ('The bone is surprisingly sturdy..', 'Whalebone.')
            },
        'S' : {
            'title'       : 'Something Dark is Locked Inside the Frost..',
            'desc'        : 'Old earth, frozen for a thousand winters.',
            'opt'         : ('Chip it Loose', 'Leave it Frozen'),
            'item'        : 'Permafrost Chunk',
            'amountrange' : (1, 3),
            'result'      : ('It splits with a sharp crack..', 'Permafrost Chunk.')
            },
        'O' : {
            'title'       : 'A Green Glow Pulses Under the Ice..',
            'desc'        : 'The seam hums softly, like it\'s alive.',
            'opt'         : ('Break the Ice Open', 'Let it Glow'),
            'item'        : 'Aurorite',
            'amountrange' : (1, 2),
            'result'      : ('The ice splits..', 'Aurorite falls into your hands.')
            }},
    2 : {
        'T' : {
            'title'       : 'A Giant Beanstalk Climbs into the Sky',
            'desc'        : 'It\'s vine are thick as ropes and still growing.',
            'opt'         : ('Strip the Fibers', 'Let it Climb'),
            'item'        : 'Beanstalk Fiber',
            'amountrange' : (1, 5),
            'result'      : ('You peel off long strands..', 'Beanstalk Fiber.')
            },
        'S' : {
            'title'       : 'A Cloudstone Rests Among the Mist..',
            'desc'        : 'Soft gray layers, stacked like pages.',
            'opt'         : ('Slice Off a Layer', 'Float Past'),
            'item'        : 'Cumulus Slate',
            'amountrange' : (1, 3),
            'result'      : ('It cleaves like slate..', 'Cumulus Slate.')
            },
        'O' : {
            'title'       : 'The Air Crackles Around A Scorched Rock..',
            'desc'        : 'Tiny sparks crawl across the glassy surface.',
            'opt'         : ('Pry it Loose', 'Step Away'),
            'item'        : 'Voltsteel',
            'amountrange' : (1, 2),
            'result'      : ('Static bites your fingers..', 'Voltsteel is yours.')
            }},
    3 : {
        'T' : {
            'title'       : 'A Thread of the Cosmic Web Glimmers..',
            'desc'        : 'It trembles when you look at it.',
            'opt'         : ('Pull the Strand', 'Don\'t Touch it'),
            'item'        : 'Void Thread',
            'amountrange' : (1, 5),
            'result'      : ('It coils into your palm..', 'Void Thread in your hand.')
            },
        'S' : {
            'title'       : 'Dust Hangs Around A Grey Chunk..',
            'desc'        : 'Pale grey rock, silent and ancient.',
            'opt'         : ('Break Off A Piece', 'Let it Drift'),
            'item'        : 'Lunar Slag',
            'amountrange' : (1, 3),
            'result'      : ('A shard floats into your hand..', 'Lunar Slag.')
            },
        'O' : {
            'title'       : 'A Dim Red Light Flickers in the Void..',
            'desc'        : 'A fragment of a dying star, still faintly warm.',
            'opt'         : ('Reach for it', 'Drift Pass'),
            'item'        : 'Pulsarite',
            'amountrange' : (1, 2),
            'result'      : ('It pulses once, then goes still..', 'Pulsarite in your grasp.')
            }}}

## CHEST DATA
chest_loot = {
    0 : {
        'Stale Bread'           : 0.50,
        'Cave Mushroom Skewer'  : 0.25,
        'Slime Jelly'           : 0.05,
        'Blue Drop'             : 0.20
        },
    1 : {
        'Frozen Fish Stick' : 0.50,
        'Hot Cocoa'         : 0.25,
        'Seal Blubber Bar'  : 0.05,
        'Blue Drop'         : 0.20
        },
    2 : {
        'Cloud Honey'         : 0.45,
        'Griffin Jerky'       : 0.25,
        'Phoenix Feather Tea' : 0.05,
        'Stardust Tonic'      : 0.25
        },
    3 : {
        'Zero-G Ration'    : 0.45,
        'Stardust Cookie'  : 0.25,
        'Tardigrade Jelly' : 0.05,
        'Stardust Tonic'   : 0.25
        }}

consumables = {
    # CHAPTER 0
    'Stale Bread' : {
        'hp'   : 8,
        'desc' : 'Hard as a rock, but food is food.'
        },
    'Cave Mushroom Skewer' : {
        'hp'   : 14,
        'desc' : 'Smells weird. Tastes.. okay?'
        },
    'Slime Jelly' : {
        'hp'   : 20,
        'desc' : 'Wobbly and surprisingly nutritious.'
        },

    # CHAPTER 1
    'Frozen Fish Stick' : {
        'hp'   : 14,
        'desc' : 'Thaw it with your breath. Then eat.'
        },
    'Hot Cocoa' : {
        'hp'   : 24,
        'desc' : 'Warmth in a cup.'
        },
    'Seal Blubber Bar' : {
        'hp'   : 35,
        'desc' : 'Heavy, rich, very filling.'
        },

    # CHAPTER 2
    'Cloud Honey' : {
        'hp'   : 22,
        'desc' : 'Sweet enough to make you dizzy.'
        },
    'Griffin Jerky' : {
        'hp'   : 38,
        'desc' : 'Tough, but worth the chewing.'
        },
    'Phoenix Feather Tea' : {
        'hp'   : 55,
        'desc' : 'Warm, golden, and a little alive.'
        },

    # CHAPTER 3
    'Zero-G Ration' : {
        'hp'   : 34,
        'desc' : 'Squeeze it out of the tube.'
        },
    'Stardust Cookie' : {
        'hp'   : 58,
        'desc' : 'Crunchy, glittery, oddly sweet.'
        },
    'Tardigrade Jelly' : {
        'hp'   : 85,
        'desc' : 'Nothing can kill it. Why not you?'
        },

    # MANA
    'Blue Drop' : {
        'mana' : 0.40,
        'desc' : 'A single drop of pure focus.'
        },
    'Stardust Tonic' : {
        'mana' : 0.65,
        'desc' : 'Your mind feels like the night sky.'
        }}

equipment = {
    # BOSS ACC
    'Ancient Necklace' : {
        'slot'       : 'neck',
        'maxhpmulti' : 1.1,
        'battlehp'   : 0.05,
        'desc'       : 'A crude bone charm, worn smooth by a thousand wars, It still hums with the Orc\'s stubborn will to live.'
        },
    'Ivory Armlet' : {
        'slot'       : 'arm',
        'armormulti' : 1.4,
        'immortal'   : 1,
        'desc'       : 'A thick band carved from a mammoth\'s tusk. Glaciers could not break it, and neither will your enemies.'
        }, 
    'Almighty Core'  : {
        'slot'       : 'finger',
        'wismulti'   : 1.15,
        'freeskill'  : 1,
        'desc'       : 'A ring set with a shard of Almighty\'s core. Power flows through it like a quiet, endless river.'
        },

    # CHAPTER 0
    'Sticky Club' : {
        'slot'  : 'weapon',
        'class' : 'Warrior',
        'str'   : 9,
        'agi'   : 3,
        'wis'   : 3,
        'luk'   : 3,
        'vit'   : 3,
        'desc'  : 'Coated in slime. Enemies get stuck, you do not.'
        },
    'Spiked Menace' : {
        'slot'  : 'weapon',
        'class' : 'Archer',
        'str'   : 3,
        'agi'   : 9,
        'wis'   : 3,
        'luk'   : 3,
        'vit'   : 3,
        'desc'  : 'Every spike was filed by hand. Pointy, and proud of it.'
        },
    'Quarterstaff' : {
        'slot'  : 'weapon',
        'class' : 'Wizard',
        'str'   : 3,
        'agi'   : 3,
        'wis'   : 9,
        'luk'   : 3,
        'vit'   : 3,
        'desc'  : 'A plain staff with a mushroom cap crown. It works.'
        },
    'Bandage Wraps' : {
        'slot'  : 'weapon',
        'class' : 'Journeyman',
        'str'   : 3,
        'agi'   : 3,
        'wis'   : 3,
        'luk'   : 9,
        'vit'   : 3,
        'desc'  : 'Silk bound tight around your fists. Fast hands win fights.'
        },
    'Imperium Helmet' : {
        'slot'  : 'helmet',
        'armor' : 8,
        'desc'  : 'Iron, stone and beetle horn. It looks like it belongs to a commander.'
        },

    # CHAPTER 1
    'Ice Breaker' : {
        'slot'  : 'weapon',
        'class' : 'Warrior',
        'str'   : 18,
        'agi'   : 6,
        'wis'   : 6,
        'luk'   : 6,
        'vit'   : 6,
        'desc'  : 'Cracks glaciers. Cracks skulls, too.'
        },
    'Blizzard Bow' : {
        'slot'  : 'weapon',
        'class' : 'Archer',
        'str'   : 6,
        'agi'   : 18,
        'wis'   : 6,
        'luk'   : 6,
        'vit'   : 6,
        'desc'  : 'Whalebone limbs and penguin fletching. The wind itself aims for you.'
        },
    'Beastly Orblauncher' : {
        'slot'  : 'weapon',
        'class' : 'Wizard',
        'str'   : 6,
        'agi'   : 6,
        'wis'   : 18,
        'luk'   : 6,
        'vit'   : 6,
        'desc'  : 'A frozen orb sits in its jaws, ready to be spat.'
        },
    'Slippy Glove' : {
        'slot'  : 'weapon',
        'class' : 'Journeyman',
        'str'   : 6,
        'agi'   : 6,
        'wis'   : 6,
        'luk'   : 18,
        'vit'   : 6,
        'desc'  : 'Seal-skin smooth. Nothing keeps a grip on you.'
        },
    'Shivering Shieldshoe' : {
        'slot'  : 'boots',
        'armor' : 20,
        'desc'  : 'A shoe that is also a shield. Do not ask.'
        },

    # CHAPTER 2
    'Enforced Lance' : {
        'slot'  : 'weapon',
        'class' : 'Warrior',
        'str'   : 30,
        'agi'   : 10,
        'wis'   : 10,
        'luk'   : 10,
        'vit'   : 10,
        'desc'  : 'Beanstalk shaft, voltsteel tip. It hits where lightning would.'
        },
    'Wingman Bow' : {
        'slot'  : 'weapon', 
        'class' : 'Archer', 
        'str'   : 10, 
        'agi'   : 30,
        'wis'   : 10,
        'luk'   : 10,
        'vit'   : 10,
        'desc'  : 'Eagle feathers keep every arrow honest.'
        },
    'Annihilator Staff' : {
        'slot'  : 'weapon',
        'class' : 'Wizard',
        'str'   : 10, 
        'agi'   : 10, 
        'wis'   : 30, 
        'luk'   : 10, 
        'vit'   : 10,
        'desc'  : 'Phoenix ash sparks at its tip. Use it kindly.'
        },
    'Talon of the Griffin' : {
        'slot'  : 'weapon',
        'class' : 'Journeyman',
        'str'   : 10,
        'agi'   : 10,
        'wis'   : 10,
        'luk'   : 30,
        'vit'   : 10,
        'desc'  : 'A griffin\'s claw on a steel frame. Still sharp.'
        },
    'Electical Platebody' : {
        'slot'  : 'body',
        'armor' : 32,
        'desc'  : 'Plates of cloud stone and voltsteel. Heavy enough to ground a lightning bolt.'
        },   

    # CHAPTER 3
    'Massive Godbreaker' : {
        'slot'  : 'weapon',
        'class' : 'Warrior',
        'str'   : 45,
        'agi'   : 15,
        'wis'   : 15,
        'luk'   : 15,
        'vit'   : 15,
        'desc'  : 'Too large to swing. You swing it anyway.'
        },
    'Doublestring Shardslinger' : {
        'slot'  : 'weapon',
        'class' : 'Archer',
        'str'   : 15,
        'agi'   : 45,
        'wis'   : 15,
        'luk'   : 15,
        'vit'   : 15,
        'desc'  : 'Two strings, twice the shards.'
        },
    'Diabolical Opticule' : {
        'slot'  : 'weapon',
        'class' : 'Wizard',
        'str'   : 15,
        'agi'   : 15,
        'wis'   : 45,
        'luk'   : 15,
        'vit'   : 15,
        'desc'  : 'It watches you back.'
        },
    'Mittens of the Gods' : {
        'slot'  : 'weapon',
        'class' : 'Journeyman',
        'str'   : 15,
        'agi'   : 15,
        'wis'   : 15,
        'luk'   : 45,
        'vit'   : 15,
        'desc'  : 'Soft as a prayer. Hits like one answered.'
        },
    'Void Shardshins' : {
        'slot'  : 'leg',
        'armor' : 45,
        'desc'  : 'Shards of nothing, wrapped around your legs.'
        }}

recipes = {
    0 : {
        'Sticky Club' : {
            'Wood'        : 12,
            'Slimey Ball' : 6,
            'Stone'       : 4
            },
        'Spiked Menace' : {
            'Iron'        : 7,
            'Beetle Horn' : 5,
            'Wood'        : 6
            },
        'Quarterstaff' : {
            'Wood'       : 14,
            'Shroom Cap' : 5,
            'Iron'       : 3
            },
        'Bandage Wraps' : {
            'Silk'        : 7,
            'Slimey Ball' : 3,
            'Iron'        : 4
            },
        'Imperium Helmet' : {
            'Iron'        : 6,
            'Stone'       : 4,
            'Beetle Horn' : 3,
            'Silk'        : 2,
            'Mimic Fang'  : 2
            },
        'Chest Key' : {
            'Iron'  : 4,
            'Stone' : 2
            }},
    1 : {
        'Ice Breaker' : {
            'Whalebone'        : 8,
            'Permafrost Chunk' : 8,
            'Aurorite'         : 6,
            'Ram Horn'         : 5
            },
        'Blizzard Bow' : {
            'Whalebone'       : 14,
            'Penguin Feather' : 7,
            'Aurorite'        : 3
            },
        'Beastly Orblauncher' : {
            'Aurorite'         : 8,
            'Permafrost Chunk' : 8,
            'Polar Fur'        : 6,
            'Whalebone'        : 4
            },
        'Slippy Glove' : {
            'Seal Pelt'        : 8,
            'Polar Fur'        : 3,
            'Permafrost Chunk' : 4
            },
        'Shivering Shieldshoe' : {
            'Whalebone'        : 8,
            'Permafrost Chunk' : 6,
            'Polar Fur'        : 5,
            'Seal Pelt'        : 4,
            'Mimic Claw'       : 2
            },
        'Chest Key' : {
            'Aurorite'         : 5,
            'Permafrost Chunk' : 2
            }},
    2 : {
        'Enforced Lance' : {
            'Beanstalk Fiber' : 10,
            'Voltsteel'       : 7,
            'Griffin Claw'    : 5
            },
        'Wingman Bow' : {
            'Beanstalk Fiber' : 12,
            'Eagle Feather'   : 6,
            'Voltsteel'       : 3
            },
        'Annihilator Staff' : {
            'Voltsteel'       : 6,
            'Phoenix Ash'     : 5,
            'Cumulus Slate'   : 4,
            'Beanstalk Fiber' : 4
            },
        'Talon of the Griffin' : {
            'Griffin Claw'    : 6,
            'Voltsteel'       : 6,
            'Beanstalk Fiber' : 4
            },
        'Electical Platebody' : {
            'Voltsteel'       : 6,
            'Cumulus Slate'   : 8,
            'Beanstalk Fiber' : 3,
            'Pegasus Wing'    : 3,
            'Mimic Shell'     : 2
            },
        'Chest Key' : {
            'Voltsteel'     : 4,
            'Cumulus Slate' : 2
            }},
    3 : {
        'Massive Godbreaker' : {
            'Pulsarite'    : 8,
            'Lunar Slag'   : 8,
            'Dragon Scale' : 5,
            'Void Thread'  : 4
            },
        'Doublestring Shardslinger' : {
            'Void Thread' : 12,
            'Cosmic Silk' : 6,
            'Pulsarite'   : 4
            },
        'Diabolical Opticule' : {
            'Pulsarite'    : 6,
            'Viral Capsid' : 6,
            'Lunar Slag'   : 4,
            'Void Thread'  : 4
            },
        'Mittens of the Gods' : {
            'Cosmic Silk' : 7,
            'Void Thread' : 6,
            'Pulsarite'   : 3
            },
        'Void Shardshins' : {
            'Lunar Slag'       : 8,
            'Tardigrade Shell' : 5,
            'Dragon Scale'     : 3,
            'Mimic Core'       : 1
            },
        'Chest Key' : {
            'Pulsarite'  : 5,
            'Lunar Slag' : 3
            }}}

## TIER 0 ENEMIES DATA
slime       = Enemy('SLIME', 22, 0, 3, 4, 4, 20, 'Slimey Ball')
shroom      = Enemy('CAVE SHROOM', 24, 2, 4, 5, 6, 20, 'Shroom Cap')
worm        = Enemy('WORM', 26, 3, 4, 5, 8, 20, 'Silk')
beetle      = Enemy('BEETLE', 28, 8, 5, 7, 6, 20, 'Beetle Horn')
enemies1    = [slime, shroom, worm, beetle]

## TIER 1 ENEMIES DATA
seal        = Enemy('SEAL', 49, 5, 8, 14, 12, 40, 'Seal Pelt')
penguin     = Enemy('PENGUIN', 48, 10, 7, 16, 14, 40, 'Penguin Feather')
ram         = Enemy('RAM', 54, 8, 11, 18, 12, 40, 'Ram Horn')
polar       = Enemy('POLAR BEAR', 54, 20, 10, 22, 10, 40, 'Polar Fur')
enemies2    = [penguin, ram, polar, seal]

## TIER 2 ENEMIES DATA
eagle       = Enemy('EAGLE', 88, 12, 15, 38, 24, 60, 'Eagle Feather')
phoenix     = Enemy('PHOENIX', 92, 15, 21, 46, 20, 60, 'Phoenix Ash')
griffin     = Enemy('GRIFFIN', 110, 30, 18, 52, 16, 60, 'Griffin Claw')
pegasus     = Enemy('PEGASUS', 95, 18, 16, 42, 22, 60, 'Pegasus Wing')
enemies3    = [eagle, phoenix, griffin, pegasus]

## TIER 3 ENEMIES DATA
tardi       = Enemy('MUTANT TARDIGRADE', 210, 50, 25, 115, 18, 80, 'Tardigrade Shell')
bacteria    = Enemy('BACTERIOPHAGE', 155, 20, 26, 95, 32, 80, 'Viral Capsid')
spaceworm   = Enemy('SPACE WORM', 175, 28, 29, 105, 28, 80, 'Cosmic Silk')
dragon      = Enemy('BLACK DRAGON', 195, 40, 35, 130, 26, 80, 'Dragon Scale')
enemies4    = [tardi, bacteria, spaceworm, dragon]

## ALL ENEMIES DATA
enemies     = [enemies1, enemies2, enemies3, enemies4]

## BOSSES DATA
orc         = Enemy('GIANT ORC', 90, 10, 8, 40, 8, 20, 'Ancient Necklace')
mammoth     = Enemy('MAMMOTH', 170, 25, 14, 90, 10, 40, 'Ivory Armlet')
almighty    = Enemy('ALMIGHTY', 310, 40, 24, 200, 18, 60, 'Almighty Core')
celestial   = Enemy('CELESTIALS', 560, 65, 40, 500, 25, 80, 'Celestial Crown')
bosses      = [orc, mammoth, almighty, celestial]

## SPECIAL ENEMY
mimic0      = Enemy('MIMIC', 48, 6, 7, 20, 10, 20, 'Mimic Fang')
mimic1      = Enemy('MIMIC', 95, 14, 12, 45, 15, 40, 'Mimic Claw')
mimic2      = Enemy('MIMIC', 175, 30, 20, 90, 20, 60, 'Mimic Shell')
mimic3      = Enemy('MIMIC', 320, 55, 32, 220, 25, 80, 'Mimic Core')
mimics      = [mimic0, mimic1, mimic2, mimic3]

## MAP DATA FUNCTION
def reachout(maps, entrypoint): # FLOODFILL FUNC FOR MAP GENERATOR
    direction = ((1, 0), (-1, 0), (0, 1), (0, -1))
    reached = {entrypoint}
    queue = deque([entrypoint])
    while queue:
        qr, qc = queue.popleft()
        for dr, dc in direction:
            mr = qr + dr
            mc = qc + dc
            if maps[mr][mc] == '.' and (mr, mc) not in reached:
                queue.append((mr, mc))
                reached.add((mr, mc))
    return reached

def droptile(maps, tiletype, symbol): # PLACE DOOR FUNC FOR MAP GENERATOR
    match tiletype:
        case 'left':
            doortile = random.randint(15, 25)
            maps[doortile][0] = symbol
            maps[doortile + 1][0] = symbol
            maps[doortile][1] = '.'
            maps[doortile + 1][1] = '.'
            return (doortile, 1)
        case 'right':
            doortile = random.randint(15, 25)
            maps[doortile][40] = symbol
            maps[doortile + 1][40] = symbol
            maps[doortile][39] = '.'
            maps[doortile + 1][39] = '.'
            return (doortile, 39)
        case 'upper':
            doortile = random.randint(15, 25)
            maps[0][doortile] = symbol
            maps[0][doortile + 1] = symbol
            maps[1][doortile] = '.'
            maps[1][doortile + 1] = '.'
            return (1, doortile)
        case 'lower':
            doortile = random.randint(15, 25)
            maps[40][doortile] = symbol
            maps[40][doortile + 1] = symbol
            maps[39][doortile] = '.'
            maps[39][doortile + 1] = '.'
            return (39, doortile)

def mapgenerator(density, polish, obj, objchance): # MAP GENERATOR FUNC
    while True:
        maps = []
        for i in range(41):
            rows = []
            for j in range(41):
                rows.append('#' if i in (0, 40) or j in (0, 40) else '.' if random.random() > density else '#')
            maps.append(rows)
        for repolish in range(polish):
            wallpolish = []
            floorpolish = []
            for r in range(1, 40):
                for c in range(1, 40):
                    counter = 0
                    uncheck = [(r - 1, c - 1), (r - 1, c), (r - 1, c + 1), (r, c - 1), (r, c), (r, c + 1), (r + 1, c - 1), (r + 1, c), (r + 1, c + 1)]
                    for tr, tc in uncheck:
                        if maps[tr][tc] == '#':
                            counter += 1
                    wallpolish.append((r, c)) if counter > 4 else floorpolish.append((r, c))
            for wr, wc in wallpolish:
                maps[wr][wc] = '#'
            for fr, fc in floorpolish:
                maps[fr][fc] = '.'
        mapentry, mapexit = random.sample(('left', 'right', 'upper', 'lower'), 2)
        entrypoint = droptile(maps, mapentry, 'X')
        exitpoint = droptile(maps, mapexit, 'Z')
        reached = reachout(maps, entrypoint)
        if exitpoint not in reached:
            continue
        for i in range(1, 40):
            for j in range(1, 40):
                if (i, j) not in reached:
                    maps[i][j] = '#'
        for i in range(2, 39):
            for j in range(2, 39):
                if maps[i][j] == '.' and random.random() > 0.9:
                    mapobj = random.choices(obj, objchance)
                    maps[i][j] = mapobj[0]
        if len(reached) < 500:
            continue
        return maps, entrypoint, exitpoint

## GAMEPLAY FUNCTION
def artDraw(art): # DRAW ART FUNC
    for draw in art:
        print(draw.center(100))

def openmap(player): # OPEN MAP FUNC
    currentMap = player.charMap[player.stage]
    header(f'STAGE {player.chapter} - {player.stage}')
    for r in range(len(currentMap)):
        text = ''
        for c in range(len(currentMap[r])):
            text += '@ ' if r == player.row and c == player.col else f'{currentMap[r][c]} '
        print(text)

def showItems(obj): # SHOW ITEM FUNC
    for i, (item, value) in enumerate(obj.items(), start = 1):
        opt(i, f'{item} x{value}')
        line('-') if i != len(obj.items()) else line('=')
    return list(obj)

def inputValidation(inputmsg, invalidmsg, validgroup):
    while True:
        try:
            inputopt = int(input(inputmsg))
        except ValueError:
            print(invalidmsg)
            continue
        if inputopt not in validgroup:
            print(invalidmsg)
            continue
        return inputopt

def confirmchoice(inputmsg = ''):
    while True:
        choice = input(inputmsg)
        if choice.lower() in ('y', 'n'):
            return choice.lower() == 'y' 
        print('Enter Y to confirm or N to cancel!')

def addItem(bp, name, qty = 1):
    bp[name] = bp.get(name, 0) + qty

def removeItem(bp, name, qty = 1):
    if bp[name] == qty:
        del bp[name]
    else:
        bp[name] -= qty

def openbp(player, in_combat = False): # OPEN BACKPACK/INVENTORY FUNC
    while True:
        charBackpack = player.backpack
        clsc()
        header('INVENTORY')
        if not charBackpack: 
            print('Your Backpack Is Empty!')
            line('-')
            pressEnter()
            clsc()
            return False
        iName = showItems(charBackpack)
        opt(0, 'CLOSE INVENTORY')
        line('=')
        bpopt = inputValidation('Choose an item by list number : ', 'Choose an item by list number, or enter 0 to close your inventory!', range(len(charBackpack) + 1))
        if bpopt == 0:
            clsc()
            return False
        clsc()
        line('-')
        itemName = iName[bpopt - 1]
        if itemName in consumables:
            itemdict = consumables[itemName]
            removeItem(charBackpack, itemName)
            runMsg(itemdict['desc'])
            if 'hp' in itemdict:
                healed = player.hpFill(itemdict['hp'])
                header(f'You healed {healed} HP!')
                pressEnter()
            if 'mana' in itemdict:
                recovered = player.manaFill(itemdict['mana'] * player.maxMana)
                header(f'You\'ve recovered {recovered} Mana!')
                pressEnter()
            if in_combat:
                return True
        elif itemName in equipment:
            if in_combat:
                runMsg('You can\'t wear equipment in combat, bruh..')
                line('=')
                pressEnter()
                clsc()
                continue
            slot = equipment[itemName]['slot']
            bufflist = ['str', 'agi', 'wis', 'luk', 'vit', 'armor']
            if slot in player.equipped:
                iteminslot = player.equipped[slot]
                addItem(charBackpack, iteminslot)
                for buff in bufflist:
                    if buff in equipment[iteminslot]:
                        setattr(player, buff, getattr(player, buff) - equipment[iteminslot].get(buff, 0))
            player.equipped[slot] = itemName
            for buff in bufflist:
                if buff in equipment[itemName]:
                    setattr(player, buff, getattr(player, buff) + equipment[itemName].get(buff, 0))
            removeItem(charBackpack, itemName)
            player.currentHp = min(player.currentHp, player.maxHp)
            player.currentMana = min(player.currentMana, player.maxMana)
            runMsg(f'{itemName} equipped!')
            line('=')
            pressEnter()
        else:
            runMsg(f'You can\'t use {itemName} right now..')
            line('=')
            pressEnter()

def combat(player, enemy, mimicbattle = False, bossBattle = False): # COMBAT FUNC
    immortal = False
    freeskill = False
    ebleed = 0
    ebleeddmg = 0
    bleedgiven = False
    estun = 0
    stungiven = False
    efreeze = 0
    freezegiven = False
    epoison = 0
    poisonpercent = 0
    poisongiven = False
    for item in player.equipped.values():
        if 'immortal' in equipment[item]:
            immortal = True
        if 'freeskill' in equipment[item]:
            freeskill = True
    tchance = player.agi / (player.agi + enemy.agi)
    turn = 1 if tchance >= random.random() else 0
    artDraw(mimicart) if mimicbattle else artDraw(battleAxe[player.chapter])
    header(f'BATTLE - {enemy.name}')
    runMsg('You seized the initiative attack!' if turn == 1 else f'{enemy.name.title()} is faster and strikes first!')
    line('=')
    pressEnter()
    while True:
        skillfail = False
        surecrit = False
        hitcount = 1
        pierced = 0
        critbonusvalue = 0
        clsc()
        line('-')
        if turn == 0:
            if epoison > 0:
                epoison -= 1
                poisondmg = poisonpercent * enemy.maxHp
                enemy.currentHp -= poisondmg
                poisonpercent = 0 if epoison == 0 else poisonpercent
                runMsg(f'{enemy.name} poisoned and taking {poisondmg:.2f} damage.')
                line('=')
                pressEnter()
            if ebleed > 0:
                ebleed -= 1
                enemy.currentHp -= ebleeddmg
                runMsg(f'{enemy.name} bleeding and taking {ebleeddmg:.2f} damage.')
                line('=')
                pressEnter()
        clsc()
        if player.isDead:
            if not immortal:
                break
            player.currentHp = 1
            immortal = False
            line('-')
            runMsg('You.. survived?')
            line('=')
            pressEnter()
        if enemy.isDead:
            break
        if bossBattle:
            artDraw(crownart)
        artDraw(mimicart) if mimicbattle else artDraw(battleAxe[player.chapter])
        header(f'BOSS BATTLE - {enemy.name}' if bossBattle else f'BATTLE - {enemy.name}')
        enemy.showHp()
        line('=')
        if turn == 1:
            opt(1, 'Show it Who is Boss')
            line('-')
            opt(2, 'Show off My Training')
            line('-')
            opt(3, 'Snack Break')
            if not bossBattle:
                line('-')
                opt(4, 'Tactical Retreat')
            line('=')
            player.showHp()
            player.showMana()
            line('=')
            battleopt = inputValidation('Choose your action by list number : ', 'Invalid Action!', (1, 2, 3) if bossBattle else (1, 2, 3, 4))
            match battleopt:
                case 1:
                    dmgDealt, crit = player.attack(enemy)
                    line('-')
                    if crit:
                        runMsg('CRITICAL HIT!', 0.05)
                    runMsg(f'You dealt {dmgDealt:.2f} damage to your enemy!')
                    line('=')
                    pressEnter()
                    turn = 0
                case 2:
                    clsc()
                    line('-')
                    if not player.battleSkill:
                        print(f'You haven\'t learned any skills yet, {player.name}!')
                        line('=')
                        pressEnter()
                        continue
                    for i, skill in enumerate(player.battleSkill, 1):
                        opt(i, skill)
                        line('=' if i == len(player.battleSkill) else '-')
                    opt(0, 'CANCEL')
                    line('=')
                    skillopt = inputValidation('Choose your skill by list number : ', 'Invalid Action!', range(len(player.battleSkill) + 1))
                    if skillopt == 0:
                        continue
                    clsc()
                    chosenskill = player.battleSkill[skillopt - 1]
                    header(chosenskill)
                    for effect, value in skillinfo[chosenskill].items():
                        match effect:
                            case 'mana':
                                if freeskill:
                                    runMsg('Free casting for this time..')
                                    freeskill = False
                                else:
                                    if player.currentMana < value * player.maxMana:
                                        skillfail = True
                                        runMsg('Insufficient mana, dude..')
                                        line('=')
                                        pressEnter()
                                        break
                                    runMsg(f'{value * player.maxMana:.2f} mana consumed!')
                                    player.currentMana -= value * player.maxMana
                                    line('-')
                            case 'multi':
                                rawDmg = player.basedmg * value
                            case 'coin':
                                rawDmg = player.basedmg * random.choice(value)
                            case 'hits':
                                hitcount = value
                            case 'pierce':
                                pierced = value
                            case 'stun' if random.random() < value:
                                estun += 1
                                stungiven = True
                            case 'bleed':
                                ebleed += value[1]
                                bleedgiven = True
                                ebleeddmg = value[0] * player.basedmg
                            case 'freeze' if random.random() < value[0]:
                                efreeze += value[1]
                                freezegiven = True
                            case 'poison':
                                epoison += value[1]
                                poisonpercent = value[0]
                                poisongiven = True
                            case 'surecrit':
                                surecrit = True
                            case 'critbonus':
                                critbonusvalue = value
                            case 'desc':
                                runMsg(value)
                    if skillfail:
                        continue
                    line('=')
                    for i in range(hitcount):
                        dmgDealt, crit = player.attack(enemy, rawDmg, pierced = pierced, crit = surecrit, critbonusvalue = critbonusvalue)
                        if crit:
                            runMsg('CRITICAL HIT!', 0.05)
                        runMsg(f'You dealt {dmgDealt:.2f} damage to your enemy!')
                    if stungiven:
                        header('YOU STUNNED YOUR ENEMY !')
                        stungiven = False
                    elif bleedgiven:
                        header('YOU BLED YOUR EMENY !')
                        bleedgiven = False
                    elif freezegiven:
                        header('YOU FROZE YOUR ENEMY !')
                        freezegiven = False
                    elif poisongiven:
                        header('YOU POISONED YOUR ENEMY !')
                        poisongiven = False
                    else:
                        line('=')
                    pressEnter()
                    turn = 0     
                case 3:
                    clsc()
                    useitem = openbp(player, True)
                    if useitem:
                        turn = 0
                    continue
                case 4:
                    clsc()
                    line('-')
                    fleeChance = player.agi / (player.agi + enemy.agi)
                    if fleeChance > random.random():
                        dmgTaken = player.takeDmg(enemy.damage / 2)
                        if not player.isDead:
                            runMsg(f'You turned your back and ran, but {enemy.name} wasn\'t done with you yet..')
                            line('=')
                            print(f'{dmgTaken:.2f} Damage Taken!')
                            player.showHp()
                            pressEnter()
                            clsc()
                            break
                        runMsg('You escaped.. just not alive.', gap = 1)
                        line('=')
                        pressEnter()
                    else:
                        dmgTaken = player.takeDmg(enemy.damage)
                        runMsg(f'{enemy.name} says, NO! You can\'t run!')
                        runMsg('Then it hits you hard..')
                        header(f'{dmgTaken:.2f} Damage Taken!')
                        player.showHp()
                        line('=')
                        pressEnter()
            player.manaRegen()
        else:
            if efreeze > 0:
                efreeze -= 1
                turn = 1
                runMsg(f'{enemy.name} is currently frozen')
                line('=')
                pressEnter()
                continue
            if estun > 0:
                turn = 1
                estun -= 1
                runMsg(f'{enemy.name} is currently stunned')
                line('=')
                pressEnter()
                continue
            dmgDealt = enemy.attack(player)
            turn = 1
            runMsg(f'You were struck, {dmgDealt:.2f} Damage Taken!')
            line('-')
            player.showHp()
            line('=')
            pressEnter()
            
def endbattle(player, enemy, data, maps, row, col, drop, bp, regTile = None, regKey = None, bossBattle = False): # END BATTLE FUNC
    clsc()
    if player.isDead:
        del characters[data]
        header('Y O U   A R E   D E A D ! !')
        runMsg('Your journey ended here...', 0.5, 1)
        line('=')
        pressEnter()
        clsc()
        return True
    if enemy.isDead:
        maps[row][col] = '.'
        if regTile is not None:
            regTile.pop(regKey)
        bp[drop] = bp.get(drop, 0) + 1
        foundkey = random.random() > 0.95
        if foundkey:
            addItem(bp, 'Chest Key')
        gotxp = enemy.xp * random.uniform(0.85, 1.15)
        healed = player.battleheal()
        header(f'You Defeated the {enemy.name.title()}!')
        if not bossBattle:
            runMsg(f'You got {drop} and {gotxp:.2f} XP!')
        if foundkey:
            runMsg(f'{enemy.name} drop a Chest Key!')
        if healed > 0:
            runMsg(f'You healed {healed:.2f} HP!')
        line('=')
        pressEnter()
        clsc()
        if bossBattle:
            artDraw(bossitems[player.chapter])
            header(f'You Recieved a Boss Item : {drop}!')
        player.getXp(gotxp)
    return False

def enemyTile(player, data, maps, bp, row, col, regTile): # ENEMY TILE FUNC
    clsc()
    ekey = (player.stage, row, col)
    if ekey in regTile:
        enemy = regTile[ekey]
    else:
        enemy = copy.copy(random.choice(enemies[player.chapter]))
        regTile[ekey] = enemy
    artDraw(battleAxe[player.chapter])
    header(f'YOU MEET A {enemy.name}!')
    opt(1, 'Test My Combat Skill')
    line('-')
    opt(2, 'Flee This Creep')
    line('=')
    enemyOpt = inputValidation('Choose your action by list number : ', 'Invalid Action!', (1, 2))
    if enemyOpt == 1:
        clsc()
        combat(player, enemy)
    else:
        clsc()
        fleeChance = player.agi / (player.agi + enemy.agi)
        if fleeChance >= random.random():
            line('-')
            runMsg('You fled, coward!')
            line('=')
            pressEnter()
        else:
            dmgTaken = player.takeDmg(enemy.damage / 2)
            if not player.isDead:
                line('-')
                runMsg('You fled, but at some Cost..')
                header(f'{dmgTaken:.2f} Damage Taken!')
                player.showHp()
                line('=')
                pressEnter()
    return endbattle(player, enemy, data, maps, row, col, enemy.drop, bp, regTile, ekey)

def bossTile(player, data, maps, bp, row, col): # BOSS TILE FUNC
    eboss = copy.copy(bosses[player.chapter])
    bossdrop = eboss.drop
    clsc()
    line('-')
    runMsg('You\'re about to enter the boss battle..')
    runMsg('..prepare your self.')
    line('=')
    pressEnter()
    clsc()
    combat(player, eboss, bossBattle = True)
    return endbattle(player, eboss, data, maps, row, col, bossdrop, bp, bossBattle = True)

def chestTile(player, data, maps, bp, row, col): # CHEST TILE FUNC
    clsc()
    chestRegTile = player.chestRegTile
    ckey = (player.stage, row, col)
    if ckey not in chestRegTile:
        chestRegTile[ckey] = {}
        mimicChance = random.uniform(0.1, 0.5)
        citems = {}
        cloot = chest_loot[player.chapter]
        croll = random.choices((1, 2, 3, 4, 5), (30, 25, 20, 15, 10))[0]
        cdraw = random.choices(list(cloot), list(cloot.values()), k = croll)
        for item in cdraw:
            citems[item] = citems.get(item, 0) + 1
        chestRegTile[ckey]['mimicChance'] = mimicChance
        chestRegTile[ckey]['citem'] = citems
        chestRegTile[ckey]['lock'] = random.choices((True, False), (20, 80))[0]
        chestRegTile[ckey]['mimic'] = False
        if random.random() < mimicChance:
            chestRegTile[ckey]['mimic'] = True
    mimicChance = chestRegTile[ckey]['mimicChance']
    citems = chestRegTile[ckey]['citem']
    locked = chestRegTile[ckey]['lock']

    def openchest(): # OPEN CHEST FUNC
        if citems:
            showItems(citems)           
    
    header('YOU FOUND A CHEST!')
    opt(1, 'Open Chest')
    line('-')
    opt(2, 'Take a Look')
    line('-')
    opt(3, 'Examine the Chest')
    line('-')
    opt(4, 'Ignore it')
    line('=')
    chestopt = inputValidation('Choose your action by list number : ', 'Invalid Action!', (1, 2, 3, 4))
    clsc()
    match chestopt:
        case 1: # OPEN CHEST
            if chestRegTile[ckey]['mimic']:
                clsc()
                line('-')
                runMsg('It\'s become a Mimic!')
                line('=')
                pressEnter()
                clsc()
                if 'enemy' not in chestRegTile[ckey]:
                    emimic = copy.copy(mimics[player.chapter])
                    chestRegTile[ckey]['enemy'] = emimic
                else:
                    emimic = chestRegTile[ckey]['enemy']
                combat(player, emimic, mimicbattle = True)
                return endbattle(player, emimic, data, maps, row, col, emimic.drop, bp, chestRegTile, ckey)
            while True:
                chestname = ['WOODEN CHEST', 'FROZEN BOX', 'AIR SUPPLY', 'SPACE CRATE']
                header(chestname[player.chapter])
                if chestRegTile[ckey]['lock']:
                    if 'Chest Key' in bp:
                        runMsg('Use item Chest Key from your backpack? (y/n)')
                        confirmunlock = confirmchoice()
                        if confirmunlock:
                            chestRegTile[ckey]['lock'] = False
                            removeItem(bp, 'Chest Key')
                            line('-')
                            runMsg('You unlock the chest.')
                            line('=')
                            pressEnter()
                            clsc()
                            continue
                        break
                    runMsg('You need a Chest Key to open this chest..')
                    line('=')
                    pressEnter()
                    clsc()
                    break
                openchest()
                print('CHOOSE ACTION'.center(100))
                line('=')
                opt(1, 'Take All Items from Chest')
                line('-')
                opt(2, 'Close the Chest')
                line('=')
                onchestopt = inputValidation('Choose your action by list number : ', 'Invalid Action!', (1, 2))
                if onchestopt == 1:
                    for item, value in citems.items():
                        addItem(bp, item, value)
                    citems.clear()
                    del chestRegTile[ckey]
                    maps[row][col] = '.'
                    line('-')
                    runMsg('You took everything inside the chest..')
                    line('=')
                    pressEnter()
                break

        case 2: # PEEK CHEST
            line('-')
            if 'peek'in chestRegTile[ckey]:
                peekroll = chestRegTile[ckey]['peek']
            else:
                peekroll = random.randint(0, 100)
                chestRegTile[ckey]['peek'] = peekroll
            runMsg('You try to peek inside the chest..')
            if peekroll > player.wis * 3:
                runMsg('..but you can only see the darkness.')
                line('=')
                pressEnter()
            else:
                runMsg('..and you can see these items inside.')
                header('CHEST')
                openchest()
                print('This chest is locked!' if locked else 'You can open this chest without key!')
                line('=')
                pressEnter()

        case 3: # EXAMINE CHEST
            line('-')
            if 'exam' in chestRegTile[ckey]:
                examroll = chestRegTile[ckey]['exam']
            else:
                examroll = random.randint(0, player.wis * 3) / 100
                chestRegTile[ckey]['exam'] = examroll
            runMsg('You examined the chest, then you realized..', gap = 1)
            if examroll > mimicChance:
                runMsg(f'..this chest has {mimicChance:.0%} chance of being a mimic!')
                line('=')
                pressEnter()
            else:
                runMsg('..you need more Wisdom to exam this chest.')
                line('=')
                pressEnter()

        case 4: # LEAVE CHEST
            line('-')
            runMsg('OK..')
            line('=')
            pressEnter()
    clsc()
    return False

def anvilTile(player): # ANVIL TILE FUNC
    while True:
        clsc()
        artDraw(anvil)
        header('YOU FOUND AN ANVIL !')
        runMsg('Finally, you can craft something usefull here..')
        line('-')
        opt(1, 'Novice Tier - Chapter 0')
        line('-')
        opt(2, 'Apprentice Tier - Chapter 1')
        line('-')
        opt(3, 'Adept Tier - Chapter 2')
        line('-')
        opt(4, 'Master Tier - Chapter 3')
        line('=')
        opt(0, 'CLOSE ANVIL')
        line('=')
        anviltieropt = inputValidation('Choose crafting tier by list number : ', 'Invalid Choice!', (0, 1, 2, 3, 4))
        if anviltieropt == 0:
            clsc()
            break
        anvilMenu(anviltieropt - 1, player)

def anvilMenu(tier, player): # ANVIL MENU FUNC
    while True:
        charBackpack = player.backpack
        chosenTier = recipes[tier]
        availItems = []
        for iName in chosenTier:
            if iName not in equipment or 'class' not in equipment[iName] or equipment[iName]['class'] == player.classType:
                availItems.append(iName)
        clsc()
        header(f'ANVIL - TIER {tier}')
        for i, itemName in enumerate(availItems, 1):
            ingredientlist = chosenTier[itemName]
            ingredient = ', '.join(f'{name}, x{qty}' for name, qty in ingredientlist.items())
            opt(i, f'{ingredient} >> {itemName}')
            line('=') if i == len(availItems) else line('-')
        opt(0, 'BACK TO TIER CHOOSE')
        craftOpt = inputValidation('Choose an item to craft by list number : ', 'Choose item by list number, or enter 0 to go back!', range(len(availItems) + 1))
        if craftOpt == 0:
            break
        chosenItem = availItems[craftOpt - 1]
        ingredPair = chosenTier[chosenItem].items()
        clsc()
        line('-')
        if any(charBackpack.get(name, 0) < qty for name, qty in ingredPair):
            print('You don\'t have enough materials!')
            line('=')
            pressEnter()
            continue
        print(f'Wanna craft {chosenItem}? (y/n)')
        confirmCraft = confirmchoice()
        if not confirmCraft:
            continue
        for name, qty in ingredPair:
            removeItem(charBackpack, name, qty)
        addItem(charBackpack, chosenItem)
        header(f'{chosenItem} Crafted!')
        pressEnter()
        clsc()
        break

def fountainTile(player): # FOUNTAIN TILE FUNC
    clsc()
    header('YOU FOUND A FOUNTAIN !')
    opt(1, 'Take A Rest')
    line('-')
    opt(2, 'Leave the Fountain')
    line('=')
    fountainOpt = inputValidation('Choose your action by list number : ', 'Invalid Action!', (1, 2))
    if fountainOpt == 1:
        player.currentHp = player.maxHp
        player.currentMana = player.maxMana
        clsc()
        line('-')
        runMsg('You\'ve rested your soul for a while..')
        runMsg('..and you feel stronger.')
        header('RECOVER YOUR HP & MANA!')
        pressEnter()
    clsc()

def inputMove(player, msg): # INPUT MOVE FUNC
    movement = input(msg)
    match movement.upper():
        case 'I':
            openbp(player)
            return False
        case 'W':
            clsc()
            return move(-1, 0)
        case 'A':
            clsc()
            return move(0, -1)
        case 'S':
            clsc()
            return move(1, 0)
        case 'D':
            clsc()
            return move(0, 1)
        case 'P':
            clsc()
            return openpause()
        case _:
            clsc()
            line('-')
            print('Bruh...')
            return False
        
def gameplay(gameData): # MAIN GAMEPLAY FUNC
    chosenChar = characters[gameData]
    currentMap = chosenChar.charMap[chosenChar.stage]
    charBackpack = chosenChar.backpack
    allowMove = True
    moving = False
    backLobby = False
    movetutor = False
    global move
    global openpause
    def move(row, col): # MOVEMENT FUNC
        nonlocal moving
        nonlocal currentMap
        nonlocal chosenChar
        nonlocal movetutor
        tileRow = chosenChar.row + row
        tileCol = chosenChar.col + col
        if 0 <= tileRow < len(currentMap) and 0 <= tileCol < len(currentMap[tileRow]):
            if currentMap[tileRow][tileCol] == '#':
                line('-')
                hitWallMsg()
            else:
                movetutor = False
                # CHECK TILE #
                tile = currentMap[tileRow][tileCol]
                def resourceTile(resourceType):
                    nonlocal moving
                    rTile = resourceData[chosenChar.chapter][resourceType]
                    clsc()
                    header(rTile['title'])
                    runMsg(rTile['desc'])
                    line('-')
                    opt(1, rTile['opt'][0])
                    line('-')
                    opt(2, rTile['opt'][1])
                    line('=')
                    chunkOpt = inputValidation('Choose your action by list number : ', 'Invalid action!', (1, 2))
                    if chunkOpt == 1:
                        clsc()
                        moving = True
                        currentMap[tileRow][tileCol] = '.'
                        harvested = random.randint(rTile['amountrange'][0], rTile['amountrange'][1])
                        addItem(charBackpack, rTile['item'], harvested)
                        line('-')
                        runMsg(f'{rTile['result'][0]} {harvested} {rTile['result'][1]}')
                        line('=')
                        pressEnter()
                    clsc()
                match tile:
                    case '.':
                        moving = True

                    case 'C': # CHEST TILE
                        return chestTile(chosenChar, gameData, currentMap, charBackpack, tileRow, tileCol)

                    case 'E': # ENEMY TILE
                        return enemyTile(chosenChar, gameData, currentMap, charBackpack, tileRow, tileCol, chosenChar.enemyRegTile)

                    case 'A': # ANVIL TILE
                        anvilTile(chosenChar)

                    case 'F': # FOUNTAIN TILE
                        fountainTile(chosenChar)

                    case 'B': # BOSS TILE
                        return bossTile(chosenChar, gameData, currentMap, charBackpack, tileRow, tileCol)
                    
                    case 'X': # ENTRY DOOR
                        clsc()
                        header('ENTRY DOOR')
                        opt(1, 'Go To The Previous Map')
                        line('-')
                        opt(2, 'Step Back From The Door')
                        line('=')
                        endooropt = inputValidation('Choose your action by list number : ', 'Invalid Action', (1, 2))
                        if endooropt == 1:
                            if characters[gameData].stage == 0:
                                line('-')
                                print('Leaving yet, coward? (y/n)')
                                confirmleavegame = confirmchoice()
                                if confirmleavegame:
                                    return True
                            else:
                                chosenChar.stage -= 1
                                currentMap = chosenChar.charMap[chosenChar.stage]
                                chosenChar.row = chosenChar.finalPosition[chosenChar.stage][0]
                                chosenChar.col = chosenChar.finalPosition[chosenChar.stage][1]
                        clsc()

                    case 'Z': # EXIT DOOR
                        clsc()
                        header('EXIT DOOR')
                        opt(1, 'Move To The Next Map')
                        line('-')
                        opt(2, 'Step Back From The Door')
                        line('=')
                        exdooropt = inputValidation('Choose your action by list number : ', 'Invalid Action!', (1, 2))
                        if exdooropt == 1:
                            if chosenChar.stage == len(chosenChar.charMap) - 1:
                                clsc()
                                header('C O N G R A T S ! !')
                                runMsg(f'Congrats, {chosenChar.name}, you\'ve completed the game!')
                                line('=')
                                pressEnter()
                                return True
                            chosenChar.stage += 1
                            if (chosenChar.stage - 1) % 5 == 0 and len(chosenChar.battleSkill) == chosenChar.chapter and 0 < chosenChar.stage < 16:
                                newskill = classprogress[chosenChar.classType]['skills'][chosenChar.chapter]
                                chosenChar.className = classprogress[chosenChar.classType]['classes'][chosenChar.chapter]
                                chosenChar.battleSkill.append(newskill)
                                line('-')
                                runMsg(f'You\'ve learned a new skill..')
                            currentMap = chosenChar.charMap[chosenChar.stage]
                            chosenChar.row = chosenChar.initPosition[chosenChar.stage][0]
                            chosenChar.col = chosenChar.initPosition[chosenChar.stage][1]
                        clsc()

                    case _: # RESOURCE TILE
                        resourceTile(tile)

                if moving:
                    chosenChar.row += row
                    chosenChar.col += col
                    moving = False

    def openpause():
        header('ADVENTURE BREAK')
        opt(1, 'Continue')
        line('-')
        opt(2, 'Back to Lobby')
        line('=')
        pause_choice = inputValidation('Enter your choice by list number : ', 'Invalid Choice!', (1, 2))
        if pause_choice == 2:
            nonlocal allowMove
            nonlocal movetutor
            allowMove = False
            movetutor = False
            return True
        clsc()
    if chosenChar.tutorial: # GAMEPLAY TUTORIAL
        line('-')
        runMsg('Your character is represented by @ on the minimap.')
        runMsg('Enter W/A/S/D to move your character!')
        movetutor = True
        while movetutor:
            openmap(chosenChar)
            line('=')
            chosenChar.showHp()
            chosenChar.showMana()
            line('=')
            backLobby = inputMove(chosenChar, 'Try your first move : ')
            if backLobby:
                return True
        if allowMove:
            chosenChar.tutorial = False
    ## IN GAME 
    while allowMove: ## MOVEMENT
        openmap(chosenChar)
        line('=')
        chosenChar.showHp()
        chosenChar.showMana()
        line('=')
        backLobby = inputMove(chosenChar, 'Enter your move : ')
        if backLobby:
            return True
### GAME LOBBY ###
while True:
    clsc()
    artDraw(lobbyart)
    header('GAME LOBBY')
    opt(1, 'New Game')
    line('-')
    opt(2, 'Continue')
    line('-')
    opt(3, 'Guidelines')
    line('-')
    opt(4, 'Exit Game')
    line('=')
    lobbymenu = inputValidation('Choose menu by list number: ', 'Invalid choice!', (1, 2, 3, 4))
    match lobbymenu:
        case 1: # CREATE NEW GAME ###
            clsc()
            while True:
                artDraw(hangsign)
                header('CREATE YOUR CHARACTER NAME!')
                while True:
                    createname = input('Enter your character name : ')
                    if createname.strip() == '':
                        print('Character Name can\'t be empty!')
                        line('-')
                        continue
                    break
                line('-')
                print(f'Are you sure, {createname}? (y/n)')
                confirmname = confirmchoice()
                if confirmname:
                    print(f'Your name is confirmed, {createname}!')
                    pressEnter()
                    clsc()
                    break
                clsc()
            while True:
                clsc()
                artDraw(hangsign)
                header('CHOOSE YOUR CLASS!')
                opt(1, 'Warrior')
                line('-')
                opt(2, 'Archer')
                line('-')
                opt(3, 'Wizard')
                line('-')
                opt(4, 'Journeyman')
                line('=')
                chooseclass = inputValidation('Choose your class by list number : ', 'Invalid choice!', (1, 2, 3, 4))
                className = classes[chooseclass - 1][0]
                print(f'Are you sure, {className}? (y/n)')
                confirmclass = confirmchoice()
                if confirmclass:
                    print(f'You assigned as {className}, {createname}!')
                    pressEnter()
                    clsc()
                    break
            match chooseclass:
                case 1:
                    strpoint = random.randint(12, 20)
                    agipoint = random.randint(2, 10)
                    wispoint = random.randint(6, 14)
                    lukpoint = random.randint(6, 14)
                    vitpoint = random.randint(16, 20)
                case 2:
                    strpoint = random.randint(8, 16)
                    agipoint = random.randint(16, 20)
                    wispoint = random.randint(4, 12)
                    lukpoint = random.randint(10, 18)
                    vitpoint = random.randint(4, 12)
                case 3:
                    strpoint = random.randint(4, 12)
                    agipoint = random.randint(4, 12)
                    wispoint = random.randint(16, 20)
                    lukpoint = random.randint(8, 16)
                    vitpoint = random.randint(12, 16)
                case 4:
                    strpoint = random.randint(6, 14)
                    agipoint = random.randint(8, 12)
                    wispoint = random.randint(6, 14)
                    lukpoint = random.randint(16, 20)
                    vitpoint = random.randint(8, 16)
            artDraw(random.choice(rolldice))
            header('LET\'S ROLL YOUR STATS !')
            runMsg('Let\'s see how hard you can hit..')
            runMsg('..flex for me, just a little..', gap = 1)
            header(f'>> {strpoint} STR ! <<')
            pressEnter()
            
            clsc()
            artDraw(random.choice(rolldice))
            header('LET\'S ROLL YOUR STATS !')
            runMsg('QUICK!', 0.01, end = ' ')
            runMsg('Behind you!', 0.02, end = ' ')
            runMsg('A giant rock!', 0.05)
            runMsg('..did you dodge it? Your agility says..', gap = 1)
            header(f'>> {agipoint} AGI ! <<')
            pressEnter()

            clsc()
            artDraw(random.choice(rolldice))
            header('LET\'S ROLL YOUR STATS !')
            runMsg('Knowledge is a moonlight spark..')
            runMsg('..may yours bless our night..', gap = 1)
            header(f'>> {wispoint} WIS ! <<')
            pressEnter()

            clsc()
            artDraw(random.choice(rolldice))
            header('LET\'S ROLL YOUR STATS !')
            runMsg('Even God plays dice sometimes..')
            runMsg('..I told the dice to be nice to you..', gap = 1)
            header(f'>> {lukpoint} LUK ! <<')
            pressEnter()
            
            clsc()
            artDraw(random.choice(rolldice))
            header('LET\'S ROLL YOUR STATS !')
            runMsg('Every hero needs a body that refuses to quit..')
            runMsg('..let\'s see how much you can take..', gap = 1)
            header(f'>> {vitpoint} VIT ! <<')
            pressEnter()

            clsc()
            artDraw(random.choice(rolldice))
            line('=')
            runMsg(f'Fate has dealt your cards, {createname}..')
            runMsg('..off you go, let\'s see how you play them.', gap = 1)
            line('=')
            pressEnter()
            clsc()

            newChar = Character(createname, className, className, strpoint, agipoint, wispoint, lukpoint, vitpoint)

            def addmap(counts, dens, polish):
                for i in range(counts):
                    maps, initPosition, finalPosition = mapgenerator(dens, polish, ('.', 'E', 'C', 'T', 'S', 'O'), (50, 30, 5, 5, 5, 5))
                    newChar.charMap.append(maps)
                    newChar.initPosition.append(initPosition)
                    newChar.finalPosition.append(finalPosition)

            addmap(5, 0.48, 5)
            addmap(4, 0.33, 3)
            addmap(4, 0.45, 4)
            addmap(4, 0.41, 2)

            def addBossMap(part, init, final):
                bossMap = [list(row) for row in bossMaps[part - 1]]
                newChar.charMap.insert(part * 5, bossMap)
                newChar.initPosition.insert(part * 5, init)
                newChar.finalPosition.insert(part * 5, final)

            addBossMap(1, (28, 20), (16, 20))
            addBossMap(2, (4, 1), (1, 1))
            addBossMap(3, (4, 1), (1, 1))
            addBossMap(4, (4, 1), (1, 1))
            newChar.row = newChar.initPosition[0][0]
            newChar.col = newChar.initPosition[0][1]
            characters.append(newChar)
            chosenData = len(characters) - 1
            chosenChar = characters[chosenData]
            while True:
                backLobby = gameplay(chosenData)
                if backLobby:
                    break

        case 2: # LOAD SAVED GAME ###
            clsc()
            header('SAVED CHARACTERS')
            if len(characters) == 0:
                print('No saved game found!')
                line('=')
                pressEnter()
                clsc()
                continue
            for i, char in enumerate(characters, 1):
                opt(i, f'{char.name} - {char.className}') ####pending
                line('=' if i == len(characters) else '-')
            opt(0, 'BACK TO LOBBY')
            line('=')
            chosenData = inputValidation('Choose your character by list number : ', 'Invalid choice!', range(len(characters) + 1))
            if chosenData == 0:
                clsc()
                continue
            clsc()
            while True:
                backLobby = gameplay(chosenData - 1)
                if backLobby:
                    break

        case 3: # GUIDELINES ###
            clsc()
            currentPage = 1
            while True:
                header('TRAVELLER\'s GUIDEBOOK')
                match currentPage:
                    case 1:
                        subhead('CREATE YOUR CHARACTER')
                        print('''

                        ''')
                        line('-')

                    case 2:
                        subhead('GAMEPLAY')
                        print('''

                        ''')
                        line('-')

                    case 3:
                        subhead('TILES')
                        print('''

                        ''')
                        line('-')

                    case 4:
                        subhead('ENEMES')
                        print('''

                        ''')
                        line('-')
                        
                    case 5:
                        subhead('BOSS   ')
                        print('''

                        ''')
                        line('-')
                while True:
                    pageConfirm = input('Enter Z for previous page, or X for next page, or Q to close the guidebook : ')
                    match pageConfirm.lower():
                        case 'z':
                            if currentPage != 1:
                                clsc()
                                currentPage -= 1
                                break
                            else:
                                print('This is the first page of GuideBook!')

                        case 'x':
                            if currentPage != 5:
                                clsc()
                                currentPage += 1
                                break
                            else:
                                print('This is the last page of GuideBook!')

                        case 'q':
                            clsc()
                            break

                        case _:
                            print('Invalid input!')         
                if pageConfirm.lower() == 'q':
                    break

        case 4: # EXIT GAME
            clsc()
            header('Exit Game')
            confirmExit = confirmchoice('Are you sure (y/n): ')
            if confirmExit:
                print('Goodbye, Traveller!')
                break
            clsc()