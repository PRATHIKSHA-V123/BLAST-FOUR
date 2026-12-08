"""Sound effects + background music, synthesised in code (port of sound.js)."""
import math
import random
import time
from array import array

# pygame is optional: on a server (like Render) there is no audio device,
# so the game must still run silently without it.
try:
    import pygame
except ImportError:
    pygame = None

from storage import Store

RATE = 44100
PENTATONIC = [523, 587, 659, 784, 880, 1047]  # notes for the melody
BASS = [131, 110, 175, 196]                   # one bass note per bar

# sound effects: (frequency, delay, length)
SONGS = {
    "click": [(600, 0, 0.06)],
    "drop": [(260, 0, 0.12), (180, 0.06, 0.1)],
    "win": [(523, 0, 0.2), (659, 0.15, 0.2), (784, 0.3, 0.2), (1047, 0.45, 0.4)],
    "lose": [(392, 0, 0.25), (330, 0.2, 0.25), (262, 0.4, 0.4)],
    "draw": [(440, 0, 0.2), (392, 0.2, 0.3)],
}


def _wave(kind, phase):
    if kind == "sine":
        return math.sin(2 * math.pi * phase)
    return 2 * abs(2 * (phase - math.floor(phase + 0.5))) - 1  # triangle


def _envelope(t, length, level):
    if t < 0.02:
        return 0.0001 + (level - 0.0001) * t / 0.02
    if t < length:
        return level * (0.001 / level) ** ((t - 0.02) / (length - 0.02))
    return 0.001


def _render(notes, kind, level):
    total = max(d + l for _, d, l in notes)
    n = int(total * RATE) + 1
    buf = [0.0] * n
    for freq, delay, length in notes:
        s0 = int(delay * RATE)
        for i in range(int(length * RATE)):
            if s0 + i >= n:
                break
            t = i / RATE
            buf[s0 + i] += _wave(kind, (freq * t) % 1.0) * _envelope(t, length, level)
    data = array("h", (int(max(-1.0, min(1.0, x)) * 32767) for x in buf))
    return pygame.mixer.Sound(buffer=data.tobytes())


class _Sound:
    def __init__(self):
        self.ok = False
        self.sfx_on = Store.get("sound", True)
        self.music_on = Store.get("music", True)
        self.volume = Store.get("mvol", 0.5)
        self.playing = False
        self.next_time = 0.0
        self.step = 0
        self.cache = {}

    def init(self):
        if pygame is None:
            self.ok = False  # pygame not installed (e.g. on the server)
            return
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(RATE, -16, 1, 512)
            pygame.mixer.set_num_channels(32)
            self.ok = True
        except Exception:
            self.ok = False  # no audio device: the game still works silently

    def _sound(self, key, notes, kind, level):
        if key not in self.cache:
            self.cache[key] = _render(notes, kind, level)
        return self.cache[key]

    # ----- sound effects -----
    def play(self, name):
        if pygame is None or not self.sfx_on or not self.ok:
            return
        snd = self._sound(("sfx", name), SONGS[name], "triangle", 0.2)
        snd.set_volume(1.0)
        snd.play()

    # ----- background music -----
    def start_music(self):
        if pygame is None or not self.music_on or self.playing or not self.ok:
            return
        self.playing = True
        self.next_time = time.time()

    def stop_music(self):
        self.playing = False

    def _note(self, freq, length, kind, level):
        if pygame is None:
            return
        snd = self._sound(("m", freq, length, kind), [(freq, 0, length)], kind, level)
        snd.set_volume(self.volume)
        snd.play()

    def update(self):
        """Call every frame: plays the next notes when they are due."""
        if pygame is None or not self.playing:
            return
        now = time.time()
        if self.next_time < now - 0.5:
            self.next_time = now
        while self.next_time <= now:
            bar = (self.step >> 3) % 4
            if self.step % 4 == 0:
                self._note(BASS[bar], 0.9, "triangle", 0.18)
            if self.step % 2 == 0 or random.random() < 0.4:
                pick = (self.step * 3 + bar * 2 + random.randint(0, 1)) % 6
                self._note(PENTATONIC[pick], 0.35, "sine", 0.12)
            self.next_time += 0.22
            self.step += 1

    # ----- settings -----
    def set_music(self, on):
        self.music_on = on
        Store.set("music", on)
        if on:
            self.start_music()
        else:
            self.stop_music()

    def set_sfx(self, on):
        self.sfx_on = on
        Store.set("sound", on)

    def set_volume(self, value):
        self.volume = value
        Store.set("mvol", value)

    # ----- button labels -----
    def music_btn(self):
        return "🎵 Music on" if self.music_on else "🔇 Music off"

    def sound_btn(self):
        return "🔊 Sound on" if self.sfx_on else "🔇 Sound off"

    def music_toggle(self):
        return "Music: ON" if self.music_on else "Music: OFF"

    def sfx_toggle(self):
        return "Effects: ON" if self.sfx_on else "Effects: OFF"


Sound = _Sound()