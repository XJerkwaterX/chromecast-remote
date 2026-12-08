# Chromecast Remote, PC version

A small app that runs on your Windows PC, finds your Chromecast on the home network, and lets you control it from a browser page. It talks to the Chromecast directly, so it does not need Google Home.

## Setup (once)

1. Install Python 3 from https://www.python.org/downloads/ and tick **"Add python.exe to PATH"** in the installer.
2. Put this folder anywhere, for example `Documents\chromecast-remote`.
3. Double-click **start.bat**. The first run installs what it needs (about a minute).
4. If Windows Firewall asks about Python, allow it on **Private networks**. Without this, the Chromecast can't be found.

After that, double-clicking `start.bat` opens the remote in your browser. The app window shows a private link with a secret code in it. Only that link opens the remote, and it changes every time you start the app.

## What it does

- Finds Chromecasts on your Wi-Fi (press **Scan**).
- Play, pause, stop, and close the app running on the TV.
- Volume slider and mute.
- Cast a direct media link (.mp4, .mp3, .webm, .m3u8 and similar) to the TV.

## If your Chromecast isn't found

- Make sure the PC and the Chromecast are on the same Wi-Fi network (not a guest network).
- Look up the Chromecast's IP address in your router's list of devices, then use **Add by IP address** on the page, or start with `start.bat --host 192.168.1.50`.

## Use it from your phone

Run `start.bat --lan` and open the "Phone:" link from the app window on your phone, with your PC's IP address filled in (same Wi-Fi). Without the secret code in that link, the remote can't be used. Phone mode uses plain http, so only use it on your own trusted Wi-Fi.

## Limits of this first version

- It casts direct media links only. Web pages such as a YouTube or Netflix page won't play this way.
- It can't change Chromecast settings (Wi-Fi, name, factory reset). Those still need Google Home or the reset button.

## Security

- The remote only opens with the secret link from the app window. The code is kept in a cookie that other websites can't use or read.
- Requests from other websites and from outside your home network are refused.
- Only http/https media links can be cast, and only private-network IP addresses can be added.
- Library versions are pinned in `requirements.txt`.
- The Chromecast itself has no password: any device on your Wi-Fi can cast to it with any Cast app. That is how Cast works and no app can change it. Keep your Wi-Fi password strong and use a guest network for visitors.
