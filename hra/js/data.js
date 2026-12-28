'use strict';
// Data hry: zbraně, zbroje, soupeři. Směry útoku: U = shora, L = zleva, R = zprava, D = bodnutí.

const WEAPONS = {
  dlouhy: { name: 'Dlouhý meč', type: 'two', reach: 2.35, speed: 1, stam: 12, slash: 25, stab: 23, blunt: 5, drain: 1, pw: 0, price: 0,
    info: 'Obouruční, vyvážený. Seká i bodá.',
    combos: [{ n: 'Hněvivá rána', s: 'LRU', m: 1.9 }, { n: 'Zrádný bod', s: 'RLD', m: 1.5, bleed: 5 }] },
  mec: { name: 'Meč a štít', type: 'one', reach: 2.15, speed: 1.14, stam: 10, slash: 20, stab: 20, blunt: 4, drain: .55, pw: .05, price: 120,
    info: 'Rychlý, štít odpouští chyby v krytu.',
    combos: [{ n: 'Pod štítem', s: 'RRD', m: 1.7, bleed: 4 }, { n: 'Křížový sek', s: 'ULR', m: 1.8 }] },
  palcat: { name: 'Palcát a štít', type: 'one', reach: 2.05, speed: .98, stam: 12, slash: 0, stab: 0, blunt: 23, drain: .55, pw: .05, price: 200,
    info: 'Drtí i plátovou zbroj. Kratší dosah.',
    combos: [{ n: 'Kovadlina', s: 'URU', m: 1.9, stun: 1 }, { n: 'Zvoník', s: 'LRL', m: 1.7, stun: 1 }] },
  halapartna: { name: 'Halapartna', type: 'pole', reach: 2.85, speed: .82, stam: 16, slash: 30, stab: 27, blunt: 9, drain: 1.15, pw: -.02, price: 320,
    info: 'Největší dosah i rána, ale pomalá.',
    combos: [{ n: 'Porážka', s: 'DDU', m: 1.9 }, { n: 'Žnec', s: 'RLR', m: 1.8, bleed: 4 }] }
};

const ARMORS = [
  { name: 'Prošívanice', price: 0, info: 'Lehká. Tlumí tupé rány, meč ji prosekne.', slash: .1, stab: .06, blunt: .22 },
  { name: 'Kroužková zbroj', price: 180, info: 'Dobrá proti sekům, slabší proti bodnutí.', slash: .38, stab: .2, blunt: .16 },
  { name: 'Plátová zbroj', price: 450, info: 'Seky po ní kloužou. Bojte se palcátu.', slash: .5, stab: .36, blunt: .18 }
];
const SHARP = [0, 60, 140, 260]; // cena nabroušení na daný stupeň, každý +8 % k ráně

const DIFFS = {
  lehka: { name: 'Lehká', pw: .44, dmg: .65, wind: 1.18, smart: .75 },
  rytirska: { name: 'Rytířská', pw: .34, dmg: 1, wind: 1, smart: 1 },
  kruta: { name: 'Krutá', pw: .25, dmg: 1.3, wind: .88, smart: 1.25 }
};

// ai: wind = délka nápřahu, cd = pauza mezi útoky, block/perfect/master/dodge/feint/heavy = šance, chain = délka série
const FOES = [
  { name: 'Vávra z Podlesí', title: 'Zbrojnoš', bio: 'Meč drží teprve od žní. Máchá široce a hlásí každou ránu předem.', hp: 70, armor: 0, helm: 'kettle', face: 'vavra', weapon: 'mec', reward: 50,
    arms: { a: '#8a5a24', b: '#e6d3a1', div: 'pale', charge: 'rake', c: '#4a2c10' }, sky: 'day',
    ai: { wind: .82, cd: [1, 1.9], block: .22, perfect: .02, master: 0, dodge: .04, feint: 0, heavy: .1, chain: 1, kick: .05 } },
  { name: 'Ota Kovář', title: 'Měšťan', bio: 'Palcát si ukoval sám. Pomalý, ale jeho rány projdou vším.', hp: 95, armor: 0, helm: 'coif', face: 'ota', weapon: 'palcat', reward: 70,
    arms: { a: '#23262b', b: '#c9541f', div: 'chevron', charge: 'none', c: '#e9e2d2' }, sky: 'day',
    ai: { wind: .8, cd: [.8, 1.7], block: .3, perfect: .04, master: 0, dodge: .02, feint: 0, heavy: .35, chain: 2, kick: .15 } },
  { name: 'Jindra Sokol', title: 'Zeman', bio: 'Rychlé nohy, rychlejší jazyk. Uskakuje a bodá.', hp: 85, armor: 1, helm: 'open', face: 'jindra', weapon: 'dlouhy', reward: 95,
    arms: { a: '#1f5aa6', b: '#f0e9d8', div: 'bend', charge: 'star', c: '#f2c230' }, sky: 'day',
    ai: { wind: .66, cd: [.6, 1.4], block: .36, perfect: .08, master: 0, dodge: .22, feint: .08, heavy: .1, chain: 2, kick: .05 } },
  { name: 'Hynek Věžník', title: 'Purkrabí', bio: 'Stojí za halapartnou jako za hradbou. Dostaňte se k němu blíž.', hp: 110, armor: 1, helm: 'great', weapon: 'halapartna', reward: 120,
    arms: { a: '#2f6b3a', b: '#ece4cf', div: 'fess', charge: 'tower', c: '#2a2a2a' }, sky: 'grey',
    ai: { wind: .74, cd: [.55, 1.3], block: .4, perfect: .1, master: 0, dodge: .05, feint: .1, heavy: .25, chain: 2, kick: .3 } },
  { name: 'Bořek z Havraní', title: 'Rytíř', bio: 'Rád klame. Když napřáhne, ještě to neznamená, že udeří.', hp: 110, armor: 1, helm: 'bascinet', weapon: 'mec', reward: 150,
    arms: { a: '#17181c', b: '#a51d2a', div: 'quarter', charge: 'moon', c: '#efe8d6' }, sky: 'grey',
    ai: { wind: .6, cd: [.4, 1.1], block: .42, perfect: .15, master: .03, dodge: .12, feint: .34, heavy: .12, chain: 3, kick: .15 } },
  { name: 'Mikeš Železný', title: 'Kapitán žoldnéřů', bio: 'Celý v plátech. Na meč se směje, na palcát už méně.', hp: 125, armor: 2, helm: 'great', weapon: 'palcat', reward: 190,
    arms: { a: '#e2b021', b: '#16171a', div: 'pale', charge: 'cross', c: '#a51d2a' }, sky: 'grey',
    ai: { wind: .64, cd: [.4, 1.1], block: .44, perfect: .16, master: .04, dodge: .04, feint: .14, heavy: .35, chain: 3, kick: .3 } },
  { name: 'Vilém z Růžového vrchu', title: 'Mistr šermu', bio: 'Učí syny pánů. Na lenivý útok odpoví mistrovským úderem.', hp: 120, armor: 2, helm: 'bascinet', weapon: 'dlouhy', reward: 240,
    arms: { a: '#f0e9d8', b: '#b3202e', div: 'plain', charge: 'rose', c: '#b3202e' }, sky: 'dusk',
    ai: { wind: .55, cd: [.35, .95], block: .48, perfect: .24, master: .1, dodge: .14, feint: .26, heavy: .15, chain: 3, kick: .12 } },
  { name: 'Černý hrabě', title: 'Šampion arény', bio: 'Třináct let bez porážky. Jeho jméno se tu říká potichu.', hp: 135, armor: 2, helm: 'horned', weapon: 'dlouhy', reward: 400,
    arms: { a: '#121216', b: '#3a0d14', div: 'pale', charge: 'crown', c: '#e2b021' }, dark: true, sky: 'dusk',
    ai: { wind: .5, cd: [.3, .85], block: .5, perfect: .28, master: .13, dodge: .12, feint: .3, heavy: .25, chain: 4, kick: .22 } }
];
const DUMMY = { name: 'Mistr Bernard', title: 'Učitel šermu', bio: '', hp: 9999, armor: 1, helm: 'kettle', face: 'bernard', weapon: 'dlouhy', reward: 0, sky: 'day',
  arms: { a: '#b3202e', b: '#f0e9d8', div: 'chevron', charge: 'none', c: '#f0e9d8' },
  ai: { wind: .95, cd: [1.4, 2], block: 0, perfect: 0, master: 0, dodge: 0, feint: 0, heavy: 0, chain: 1, kick: 0 } };
const HERO_ARMS = { a: '#a3182a', b: '#f0e9d8', div: 'quarter', charge: 'lionish', c: '#f2c230' };

const uTime = { value: 0 };
const rand = (a, b) => a + Math.random() * (b - a);
const clamp = (x, a, b) => x < a ? a : x > b ? b : x;
const lerp = (a, b, t) => a + (b - a) * t;
const pick = a => a[Math.random() * a.length | 0];
const mirror = z => z === 'L' ? 'R' : z === 'R' ? 'L' : z;
const REDUCED = matchMedia('(prefers-reduced-motion: reduce)').matches;
