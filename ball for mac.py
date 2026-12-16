import os, platform, subprocess, sys

YAML = """name: Build Mac App
on: [push, workflow_dispatch]
jobs:
  build:
    runs-on: macos-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.11'
      - run: pip install pyinstaller pynput pyobjc-framework-Quartz
      - run: pyinstaller --noconfirm --windowed --name DesktopPlatformer --hidden-import Quartz --hidden-import pynput.keyboard._darwin --hidden-import pynput.mouse._darwin "ball for mac.py"
      - run: cd dist && zip -r DesktopPlatformer-Mac.zip DesktopPlatformer.app
      - uses: actions/upload-artifact@v4
        with:
          name: DesktopPlatformer-Mac
          path: dist/DesktopPlatformer-Mac.zip
"""

if not getattr(sys, "frozen", False):
  try:
    d = os.path.join(
        os.path.dirname(os.path.abspath(__file__)), ".github", "workflows"
    )
    p = os.path.join(d, "build-mac.yml")
    if not os.path.exists(p):
      os.makedirs(d, exist_ok=True)
      open(p, "w", encoding="utf-8").write(YAML)
  except Exception:
    pass

MAC = platform.system() == "Darwin"
if not getattr(sys, "frozen", False):
  for pkg, mod in [
      ("pynput", "pynput"),
      ("pyobjc-framework-Quartz", "Quartz")
      if MAC
      else ("pygetwindow", "pygetwindow"),
  ]:
    try:
      __import__(mod)
    except ImportError:
      subprocess.check_call([sys.executable, "-m", "pip", "install", pkg])

import tkinter as tk
from pynput import keyboard

if MAC:
  import Quartz
else:
  import pygetwindow as gw

W, H, BG = 32, 42, "systemTransparent" if MAC else "#000001"


class Game:

  def __init__(self):
    self.r = tk.Tk()
    self.r.overrideredirect(True)
    self.r.wm_attributes("-topmost", True)
    if MAC:
      self.r.wm_attributes("-transparent", True)
    else:
      self.r.wm_attributes("-transparentcolor", BG)
    self.r.config(bg=BG)
    self.sw, self.sh = self.r.winfo_screenwidth(), self.r.winfo_screenheight()
    self.x, self.y, self.vx, self.vy = self.sw // 2, 100, 0.0, 0.0
    self.gnd, self.dir, self.wf, self.drag, self.ox, self.oy = (
        False,
        True,
        0,
        False,
        0,
        0,
    )
    self.plats, self.keys, self.alt = [], set(), False
    self.lst = keyboard.Listener(on_press=self.kp, on_release=self.kr)
    self.lst.start()
    self.c = tk.Canvas(self.r, width=W, height=H, bg=BG, highlightthickness=0)
    self.c.pack()
    self.c.bind("<Button-1>", self.ds)
    self.c.bind("<B1-Motion>", self.dm)
    self.c.bind("<ButtonRelease-1>", self.dr)
    self.solids, self.rooms, self.fc = [], [], 0
    self.loop()
    self.r.mainloop()

  def spawn(self):
    wx = max(0, min(self.sw - 240, self.r.winfo_pointerx() - 120))
    wy = max(0, min(self.sh - 180, self.r.winfo_pointery()))
    p = tk.Toplevel(self.r)
    p.title("Platform")
    p.geometry(f"240x120+{wx}+{wy}")
    p.config(bg="#F3F4F6")
    self.r.lift()
    self.plats.append(p)

  def kp(self, k):
    if k in (keyboard.Key.alt, keyboard.Key.alt_l, keyboard.Key.alt_r):
      self.alt = True
      return
    if self.alt and (
        getattr(k, "char", None) in ("5", "∞")
        or getattr(k, "vk", None) in (53, 23)
    ):
      self.r.after(0, self.spawn)
      return
    try:
      self.keys.add(k.char.lower())
    except AttributeError:
      if k in (
          keyboard.Key.left,
          keyboard.Key.right,
          keyboard.Key.up,
          keyboard.Key.space,
      ):
        self.keys.add(k)
      elif k == keyboard.Key.esc:
        self.r.after(0, self.quit)

  def kr(self, k):
    if k in (keyboard.Key.alt, keyboard.Key.alt_l, keyboard.Key.alt_r):
      self.alt = False
      return
    try:
      self.keys.discard(k.char.lower())
    except AttributeError:
      self.keys.discard(k)

  def quit(self):
    self.lst.stop()
    self.r.destroy()

  def ds(self, e):
    self.drag, self.ox, self.oy, self.vx, self.vy = True, e.x, e.y, 0, 0

  def dm(self, e):
    if self.drag:
      self.x, self.y = (
          self.r.winfo_pointerx() - self.ox,
          self.r.winfo_pointery() - self.oy,
      )

  def dr(self, e):
    self.drag = False

  def draw(self):
    self.c.delete("all")
    bob = leg = 0
    if self.gnd and abs(self.vx) > 0.5:
      self.wf += 0.35
      bob = -2 if int(self.wf) % 2 == 0 else 0
      leg = 3 if int(self.wf) % 2 == 0 else -3
    self.c.create_rectangle(9, 32 + leg, 14, 41, fill="#222", outline="")
    self.c.create_rectangle(18, 32 - leg, 23, 41, fill="#222", outline="")
    self.c.create_rectangle(
        6, 18 + bob, 26, 33 + bob, fill="#3B82F6", outline="#1D4ED8"
    )
    self.c.create_oval(
        5, 2 + bob, 27, 22 + bob, fill="#FDE68A", outline="#D97706"
    )
    es = 3 if self.dir else -3
    self.c.create_oval(11 + es, 9 + bob, 14 + es, 13 + bob, fill="#111")
    self.c.create_oval(18 + es, 9 + bob, 21 + es, 13 + bob, fill="#111")

  def scan(self):
    s, rm, bm = [], [], (70 if MAC else 40)
    try:
      if MAC:
        opts = (
            Quartz.kCGWindowListOptionOnScreenOnly
            | Quartz.kCGWindowListExcludeDesktopElements
        )
        for w in Quartz.CGWindowListCopyWindowInfo(
            opts, Quartz.kCGNullWindowID
        ):
          if w.get("kCGWindowLayer", 0) != 0 or w.get(
              "kCGWindowOwnerName", ""
          ) in {"Window Server", "Dock", "Control Center", "Spotlight"}:
            continue
          b = w.get("kCGWindowBounds", {})
          ww, wh = b.get("Width", 0), b.get("Height", 0)
          if ww > 50 and wh > 50:
            l, t = max(0, b.get("X", 0)), max(25, b.get("Y", 0))
            r, bt = min(self.sw, l + ww), min(self.sh - bm, t + wh)
            (rm if (ww >= self.sw * 0.8 and wh >= self.sh * 0.8) else s).append(
                (l, t, r, bt)
            )
      else:
        for w in gw.getAllWindows():
          if (
              w.visible
              and not w.isMinimized
              and w.title
              not in {
                  "",
                  "Program Manager",
                  "Settings",
                  "Windows Input Experience",
                  "tk",
              }
              and w.width > 50
              and w.height > 50
          ):
            l, t = max(0, w.left), max(0, w.top)
            r, bt = min(self.sw, w.right), min(self.sh - bm, w.bottom)
            (
                rm
                if (w.width >= self.sw * 0.8 and w.height >= self.sh * 0.8)
                else s
            ).append((l, t, r, bt))
    except Exception:
      pass
    return s, rm

  def phys(self):
    bm, tm = (70 if MAC else 40), (25 if MAC else 0)
    self.x += self.vx
    for wl, wt, wr, wb in self.solids:
      if self.x + W > wl and self.x < wr and self.y + H > wt and self.y < wb:
        self.x, self.vx = ((wl - W) if self.vx > 0 else wr), 0
    for rl, rt, rr, rb in self.rooms:
      if rl <= self.x + W / 2 <= rr and rt <= self.y + H / 2 <= rb:
        if self.x < rl:
          self.x, self.vx = rl, 0
        elif self.x + W > rr:
          self.x, self.vx = rr - W, 0
    self.x = max(0, min(self.sw - W, self.x))
    self.y += self.vy
    self.gnd = False
    for wl, wt, wr, wb in self.solids:
      if self.x + W > wl and self.x < wr and self.y + H > wt and self.y < wb:
        if self.vy > 0:
          self.y, self.vy, self.gnd = wt - H, 0, True
        elif self.vy < 0:
          self.y, self.vy = wb, 0
    for rl, rt, rr, rb in self.rooms:
      if rl <= self.x + W / 2 <= rr and rt <= self.y + H / 2 <= rb:
        if self.vy > 0 and self.y + H >= rb:
          self.y, self.vy, self.gnd = rb - H, 0, True
        elif self.vy < 0 and self.y <= rt:
          self.y, self.vy = rt, 0
    if self.y >= self.sh - H - bm:
      self.y, self.vy, self.gnd = self.sh - H - bm, 0, True
    elif self.y <= tm:
      self.y, self.vy = tm, 0

  def loop(self):
    if self.fc % 10 == 0:
      self.solids, self.rooms = self.scan()
    self.fc += 1
    self.r.lift()
    if not self.drag:
      ml = "a" in self.keys or keyboard.Key.left in self.keys
      mr = "d" in self.keys or keyboard.Key.right in self.keys
      jmp = (
          "w" in self.keys
          or keyboard.Key.up in self.keys
          or keyboard.Key.space in self.keys
      )
      self.vx = -5.5 if (ml and not mr) else (5.5 if (mr and not ml) else 0)
      if ml != mr:
        self.dir = mr
      if jmp and self.gnd:
        self.vy, self.gnd = -14.5, False
      self.vy = min(20, self.vy + 0.75)
      self.phys()
    self.draw()
    self.r.geometry(f"{W}x{H}+{int(self.x)}+{int(self.y)}")
    self.r.after(16, self.loop)


Game()
