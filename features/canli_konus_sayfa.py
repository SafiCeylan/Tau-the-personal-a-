# -*- coding: utf-8 -*-
"""
Canlı Konuş telefon sayfası (features/canli_konus.py sunar).

Python modülü olarak duruyor çünkü exe paketine (PyInstaller) ayrı bir .html
dosyası eklemek ULTRON.spec'te ayrıca `datas` satırı ister; unutulursa sayfa
yalnız exe'de 404 verir. Modül olarak her ortamda aynı yoldan gelir.

Sayfa dışarıdan hiçbir şey yüklemez (CSP: default-src 'self').

DİNLEME SENİN ELİNDE (2 Kas, kullanıcı: "sürekli dinleme döngüsünde, ben
istediğim zaman dinlemeye geçsin")
  • Varsayılan DOKUN-KONUŞ: küreye dokun → bir cümle dinler → cevap → "hazır"
    durumunda BEKLER. Hazırken mikrofon açık kalır (her seferinde izin
    sorulmasın) ama ses İŞLENMEZ ve hiçbir şey gönderilmez.
  • Dinlerken dokun → vazgeç; konuşurken dokun → sessizliği beklemeden gönder;
    Ultron konuşurken dokun → sustur ve dinle. 10 sn ses gelmezse hazıra döner.
  • "Sürekli dinle" seçeneği eski döngü: cevaptan sonra kendiliğinden dinler,
    sesle söz kesme yalnız bu kipte. Seçim localStorage'da.

SES AKIŞI
  • Mikrofon AudioContext + ScriptProcessor ile okunur; her ~40 ms'lik
    parçanın enerjisi (RMS) ortam gürültüsüyle kıyaslanır (basit VAD).
  • Konuşma başlayınca önceki ~300 ms de alınır (ilk hece kesilmesin);
    ~0,9 sn sessizlik cümleyi bitirir. 16 kHz / 16 bit PCM'e indirilip
    POST /api/konus ile gönderilir.
  • Cevap sesi AudioContext ile çalınır (iOS'ta <audio> ikinci kez dokunuş
    ister; aynı bağlam dokunuşla bir kez açıldıktan sonra serbest).
  • SÖZ KESME: Ultron konuşurken daha YÜKSEK eşikte ve 300 ms süren ses
    gelirse çalma durur, yeni cümle kaydedilir. Hoparlörden kendi sesini
    duyup kendini kesmesin diye eşik yüksek; kulaklıkla en iyisi. Kapatılabilir.
"""

SAYFA = r'''<!doctype html>
<html lang="tr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="theme-color" content="#0b0306">
<title>ULTRON · Canlı Konuş</title>
<style>
  :root { --kirmizi:#ff1a26; --acik:#ff4d58; --zemin:#0b0306; --kart:#1a070b; --yazi:#f4ecec; --soluk:#a68a8d; }
  * { box-sizing:border-box; }
  html,body { margin:0; background:var(--zemin); color:var(--yazi);
    font:16px/1.45 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif; }
  main { max-width:560px; margin:0 auto; padding:16px 16px 28px; min-height:100dvh;
    display:flex; flex-direction:column; gap:14px; }
  header { display:flex; align-items:baseline; justify-content:space-between; }
  h1 { font-size:15px; letter-spacing:3px; margin:0; color:var(--acik); }
  #baglanti { font-size:12px; color:var(--soluk); }
  #kure { align-self:center; width:170px; height:170px; border-radius:50%; margin:10px 0 2px;
    border:2px solid rgba(255,26,38,.45); background:radial-gradient(circle at 50% 45%, #3a0a10, #12040a 70%);
    color:var(--yazi); font-size:15px; font-weight:600; cursor:pointer; transition:box-shadow .15s, border-color .15s;
    -webkit-tap-highlight-color:transparent; }
  #kure[data-durum="hazir"] { border-color:rgba(255,77,88,.75); }
  #kure[data-durum="dinliyor"] { border-color:var(--kirmizi); box-shadow:0 0 0 6px rgba(255,26,38,.12); }
  #kure[data-durum="konusuyor"] { border-color:#fff; box-shadow:0 0 calc(10px + var(--seviye,0) * 60px) rgba(255,77,88,.8); }
  #kure[data-durum="dusunuyor"] { border-color:var(--acik); animation:nabiz 1s ease-in-out infinite; }
  #kure[data-durum="cevapliyor"] { border-color:#ffb3b8; box-shadow:0 0 30px rgba(255,26,38,.45); }
  @keyframes nabiz { 50% { box-shadow:0 0 0 12px rgba(255,26,38,.08); } }
  #durum { text-align:center; color:var(--soluk); min-height:1.4em; }
  #kayit { flex:1; display:flex; flex-direction:column; gap:8px; overflow-y:auto; }
  .balon { padding:9px 12px; border-radius:12px; max-width:88%; white-space:pre-wrap; word-wrap:break-word; }
  .sen { align-self:flex-end; background:#2a1216; }
  .ultron { align-self:flex-start; background:var(--kart); border:1px solid rgba(255,26,38,.25); }
  .not { font-size:13px; color:var(--soluk); font-style:italic; margin-top:4px; }
  .hata { align-self:center; color:#ffb3b8; font-size:14px; text-align:center; }
  form { display:flex; gap:8px; }
  input[type=text] { flex:1; min-width:0; padding:10px 12px; border-radius:10px; border:1px solid #3a1a1e;
    background:#140509; color:var(--yazi); font-size:16px; }
  button.kucuk { padding:10px 14px; border-radius:10px; border:1px solid #3a1a1e; background:#22080d;
    color:var(--yazi); font-size:15px; }
  .alt { display:flex; justify-content:space-between; align-items:center; gap:10px; font-size:14px; color:var(--soluk); }
  label { display:flex; gap:6px; align-items:center; }
  label[hidden] { display:none; }
  .secenek { display:flex; flex-direction:column; gap:6px; }
</style>
</head>
<body>
<main>
  <header><h1>ULTRON · CANLI KONUŞ</h1><span id="baglanti"></span></header>
  <button id="kure" data-durum="kapali" type="button">Konuşmaya<br>başla</button>
  <div id="durum">Başlamak için dokun</div>
  <section id="kayit" aria-live="polite"></section>
  <form id="yazForm" autocomplete="off">
    <input id="yazi" type="text" placeholder="Ya da yaz…" enterkeyhint="send">
    <button class="kucuk" type="submit">Gönder</button>
  </form>
  <div class="alt">
    <div class="secenek">
      <label><input id="surekli" type="checkbox"> Sürekli dinle</label>
      <label id="kesmeEtiket" hidden><input id="kesme" type="checkbox" checked> Konuşurken sözünü kesebileyim</label>
    </div>
    <button id="bitir" class="kucuk" type="button" hidden>Bitir</button>
  </div>
</main>
<script>
"use strict";
const HEDEF_HZ = 16000;
const BITIS_MS = 900;            // bu kadar sessizlik cümleyi bitirir
const ASGARI_KONUSMA_MS = 350;   // daha kısası öksürük/tık sayılır
const AZAMI_MS = 28000;          // sunucu sınırı 30 sn
const ON_TAMPON_MS = 300;
const BOSTA_KAPAT_MS = 3 * 60 * 1000;
const DOKUN_BEKLE_MS = 10000;    // dokun-konuş: bu kadar ses gelmezse hazıra dön

const $ = (id) => document.getElementById(id);
const kure = $("kure"), durumEl = $("durum"), kayit = $("kayit");

// ---- Token: adresin #t= parçasından alınır, adres çubuğundan silinir ----
let token = null;
(function () {
  const m = location.hash.match(/[#&]t=([A-Za-z0-9_\-]+)/);
  if (m) {
    token = m[1];
    try { localStorage.setItem("ultron_t", token); } catch (e) {}
    history.replaceState(null, "", location.pathname);
  } else {
    try { token = localStorage.getItem("ultron_t"); } catch (e) {}
  }
  if (!token) uyar("Bağlantı anahtarı yok. Telegram'da /canli yazıp gelen düğmeyle aç.");
})();

let ctx = null, akis = null, isleyici = null, oynatici = null;
let durum = "kapali";
let onTampon = [], tampon = [];
let gurultu = 0.008, konusmaMs = 0, sessizMs = 0, toplamMs = 0, sonSesZamani = 0, dinlemeBas = 0;
let kilit = null;

// ---- Kip: dokun-konuş (varsayılan) ya da sürekli dinle ----
let surekli = false;
try { surekli = localStorage.getItem("ultron_surekli") === "1"; } catch (e) {}
$("surekli").checked = surekli;
$("kesmeEtiket").hidden = !surekli;
$("surekli").addEventListener("change", () => {
  surekli = $("surekli").checked;
  try { localStorage.setItem("ultron_surekli", surekli ? "1" : "0"); } catch (e) {}
  $("kesmeEtiket").hidden = !surekli;
  if (surekli && durum === "hazir") dinle();
  else if (!surekli && durum === "dinliyor") hazir();
  else if (durum !== "kapali") durumYap(durum);          // durum yazısı kipe göre değişsin
});

function durumYap(d, yazi) {
  durum = d;
  kure.dataset.durum = d;
  const etiket = { kapali: "Konuşmaya<br>başla", hazir: "Konuşmak<br>için dokun", dinliyor: "Dinliyorum",
                   konusuyor: "Seni<br>duyuyorum", dusunuyor: "Düşünüyorum", cevapliyor: "Konuşuyorum" }[d];
  kure.innerHTML = etiket;
  const sesleKes = surekli && $("kesme").checked;
  durumEl.textContent = yazi || { kapali: "Başlamak için dokun",
    hazir: "Hazırım — konuşmak için küreye dokun",
    dinliyor: surekli ? "Konuş, bitince kendim anlarım" : "Dinliyorum — bitince sus ya da küreye dokun",
    konusuyor: surekli ? "Dinliyorum…" : "Dinliyorum… (bitince dokun)", dusunuyor: "Ultron düşünüyor…",
    cevapliyor: sesleKes ? "Konuşuyorum — araya girebilirsin" : "Konuşuyorum — susturmak için dokun" }[d];
  $("bitir").hidden = d === "kapali";
}

function balon(sinif, metin, notu) {
  if (!metin) return;
  const b = document.createElement("div");
  b.className = "balon " + sinif;
  b.textContent = metin;
  if (notu) { const n = document.createElement("div"); n.className = "not"; n.textContent = notu; b.appendChild(n); }
  kayit.appendChild(b);
  while (kayit.children.length > 40) kayit.removeChild(kayit.firstChild);
  kayit.scrollTop = kayit.scrollHeight;
}

function uyar(metin) {
  const b = document.createElement("div");
  b.className = "hata";
  b.textContent = metin;
  kayit.appendChild(b);
  kayit.scrollTop = kayit.scrollHeight;
}

// ---- Mikrofon ----
async function baslat() {
  if (!token) { uyar("Bağlantı anahtarı yok. Telegram'da /canli yaz."); return; }
  try {
    ctx = ctx || new (window.AudioContext || window.webkitAudioContext)();
    await ctx.resume();
    akis = await navigator.mediaDevices.getUserMedia({
      audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true, channelCount: 1 } });
  } catch (e) {
    uyar("Mikrofon açılamadı: " + (e && e.message ? e.message : e) +
         ". Sayfa https:// ile açılmalı ve mikrofon izni verilmeli.");
    return;
  }
  const kaynak = ctx.createMediaStreamSource(akis);
  isleyici = ctx.createScriptProcessor(2048, 1, 1);
  const sessiz = ctx.createGain();
  sessiz.gain.value = 0;                       // işlemci çalışsın diye çıkışa bağlı, ama duyulmaz
  kaynak.connect(isleyici); isleyici.connect(sessiz); sessiz.connect(ctx.destination);
  isleyici.onaudioprocess = parcaGeldi;
  try { kilit = await navigator.wakeLock.request("screen"); } catch (e) {}
  sonSesZamani = Date.now();
  dinle();
}

function dinle() {
  tampon = []; konusmaMs = 0; sessizMs = 0; toplamMs = 0;
  dinlemeBas = Date.now();
  durumYap("dinliyor");
}

// Mikrofon açık ama ses İŞLENMEZ, hiçbir şey gönderilmez; dokununca dinler.
function hazir(yazi) {
  tampon = []; onTampon = []; konusmaMs = 0; sessizMs = 0; toplamMs = 0;
  sonSesZamani = Date.now();
  durumYap("hazir", yazi);
}

function bitir(neden) {
  sustur();
  if (isleyici) { isleyici.onaudioprocess = null; try { isleyici.disconnect(); } catch (e) {} isleyici = null; }
  if (akis) { akis.getTracks().forEach((t) => t.stop()); akis = null; }
  if (kilit) { try { kilit.release(); } catch (e) {} kilit = null; }
  durumYap("kapali", neden || "Başlamak için dokun");
}

function parcaGeldi(e) {
  if (durum === "kapali" || durum === "dusunuyor") return;
  if (durum === "hazir") {
    if (Date.now() - sonSesZamani > BOSTA_KAPAT_MS) bitir("Uzun süredir konuşmadın, mikrofonu kapattım.");
    return;
  }
  const x = e.inputBuffer.getChannelData(0);
  let t = 0;
  for (let i = 0; i < x.length; i++) t += x[i] * x[i];
  const rms = Math.sqrt(t / x.length);
  const ms = (x.length / ctx.sampleRate) * 1000;
  const kopya = new Float32Array(x);

  // Ultron konuşurken söz kesme eşiği yüksek: hoparlörden kendi sesini duymasın
  const cevapta = durum === "cevapliyor";
  if (cevapta && !(surekli && $("kesme").checked)) return;   // dokun-konuşta söz kesme dokunuşla
  const esik = cevapta ? Math.max(gurultu * 6, 0.045) : Math.max(gurultu * 3, 0.012);
  const sesVar = rms > esik;

  if (durum === "konusuyor") {
    tampon.push(kopya);
    toplamMs += ms;
    if (sesVar) { sessizMs = 0; konusmaMs += ms; } else { sessizMs += ms; }
    kure.style.setProperty("--seviye", Math.min(1, rms * 8).toFixed(2));
    if (sessizMs >= BITIS_MS || toplamMs >= AZAMI_MS) gonder();
    return;
  }

  // dinliyor / cevapliyor: önceki ~300 ms'yi tut, konuşma başlangıcını bekle
  onTampon.push(kopya);
  let onMs = onTampon.length * ms;
  while (onMs > ON_TAMPON_MS && onTampon.length > 1) { onTampon.shift(); onMs -= ms; }
  if (sesVar) {
    konusmaMs += ms;
    if (konusmaMs >= (cevapta ? 300 : 100)) {
      if (cevapta) sustur();
      tampon = onTampon.slice(); onTampon = [];
      toplamMs = tampon.length * ms; sessizMs = 0;
      durumYap("konusuyor");
    }
  } else {
    konusmaMs = 0;
    if (!cevapta) gurultu = 0.95 * gurultu + 0.05 * rms;     // ortam gürültüsünü öğren
    if (durum === "dinliyor" && !surekli && Date.now() - dinlemeBas > DOKUN_BEKLE_MS)
      hazir("Bir şey duymadım — konuşmak için tekrar dokun.");
    else if (durum === "dinliyor" && Date.now() - sonSesZamani > BOSTA_KAPAT_MS)
      bitir("Uzun süre ses gelmedi, dinlemeyi bıraktım.");
  }
}

function birlestir(parcalar) {
  let n = 0; parcalar.forEach((p) => n += p.length);
  const o = new Float32Array(n); let k = 0;
  parcalar.forEach((p) => { o.set(p, k); k += p.length; });
  return o;
}

function indir(f32, giris) {
  if (giris === HEDEF_HZ) return f32;
  const oran = giris / HEDEF_HZ, n = Math.floor(f32.length / oran), o = new Float32Array(n);
  for (let i = 0; i < n; i++) {
    const bas = Math.floor(i * oran), son = Math.min(Math.floor((i + 1) * oran), f32.length);
    let t = 0; for (let k = bas; k < son; k++) t += f32[k];
    o[i] = t / Math.max(1, son - bas);
  }
  return o;
}

function pcm16(f32) {
  const o = new Int16Array(f32.length);
  for (let i = 0; i < f32.length; i++) {
    const s = Math.max(-1, Math.min(1, f32[i]));
    o[i] = s < 0 ? s * 0x8000 : s * 0x7fff;
  }
  return o;
}

async function gonder() {
  const konusma = konusmaMs, parcalar = tampon;
  tampon = [];
  if (konusma < ASGARI_KONUSMA_MS) { dinle(); return; }
  sonSesZamani = Date.now();
  durumYap("dusunuyor");
  const govde = pcm16(indir(birlestir(parcalar), ctx.sampleRate));
  await istek("/api/konus", govde.buffer,
              { "Content-Type": "application/octet-stream", "X-Ornekleme": String(HEDEF_HZ) });
}

async function istek(yol, govde, basliklar) {
  let cevap;
  try {
    const r = await fetch(yol, { method: "POST", body: govde,
      headers: Object.assign({ "X-Ultron-Token": token }, basliklar) });
    cevap = await r.json().catch(() => ({}));
    if (r.status === 401) { uyar(cevap.hata || "Bağlantının süresi dolmuş."); bitir(); return; }
    if (!r.ok) { uyar(cevap.hata || ("Hata " + r.status)); devam(); return; }
  } catch (e) {
    uyar("Ultron'a ulaşılamadı. Bilgisayar açık ve Tailscale bağlı mı?");
    devam(); return;
  }
  $("baglanti").textContent = "bağlı";
  if (cevap.duydum) balon("sen", cevap.duydum);
  if (cevap.cevap) balon("ultron", cevap.cevap, cevap.not);
  if (cevap.ses) { await cal(cevap.ses, cevap.kapat); return; }
  if (cevap.kapat) { bitir("Görüşürüz."); return; }
  devam();
}

function devam() {
  if (!akis) durumYap("kapali");
  else if (surekli) dinle();
  else hazir();
}

// ---- Çalma ----
async function cal(b64, sonra_kapat) {
  try {
    const ikili = atob(b64), u = new Uint8Array(ikili.length);
    for (let i = 0; i < ikili.length; i++) u[i] = ikili.charCodeAt(i);
    const tamponSes = await ctx.decodeAudioData(u.buffer);
    const src = ctx.createBufferSource();
    src.buffer = tamponSes; src.connect(ctx.destination);
    oynatici = src;
    src.onended = () => {
      if (oynatici !== src) return;          // söz kesildi, yeni kayıt sürüyor
      oynatici = null;
      if (sonra_kapat) bitir("Görüşürüz.");
      else if (durum === "cevapliyor") devam();
    };
    konusmaMs = 0; onTampon = [];
    if (akis) durumYap("cevapliyor"); else durum = "cevapliyor";
    src.start();
  } catch (e) {
    uyar("Ses çalınamadı: " + e);
    devam();
  }
}

function sustur() {
  if (oynatici) { const o = oynatici; oynatici = null; try { o.stop(); } catch (e) {} }
}

// ---- Düğmeler ----
kure.addEventListener("click", () => {
  if (durum === "kapali") baslat();
  else if (durum === "hazir") dinle();
  else if (durum === "dinliyor") hazir();                 // vazgeç
  else if (durum === "konusuyor") gonder();               // bitirdim: sessizliği bekleme
  else if (durum === "cevapliyor") { sustur(); dinle(); }
});
$("bitir").addEventListener("click", () => bitir());
$("yazForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const metin = $("yazi").value.trim();
  if (!metin || !token) return;
  $("yazi").value = "";
  if (!ctx) { try { ctx = new (window.AudioContext || window.webkitAudioContext)(); await ctx.resume(); } catch (er) {} }
  sustur();
  durumYap("dusunuyor");
  await istek("/api/yaz", JSON.stringify({ metin }), { "Content-Type": "application/json" });
});
document.addEventListener("visibilitychange", async () => {
  // Ekran kilidi sekme arka plana gidince tarayıcı tarafından bırakılır
  if (document.visibilityState === "visible" && akis && (!kilit || kilit.released)) {
    try { kilit = await navigator.wakeLock.request("screen"); } catch (e) {}
  }
});
</script>
</body>
</html>
'''
