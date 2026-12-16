
import tkinter as tk
import random
import math
import json
import os
import sys
import wave
import struct
import time
import queue
import threading
import tempfile

try:
    import winsound
    HAS_WINSOUND = True
except ImportError:
    winsound = None
    HAS_WINSOUND = False

# ============================================================================
# CONFIGURATION & CONSTANTS
# ============================================================================
GAME_TITLE = "STARWALKER"
GAME_SUBTITLE = "STARWALKER LEGACY"
WIDTH = 900
HEIGHT = 720
HUD_HEIGHT = 58
TARGET_MS = 16
SAVE_FILE = "starwalker_save.json"

MAPS = [
    {
        "id": 0,
        "name": "DEEP NEBULA",
        "unlock_score": 0,
        "bg": "#060811",
        "nebula": ["#0d1226", "#130d24", "#091726"],
        "star_colors": ["#94a3b8", "#64748b", "#7dd3fc"],
        "accent": "#38bdf8",
        "style": "NEBULA",
    },
    {
        "id": 1,
        "name": "CRIMSON NOVA",
        "unlock_score": 1500,
        "bg": "#110508",
        "nebula": ["#240910", "#300c14", "#1b070e"],
        "star_colors": ["#94a3b8", "#fda4af", "#fdba74"],
        "accent": "#fb7185",
        "style": "NEBULA",
    },
    {
        "id": 2,
        "name": "CYBER GRID",
        "unlock_score": 3500,
        "bg": "#040f12",
        "nebula": ["#071f24", "#09282e", "#05161b"],
        "star_colors": ["#64748b", "#5eead4", "#38bdf8"],
        "accent": "#2dd4bf",
        "style": "GRID",
    },
    {
        "id": 3,
        "name": "EMERALD VOID",
        "unlock_score": 6000,
        "bg": "#041009",
        "nebula": ["#082112", "#0c2e19", "#06170e"],
        "star_colors": ["#64748b", "#86efac", "#bef264"],
        "accent": "#4ade80",
        "style": "NEBULA",
    },
    {
        "id": 4,
        "name": "SOLAR ECLIPSE",
        "unlock_score": 10000,
        "bg": "#0f0a03",
        "nebula": ["#241605", "#301d07", "#1a0e03"],
        "star_colors": ["#94a3b8", "#fcd34d", "#fb923c"],
        "accent": "#fbbf24",
        "style": "RINGS",
    },
    {
        "id": 5,
        "name": "VIOLET RIFT",
        "unlock_score": 15000,
        "bg": "#0b0514",
        "nebula": ["#1a0b2e", "#250f40", "#130824"],
        "star_colors": ["#94a3b8", "#d8b4fe", "#f0abfc"],
        "accent": "#c084fc",
        "style": "RINGS",
    },
    {
        "id": 6,
        "name": "COBALT CITADEL",
        "unlock_score": 22000,
        "bg": "#040b17",
        "nebula": ["#081936", "#0b2247", "#061229"],
        "star_colors": ["#94a3b8", "#93c5fd", "#67e8f9"],
        "accent": "#60a5fa",
        "style": "GRID",
    },
    {
        "id": 7,
        "name": "OBSIDIAN ABYSS",
        "unlock_score": 30000,
        "bg": "#0d0706",
        "nebula": ["#21110e", "#2b1511", "#180c0a"],
        "star_colors": ["#94a3b8", "#fca5a5", "#fdba74"],
        "accent": "#f87171",
        "style": "RINGS",
    },
    {
        "id": 8,
        "name": "PRISM CORRIDOR",
        "unlock_score": 40000,
        "bg": "#051114",
        "nebula": ["#092229", "#0e1d33", "#071821"],
        "star_colors": ["#67e8f9", "#d8b4fe", "#fde047"],
        "accent": "#22d3ee",
        "style": "GRID",
    },
    {
        "id": 9,
        "name": "SUPERNOVA CORE",
        "unlock_score": 52000,
        "bg": "#140605",
        "nebula": ["#2b0d09", "#361408", "#1f0806"],
        "star_colors": ["#fde047", "#fb7185", "#fdba74"],
        "accent": "#fb923c",
        "style": "NEBULA",
    },
    {
        "id": 10,
        "name": "ASTRAL SANCTUM",
        "unlock_score": 66000,
        "bg": "#06081a",
        "nebula": ["#0e1338", "#18103d", "#090d26"],
        "star_colors": ["#bae6fd", "#e9d5ff", "#cbd5e1"],
        "accent": "#a5b4fc",
        "style": "RINGS",
    },
    {
        "id": 11,
        "name": "SINGULARITY GATE",
        "unlock_score": 82000,
        "bg": "#090410",
        "nebula": ["#1a0826", "#24092e", "#11051c"],
        "star_colors": ["#f5d0fe", "#67e8f9", "#e2e8f0"],
        "accent": "#e879f9",
        "style": "GRID",
    },
]

POWERUP_TYPES = [
    {"type": "WEAPON", "label": "W", "color": "#38bdf8", "desc": "WEAPON UP"},
    {"type": "SPREAD", "label": "S", "color": "#a855f7", "desc": "SPREAD SHOT"},
    {"type": "RAPID",  "label": "R", "color": "#facc15", "desc": "RAPID FIRE"},
    {"type": "SHIELD", "label": "E", "color": "#2dd4bf", "desc": "SHIELD +25"},
    {"type": "HEAL",   "label": "+", "color": "#4ade80", "desc": "REPAIR +25"},
]


# ============================================================================
# SOFT, EAR-FRIENDLY PROCEDURAL SOUND ENGINE
# ============================================================================
class SoundFX:
    def __init__(self, sample_rate=22050):
        self.sample_rate = sample_rate
        self.muted = False
        self.enabled = HAS_WINSOUND and (sys.platform == "win32")
        self.last_play_times = {}
        self.wav_paths = {}
        self.last_status = "SOFT AUDIO READY" if self.enabled else "NON-WIN32 / NO WINSOUND"
        self._queue = queue.Queue(maxsize=32)

        if self.enabled:
            self._build_sounds()
            self._worker = threading.Thread(target=self._audio_worker, daemon=True)
            self._worker.start()

    def _triangle(self, phase):
        norm = (phase / (2.0 * math.pi)) % 1.0
        return 4.0 * abs(norm - 0.5) - 1.0

    def _write_wav_file(self, name, samples):
        tmp = tempfile.NamedTemporaryFile(prefix=f"sw_soft_{name}_", suffix=".wav", delete=False)
        path = tmp.name
        tmp.close()
        with wave.open(path, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(self.sample_rate)
            frames = bytearray()
            for s in samples:
                clamped = max(-1.0, min(1.0, s))
                frames.extend(struct.pack("<h", int(clamped * 32767)))
            wf.writeframes(bytes(frames))
        self.wav_paths[name] = path

    def _build_sounds(self):
        sr = self.sample_rate

        # 1. Soft rounded laser pulse
        n_laser = int(sr * 0.065)
        laser_samples = []
        phase = 0.0
        lp_laser = 0.0
        for i in range(n_laser):
            t = i / max(1, n_laser - 1)
            freq = 450.0 * ((1.0 - t) ** 1.25) + 150.0
            phase += 2.0 * math.pi * freq / sr
            attack = min(1.0, t / 0.14)
            release = (1.0 - t) ** 1.8
            env = attack * release
            raw = 0.72 * math.sin(phase) + 0.28 * self._triangle(phase)
            lp_laser = lp_laser + 0.24 * (raw - lp_laser)
            laser_samples.append(lp_laser * env * 0.14)
        self._write_wav_file("laser", laser_samples)

        # 2. Warm muffled explosion
        n_exp = int(sr * 0.26)
        exp_samples = []
        rng = random.Random(42)
        lp = 0.0
        for i in range(n_exp):
            t = i / max(1, n_exp - 1)
            attack = min(1.0, t / 0.04)
            env = attack * ((1.0 - t) ** 1.9)
            noise = rng.uniform(-1.0, 1.0)
            lp = lp + (0.065 * (1.0 - 0.5 * t)) * (noise - lp)
            thud = math.sin(2.0 * math.pi * (76.0 - 34.0 * t) * (i / sr)) * 0.55
            exp_samples.append((lp * 1.15 + thud) * env * 0.24)
        self._write_wav_file("explosion", exp_samples)

        # 3. Deep warm boss rumble-boom
        n_boss = int(sr * 0.62)
        boss_samples = []
        lp_b = 0.0
        for i in range(n_boss):
            t = i / max(1, n_boss - 1)
            attack = min(1.0, t / 0.05)
            env = attack * ((1.0 - t) ** 1.45)
            noise = rng.uniform(-1.0, 1.0)
            lp_b = lp_b + 0.05 * (noise - lp_b)
            sub = math.sin(2.0 * math.pi * (58.0 - 24.0 * t) * (i / sr)) * 0.65
            boss_samples.append((lp_b * 1.1 + sub) * env * 0.30)
        self._write_wav_file("boss_boom", boss_samples)

        # 4. Gentle warm major-9th chime
        n_pu = int(sr * 0.24)
        pu_samples = []
        notes = [329.63, 392.00, 493.88, 587.33]
        for i in range(n_pu):
            t = i / max(1, n_pu - 1)
            idx = min(len(notes) - 1, int(t * len(notes)))
            local_t = (t * len(notes)) - idx
            freq = notes[idx]
            soft_env = math.sin(min(1.0, local_t * 1.15) * math.pi) * ((1.0 - t) ** 1.1)
            val = 0.78 * math.sin(2.0 * math.pi * freq * (i / sr)) + 0.22 * self._triangle(2.0 * math.pi * freq * (i / sr))
            pu_samples.append(val * soft_env * 0.20)
        self._write_wav_file("powerup", pu_samples)

        # 5. Soft low thump on player hit
        n_hit = int(sr * 0.15)
        hit_samples = []
        for i in range(n_hit):
            t = i / max(1, n_hit - 1)
            attack = min(1.0, t / 0.03)
            env = attack * ((1.0 - t) ** 1.7)
            freq = 145.0 - 65.0 * t
            val = 0.75 * math.sin(2.0 * math.pi * freq * (i / sr)) + 0.25 * self._triangle(2.0 * math.pi * freq * (i / sr))
            hit_samples.append(val * env * 0.22)
        self._write_wav_file("hit", hit_samples)

        # 6. Gentle descending warm cadence on game over
        n_go = int(sr * 0.55)
        go_samples = []
        go_notes = [293.66, 261.63, 220.00, 196.00]
        for i in range(n_go):
            t = i / max(1, n_go - 1)
            idx = min(len(go_notes) - 1, int(t * len(go_notes)))
            freq = go_notes[idx]
            env = (1.0 - t) ** 1.25
            val = 0.8 * math.sin(2.0 * math.pi * freq * (i / sr)) + 0.2 * math.sin(2.0 * math.pi * (freq * 0.5) * (i / sr))
            go_samples.append(val * env * 0.22)
        self._write_wav_file("gameover", go_samples)

    def _audio_worker(self):
        while True:
            path = self._queue.get()
            if path is None:
                break
            try:
                winsound.PlaySound(path, winsound.SND_FILENAME | winsound.SND_ASYNC)
                self.last_status = "SOFT AUDIO OK"
            except Exception as e:
                self.last_status = f"ERR: {e}"
            finally:
                self._queue.task_done()

    def toggle_mute(self):
        self.muted = not self.muted
        return self.muted

    def play(self, name, min_gap_sec=0.0):
        if self.muted or not self.enabled:
            return
        path = self.wav_paths.get(name)
        if not path:
            return

        now = time.perf_counter()
        default_gaps = {
            "laser": 0.12,
            "explosion": 0.08,
            "hit": 0.12,
        }
        gap = max(default_gaps.get(name, 0.0), min_gap_sec)
        last = self.last_play_times.get(name, 0.0)
        if now - last < gap:
            return
        self.last_play_times[name] = now

        try:
            self._queue.put_nowait(path)
        except queue.Full:
            pass

    def cleanup(self):
        for p in self.wav_paths.values():
            try:
                if os.path.exists(p):
                    os.remove(p)
            except Exception:
                pass


# ============================================================================
# SAVE DATA MANAGEMENT
# ============================================================================
def load_save_data():
    if os.path.exists(SAVE_FILE):
        try:
            with open(SAVE_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                return {
                    "high_score": int(data.get("high_score", 0)),
                    "selected_map": int(data.get("selected_map", 0)),
                }
        except Exception:
            pass
    return {"high_score": 0, "selected_map": 0}


def write_save_data(high_score, selected_map):
    try:
        with open(SAVE_FILE, "w", encoding="utf-8") as f:
            json.dump({"high_score": high_score, "selected_map": selected_map}, f)
    except Exception:
        pass


# ============================================================================
# MAIN GAME ENGINE
# ============================================================================
class StarwalkerApp:
    def __init__(self, root):
        self.root = root
        self.root.title(f"{GAME_TITLE} // {GAME_SUBTITLE}")
        self.root.resizable(False, False)
        self.root.configure(bg="#05070e")

        self.canvas = tk.Canvas(
            root, width=WIDTH, height=HEIGHT, bg="#060811", highlightthickness=0
        )
        self.canvas.pack()

        self.sfx = SoundFX()
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

        save = load_save_data()
        self.high_score = save["high_score"]
        self.selected_map_id = save["selected_map"]
        if self.selected_map_id < 0 or self.selected_map_id >= len(MAPS):
            self.selected_map_id = 0
        if MAPS[self.selected_map_id]["unlock_score"] > self.high_score:
            self.selected_map_id = 0

        self.state = "MENU"
        self.keys = set()
        self.frame_count = 0
        self.last_tick = time.perf_counter()
        self.shake_timer = 0.0
        self.shake_intensity = 0.0

        self.mouse_x = WIDTH / 2
        self.mouse_y = HEIGHT - 95
        self.mouse_active = False

        self.stars = []
        self.nebula_clouds = []
        self.init_background(MAPS[self.selected_map_id])

        self.menu_buttons = []
        self.reset_game_state()

        self.root.bind("<KeyPress>", self.on_key_down)
        self.root.bind("<KeyRelease>", self.on_key_up)
        self.canvas.bind("<Button-1>", self.on_click)
        self.canvas.bind("<Motion>", self.on_mouse_move)
        self.canvas.bind("<Leave>", self.on_mouse_leave)

        self.game_loop()

    def on_close(self):
        self.sfx.cleanup()
        self.root.destroy()

    # ------------------------------------------------------------------------
    # BACKGROUND & MAP VISUALS (LOW-CONTRAST SO BULLETS STAND OUT)
    # ------------------------------------------------------------------------
    def init_background(self, map_cfg):
        self.stars.clear()
        self.nebula_clouds.clear()

        for _ in range(5):
            self.nebula_clouds.append({
                "x": random.randint(90, WIDTH - 90),
                "y": random.randint(HUD_HEIGHT + 50, HEIGHT - 50),
                "r": random.randint(120, 210),
                "color": random.choice(map_cfg["nebula"]),
                "speed": random.uniform(0.14, 0.30),
            })

        for layer in range(3):
            count = [38, 24, 14][layer]
            speed = [0.55, 1.25, 2.35][layer]
            size = [1.0, 1.6, 2.1][layer]
            for _ in range(count):
                self.stars.append({
                    "x": random.uniform(0, WIDTH),
                    "y": random.uniform(0, HEIGHT),
                    "speed": speed,
                    "size": size,
                    "color": random.choice(map_cfg["star_colors"]),
                    "twinkle": random.uniform(0, math.pi * 2),
                })

    def update_background(self, dt):
        for cloud in self.nebula_clouds:
            cloud["y"] += cloud["speed"] * dt
            if cloud["y"] - cloud["r"] > HEIGHT:
                cloud["y"] = -cloud["r"]
                cloud["x"] = random.randint(90, WIDTH - 90)

        for star in self.stars:
            star["y"] += star["speed"] * dt
            star["twinkle"] += 0.06 * dt
            if star["y"] > HEIGHT:
                star["y"] = 0
                star["x"] = random.uniform(0, WIDTH)

    def draw_background(self, ox=0, oy=0):
        map_cfg = MAPS[self.selected_map_id]
        self.canvas.configure(bg=map_cfg["bg"])

        for cloud in self.nebula_clouds:
            x, y, r = cloud["x"] + ox, cloud["y"] + oy, cloud["r"]
            self.canvas.create_oval(
                x - r, y - r, x + r, y + r,
                fill=cloud["color"], outline=""
            )

        style = map_cfg.get("style", "NEBULA")
        if style == "GRID":
            grid_offset = (self.frame_count * 1.4) % 64
            grid_colors = {
                2: "#092329",
                6: "#0a2242",
                8: "#0b2833",
                11: "#1d0a2e",
            }
            line_col = grid_colors.get(map_cfg["id"], "#0a2242")
            for gx in range(0, WIDTH + 64, 64):
                self.canvas.create_line(
                    gx + ox, HUD_HEIGHT, gx + ox, HEIGHT,
                    fill=line_col, width=1
                )
            for gy in range(HUD_HEIGHT, HEIGHT + 64, 64):
                y_pos = gy + grid_offset + oy
                self.canvas.create_line(
                    0, y_pos, WIDTH, y_pos,
                    fill=line_col, width=1
                )
        elif style == "RINGS":
            ring_colors = {
                4: "#241707",
                5: "#1c102e",
                7: "#26120e",
                10: "#121842",
            }
            ring_col = ring_colors.get(map_cfg["id"], "#1c102e")
            cx = WIDTH // 2 + ox
            cy = (HEIGHT + HUD_HEIGHT) // 2 + oy
            pulse_offset = (self.frame_count * 0.6) % 90
            for base_r in (110, 200, 290, 380):
                rr = base_r + pulse_offset * 0.25
                self.canvas.create_oval(cx - rr, cy - rr, cx + rr, cy + rr, outline=ring_col, width=1)

        for star in self.stars:
            pulse = 0.78 + 0.22 * math.sin(star["twinkle"])
            r = star["size"] * pulse
            x, y = star["x"] + ox, star["y"] + oy
            self.canvas.create_oval(
                x - r, y - r, x + r, y + r,
                fill=star["color"], outline=""
            )

    # ------------------------------------------------------------------------
    # GAME STATE INITIALIZATION (ACCESSIBLE / FUN PACING)
    # ------------------------------------------------------------------------
    def reset_game_state(self):
        self.score = 0
        self.phase = 1
        self.kills_in_phase = 0
        self.kills_needed_for_boss = 10
        self.siphon_kills = 0
        self.boss_active = False
        self.boss = None
        self.phase_banner_timer = 100.0
        self.unlock_toast_timer = 0.0
        self.unlock_toast_text = ""

        self.player = {
            "x": WIDTH / 2,
            "y": HEIGHT - 95,
            "vx": 0.0,
            "vy": 0.0,
            "speed": 8.0,
            "hp": 100,
            "max_hp": 100,
            "shield": 25,
            "max_shield": 60,
            "weapon_level": 1,
            "spread_timer": 0.0,
            "rapid_timer": 0.0,
            "fire_cooldown": 0.0,
            "invuln_timer": 0.0,
            "regen_timer": 0.0,
            "heal_pulse": 0.0,
            "tilt": 0.0,
        }

        self.mouse_x = self.player["x"]
        self.mouse_y = self.player["y"]

        self.player_bullets = []
        self.enemy_bullets = []
        self.enemies = []
        self.powerups = []
        self.particles = []
        self.floating_texts = []
        self.spawn_timer = 32.0

    # ------------------------------------------------------------------------
    # INPUT HANDLING (KEYBOARD + MOUSE)
    # ------------------------------------------------------------------------
    def on_mouse_move(self, event):
        self.mouse_active = True
        self.mouse_x = event.x
        self.mouse_y = event.y

    def on_mouse_leave(self, event):
        self.mouse_active = False

    def on_key_down(self, event):
        key = event.keysym.lower()
        self.keys.add(key)

        if key in ("left", "right", "up", "down", "w", "a", "s", "d"):
            self.mouse_active = False

        if key == "m":
            muted = self.sfx.toggle_mute()
            status = "SFX MUTED" if muted else "SFX ENABLED"
            self.spawn_floating_text(self.player["x"], self.player["y"] - 36, status, "#e2e8f0")
        elif key == "t":
            self.sfx.play("powerup")
            self.spawn_floating_text(self.player["x"], self.player["y"] - 36, f"AUDIO TEST ({self.sfx.last_status})", "#38bdf8")
        elif key == "p" and self.state == "PLAYING":
            self.state = "PAUSED"
        elif key == "p" and self.state == "PAUSED":
            self.last_tick = time.perf_counter()
            self.state = "PLAYING"
        elif key in ("return", "space") and self.state == "MENU":
            self.start_game()
        elif key == "r" and self.state == "GAMEOVER":
            self.start_game()
        elif key == "escape" and self.state in ("PLAYING", "PAUSED", "GAMEOVER"):
            self.state = "MENU"

    def on_key_up(self, event):
        key = event.keysym.lower()
        if key in self.keys:
            self.keys.remove(key)

    def on_click(self, event):
        self.mouse_active = True
        self.mouse_x = event.x
        self.mouse_y = event.y

        if self.state == "MENU":
            for btn in self.menu_buttons:
                x1, y1, x2, y2 = btn["rect"]
                if x1 <= event.x <= x2 and y1 <= event.y <= y2:
                    if btn["action"] == "SELECT_MAP":
                        m_id = btn["map_id"]
                        if self.high_score >= MAPS[m_id]["unlock_score"]:
                            self.selected_map_id = m_id
                            write_save_data(self.high_score, self.selected_map_id)
                            self.init_background(MAPS[self.selected_map_id])
                    elif btn["action"] == "START":
                        self.start_game()
                    elif btn["action"] == "TOGGLE_MUTE":
                        self.sfx.toggle_mute()
                    elif btn["action"] == "TEST_SOUND":
                        self.sfx.play("powerup")
        elif self.state == "GAMEOVER":
            if WIDTH // 2 - 140 <= event.x <= WIDTH // 2 + 140 and 460 <= event.y <= 512:
                self.start_game()
            elif WIDTH // 2 - 140 <= event.x <= WIDTH // 2 + 140 and 528 <= event.y <= 576:
                self.state = "MENU"

    def start_game(self):
        self.init_background(MAPS[self.selected_map_id])
        self.reset_game_state()
        self.last_tick = time.perf_counter()
        self.state = "PLAYING"

    # ------------------------------------------------------------------------
    # HP RECOVERY & SCORE HELPERS
    # ------------------------------------------------------------------------
    def heal_player(self, amount, label=None):
        p = self.player
        if p["hp"] >= p["max_hp"]:
            return False
        before = p["hp"]
        p["hp"] = min(p["max_hp"], p["hp"] + amount)
        gained = int(p["hp"] - before)
        if gained > 0:
            p["heal_pulse"] = 14.0
            if label:
                self.spawn_floating_text(p["x"], p["y"] - 32, label, "#4ade80")
            return True
        return False

    def register_enemy_kill(self, score_pts, x, y, color):
        self.add_score(score_pts)
        self.kills_in_phase += 1
        self.siphon_kills += 1

        if self.siphon_kills >= 10:
            self.siphon_kills = 0
            self.sfx.play("powerup")
            if not self.heal_player(8, "SIPHON +8 HP"):
                self.player["shield"] = min(self.player["max_shield"], self.player["shield"] + 12)
                self.spawn_floating_text(self.player["x"], self.player["y"] - 32, "SIPHON SHD +12", "#2dd4bf")
        else:
            self.sfx.play("explosion")

        self.spawn_explosion(x, y, [color, "#facc15", "#ffffff"], count=18)
        self.maybe_drop_powerup(x, y)

    def add_score(self, pts):
        old_high = self.high_score
        self.score += pts
        if self.score > self.high_score:
            self.high_score = self.score
            write_save_data(self.high_score, self.selected_map_id)

            for m in MAPS:
                if old_high < m["unlock_score"] <= self.high_score:
                    self.unlock_toast_text = f"NEW MAP UNLOCKED: {m['name']}!"
                    self.unlock_toast_timer = 160.0
                    self.sfx.play("powerup")

    def trigger_shake(self, duration=10.0, intensity=4.0):
        self.shake_timer = max(self.shake_timer, duration)
        self.shake_intensity = max(self.shake_intensity, intensity)

    def spawn_floating_text(self, x, y, text, color="#ffffff"):
        for ft in self.floating_texts:
            if abs(ft["x"] - x) < 105 and abs(ft["y"] - y) < 24:
                y = ft["y"] - 24
        self.floating_texts.append({
            "x": max(85, min(WIDTH - 85, x)),
            "y": max(HUD_HEIGHT + 30, y),
            "text": text,
            "color": color,
            "life": 48.0,
        })

    def spawn_explosion(self, x, y, colors, count=18, speed_scale=1.0):
        for _ in range(count):
            angle = random.uniform(0, math.pi * 2)
            spd = random.uniform(1.2, 5.0) * speed_scale
            self.particles.append({
                "x": x,
                "y": y,
                "vx": math.cos(angle) * spd,
                "vy": math.sin(angle) * spd,
                "r": random.uniform(2.0, 4.8),
                "color": random.choice(colors),
                "life": random.uniform(18.0, 34.0),
                "max_life": 34.0,
            })

    def fire_player_weapons(self):
        p = self.player
        base_cd = 12.5 - min(2.5, float(p["weapon_level"] - 1) * 0.8)
        if p["rapid_timer"] > 0:
            base_cd = max(7.0, base_cd * 0.7)
        p["fire_cooldown"] = base_cd
        self.sfx.play("laser")

        lvl = p["weapon_level"]
        dmg = 13 + (lvl - 1) * 4
        color = ["#38bdf8", "#60a5fa", "#c084fc", "#f43f5e"][lvl - 1]

        shots = []
        if lvl == 1:
            shots.append((0, -14.5, 0))
        elif lvl == 2:
            shots.append((-11, -15.0, 0))
            shots.append((11, -15.0, 0))
        elif lvl == 3:
            shots.append((0, -15.5, 0))
            shots.append((-15, -15.0, -0.05))
            shots.append((15, -15.0, 0.05))
        else:
            shots.append((-7, -16.0, 0))
            shots.append((7, -16.0, 0))
            shots.append((-20, -15.0, -0.09))
            shots.append((20, -15.0, 0.09))

        if p["spread_timer"] > 0:
            shots.append((-16, -14.5, -0.20))
            shots.append((16, -14.5, 0.20))

        for ox, vy, angle in shots:
            vx = math.sin(angle) * abs(vy)
            self.player_bullets.append({
                "x": p["x"] + ox,
                "y": p["y"] - 22,
                "vx": vx,
                "vy": vy,
                "dmg": dmg,
                "color": color,
                "w": 4 if lvl < 3 else 5,
                "h": 13 if lvl < 3 else 15,
                "r": 6,
            })

    def make_enemy_bullet(self, x, y, vx, vy, r, color, dmg, kind="ORB"):
        return {
            "x": x,
            "y": y,
            "vx": vx,
            "vy": vy,
            "r": r,
            "color": color,
            "dmg": dmg,
            "kind": kind,
            "spin": random.uniform(0, math.pi * 2),
        }

    def spawn_enemy(self):
        pool = ["SCOUT", "ZIGZAG", "INTERCEPTOR"]
        if self.phase >= 2:
            pool.extend(["SCOUT", "TANK", "SNIPER"])
        if self.phase >= 3:
            pool.extend(["SNIPER", "TANK", "ZIGZAG"])

        etype = random.choice(pool)
        hp_scale = 1.0 + (self.phase - 1) * 0.14
        spd_scale = 1.0 + (self.phase - 1) * 0.05
        cd_scale = 1.0 + (self.phase - 1) * 0.07

        x = random.randint(65, WIDTH - 65)
        y = HUD_HEIGHT - 25

        configs = {
            "SCOUT":       {"hp": 24,  "spd": 2.35, "r": 18, "score": 90,  "color": "#fb7185", "cd": 105},
            "ZIGZAG":      {"hp": 30,  "spd": 2.25, "r": 19, "score": 120, "color": "#f59e0b", "cd": 98},
            "INTERCEPTOR": {"hp": 38,  "spd": 2.85, "r": 20, "score": 160, "color": "#c084fc", "cd": 92},
            "TANK":        {"hp": 82,  "spd": 1.30, "r": 27, "score": 250, "color": "#f97316", "cd": 84},
            "SNIPER":      {"hp": 46,  "spd": 1.75, "r": 20, "score": 200, "color": "#2dd4bf", "cd": 82},
        }
        cfg = configs[etype]
        self.enemies.append({
            "type": etype,
            "x": x,
            "y": y,
            "hp": int(cfg["hp"] * hp_scale),
            "max_hp": int(cfg["hp"] * hp_scale),
            "spd": cfg["spd"] * spd_scale,
            "r": cfg["r"],
            "score": int(cfg["score"] * hp_scale),
            "color": cfg["color"],
            "fire_cd": random.uniform(35.0, float(cfg["cd"])),
            "base_cd": max(42.0, cfg["cd"] / cd_scale),
            "age": random.uniform(0, 6.28),
            "hit_flash": 0.0,
        })

    def spawn_boss(self):
        self.boss_active = True
        boss_index = (self.phase - 1) % 6
        scale = 1.0 + (self.phase - 1) * 0.24

        boss_defs = [
            {
                "name": f"PHASE {self.phase} BOSS: IRON DREADNOUGHT",
                "style": 0,
                "hp": int(480 * scale),
                "color": "#f43f5e",
                "accent": "#fda4af",
                "r": 58,
            },
            {
                "name": f"PHASE {self.phase} BOSS: VORTEX CORE",
                "style": 1,
                "hp": int(590 * scale),
                "color": "#a855f7",
                "accent": "#e9d5ff",
                "r": 62,
            },
            {
                "name": f"PHASE {self.phase} BOSS: SOLAR OVERLORD",
                "style": 2,
                "hp": int(700 * scale),
                "color": "#f59e0b",
                "accent": "#fef08a",
                "r": 66,
            },
            {
                "name": f"PHASE {self.phase} BOSS: AEGIS BASTION",
                "style": 3,
                "hp": int(810 * scale),
                "color": "#14b8a6",
                "accent": "#99f6e4",
                "r": 62,
            },
            {
                "name": f"PHASE {self.phase} BOSS: CRYO LEVIATHAN",
                "style": 4,
                "hp": int(920 * scale),
                "color": "#38bdf8",
                "accent": "#bae6fd",
                "r": 64,
            },
            {
                "name": f"PHASE {self.phase} BOSS: VOID SOVEREIGN",
                "style": 5,
                "hp": int(1050 * scale),
                "color": "#ec4899",
                "accent": "#fbcfe8",
                "r": 66,
            },
        ]
        bdef = boss_defs[boss_index]
        self.boss = {
            "name": bdef["name"],
            "style": bdef["style"],
            "x": WIDTH / 2,
            "y": HUD_HEIGHT - 80,
            "target_y": HUD_HEIGHT + 115,
            "vx": 2.15 + min(1.8, self.phase * 0.14),
            "hp": bdef["hp"],
            "max_hp": bdef["hp"],
            "color": bdef["color"],
            "accent": bdef["accent"],
            "r": bdef["r"],
            "attack_timer": 58.0,
            "volley_toggle": 0,
            "angle": 0.0,
            "hit_flash": 0.0,
        }
        self.trigger_shake(14.0, 4.0)

    def maybe_drop_powerup(self, x, y, guaranteed=False):
        p = self.player
        hp_ratio = p["hp"] / p["max_hp"]
        drop_chance = 0.32 if hp_ratio < 0.50 else 0.22

        if guaranteed or random.random() < drop_chance:
            if hp_ratio < 0.50:
                weights = [2, 2, 2, 3, 4]
            else:
                weights = [3, 2, 2, 2, 2]

            ptype = random.choices(POWERUP_TYPES, weights=weights, k=1)[0]
            self.powerups.append({
                "x": x,
                "y": y,
                "vy": 2.15,
                "r": 16,
                "type": ptype["type"],
                "label": ptype["label"],
                "color": ptype["color"],
                "desc": ptype["desc"],
                "pulse": 0.0,
            })

    def apply_powerup(self, pu):
        p = self.player
        t = pu["type"]
        self.sfx.play("powerup")

        if t == "WEAPON":
            if p["weapon_level"] < 4:
                p["weapon_level"] += 1
                self.spawn_floating_text(p["x"], p["y"] - 30, f"WEAPON LV.{p['weapon_level']}", pu["color"])
            else:
                self.add_score(200)
                self.spawn_floating_text(p["x"], p["y"] - 30, "MAX WEAPON +200", pu["color"])
        elif t == "SPREAD":
            p["spread_timer"] = 420.0
            self.spawn_floating_text(p["x"], p["y"] - 30, "SPREAD (7s)", pu["color"])
        elif t == "RAPID":
            p["rapid_timer"] = 390.0
            self.spawn_floating_text(p["x"], p["y"] - 30, "RAPID (6.5s)", pu["color"])
        elif t == "SHIELD":
            p["shield"] = min(p["max_shield"], p["shield"] + 25)
            self.spawn_floating_text(p["x"], p["y"] - 30, "SHIELD +25", pu["color"])
        elif t == "HEAL":
            if not self.heal_player(25, "REPAIR +25 HP"):
                p["shield"] = min(p["max_shield"], p["shield"] + 15)
                self.spawn_floating_text(p["x"], p["y"] - 30, "FULL HULL • SHD +15", pu["color"])

        self.add_score(40)

    def damage_player(self, dmg):
        p = self.player
        if p["invuln_timer"] > 0:
            return

        p["invuln_timer"] = 48.0
        self.trigger_shake(10.0, 4.5)

        if p["shield"] > 0:
            absorbed = min(p["shield"], dmg)
            p["shield"] -= absorbed
            dmg -= absorbed
            self.spawn_explosion(p["x"], p["y"], ["#2dd4bf", "#99f6e4"], count=10, speed_scale=0.8)

        if dmg > 0:
            p["hp"] -= dmg
            self.spawn_explosion(p["x"], p["y"], ["#fb7185", "#facc15"], count=14, speed_scale=1.0)

        if p["hp"] <= 0:
            p["hp"] = 0
            self.spawn_explosion(p["x"], p["y"], ["#38bdf8", "#f43f5e", "#facc15"], count=45, speed_scale=1.6)
            self.sfx.play("gameover")
            self.state = "GAMEOVER"
        else:
            self.sfx.play("hit")

    # ------------------------------------------------------------------------
    # UPDATE STEP
    # ------------------------------------------------------------------------
    def update_gameplay(self, dt):
        p = self.player

        if self.phase_banner_timer > 0:
            self.phase_banner_timer = max(0.0, self.phase_banner_timer - dt)
        if self.unlock_toast_timer > 0:
            self.unlock_toast_timer = max(0.0, self.unlock_toast_timer - dt)
        if self.shake_timer > 0:
            self.shake_timer = max(0.0, self.shake_timer - dt)
        if p["heal_pulse"] > 0:
            p["heal_pulse"] = max(0.0, p["heal_pulse"] - dt)

        if p["shield"] > 0 and p["hp"] < p["max_hp"]:
            p["regen_timer"] += dt
            if p["regen_timer"] >= 120.0:
                p["regen_timer"] = 0.0
                self.heal_player(1)
        else:
            p["regen_timer"] = 0.0

        dx = 0.0
        dy = 0.0
        if "left" in self.keys or "a" in self.keys:
            dx -= 1.0
        if "right" in self.keys or "d" in self.keys:
            dx += 1.0
        if "up" in self.keys or "w" in self.keys:
            dy -= 1.0
        if "down" in self.keys or "s" in self.keys:
            dy += 1.0

        if dx != 0.0 or dy != 0.0:
            if dx != 0.0 and dy != 0.0:
                dx *= 0.70710678
                dy *= 0.70710678
            target_vx = dx * p["speed"]
            target_vy = dy * p["speed"]
            blend = min(1.0, 0.75 * dt)
            p["vx"] = p["vx"] * (1.0 - blend) + target_vx * blend
            p["vy"] = p["vy"] * (1.0 - blend) + target_vy * blend
            p["x"] += p["vx"] * dt
            p["y"] += p["vy"] * dt
        elif self.mouse_active:
            target_x = max(32, min(WIDTH - 32, self.mouse_x))
            target_y = max(HUD_HEIGHT + 40, min(HEIGHT - 36, self.mouse_y))
            diff_x = target_x - p["x"]
            diff_y = target_y - p["y"]

            max_step = 26.0 * dt
            dist = math.hypot(diff_x, diff_y)
            if dist > max_step and dist > 0:
                diff_x = (diff_x / dist) * max_step
                diff_y = (diff_y / dist) * max_step

            follow = min(1.0, 0.65)
            step_x = diff_x * follow
            step_y = diff_y * follow
            p["vx"] = step_x / max(0.5, dt)
            p["vy"] = step_y / max(0.5, dt)
            p["x"] += step_x
            p["y"] += step_y
        else:
            damp = max(0.0, 1.0 - 0.65 * dt)
            p["vx"] *= damp
            p["vy"] *= damp
            if abs(p["vx"]) < 0.08:
                p["vx"] = 0.0
            if abs(p["vy"]) < 0.08:
                p["vy"] = 0.0
            p["x"] += p["vx"] * dt
            p["y"] += p["vy"] * dt

        p["x"] = max(32, min(WIDTH - 32, p["x"]))
        p["y"] = max(HUD_HEIGHT + 40, min(HEIGHT - 36, p["y"]))
        p["tilt"] = max(-14.0, min(14.0, p["vx"] * 1.4))

        if self.frame_count % 2 == 0:
            self.particles.append({
                "x": p["x"] + random.uniform(-4, 4),
                "y": p["y"] + 22,
                "vx": random.uniform(-0.5, 0.5),
                "vy": random.uniform(2.5, 4.5),
                "r": random.uniform(2.0, 3.8),
                "color": random.choice(["#38bdf8", "#7dd3fc", "#facc15"]),
                "life": 14.0,
                "max_life": 14.0,
            })

        p["fire_cooldown"] = max(0.0, p["fire_cooldown"] - dt)
        p["spread_timer"] = max(0.0, p["spread_timer"] - dt)
        p["rapid_timer"] = max(0.0, p["rapid_timer"] - dt)
        p["invuln_timer"] = max(0.0, p["invuln_timer"] - dt)

        if p["fire_cooldown"] <= 0.0:
            self.fire_player_weapons()

        for b in self.player_bullets[:]:
            b["x"] += b["vx"] * dt
            b["y"] += b["vy"] * dt
            if b["y"] < HUD_HEIGHT - 15 or b["x"] < -20 or b["x"] > WIDTH + 20:
                self.player_bullets.remove(b)

        if not self.boss_active:
            if self.kills_in_phase >= self.kills_needed_for_boss and len(self.enemies) == 0:
                self.spawn_boss()
            elif self.kills_in_phase < self.kills_needed_for_boss:
                self.spawn_timer -= dt
                if self.spawn_timer <= 0:
                    self.spawn_enemy()
                    self.spawn_timer = max(26.0, 50.0 - self.phase * 2.5)

        for e in self.enemies[:]:
            e["age"] += 0.06 * dt
            e["hit_flash"] = max(0.0, e["hit_flash"] - dt)

            if e["type"] == "SCOUT":
                e["y"] += e["spd"] * dt
            elif e["type"] == "ZIGZAG":
                e["y"] += e["spd"] * dt
                e["x"] += math.sin(e["age"] * 1.45) * 3.1 * dt
            elif e["type"] == "INTERCEPTOR":
                e["y"] += e["spd"] * dt
                if e["x"] < p["x"]:
                    e["x"] += 1.45 * dt
                else:
                    e["x"] -= 1.45 * dt
            elif e["type"] == "TANK":
                e["y"] += e["spd"] * dt
            elif e["type"] == "SNIPER":
                if e["y"] < HUD_HEIGHT + 150:
                    e["y"] += e["spd"] * dt
                else:
                    e["x"] += math.cos(e["age"] * 1.0) * 2.2 * dt

            e["x"] = max(35, min(WIDTH - 35, e["x"]))

            e["fire_cd"] -= dt
            if e["fire_cd"] <= 0 and e["y"] > HUD_HEIGHT + 15:
                e["fire_cd"] = e["base_cd"]
                bullet_spd_bonus = min(1.4, (self.phase - 1) * 0.12)
                if e["type"] == "SNIPER":
                    ang = math.atan2(p["y"] - e["y"], p["x"] - e["x"])
                    self.enemy_bullets.append(self.make_enemy_bullet(
                        e["x"], e["y"] + e["r"],
                        math.cos(ang) * (4.1 + bullet_spd_bonus),
                        math.sin(ang) * (4.1 + bullet_spd_bonus),
                        7, "#2dd4bf", 10, kind="DART"
                    ))
                elif e["type"] == "TANK":
                    for spread in (-0.24, 0.0, 0.24):
                        self.enemy_bullets.append(self.make_enemy_bullet(
                            e["x"], e["y"] + e["r"],
                            math.sin(spread) * (3.5 + bullet_spd_bonus),
                            math.cos(spread) * (3.5 + bullet_spd_bonus),
                            7, "#fb923c", 9, kind="DIAMOND"
                        ))
                else:
                    self.enemy_bullets.append(self.make_enemy_bullet(
                        e["x"], e["y"] + e["r"],
                        0, 3.6 + bullet_spd_bonus,
                        6, e["color"], 9, kind="DIAMOND"
                    ))

            if math.hypot(e["x"] - p["x"], e["y"] - p["y"]) < e["r"] + 16:
                self.damage_player(14)
                self.spawn_explosion(e["x"], e["y"], [e["color"], "#ffffff"], count=18)
                self.enemies.remove(e)
                continue

            destroyed = False
            for b in self.player_bullets[:]:
                if math.hypot(e["x"] - b["x"], e["y"] - b["y"]) < e["r"] + b["r"] + 2:
                    e["hp"] -= b["dmg"]
                    e["hit_flash"] = 4.0
                    self.spawn_explosion(b["x"], b["y"], [b["color"], "#ffffff"], count=4, speed_scale=0.5)
                    self.player_bullets.remove(b)
                    if e["hp"] <= 0:
                        self.register_enemy_kill(e["score"], e["x"], e["y"], e["color"])
                        self.enemies.remove(e)
                        destroyed = True
                        break
            if destroyed:
                continue

            if e["y"] > HEIGHT + 40:
                self.enemies.remove(e)

        if self.boss_active and self.boss:
            b = self.boss
            b["angle"] += 0.045 * dt
            b["hit_flash"] = max(0.0, b["hit_flash"] - dt)

            if b["y"] < b["target_y"]:
                b["y"] += 1.65 * dt
            else:
                b["x"] += b["vx"] * dt
                if b["x"] - b["r"] < 55:
                    b["x"] = 55 + b["r"]
                    b["vx"] *= -1
                elif b["x"] + b["r"] > WIDTH - 55:
                    b["x"] = WIDTH - 55 - b["r"]
                    b["vx"] *= -1

                b["attack_timer"] -= dt
                if b["attack_timer"] <= 0:
                    self.fire_boss_pattern(b)

            if math.hypot(b["x"] - p["x"], b["y"] - p["y"]) < b["r"] + 16:
                self.damage_player(18)

            for pb in self.player_bullets[:]:
                if math.hypot(b["x"] - pb["x"], b["y"] - pb["y"]) < b["r"] + pb["r"] + 2:
                    b["hp"] -= pb["dmg"]
                    b["hit_flash"] = 3.0
                    self.spawn_explosion(pb["x"], pb["y"], [pb["color"], "#ffffff"], count=4, speed_scale=0.5)
                    self.player_bullets.remove(pb)

                    if b["hp"] <= 0:
                        self.defeat_boss()
                        break

        for eb in self.enemy_bullets[:]:
            eb["x"] += eb["vx"] * dt
            eb["y"] += eb["vy"] * dt
            eb["spin"] += 0.16 * dt

            if self.frame_count % 3 == 0:
                self.particles.append({
                    "x": eb["x"],
                    "y": eb["y"],
                    "vx": -eb["vx"] * 0.1,
                    "vy": -eb["vy"] * 0.1,
                    "r": eb["r"] * 0.52,
                    "color": eb["color"],
                    "life": 8.0,
                    "max_life": 8.0,
                })

            if math.hypot(eb["x"] - p["x"], eb["y"] - p["y"]) < eb["r"] + 11:
                self.damage_player(eb["dmg"])
                self.enemy_bullets.remove(eb)
                continue
            if eb["y"] > HEIGHT + 20 or eb["y"] < HUD_HEIGHT - 20 or eb["x"] < -20 or eb["x"] > WIDTH + 20:
                self.enemy_bullets.remove(eb)

        for pu in self.powerups[:]:
            pu["y"] += pu["vy"] * dt
            pu["pulse"] += 0.14 * dt
            if math.hypot(pu["x"] - p["x"], pu["y"] - p["y"]) < pu["r"] + 24:
                self.apply_powerup(pu)
                self.powerups.remove(pu)
                continue
            if pu["y"] > HEIGHT + 30:
                self.powerups.remove(pu)

        for pt in self.particles[:]:
            pt["x"] += pt["vx"] * dt
            pt["y"] += pt["vy"] * dt
            pt["life"] -= dt
            if pt["life"] <= 0:
                self.particles.remove(pt)

        for ft in self.floating_texts[:]:
            ft["y"] -= 0.9 * dt
            ft["life"] -= dt
            if ft["life"] <= 0:
                self.floating_texts.remove(ft)

    def fire_boss_pattern(self, b):
        p = self.player
        style = b["style"]
        spd_bonus = min(1.3, (self.phase - 1) * 0.12)
        b["volley_toggle"] = 1 - b.get("volley_toggle", 0)

        if style == 0:
            b["attack_timer"] = max(44.0, 62.0 - self.phase * 1.5)
            for i in range(-2, 3):
                ang = math.pi / 2 + i * 0.22
                self.enemy_bullets.append(self.make_enemy_bullet(
                    b["x"], b["y"] + 35,
                    math.cos(ang) * (3.8 + spd_bonus), math.sin(ang) * (3.8 + spd_bonus),
                    8, "#ff2a5f", 12, kind="DIAMOND"
                ))
        elif style == 1:
            b["attack_timer"] = max(40.0, 56.0 - self.phase * 1.4)
            for i in range(6):
                ang = b["angle"] * 1.6 + (i * math.pi / 3)
                self.enemy_bullets.append(self.make_enemy_bullet(
                    b["x"], b["y"],
                    math.cos(ang) * (3.6 + spd_bonus), math.sin(ang) * (3.6 + spd_bonus),
                    8, "#e879f9", 12, kind="ORB"
                ))
        elif style == 2:
            b["attack_timer"] = max(42.0, 58.0 - self.phase * 1.4)
            base_ang = math.atan2(p["y"] - b["y"], p["x"] - b["x"])
            for offset in (-0.20, 0.0, 0.20):
                ang = base_ang + offset
                self.enemy_bullets.append(self.make_enemy_bullet(
                    b["x"], b["y"] + 30,
                    math.cos(ang) * (4.3 + spd_bonus), math.sin(ang) * (4.3 + spd_bonus),
                    8, "#ff9e00", 12, kind="DART"
                ))
        elif style == 3:
            b["attack_timer"] = max(42.0, 58.0 - self.phase * 1.4)
            for side in (-1, 1):
                px = b["x"] + side * (b["r"] * 0.92)
                for sp in (-0.16, 0.16):
                    ang = math.pi / 2 + sp
                    self.enemy_bullets.append(self.make_enemy_bullet(
                        px, b["y"] + 22,
                        math.cos(ang) * (3.7 + spd_bonus), math.sin(ang) * (3.7 + spd_bonus),
                        7, "#5eead4", 11, kind="DIAMOND"
                    ))
            aim = math.atan2(p["y"] - b["y"], p["x"] - b["x"])
            self.enemy_bullets.append(self.make_enemy_bullet(
                b["x"], b["y"] + 32,
                math.cos(aim) * (4.1 + spd_bonus), math.sin(aim) * (4.1 + spd_bonus),
                9, "#2dd4bf", 12, kind="ORB"
            ))
        elif style == 4:
            b["attack_timer"] = max(44.0, 60.0 - self.phase * 1.4)
            for i in range(-3, 4):
                ang = math.pi / 2 + i * 0.19
                self.enemy_bullets.append(self.make_enemy_bullet(
                    b["x"], b["y"] + 28,
                    math.cos(ang) * (3.8 + spd_bonus), math.sin(ang) * (3.8 + spd_bonus),
                    8, "#7dd3fc", 12, kind="DART"
                ))
        else:
            b["attack_timer"] = max(40.0, 56.0 - self.phase * 1.4)
            for arm in range(5):
                ang = b["angle"] * 1.8 + arm * (2.0 * math.pi / 5)
                self.enemy_bullets.append(self.make_enemy_bullet(
                    b["x"], b["y"],
                    math.cos(ang) * (3.7 + spd_bonus), math.sin(ang) * (3.7 + spd_bonus),
                    8, "#f472b6", 12, kind="ORB"
                ))
            aim_ang = math.atan2(p["y"] - b["y"], p["x"] - b["x"])
            self.enemy_bullets.append(self.make_enemy_bullet(
                b["x"], b["y"] + 26,
                math.cos(aim_ang) * (4.4 + spd_bonus), math.sin(aim_ang) * (4.4 + spd_bonus),
                8, "#fbcfe8", 12, kind="DART"
            ))

    def defeat_boss(self):
        b = self.boss
        self.add_score(1000 * self.phase)
        self.sfx.play("boss_boom")
        self.spawn_explosion(b["x"], b["y"], [b["color"], b["accent"], "#ffffff"], count=55, speed_scale=1.7)
        self.trigger_shake(16.0, 5.5)
        self.maybe_drop_powerup(b["x"], b["y"], guaranteed=True)

        self.heal_player(18)
        self.spawn_floating_text(b["x"], b["y"], f"BOSS DEFEATED! +{1000 * self.phase} & +18 HP", "#facc15")

        self.boss_active = False
        self.boss = None
        self.enemy_bullets.clear()
        self.phase += 1
        self.kills_in_phase = 0
        self.kills_needed_for_boss = 10 + (self.phase - 1) * 2
        self.phase_banner_timer = 110.0

    # ------------------------------------------------------------------------
    # RENDERING
    # ------------------------------------------------------------------------
    def _draw_star_glint(self, cx, cy, r_outer, r_inner, fill="#facc15"):
        pts = []
        for i in range(8):
            ang = i * (math.pi / 4)
            rad = r_outer if i % 2 == 0 else r_inner
            pts.extend([cx + math.cos(ang) * rad, cy + math.sin(ang) * rad])
        self.canvas.create_polygon(pts, fill=fill, outline="#ffffff", width=1)

    def draw_title_emblem(self, cx, y):
        pulse = math.sin(self.frame_count * 0.08)

        # Twin orbital arcs framing the emblem cleanly above the subtitle band
        self.canvas.create_arc(
            cx - 295, y - 30, cx + 295, y + 18,
            start=175, extent=190, style="arc", outline="#1e3a8a", width=2
        )
        self.canvas.create_arc(
            cx - 278, y - 24, cx + 278, y + 14,
            start=18, extent=144, style="arc", outline="#38bdf8", width=1.5
        )

        # Side star glints positioned outside the letter span
        self._draw_star_glint(cx - 246, y - 4, 10.5 + pulse * 1.4, 3.2, "#facc15")
        self._draw_star_glint(cx + 246, y - 4, 10.5 - pulse * 1.4, 3.2, "#38bdf8")

        # Styled letter-by-letter title with single crisp shadow + cyan/gold motif
        title_str = GAME_TITLE
        char_spacing = 34.0
        total_w = (len(title_str) - 1) * char_spacing
        start_x = cx - total_w / 2.0
        palette = [
            "#7dd3fc", "#38bdf8", "#fde047", "#facc15", "#38bdf8",
            "#7dd3fc", "#fde047", "#facc15", "#38bdf8", "#7dd3fc",
        ]

        for idx, ch in enumerate(title_str):
            lx = start_x + idx * char_spacing
            ly = y - 5 + math.sin(self.frame_count * 0.07 + idx * 0.55) * 1.6
            col = palette[idx % len(palette)]

            self.canvas.create_text(
                lx + 2.5, ly + 2.5,
                text=ch, fill="#090d1c", font=("Consolas", 31, "bold"), anchor="center"
            )
            self.canvas.create_text(
                lx, ly,
                text=ch, fill=col, font=("Consolas", 31, "bold"), anchor="center"
            )

        # Framed callsign ribbon dynamically placed outside the measured text box
        sub_y = y + 32
        sub_id = self.canvas.create_text(
            cx, sub_y,
            text=f"{GAME_SUBTITLE}  •  BEST: {self.high_score:,}  •  {len(MAPS)} SECTORS",
            fill="#e2e8f0", font=("Consolas", 9, "bold"), anchor="center"
        )
        bbox = self.canvas.bbox(sub_id)
        if bbox:
            pad = 12
            line_span = 70
            left_end = bbox[0] - pad
            right_start = bbox[2] + pad
            self.canvas.create_line(left_end - line_span, sub_y, left_end, sub_y, fill="#facc15", width=2)
            self.canvas.create_line(right_start, sub_y, right_start + line_span, sub_y, fill="#38bdf8", width=2)

    def draw_player_bullet(self, b, ox=0, oy=0):
        x, y = b["x"] + ox, b["y"] + oy
        w, h = b["w"], b["h"]
        self.canvas.create_rectangle(
            x - w / 2, y - h / 2,
            x + w / 2, y + h / 2,
            fill=b["color"], outline="#ffffff", width=1
        )
        self.canvas.create_line(x, y - h * 0.35, x, y + h * 0.35, fill="#ffffff", width=1.5)

    def draw_enemy_bullet(self, eb, ox=0, oy=0):
        x, y, r = eb["x"] + ox, eb["y"] + oy, eb["r"]
        kind = eb.get("kind", "ORB")
        col = eb["color"]

        if kind == "DIAMOND":
            ang = eb["spin"]
            pts = []
            for i in range(4):
                a = ang + i * (math.pi / 2)
                pts.extend([x + math.cos(a) * r * 1.25, y + math.sin(a) * r * 1.25])
            self.canvas.create_polygon(pts, fill=col, outline="#ffffff", width=1.5)
            self.canvas.create_oval(x - r * 0.4, y - r * 0.4, x + r * 0.4, y + r * 0.4, fill="#090d1c", outline="")
        elif kind == "DART":
            ang = math.atan2(eb["vy"], eb["vx"])
            tip_x = x + math.cos(ang) * r * 1.5
            tip_y = y + math.sin(ang) * r * 1.5
            left_x = x + math.cos(ang + 2.35) * r * 1.15
            left_y = y + math.sin(ang + 2.35) * r * 1.15
            right_x = x + math.cos(ang - 2.35) * r * 1.15
            right_y = y + math.sin(ang - 2.35) * r * 1.15
            self.canvas.create_polygon(
                tip_x, tip_y, left_x, left_y, x, y, right_x, right_y,
                fill=col, outline="#ffffff", width=1.5
            )
        else:
            self.canvas.create_oval(x - r, y - r, x + r, y + r, fill=col, outline="#ffffff", width=1.5)
            self.canvas.create_oval(x - r * 0.48, y - r * 0.48, x + r * 0.48, y + r * 0.48, fill="#090d1c", outline="")

    def draw_player(self, ox=0, oy=0):
        p = self.player
        if p["invuln_timer"] > 0 and (self.frame_count % 4 < 2):
            return

        x, y = p["x"] + ox, p["y"] + oy
        tilt = p["tilt"]

        if p["heal_pulse"] > 0:
            hr = 26 + (14.0 - p["heal_pulse"]) * 1.1
            self.canvas.create_oval(x - hr, y - hr, x + hr, y + hr, outline="#4ade80", width=2)

        flame_len = 11 + 5 * math.sin(self.frame_count * 0.65)
        for side in (-8, 8):
            fx = x + side + tilt * 0.35
            fy = y + 16
            self.canvas.create_polygon(
                fx - 4, fy,
                fx + 4, fy,
                fx, fy + flame_len,
                fill="#38bdf8", outline="#e0f2fe", width=1
            )
            self.canvas.create_oval(fx - 2.5, fy - 2, fx + 2.5, fy + 3, fill="#facc15", outline="")

        canard_pts = [
            x, y - 22,
            x - 17 + tilt * 0.65, y - 3,
            x - 7 + tilt * 0.4, y - 6,
            x + 7 + tilt * 0.4, y - 6,
            x + 17 + tilt * 0.65, y - 3,
        ]
        self.canvas.create_polygon(canard_pts, fill="#0284c7", outline="#bae6fd", width=1.5)

        wing_pts = [
            x, y - 26,
            x - 32 + tilt, y + 19,
            x - 16 + tilt * 0.6, y + 14,
            x - 10 + tilt * 0.4, y + 11,
            x + 10 + tilt * 0.4, y + 11,
            x + 16 + tilt * 0.6, y + 14,
            x + 32 + tilt, y + 19,
        ]
        self.canvas.create_polygon(wing_pts, fill="#0369a1", outline="#7dd3fc", width=2)

        self.canvas.create_line(x - 7, y - 3, x - 22 + tilt * 0.72, y + 15, fill="#38bdf8", width=2)
        self.canvas.create_line(x + 7, y - 3, x + 22 + tilt * 0.72, y + 15, fill="#38bdf8", width=2)

        body_pts = [
            x, y - 35,
            x - 10 + tilt * 0.4, y + 15,
            x, y + 11,
            x + 10 + tilt * 0.4, y + 15,
        ]
        self.canvas.create_polygon(body_pts, fill="#f8fafc", outline="#38bdf8", width=2)

        cx = x + tilt * 0.3
        self.canvas.create_oval(cx - 4.5, y - 15, cx + 4.5, y + 3, fill="#0f172a", outline="#38bdf8", width=1.5)
        self.canvas.create_oval(cx - 2, y - 12, cx + 1, y - 5, fill="#7dd3fc", outline="")

        for side in (-26, 26):
            wx = x + side + tilt
            self.canvas.create_rectangle(wx - 2.5, y + 1, wx + 2.5, y + 17, fill="#f43f5e", outline="#fda4af", width=1)
            self.canvas.create_oval(wx - 2, y - 1, wx + 2, y + 3, fill="#fef08a", outline="")

        if p["shield"] > 0:
            r = 36 + math.sin(self.frame_count * 0.2) * 2
            self.canvas.create_oval(x - r, y - r, x + r, y + r, outline="#2dd4bf", width=2)
            rot = (self.frame_count * 2.5) % 360
            self.canvas.create_arc(
                x - r - 3, y - r - 3, x + r + 3, y + r + 3,
                start=rot, extent=55, style="arc", outline="#99f6e4", width=2
            )
            self.canvas.create_arc(
                x - r - 3, y - r - 3, x + r + 3, y + r + 3,
                start=rot + 180, extent=55, style="arc", outline="#99f6e4", width=2
            )

    def draw_enemy(self, e, ox=0, oy=0):
        x, y, r = e["x"] + ox, e["y"] + oy, e["r"]
        col = "#ffffff" if e["hit_flash"] > 0 else e["color"]

        if e["type"] == "SCOUT":
            pts = [
                x, y + r * 1.1,
                x - r, y - r * 0.72,
                x - r * 0.35, y - r * 0.25,
                x, y - r * 0.88,
                x + r * 0.35, y - r * 0.25,
                x + r, y - r * 0.72,
            ]
            self.canvas.create_polygon(pts, fill=col, outline="#ffe4e6", width=1.5)
            self.canvas.create_oval(x - 4.5, y - 3, x + 4.5, y + 5, fill="#0f172a", outline="#fecdd3", width=1)
        elif e["type"] == "ZIGZAG":
            pts = [x, y + r * 1.05, x - r * 1.08, y, x, y - r, x + r * 1.08, y]
            self.canvas.create_polygon(pts, fill=col, outline="#fef3c7", width=1.5)
            self.canvas.create_polygon(
                x, y + r * 0.45, x - r * 0.45, y, x, y - r * 0.45, x + r * 0.45, y,
                fill="#1e293b", outline="#fde68a", width=1
            )
        elif e["type"] == "INTERCEPTOR":
            pts = [
                x, y + r * 1.18,
                x - r * 0.98, y - r * 0.85,
                x - r * 0.35, y - r * 0.35,
                x, y - r * 0.98,
                x + r * 0.35, y - r * 0.35,
                x + r * 0.98, y - r * 0.85,
            ]
            self.canvas.create_polygon(pts, fill=col, outline="#f3e8ff", width=1.5)
            self.canvas.create_line(x - r * 0.55, y - r * 0.1, x + r * 0.55, y - r * 0.1, fill="#f5d0fe", width=2)
        elif e["type"] == "TANK":
            self.canvas.create_rectangle(x - r, y - r * 0.78, x + r, y + r * 0.78, fill=col, outline="#ffedd5", width=2)
            self.canvas.create_rectangle(x - r * 1.18, y - r * 0.35, x - r, y + r * 0.45, fill="#7c2d12", outline="#fdba74", width=1.5)
            self.canvas.create_rectangle(x + r, y - r * 0.35, x + r * 1.18, y + r * 0.45, fill="#7c2d12", outline="#fdba74", width=1.5)
            self.canvas.create_oval(x - r * 0.45, y - r * 0.45, x + r * 0.45, y + r * 0.45, fill="#1e1b4b", outline="#fdba74", width=1.5)
            self.canvas.create_oval(x - r * 0.18, y - r * 0.18, x + r * 0.18, y + r * 0.18, fill="#fb923c", outline="")
        else:
            pts = [x, y + r * 1.28, x - r * 0.78, y - r * 0.82, x, y - r * 0.45, x + r * 0.78, y - r * 0.82]
            self.canvas.create_polygon(pts, fill=col, outline="#ccfbf1", width=1.5)
            self.canvas.create_oval(x - 4.5, y - 5, x + 4.5, y + 3, fill="#042f2e", outline="#5eead4", width=1)

        if e["hp"] < e["max_hp"]:
            bw = r * 1.6
            ratio = max(0, e["hp"] / e["max_hp"])
            self.canvas.create_rectangle(x - bw / 2, y - r - 9, x + bw / 2, y - r - 5, fill="#1e293b", outline="")
            self.canvas.create_rectangle(x - bw / 2, y - r - 9, x - bw / 2 + bw * ratio, y - r - 5, fill="#4ade80", outline="")

    def draw_boss(self, ox=0, oy=0):
        b = self.boss
        if not b:
            return
        x, y, r = b["x"] + ox, b["y"] + oy, b["r"]
        col = "#ffffff" if b["hit_flash"] > 0 else b["color"]
        style = b["style"]

        if style == 0:
            for side in (-1, 1):
                px = x + side * r * 0.95
                self.canvas.create_rectangle(px - 11, y - 24, px + 11, y + 28, fill="#4c0519", outline=b["accent"], width=2)
            pts = [
                x, y + r * 1.05,
                x - r * 1.15, y + r * 0.2,
                x - r * 0.9, y - r * 0.82,
                x, y - r * 0.55,
                x + r * 0.9, y - r * 0.82,
                x + r * 1.15, y + r * 0.2,
            ]
            self.canvas.create_polygon(pts, fill=col, outline=b["accent"], width=3)
            self.canvas.create_oval(x - 21, y - 21, x + 21, y + 21, fill="#0f172a", outline=b["accent"], width=2)
            self.canvas.create_oval(x - 9, y - 9, x + 9, y + 9, fill="#fda4af", outline="")

        elif style == 1:
            for i in range(4):
                ang = b["angle"] + i * (math.pi / 2)
                nx = x + math.cos(ang) * (r * 0.92)
                ny = y + math.sin(ang) * (r * 0.92)
                self.canvas.create_oval(nx - 9, ny - 9, nx + 9, ny + 9, fill="#3b0764", outline="#e9d5ff", width=2)
            self.canvas.create_oval(x - r * 0.82, y - r * 0.82, x + r * 0.82, y + r * 0.82, fill=col, outline=b["accent"], width=3)
            inner = r * 0.45
            self.canvas.create_oval(x - inner, y - inner, x + inner, y + inner, fill="#1e1b4b", outline="#38bdf8", width=2)
            self.canvas.create_oval(x - 9, y - 9, x + 9, y + 9, fill="#e879f9", outline="")

        elif style == 2:
            pts = []
            for i in range(10):
                ang = b["angle"] * 0.5 + i * (math.pi / 5)
                rad = r if i % 2 == 0 else r * 0.62
                pts.extend([x + math.cos(ang) * rad, y + math.sin(ang) * rad])
            self.canvas.create_polygon(pts, fill=col, outline=b["accent"], width=3)
            self.canvas.create_oval(x - 22, y - 22, x + 22, y + 22, fill="#451a03", outline="#fef08a", width=2)
            self.canvas.create_oval(x - 9, y - 9, x + 9, y + 9, fill="#fef08a", outline="")

        elif style == 3:
            for side in (-1, 1):
                wx = x + side * (r * 0.92)
                self.canvas.create_polygon(
                    wx - 14, y - 26,
                    wx + 14, y - 14,
                    wx + 10, y + 26,
                    wx - 14, y + 18,
                    fill="#134e4a", outline="#99f6e4", width=2
                )
            hex_pts = []
            for i in range(6):
                ang = math.pi / 6 + i * (math.pi / 3)
                hex_pts.extend([x + math.cos(ang) * r * 0.92, y + math.sin(ang) * r * 0.92])
            self.canvas.create_polygon(hex_pts, fill=col, outline=b["accent"], width=3)
            self.canvas.create_rectangle(x - 18, y - 14, x + 18, y + 14, fill="#042f2e", outline="#5eead4", width=2)
            self.canvas.create_oval(x - 8, y - 8, x + 8, y + 8, fill="#ccfbf1", outline="")

        elif style == 4:
            fin_pts = [
                x, y + r * 1.12,
                x - r * 1.25, y - r * 0.35,
                x - r * 0.55, y - r * 0.95,
                x, y - r * 0.45,
                x + r * 0.55, y - r * 0.95,
                x + r * 1.25, y - r * 0.35,
            ]
            self.canvas.create_polygon(fin_pts, fill=col, outline=b["accent"], width=3)
            self.canvas.create_polygon(
                x, y + r * 0.42, x - r * 0.42, y, x, y - r * 0.42, x + r * 0.42, y,
                fill="#082f49", outline="#e0f2fe", width=2
            )
            self.canvas.create_oval(x - 8, y - 8, x + 8, y + 8, fill="#bae6fd", outline="")

        else:
            for i in range(6):
                ang = -b["angle"] * 1.4 + i * (math.pi / 3)
                bx = x + math.cos(ang) * (r * 0.96)
                by = y + math.sin(ang) * (r * 0.96)
                self.canvas.create_polygon(
                    bx, by - 10, bx + 10, by, bx, by + 10, bx - 10, by,
                    fill="#831843", outline="#fbcfe8", width=2
                )
            crown_pts = []
            for i in range(8):
                ang = b["angle"] * 0.4 + i * (math.pi / 4)
                rad = r * 0.88 if i % 2 == 0 else r * 0.56
                crown_pts.extend([x + math.cos(ang) * rad, y + math.sin(ang) * rad])
            self.canvas.create_polygon(crown_pts, fill=col, outline=b["accent"], width=3)
            self.canvas.create_oval(x - 18, y - 18, x + 18, y + 18, fill="#500724", outline="#f9a8d4", width=2)
            self.canvas.create_oval(x - 8, y - 8, x + 8, y + 8, fill="#fdf2f8", outline="")

    def draw_hud(self):
        self.canvas.create_rectangle(0, 0, WIDTH, HUD_HEIGHT, fill="#090d1c", outline="")
        self.canvas.create_line(0, HUD_HEIGHT, WIDTH, HUD_HEIGHT, fill="#1e293b", width=2)

        p = self.player
        map_cfg = MAPS[self.selected_map_id]

        self.canvas.create_text(16, 16, text="HULL", fill="#94a3b8", font=("Consolas", 9, "bold"), anchor="w")
        self.canvas.create_rectangle(58, 10, 188, 22, fill="#1e293b", outline="#334155")
        hp_w = int(130 * (p["hp"] / p["max_hp"]))
        hp_col = "#4ade80" if p["hp"] > 45 else ("#facc15" if p["hp"] > 25 else "#f43f5e")
        if hp_w > 0:
            self.canvas.create_rectangle(58, 10, 58 + hp_w, 22, fill=hp_col, outline="")
        self.canvas.create_text(194, 16, text=f"{int(p['hp'])}", fill=hp_col, font=("Consolas", 9, "bold"), anchor="w")

        self.canvas.create_text(16, 39, text="SHLD", fill="#94a3b8", font=("Consolas", 9, "bold"), anchor="w")
        self.canvas.create_rectangle(58, 33, 188, 45, fill="#1e293b", outline="#334155")
        sh_w = int(130 * (p["shield"] / p["max_shield"]))
        if sh_w > 0:
            self.canvas.create_rectangle(58, 33, 58 + sh_w, 45, fill="#2dd4bf", outline="")
        self.canvas.create_text(194, 39, text=f"{int(p['shield'])}", fill="#2dd4bf", font=("Consolas", 9, "bold"), anchor="w")

        self.canvas.create_text(
            234, 16,
            text=f"WPN LV.{p['weapon_level']}  •  SIPHON {self.siphon_kills}/10",
            fill="#38bdf8", font=("Consolas", 9, "bold"), anchor="w"
        )
        buffs = []
        if p["spread_timer"] > 0:
            buffs.append(f"SPREAD {int(p['spread_timer'] // 60) + 1}s")
        if p["rapid_timer"] > 0:
            buffs.append(f"RAPID {int(p['rapid_timer'] // 60) + 1}s")
        if p["shield"] > 0 and p["hp"] < p["max_hp"]:
            buffs.append("SHIELD REGEN")
        buff_str = " | ".join(buffs) if buffs else "CADET MODE • HAVE FUN"
        self.canvas.create_text(
            234, 39,
            text=buff_str,
            fill="#4ade80" if "SHIELD REGEN" in buffs else ("#c084fc" if buffs else "#94a3b8"),
            font=("Consolas", 9, "bold"), anchor="w"
        )

        self.canvas.create_text(
            535, 16,
            text=f"PHASE {self.phase}",
            fill="#facc15", font=("Consolas", 11, "bold"), anchor="center"
        )
        self.canvas.create_text(
            535, 39,
            text=map_cfg["name"],
            fill=map_cfg["accent"], font=("Consolas", 9, "bold"), anchor="center"
        )

        sfx_label = "SFX: OFF [M]" if self.sfx.muted else "SFX: ON [M]"
        sfx_col = "#f43f5e" if self.sfx.muted else "#4ade80"
        self.canvas.create_text(
            675, 28,
            text=sfx_label,
            fill=sfx_col, font=("Consolas", 9, "bold"), anchor="center"
        )

        self.canvas.create_text(
            WIDTH - 16, 16,
            text=f"SCORE: {self.score:,}",
            fill="#f8fafc", font=("Consolas", 11, "bold"), anchor="e"
        )
        self.canvas.create_text(
            WIDTH - 16, 39,
            text=f"BEST: {self.high_score:,}",
            fill="#94a3b8", font=("Consolas", 9, "bold"), anchor="e"
        )

        if self.boss_active and self.boss:
            b = self.boss
            self.canvas.create_text(
                WIDTH // 2, HUD_HEIGHT + 16,
                text=b["name"],
                fill=b["accent"], font=("Consolas", 10, "bold"), anchor="center"
            )
            bar_w = 460
            x1 = WIDTH // 2 - bar_w // 2
            y1 = HUD_HEIGHT + 28
            self.canvas.create_rectangle(x1, y1, x1 + bar_w, y1 + 10, fill="#1e293b", outline="#475569")
            ratio = max(0, b["hp"] / b["max_hp"])
            self.canvas.create_rectangle(x1, y1, x1 + int(bar_w * ratio), y1 + 10, fill=b["color"], outline="")

        if self.unlock_toast_timer > 0:
            self.canvas.create_rectangle(WIDTH // 2 - 220, HUD_HEIGHT + 46, WIDTH // 2 + 220, HUD_HEIGHT + 74, fill="#0f172a", outline="#facc15", width=2)
            self.canvas.create_text(
                WIDTH // 2, HUD_HEIGHT + 60,
                text=self.unlock_toast_text,
                fill="#facc15", font=("Consolas", 10, "bold"), anchor="center"
            )

        if self.phase_banner_timer > 0:
            self.canvas.create_text(
                WIDTH // 2, HEIGHT // 2 - 40,
                text=f"— PHASE {self.phase} —",
                fill="#f8fafc", font=("Consolas", 26, "bold"), anchor="center"
            )
            self.canvas.create_text(
                WIDTH // 2, HEIGHT // 2 - 6,
                text="DEFEAT ENEMY WAVES TO SUMMON GUARDIAN",
                fill="#94a3b8", font=("Consolas", 11, "bold"), anchor="center"
            )

    def draw_menu(self):
        self.menu_buttons.clear()

        self.draw_title_emblem(WIDTH // 2, 54)

        self.canvas.create_text(
            WIDTH // 2, 126,
            text="SELECT SECTOR MAP (REACH HIGH SCORES TO UNLOCK)",
            fill="#e2e8f0", font=("Consolas", 10, "bold"), anchor="center"
        )

        card_w = 200
        card_h = 74
        cols = 4
        col_gap = 214
        row_gap = 84
        start_x = WIDTH // 2 - (cols - 1) * col_gap // 2
        start_y = 148

        for idx, m in enumerate(MAPS):
            r_idx = idx // cols
            c_idx = idx % cols
            cx = start_x + c_idx * col_gap
            cy = start_y + r_idx * row_gap
            x1, y1 = cx - card_w // 2, cy
            x2, y2 = cx + card_w // 2, cy + card_h
            unlocked = self.high_score >= m["unlock_score"]
            selected = (self.selected_map_id == m["id"])

            fill_col = m["nebula"][0] if unlocked else "#0d111d"
            outline_col = "#facc15" if selected else (m["accent"] if unlocked else "#334155")
            border_w = 3 if selected else 1.5

            self.canvas.create_rectangle(x1, y1, x2, y2, fill=fill_col, outline=outline_col, width=border_w)

            self.canvas.create_text(
                cx, y1 + 18,
                text=m["name"],
                fill="#f8fafc" if unlocked else "#64748b",
                font=("Consolas", 9, "bold"), anchor="center"
            )

            if unlocked:
                status_text = "★ EQUIPPED" if selected else "CLICK TO SELECT"
                status_col = "#facc15" if selected else m["accent"]
            else:
                status_text = f"LOCKED • {m['unlock_score']:,}"
                status_col = "#f43f5e"

            self.canvas.create_text(
                cx, y1 + 39,
                text=status_text,
                fill=status_col,
                font=("Consolas", 8, "bold"), anchor="center"
            )

            for s_idx, sc in enumerate(m["star_colors"]):
                sx = cx - 16 + s_idx * 16
                sy = y1 + 59
                self.canvas.create_oval(sx - 3, sy - 3, sx + 3, sy + 3, fill=sc if unlocked else "#334155", outline="")

            self.menu_buttons.append({
                "rect": (x1, y1, x2, y2),
                "action": "SELECT_MAP",
                "map_id": m["id"],
            })

        bx1, by1, bx2, by2 = WIDTH // 2 - 150, 424, WIDTH // 2 + 150, 476
        self.canvas.create_rectangle(bx1, by1, bx2, by2, fill="#0284c7", outline="#7dd3fc", width=2)
        self.canvas.create_text(
            WIDTH // 2, (by1 + by2) // 2,
            text="LAUNCH MISSION",
            fill="#ffffff", font=("Consolas", 14, "bold"), anchor="center"
        )
        self.menu_buttons.append({
            "rect": (bx1, by1, bx2, by2),
            "action": "START",
        })

        mx1, my1, mx2, my2 = WIDTH // 2 - 195, 492, WIDTH // 2 - 8, 522
        m_text = "SOUND: MUTED [M]" if self.sfx.muted else "SOUND: ON [M]"
        m_col = "#f43f5e" if self.sfx.muted else "#4ade80"
        self.canvas.create_rectangle(mx1, my1, mx2, my2, fill="#0f172a", outline=m_col, width=1.5)
        self.canvas.create_text(
            (mx1 + mx2) // 2, (my1 + my2) // 2,
            text=m_text,
            fill=m_col, font=("Consolas", 9, "bold"), anchor="center"
        )
        self.menu_buttons.append({
            "rect": (mx1, my1, mx2, my2),
            "action": "TOGGLE_MUTE",
        })

        tx1, ty1, tx2, ty2 = WIDTH // 2 + 8, 492, WIDTH // 2 + 195, 522
        self.canvas.create_rectangle(tx1, ty1, tx2, ty2, fill="#0f172a", outline="#38bdf8", width=1.5)
        self.canvas.create_text(
            (tx1 + tx2) // 2, (ty1 + ty2) // 2,
            text="TEST AUDIO [T]",
            fill="#38bdf8", font=("Consolas", 9, "bold"), anchor="center"
        )
        self.menu_buttons.append({
            "rect": (tx1, ty1, tx2, ty2),
            "action": "TEST_SOUND",
        })

        self.canvas.create_text(
            WIDTH // 2, 542,
            text=f"AUDIO ENGINE: {self.sfx.last_status}",
            fill="#94a3b8", font=("Consolas", 9, "bold"), anchor="center"
        )

        self.canvas.create_text(
            WIDTH // 2, 568,
            text="CONTROLS:  [MOUSE CURSOR] OR [WASD / ARROWS] MOVE  •  AUTO-FIRE ON  •  [P] PAUSE  •  [M] MUTE",
            fill="#cbd5e1", font=("Consolas", 10, "bold"), anchor="center"
        )
        self.canvas.create_text(
            WIDTH // 2, 594,
            text="CADET SUSTAIN:  [+] +25 HP  •  10-KILL SIPHON +8 HP  •  MAX SHIELD 60  •  BOSS +18 HP",
            fill="#4ade80", font=("Consolas", 10, "bold"), anchor="center"
        )

    def draw_overlay_screens(self):
        if self.state == "PAUSED":
            self.canvas.create_rectangle(WIDTH // 2 - 190, HEIGHT // 2 - 70, WIDTH // 2 + 190, HEIGHT // 2 + 70, fill="#090d1c", outline="#38bdf8", width=2)
            self.canvas.create_text(WIDTH // 2, HEIGHT // 2 - 22, text="MISSION PAUSED", fill="#f8fafc", font=("Consolas", 20, "bold"))
            self.canvas.create_text(WIDTH // 2, HEIGHT // 2 + 22, text="PRESS [P] TO RESUME  •  [ESC] MENU", fill="#94a3b8", font=("Consolas", 10, "bold"))

        elif self.state == "GAMEOVER":
            self.canvas.create_rectangle(WIDTH // 2 - 230, 190, WIDTH // 2 + 230, 605, fill="#090d1c", outline="#f43f5e", width=2)
            self.canvas.create_text(WIDTH // 2, 240, text="SHIP DESTROYED", fill="#f43f5e", font=("Consolas", 26, "bold"))
            self.canvas.create_text(WIDTH // 2, 300, text=f"FINAL SCORE:  {self.score:,}", fill="#f8fafc", font=("Consolas", 15, "bold"))
            self.canvas.create_text(WIDTH // 2, 340, text=f"HIGH SCORE:   {self.high_score:,}", fill="#facc15", font=("Consolas", 14, "bold"))
            self.canvas.create_text(WIDTH // 2, 380, text=f"PHASE REACHED: {self.phase}", fill="#38bdf8", font=("Consolas", 13, "bold"))

            self.canvas.create_rectangle(WIDTH // 2 - 140, 460, WIDTH // 2 + 140, 512, fill="#0284c7", outline="#7dd3fc", width=2)
            self.canvas.create_text(WIDTH // 2, 486, text="PLAY AGAIN [R]", fill="#ffffff", font=("Consolas", 13, "bold"))

            self.canvas.create_rectangle(WIDTH // 2 - 140, 528, WIDTH // 2 + 140, 576, fill="#1e293b", outline="#64748b", width=1.5)
            self.canvas.create_text(WIDTH // 2, 552, text="MAP SELECT [ESC]", fill="#e2e8f0", font=("Consolas", 12, "bold"))

    # ------------------------------------------------------------------------
    # MAIN LOOP
    # ------------------------------------------------------------------------
    def game_loop(self):
        now = time.perf_counter()
        elapsed_ms = (now - self.last_tick) * 1000.0
        self.last_tick = now
        dt = max(0.25, min(2.0, elapsed_ms / float(TARGET_MS)))

        self.frame_count += 1
        self.canvas.delete("all")

        ox, oy = 0, 0
        if self.state == "PLAYING":
            self.update_background(dt)
            self.update_gameplay(dt)
            if self.shake_timer > 0:
                mag = int(max(1, round(self.shake_intensity)))
                ox = random.randint(-mag, mag)
                oy = random.randint(-mag, mag)
        elif self.state == "MENU":
            self.update_background(dt)

        self.draw_background(ox, oy)

        if self.state == "MENU":
            self.draw_menu()
        else:
            for pt in self.particles:
                r = pt["r"] * max(0.0, pt["life"] / pt["max_life"])
                if r > 0.2:
                    self.canvas.create_oval(
                        pt["x"] - r + ox, pt["y"] - r + oy,
                        pt["x"] + r + ox, pt["y"] + r + oy,
                        fill=pt["color"], outline=""
                    )

            for pu in self.powerups:
                pr = pu["r"] + math.sin(pu["pulse"]) * 2.5
                self.canvas.create_oval(
                    pu["x"] - pr + ox, pu["y"] - pr + oy,
                    pu["x"] + pr + ox, pu["y"] + pr + oy,
                    fill="#0f172a", outline=pu["color"], width=2.5
                )
                self.canvas.create_text(
                    pu["x"] + ox, pu["y"] + oy,
                    text=pu["label"], fill=pu["color"], font=("Consolas", 11, "bold")
                )

            for b in self.player_bullets:
                self.draw_player_bullet(b, ox, oy)

            for eb in self.enemy_bullets:
                self.draw_enemy_bullet(eb, ox, oy)

            for e in self.enemies:
                self.draw_enemy(e, ox, oy)
            self.draw_boss(ox, oy)
            if self.state != "GAMEOVER":
                self.draw_player(ox, oy)

            for ft in self.floating_texts:
                self.canvas.create_text(
                    ft["x"] + ox, ft["y"] + oy,
                    text=ft["text"], fill=ft["color"], font=("Consolas", 10, "bold")
                )

            self.draw_hud()
            self.draw_overlay_screens()

        self.root.after(TARGET_MS, self.game_loop)


# ============================================================================
# ENTRY POINT
# ============================================================================
if __name__ == "__main__":
    root = tk.Tk()
    app = StarwalkerApp(root)
    root.mainloop()