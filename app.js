'use strict';
const $ = id => document.getElementById(id);
const msg = (t, err) => { $('msg').textContent = t || ''; $('msg').className = err ? 'err' : ''; };
const fmt = s => { if (!isFinite(s) || s < 0) s = 0; s = Math.floor(s); const h = Math.floor(s/3600), m = Math.floor(s%3600/60), x = String(s%60).padStart(2,'0'); return h ? `${h}:${String(m).padStart(2,'0')}:${x}` : `${m}:${x}`; };

function guessType(url) {
  const p = url.split('?')[0].split('#')[0].toLowerCase();
  const map = {'.m3u8':'application/x-mpegURL','.mpd':'application/dash+xml','.mp4':'video/mp4','.m4v':'video/mp4','.webm':'video/webm',
    '.mkv':'video/x-matroska','.mp3':'audio/mpeg','.m4a':'audio/mp4','.aac':'audio/aac','.ogg':'audio/ogg','.flac':'audio/flac','.wav':'audio/wav',
    '.jpg':'image/jpeg','.jpeg':'image/jpeg','.png':'image/png','.gif':'image/gif','.webp':'image/webp'};
  for (const ext in map) if (p.endsWith(ext)) return map[ext];
  return 'video/mp4';
}

let ctx, player, ctrl, seeking = false, changingVol = false;

// No Cast support at all (e.g. iPhone, Firefox, or http:// page).
const notAvailable = () => { $('state').textContent = 'Cast is not available in this browser.'; $('help').classList.remove('hidden'); };
const loadTimer = setTimeout(() => { if (!ctx) notAvailable(); }, 8000);
if (!window.isSecureContext) notAvailable();

window.__onGCastApiAvailable = function (isAvailable) {
  clearTimeout(loadTimer);
  if (!isAvailable) { notAvailable(); return; }
  ctx = cast.framework.CastContext.getInstance();
  ctx.setOptions({
    receiverApplicationId: chrome.cast.media.DEFAULT_MEDIA_RECEIVER_APP_ID,
    autoJoinPolicy: chrome.cast.AutoJoinPolicy.ORIGIN_SCOPED,
    resumeSavedSession: true
  });
  player = new cast.framework.RemotePlayer();
  ctrl = new cast.framework.RemotePlayerController(player);
  ctx.addEventListener(cast.framework.CastContextEventType.CAST_STATE_CHANGED, renderConnection);
  ctrl.addEventListener(cast.framework.RemotePlayerEventType.ANY_CHANGE, renderPlayer);
  renderConnection();
  renderPlayer();
};

function renderConnection() {
  const s = ctx.getCastState(), S = cast.framework.CastState;
  const session = ctx.getCurrentSession();
  const connected = s === S.CONNECTED;
  $('connect').disabled = s === S.NO_DEVICES_AVAILABLE || s === S.CONNECTING;
  $('connect').classList.toggle('hidden', connected);
  $('playerCard').classList.toggle('hidden', !connected);
  $('castCard').classList.toggle('hidden', !connected);
  $('device').textContent = connected && session ? session.getCastDevice().friendlyName : 'Not connected';
  $('state').textContent = {
    [S.NO_DEVICES_AVAILABLE]: 'Looking for Chromecasts on your Wi-Fi...',
    [S.NOT_CONNECTED]: 'Chromecast found. Tap Connect.',
    [S.CONNECTING]: 'Connecting...',
    [S.CONNECTED]: 'Connected'
  }[s] || s;
}

function renderPlayer() {
  if (!player) return;
  const info = player.mediaInfo;
  $('title').textContent = info ? ((info.metadata && info.metadata.title) || info.contentId.split('/').pop().split('?')[0] || 'Playing') : (player.displayStatus || 'Nothing playing');
  $('playPause').textContent = player.isPaused || !info ? '\u25B6 Play' : '\u275A\u275A Pause';
  ['playPause','back','fwd','stop','seek'].forEach(id => $(id).disabled = !info);
  if (!seeking) {
    $('seek').max = Math.max(1, Math.floor(player.duration || 0));
    $('seek').value = Math.floor(player.currentTime || 0);
    $('cur').textContent = fmt(player.currentTime);
  }
  $('dur').textContent = player.duration ? fmt(player.duration) : (info ? 'live' : '0:00');
  if (!changingVol) {
    const v = Math.round((player.volumeLevel || 0) * 100);
    $('vol').value = v; $('volTxt').textContent = v + '%';
  }
  $('mute').textContent = player.isMuted ? 'Unmute' : 'Mute';
}

$('connect').onclick = () => ctx.requestSession().catch(e => { if (e !== 'cancel') msg('Could not connect: ' + e, true); });
$('disconnect').onclick = () => ctx.endCurrentSession(true);
$('playPause').onclick = () => ctrl.playOrPause();
$('stop').onclick = () => ctrl.stop();
$('mute').onclick = () => ctrl.muteOrUnmute();
const jump = d => { player.currentTime = Math.max(0, Math.min((player.duration || Infinity), player.currentTime + d)); ctrl.seek(); };
$('back').onclick = () => jump(-10);
$('fwd').onclick = () => jump(10);

$('seek').oninput = e => { seeking = true; $('cur').textContent = fmt(+e.target.value); };
$('seek').onchange = e => { player.currentTime = +e.target.value; ctrl.seek(); seeking = false; };
let volTimer = null;
const sendVol = () => { volTimer = null; player.volumeLevel = $('vol').value / 100; ctrl.setVolumeLevel(); };
$('vol').oninput = e => { changingVol = true; $('volTxt').textContent = e.target.value + '%'; if (!volTimer) volTimer = setTimeout(sendVol, 200); };
$('vol').onchange = () => { clearTimeout(volTimer); sendVol(); changingVol = false; };

$('castBtn').onclick = async () => {
  const url = $('url').value.trim();
  if (!/^https?:\/\//i.test(url)) { msg('Paste a link that starts with http:// or https://', true); return; }
  const session = ctx.getCurrentSession();
  if (!session) { msg('Connect to the Chromecast first.', true); return; }
  const media = new chrome.cast.media.MediaInfo(url, guessType(url));
  media.metadata = new chrome.cast.media.GenericMediaMetadata();
  media.metadata.title = $('mediaTitle').value.trim() || url.split('/').pop().split('?')[0];
  const req = new chrome.cast.media.LoadRequest(media);
  req.autoplay = true;
  msg('Starting...');
  try { await session.loadMedia(req); msg(''); localStorage.setItem('lastUrl', url); }
  catch (e) { msg('The TV could not play that link (' + e + '). It may not be a direct media file.', true); }
};
$('url').value = localStorage.getItem('lastUrl') || '';
