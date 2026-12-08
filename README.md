# Chromecast Remote

Control a Chromecast without the Google Home app.

## Phone remote (Android)

Open the GitHub Pages link for this repo in **Chrome on Android**, on the same Wi-Fi as the Chromecast. Tap **Connect to Chromecast**, pick the device, and you get play/pause, skip, seek, volume, mute, stop, and a box to cast a direct media link (.mp4, .mp3, .webm, .m3u8).

Tip: in Chrome's menu, choose **Add to Home screen** so it opens like an app.

It uses Google's Cast toolkit for web pages, which only works in Chrome (not Samsung Internet, Firefox, or iPhone browsers) and only from an https address.

## PC remote (Windows)

See [pc/README.md](pc/README.md). A small Python app that finds the Chromecast on your network and gives you a remote in the browser.

## Limits

- Casts direct media links only, not web pages like YouTube or Netflix.
- Can't change Chromecast settings (Wi-Fi, name, reset).
