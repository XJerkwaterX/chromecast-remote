# Chromecast Remote

Control a Chromecast without the Google Home app.

## Phone remote (Android)

Open the GitHub Pages link for this repo in **Chrome on Android**, on the same Wi-Fi as the Chromecast. Tap **Connect to Chromecast**, pick the device, and you get play/pause, skip, seek, volume, mute, stop, and a box to cast a direct media link (.mp4, .mp3, .webm, .m3u8).

Tip: in Chrome's menu, choose **Add to Home screen** so it opens like an app.

It uses Google's Cast toolkit for web pages, which only works in Chrome (not Samsung Internet, Firefox, or iPhone browsers) and only from an https address.

## PC remote (Windows)

See [pc/README.md](pc/README.md). A small Python app that finds the Chromecast on your network and gives you a remote in the browser.

## Security

- The phone page has no server and no login. It runs only in your browser and only talks to Chromecasts on your own Wi-Fi.
- It may only load its own files and Google's Cast script (a Content Security Policy enforces this).
- It depends on Google's Cast script and on this GitHub account. Keep two-factor authentication on for the account.
- The Chromecast itself has no password on your Wi-Fi. That is how Cast works.

## Limits

- Casts direct media links only, not web pages like YouTube or Netflix.
- Can't change Chromecast settings (Wi-Fi, name, reset).
