# PadLink

## 1. Build the app
Upload all files (including `.github`) to GitHub, open **Actions**, then download **PadLink-apk**.
Uninstall the old app before installing a new build.

## 2. Start the PC app (Windows)
Install Python 3, then run `pc/run.bat`. Accept the ViGEmBus installer if asked.
Choose a mode **before** pressing Start. Press Stop to change it.

## 3. Connect
Same Wi-Fi. On the phone: Settings, Connect, **Scan QR from PC**.
USB: enable USB debugging, install platform-tools, press **Set up USB**, use IP `127.0.0.1`.
Bluetooth: use Bluetooth tethering and enter the PC's Bluetooth IP.

## Buttons
| Button | What it does |
|---|---|
| Left stick | Move. Keyboard mode: W A S D |
| Right stick | Look or aim. Keyboard mode: mouse |
| ✕ | Jump or select. Key: Space |
| ○ | Interact or go back. Key: E |
| □ | Reload. Key: R |
| △ | Use or switch item. Key: F |
| D-pad | Menus and items. Keys: arrows |
| L1 / R1 | Weapon or ability. Keys: Q / G |
| L2 / R2 | Aim or brake / shoot or accelerate. Right / left click |
| L3 / R3 | Sprint / crouch. Keys: Shift / Ctrl |
| Options | Pause. Key: Esc |
| PS | Guide button. Key: Windows |
| Touchpad | Map or scores. Key: Tab |
| M | Runs your macro |
| Mouse and keyboard | Type on the PC and move its pointer (player 1) |

## Settings
| Setting | What it does |
|---|---|
| Game profile | Saves layout, turbo, macro and keys for each game |
| Turbo | Repeats a held button quickly |
| Macro | Presses in order, e.g. `Cross,wait200,Square` |
| Keyboard keys | Your own 17 keys, keyboard mode only |
| Button size | Bigger or smaller buttons |
| Camera sensitivity | Speed of right stick and gyro |
| Stick dead zone | Ignores tiny movements |
| Gyro aiming | Turn or tilt the phone to aim |
| Vibration | Buzz on press and game rumble |
| Move / Reset layout | Drag buttons, or restore them |

## Problems
- Stuck on "Connecting": allow TCP port 8080 and Python in Windows Firewall.
- WASD not working: choose Keyboard and mouse mode, then click inside the game.
- Do not use turbo or macros in online games that forbid them.

## Unity scripts (optional)
Copy `unity/` into `Assets/Scripts`, add **MobileInput** to an empty object and **PlayerController** to the player
(with a CharacterController and a camera pivot). Use the IP and PIN shown on screen. Don't run it with the PC app.

## Extra features
- **Game profile:** layout (Simple, Racing, Shooting, Fighting, Platform) and press-to-choose key setup.
- **Controls:** theme, action names, tilt steering, lock sprint. In **Move buttons**, tap a button to resize or fade it.
- **Connect:** Auto-find, saved PCs, and a delay dot (green, yellow, red).
- **Extras:** media, slides and app shortcuts. Edit `padlink_shortcuts.json` in your Windows user folder.
- **Fixed code:** to get a new one, delete `.padlink_pin` in your user folder.
- **EXE:** run `pc/build_exe.bat`, then open `pc/dist/PadLink.exe`. Other PCs still need the ViGEmBus driver.
