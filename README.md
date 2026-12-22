# PadLink

## Get the APK
1. Unzip, then upload everything to a new GitHub repository, including the hidden `.github` folder
   (GitHub Desktop or `git push` is safest).
2. Open the **Actions** tab, wait for **Build APK** to finish.
3. Download **PadLink-apk** from the run page, unzip it and install the APK on your phone.

## Set up Unity
1. Copy both files from `unity/` into `Assets/Scripts`.
2. Add an empty GameObject with **MobileInput**.
3. On your player add **CharacterController** and **PlayerController**. Put an empty "CameraPivot"
   child at head height, place the camera under it, and drag the pivot into the script.
4. Press Play. The IP and PIN appear in the top-left corner.
5. Allow Unity through Windows Firewall (private networks).

## Connect
Phone and PC on the same Wi-Fi. Open the app, type the IP and PIN, tap Connect.

L3 (hold) sprints, R3 toggles crouch, Cross jumps. L3 and R3 are separate buttons.
The connection is unencrypted: use it only on a Wi-Fi you trust.

## Any PC game, web game or app (Windows)
1. Install Python 3 from python.org.
2. Double-click `pc/run.bat`. Accept the ViGEmBus driver installer if it appears.
3. Choose 1 (gamepad) or 2 (keyboard and mouse), then enter the IP and PIN in the phone app.

Keyboard mode: left stick = WASD, right stick = mouse, R2 = left click, L2 = right click.
Edit `KEYS` in `pc/padlink_pc.py` to change buttons.
Don't run this together with Unity's MobileInput: both use port 8080.
