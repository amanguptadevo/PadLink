import asyncio, ctypes, json, os, random, socket, subprocess, threading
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

    def apply(self, lx, ly, rx, ry, b):
        c = lambda v: max(-1.0, min(1.0, float(v)))
        for i, button in self.map.items():
            (self.pad.press_button if b >> i & 1 else self.pad.release_button)(button)
        self.pad.left_trigger(255 * (b >> 10 & 1))
        self.pad.right_trigger(255 * (b >> 11 & 1))
        self.pad.left_joystick_float(c(lx), c(ly))
        self.pad.right_joystick_float(c(rx), c(ry))
        self.pad.update()


class Keyboard:
    held = ""   # shown in the window

    def __init__(self):
        self.down, self.keys = set(), KEYS

    def apply(self, lx, ly, rx, ry, b):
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


def event(d, out):
    ev = d["ev"]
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
        r.configure(bg="#171a21", padx=24, pady=18)
        r.minsize(360, 560)
        style = dict(bg="#171a21", fg="#e8ebf2", font=("Segoe UI", 11))
        btn = dict(bg="#3b6cff", fg="white", relief="flat", font=("Segoe UI Semibold", 11), pady=6)
        tk.Label(r, text="PadLink", bg="#171a21", fg="white", font=("Segoe UI Semibold", 22)).pack()
        self.mode = tk.StringVar(value="pad")
        for text, v in (("Gamepad (up to 4 phones)", "pad"), ("Keyboard and mouse (1 phone)", "keys")):
            tk.Radiobutton(r, text=text, value=v, variable=self.mode, selectcolor="#272c38", **style).pack(anchor="w")
        self.start = tk.Button(r, text="Start", command=self.toggle, **btn)
        self.start.pack(fill="x", pady=8)
        self.qr = tk.Label(r, **style)
        self.qr.pack()
        self.info = tk.Label(r, text="Press Start", wraplength=320, **style)
        self.info.pack(pady=6)
        self.count = tk.Label(r, **style)
        self.count.pack()
        tk.Button(r, text="Set up USB", command=self.usb, **btn).pack(fill="x", side="bottom")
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
            self.qr.config(image="")
            self.info.config(text="Stopped")
            return
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            s.connect(("8.8.8.8", 80))
            ip = s.getsockname()[0]
        except OSError:
            ip = "127.0.0.1"
        s.close()
        self.pin, self.error = str(random.randint(1000, 9999)), ""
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
                if d.get("pin") != self.pin:
                    return await ws.send('{"err":"Wrong PIN"}')
                if not out:
                    free = [n for n in range(1, 5 if mode == "pad" else 2) if n not in self.players.values()]
                    if not free:
                        return await ws.send('{"err":"No free player slot"}')
                    rumble = lambda: asyncio.run_coroutine_threadsafe(ws.send('{"v":60}'), loop)
                    out = Gamepad(rumble) if mode == "pad" else Keyboard()
                    self.players[ws] = free[0]
                    await ws.send(json.dumps({"p": free[0]}))
                if "ev" in d:
                    if d["ev"] == "keys" or self.players[ws] == 1:   # only player 1 types and moves the mouse
                        event(d, out)
                    continue
                out.apply(d["lx"], d["ly"], d["rx"], d["ry"], d["b"])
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
