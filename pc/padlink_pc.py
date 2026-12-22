import asyncio, ctypes, json, os, secrets, socket, subprocess, threading
import tkinter as tk
import pydirectinput, qrcode
from PIL import ImageTk
from pynput.keyboard import Controller, Key
from websockets.asyncio.server import serve
from websockets.exceptions import ConnectionClosed

pydirectinput.PAUSE = 0
pydirectinput.FAILSAFE = False
# Cross Circle Square Triangle Up Down Left Right L1 R1 L2 R2 L3 R3 Options PS Touchpad
KEYS = ["space", "e", "r", "f", "up", "down", "left", "right", "q", "g",
        "mouse_right", "mouse_left", "shiftleft", "ctrlleft", "esc", "win", "tab"]
mouse = ctypes.windll.user32.mouse_event
typist = Controller()


class Gamepad:
    def __init__(self, rumble):
        import vgamepad as vg
        self.pad = vg.VX360Gamepad()
        names = ("A B X Y DPAD_UP DPAD_DOWN DPAD_LEFT DPAD_RIGHT LEFT_SHOULDER RIGHT_SHOULDER "
                 "- - LEFT_THUMB RIGHT_THUMB START GUIDE BACK").split()
        self.map = {i: getattr(vg.XUSB_BUTTON, "XUSB_GAMEPAD_" + n) for i, n in enumerate(names) if n != "-"}
        def on_rumble(client, target, large_motor, small_motor, led_number, user_data):
            if large_motor or small_motor:
                rumble()
        self.pad.register_notification(callback_function=on_rumble)

    def apply(self, lx, ly, rx, ry, b, lt=0, rt=0):
        c = lambda v: max(-1.0, min(1.0, float(v)))
        for i, button in self.map.items():
            (self.pad.press_button if b >> i & 1 else self.pad.release_button)(button)
        self.pad.left_trigger(int(255 * max(c(lt), b >> 10 & 1)))
        self.pad.right_trigger(int(255 * max(c(rt), b >> 11 & 1)))
        self.pad.left_joystick_float(c(lx), c(ly))
        self.pad.right_joystick_float(c(rx), c(ry))
        self.pad.update()


class Keyboard:
    held = ""   # shown in the window

    def __init__(self):
        self.down, self.keys = set(), KEYS

    def apply(self, lx, ly, rx, ry, b, lt=0, rt=0):
        ly = 1 if rt > .3 else -1 if lt > .3 else ly
        want = {k for i, k in enumerate(self.keys) if b >> i & 1}
        want |= {k for k, on in zip("wsad", (ly > .35, ly < -.35, lx < -.35, lx > .35)) if on}
        for key in want ^ self.down:
            on = key in want
            if key.startswith("mouse_"):
                flags = (8, 16) if key == "mouse_right" else (2, 4)
                mouse(flags[0 if on else 1], 0, 0, 0, 0)
            else:
                (pydirectinput.keyDown if on else pydirectinput.keyUp)(key)
        self.down = want
        Keyboard.held = " ".join(sorted(want))
        if rx or ry:
            mouse(1, int(rx * 14), int(-ry * 14), 0, 0)


HOME = os.path.expanduser("~")
APPS = os.path.join(HOME, "padlink_shortcuts.json")
if not os.path.exists(APPS):
    with open(APPS, "w") as f:
        json.dump({"Notepad": "notepad.exe", "Poki": "https://poki.com"}, f, indent=2)


def shortcuts():
    try:
        with open(APPS) as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def fixed_pin():
    path = os.path.join(HOME, ".padlink_pin")
    if not os.path.exists(path):
        with open(path, "w") as f:
            f.write(str(secrets.randbelow(900000) + 100000))
    with open(path) as f:
        return f.read().strip()


def event(d, out):
    ev = d["ev"]
    if ev == "media":
        k = {"playpause": Key.media_play_pause, "volup": Key.media_volume_up, "voldown": Key.media_volume_down,
             "left": Key.left, "right": Key.right, "f5": Key.f5}.get(d["k"])
        if k:
            typist.tap(k)
        return
    if ev == "app":
        target = shortcuts().get(d["name"])   # only what is listed on this PC
        if target:
            os.startfile(target)
        return
    if ev == "keys" and isinstance(out, Keyboard):
        out.apply(0, 0, 0, 0, 0)
        out.keys = d["keys"] if len(d["keys"]) == 17 else KEYS
    elif ev == "move":
        mouse(1, int(d["x"]), int(d["y"]), 0, 0)
    elif ev == "click":
        down, up = (8, 16) if d["right"] else (2, 4)
        mouse(down, 0, 0, 0, 0)
        mouse(up, 0, 0, 0, 0)
    elif ev == "text":
        typist.type(d["text"])
    elif ev == "key":
        typist.tap(Key.enter if d["key"] == "enter" else Key.backspace)


class App:
    def __init__(self):
        self.root = r = tk.Tk()
        r.title("PadLink")
        r.configure(bg="#10131c", padx=20, pady=20)
        r.resizable(False, False)
        here = os.path.dirname(os.path.abspath(__file__))
        self.icon = tk.PhotoImage(file=os.path.join(here, "icon.png"))
        r.iconphoto(True, self.icon)
        card = lambda: tk.Frame(r, bg="#171c2b", padx=22, pady=20)
        left, right = card(), card()
        left.pack(side="left", fill="y", padx=(0, 16))
        right.pack(side="left", fill="y")
        def label(parent, text, size=10, color="#9aa4c0", bold=""):
            w = tk.Label(parent, text=text, bg="#171c2b", fg=color, wraplength=290, justify="left",
                         font=("Segoe UI " + bold, size))
            w.pack(anchor="w", pady=3)
            return w
        btn = dict(relief="flat", bd=0, fg="white", activeforeground="white", cursor="hand2",
                   font=("Segoe UI Semibold", 12), pady=9)
        label(left, "PadLink", 24, "white", "Semibold")
        label(left, "Your phone as a PC controller")
        self.saved = os.path.join(os.path.expanduser("~"), ".padlink_mode")
        last = open(self.saved).read() if os.path.exists(self.saved) else "pad"
        self.mode = tk.StringVar(value=last)
        self.radios = []
        for title, v, help in (("Gamepad", "pad", "For games with controller support. Up to 4 phones."),
                               ("Keyboard and mouse", "keys", "For WASD games, web games and the desktop.")):
            w = tk.Radiobutton(left, text=title, value=v, variable=self.mode, indicatoron=False, width=30,
                               bg="#232a40", selectcolor="#3b6cff", activebackground="#2f3858", **btn)
            w.pack(fill="x", pady=(14, 2))
            label(left, help, 9)
            self.radios.append(w)
        self.start = tk.Button(left, text="Start", command=self.toggle, bg="#1f9d6b", activebackground="#17805a", **btn)
        self.start.pack(fill="x", pady=(20, 8))
        tk.Button(left, text="Set up USB", command=self.usb, bg="#232a40", activebackground="#2f3858", **btn).pack(fill="x")
        label(right, "Connect your phone", 15, "white", "Semibold")
        self.blank = tk.PhotoImage(width=260, height=260)
        self.qr = tk.Label(right, image=self.blank, bg="#232a40", bd=0)
        self.qr.pack(pady=10)
        self.info = label(right, "Choose a mode, then press Start.", 11, "white")
        self.count = label(right, "", 10, "#62dcae")
        self.loop, self.players, self.error, self.active = None, {}, "", ""
        self.tick()
        r.mainloop()

    def tick(self):
        names = ", ".join(str(n) for n in sorted(self.players.values()))
        self.count.config(text=self.error or (f"Players connected: {names}" if names else "No phone connected"))
        if self.players:
            extra = f"Keys sent: {Keyboard.held or 'none'}" if self.active == "keys" else "Gamepad mode: no WASD is sent"
            self.count.config(text=self.count.cget("text") + "\n" + extra)
        self.root.after(100, self.tick)

    def usb(self):
        try:
            subprocess.run(["adb", "reverse", "tcp:8080", "tcp:8080"], check=True, capture_output=True)
            self.info.config(text=f"USB ready. On the phone use IP 127.0.0.1 and PIN {getattr(self, 'pin', '(press Start)')}")
        except Exception:
            self.info.config(text="USB failed. Install Android platform-tools, enable USB debugging, plug in the phone.")

    def toggle(self):
        if self.loop:
            self.loop.call_soon_threadsafe(self.stop.set)
            self.loop = None
            self.start.config(text="Start")
            self.qr.config(image=self.blank)
            for w in self.radios:
                w.config(state="normal")
            self.info.config(text="Stopped")
            return
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            s.connect(("8.8.8.8", 80))
            ip = s.getsockname()[0]
        except OSError:
            ip = "127.0.0.1"
        s.close()
        for w in self.radios:
            w.config(state="disabled", disabledforeground="#c5cbe0")
        open(self.saved, "w").write(self.mode.get())
        self.pin, self.error = fixed_pin(), ""
        self.image = ImageTk.PhotoImage(qrcode.make(f"padlink:{ip}:{self.pin}").resize((260, 260)))
        self.qr.config(image=self.image)
        self.info.config(text=f"Scan the code, or type IP {ip} and PIN {self.pin}")
        self.start.config(text="Stop")
        self.active = self.mode.get()
        self.loop, self.stop = asyncio.new_event_loop(), asyncio.Event()
        threading.Thread(target=self.run, args=(self.loop, self.stop, self.mode.get()), daemon=True).start()

    def run(self, loop, stop, mode):
        async def main():
            async with serve(lambda ws: self.handle(ws, mode), "0.0.0.0", 8080):
                await stop.wait()
        try:
            loop.run_until_complete(main())
        except OSError:
            self.error = "Port 8080 is busy. Close the other program, then Stop and Start."

    async def handle(self, ws, mode):
        out, loop = None, asyncio.get_running_loop()
        try:
            while True:
                try:
                    d = json.loads(await asyncio.wait_for(ws.recv(), 0.5))
                except asyncio.TimeoutError:
                    if out:
                        out.apply(0, 0, 0, 0, 0)
                    continue
                if d.get("find"):
                    return await ws.send(json.dumps({"name": socket.gethostname()}))
                if d.get("pin") != self.pin:
                    await asyncio.sleep(2)
                    return await ws.send('{"err":"Wrong PIN"}')
                if not out:
                    free = [n for n in range(1, 5 if mode == "pad" else 2) if n not in self.players.values()]
                    if not free:
                        return await ws.send('{"err":"No free player slot"}')
                    rumble = lambda: asyncio.run_coroutine_threadsafe(ws.send('{"v":60}'), loop)
                    out = Gamepad(rumble) if mode == "pad" else Keyboard()
                    self.players[ws] = free[0]
                    await ws.send(json.dumps({"p": free[0], "name": socket.gethostname(), "apps": list(shortcuts())}))
                if "ev" in d:
                    if d["ev"] == "keys" or self.players[ws] == 1:   # only player 1 types and moves the mouse
                        event(d, out)
                    continue
                out.apply(d["lx"], d["ly"], d["rx"], d["ry"], d["b"], d.get("lt", 0), d.get("rt", 0))
                if d.get("t"):
                    await ws.send(json.dumps({"t": d["t"]}))
        except ConnectionClosed:
            pass
        except Exception as e:
            self.error = f"Error: {e}"
        finally:
            if out:
                out.apply(0, 0, 0, 0, 0)
                self.players.pop(ws, None)

App()
