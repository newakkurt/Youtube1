"""
Instagram Reels yayıncı — Meta Graph API (Instagram Business/Creator hesabı gerektirir).
- IT, Network, Siber Güvenlik, Yapay Zeka ve Uzay/Havacılık Odaklı Otomasyon.
Akış: videoyu IG biçimine çevir -> geçici host'a yükle -> Reels container -> işle -> yayınla.
+ Requests tabanlı doğrudan Instagram Otomatik Takip Modülü (Tarayıcısız / %100 Bulut Uyumlu)
Gerekli env: IG_USER_ID, IG_ACCESS_TOKEN, IG_USERNAME, IG_PASSWORD
"""
import os
import re
import subprocess
import time
import random
import requests
import json
import config

# Reels paylaşımı için doğru endpoint Facebook Graph API'dir
API = "https://graph.instagram.com/v21.0"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"

# Teknoloji, Network, Siber Güvenlik, Yapay Zeka ve Uzay/Havacılık odaklı sabit hashtag setleri
TECH_HASHTAGS = "\n\n#InformationTechnology #Networking #CyberSecurity #ArtificialIntelligence #SpaceAndAviation #TechInnovation #NetworkEngineering #DevOps #TechReels"


def _get_env():
    user_id = os.environ.get("IG_USER_ID")
    token = os.environ.get("IG_ACCESS_TOKEN")
    if not user_id or not token:
        raise ValueError("IG_USER_ID veya IG_ACCESS_TOKEN ortam değişkeni eksik!")
    return user_id, token


def _check(resp, step, token):
    """Hata olursa Instagram'ın asıl cevabını (token'sız) mesaja koy."""
    if resp.ok:
        return resp
    body = resp.text.replace(token, "***")[:350]
    raise RuntimeError(f"[{step}] HTTP {resp.status_code}: {body}")


def _ffmpeg() -> str:
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return "ffmpeg"


def make_ig_compatible(src: str) -> str:
    """H.264 + yuv420p + 30fps + AAC 48k stereo + faststart. Ses yoksa sessiz ses ekler."""
    if not os.path.exists(src):
        raise FileNotFoundError(f"Video dosyası bulunamadı: {src}")

    ff = _ffmpeg()
    dst = os.path.splitext(src)[0] + "_ig.mp4"

    probe = subprocess.run([ff, "-hide_banner", "-i", src], capture_output=True, text=True)
    has_audio = bool(re.search(r"Stream #\d+:\d+.*Audio:", probe.stderr))

    cmd = [ff, "-y", "-hide_banner", "-loglevel", "error", "-i", src]
    if not has_audio:
        cmd += ["-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=48000"]
    cmd += [
        "-map", "0:v:0",
        "-map", "0:a:0" if has_audio else "1:a:0",
        "-c:v", "libx264", "-profile:v", "high", "-pix_fmt", "yuv420p",
        "-r", "30", "-preset", "veryfast", "-crf", "23",
        "-c:a", "aac", "-ar", "48000", "-ac", "2", "-b:a", "128k",
        "-movflags", "+faststart",
        "-shortest",
        dst,
    ]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0 or not os.path.exists(dst) or os.path.getsize(dst) == 0:
        raise RuntimeError(f"[ffmpeg] {r.stderr[-300:]}")
    return dst


# ---------- Geçici host'lar (doğrudan mp4 linki verenler) ----------

def _host_litterbox(path: str) -> str:
    with open(path, "rb") as f:
        r = requests.post(
            "https://litterbox.catbox.moe/resources/internals/api.php",
            data={"reqtype": "fileupload", "time": "24h"},
            files={"fileToUpload": (os.path.basename(path), f, "video/mp4")},
            headers={"User-Agent": UA}, timeout=300,
        )
    r.raise_for_status()
    return r.text.strip()


def _host_uguu(path: str) -> str:
    with open(path, "rb") as f:
        r = requests.post(
            "https://uguu.se/upload",
            files={"files[]": (os.path.basename(path), f, "video/mp4")},
            headers={"User-Agent": UA}, timeout=300,
        )
    r.raise_for_status()
    try:
        return r.json()["files"][0]["url"]
    except Exception:
        return r.text.strip()


def _host_0x0(path: str) -> str:
    with open(path, "rb") as f:
        r = requests.post(
            "https://0x0.st",
            files={"file": (os.path.basename(path), f, "video/mp4")},
            data={"expires": "24"},
            headers={"User-Agent": "curl/8.5.0"}, timeout=300,
        )
    r.raise_for_status()
    return r.text.strip()


def _host_catbox(path: str) -> str:
    with open(path, "rb") as f:
        r = requests.post(
            "https://catbox.moe/user/api.php",
            data={"reqtype": "fileupload"},
            files={"fileToUpload": (os.path.basename(path), f, "video/mp4")},
            headers={"User-Agent": UA}, timeout=300,
        )
    r.raise_for_status()
    return r.text.strip()


def _host_tmpfiles(path: str) -> str:
    with open(path, "rb") as f:
        r = requests.post(
            "https://tmpfiles.org/api/v1/upload",
            files={"file": (os.path.basename(path), f, "video/mp4")},
            headers={"User-Agent": UA}, timeout=300,
        )
    r.raise_for_status()
    page = r.json()["data"]["url"]
    # API sayfa linki döndürür; doğrudan indirme linki /dl/ altındadır.
    direct = re.sub(r"^https?://tmpfiles\.org/(?:dl/)?", "https://tmpfiles.org/dl/", page)
    if not _is_direct_mp4(direct):
        return direct
    # /dl/ HTML döndürürse sayfadaki gerçek indirme linkini ayıkla.
    html = requests.get(direct, headers={"User-Agent": UA}, timeout=30).text
    found = re.search(r'href="((?:https?://tmpfiles\.org)?/dl/[^"]+)"', html)
    if not found:
        return direct
    link = found.group(1)
    return link if link.startswith("http") else "https://tmpfiles.org" + link


def _host_tmpfilelink(path: str) -> str:
    with open(path, "rb") as f:
        r = requests.post(
            "https://tmpfile.link/api/upload",
            files={"file": (os.path.basename(path), f, "video/mp4")},
            headers={"User-Agent": UA}, timeout=300,
        )
    r.raise_for_status()
    return r.json()["downloadLink"]


def _host_x0at(path: str) -> str:
    with open(path, "rb") as f:
        r = requests.post(
            "https://x0.at",
            files={"file": (os.path.basename(path), f, "video/mp4")},
            headers={"User-Agent": "curl/8.5.0"}, timeout=300,
        )
    r.raise_for_status()
    return r.text.strip()


HOSTS = (_host_tmpfiles, _host_tmpfilelink, _host_x0at, _host_litterbox, _host_uguu, _host_0x0, _host_catbox)


def _is_direct_mp4(url: str) -> str:
    """Linkten ilk baytları çek: MP4 imzası ('ftyp') varsa doğrudan video demektir."""
    try:
        r = requests.get(url, stream=True, timeout=30, allow_redirects=True,
                         headers={"User-Agent": UA, "Range": "bytes=0-63"})
        head = next(r.iter_content(64), b"")
        ctype = r.headers.get("Content-Type", "?")
        status = r.status_code
        r.close()
        if status not in (200, 206):
            return f"HTTP {status}"
        if b"ftyp" not in head[:16]:
            return f"video değil ({ctype})"
        return ""
    except Exception as e:
        return f"erişilemedi: {str(e)[:60]}"


def upload_public(path: str):
    """İlk doğrulanmış doğrudan-MP4 linkini döndür: (url, host_adı)."""
    notes = []
    for fn in HOSTS:
        name = fn.__name__.replace("_host_", "")
        try:
            url = fn(path)
        except Exception as e:
            notes.append(f"{name}: yükleme hatası {str(e)[:60]}")
            continue
        if not url.startswith("http"):
            notes.append(f"{name}: beklenmedik cevap {url[:50]}")
            continue
        why = _is_direct_mp4(url)
        if not why:
            return url, name
        notes.append(f"{name}: {why}")
    raise RuntimeError("Hiçbir host uygun değil -> " + " | ".join(notes))


def test_hosts() -> int:
    """Paylaşım yapmadan her geçici host'u küçük bir test videosuyla dener; çalışan sayısını döndürür."""
    sample = "hosttest.mp4"
    subprocess.run([_ffmpeg(), "-y", "-loglevel", "error", "-f", "lavfi", "-i",
                    "testsrc=size=320x568:rate=30:duration=3", "-pix_fmt", "yuv420p", sample], check=True)
    working = 0
    for fn in HOSTS:
        name = fn.__name__.replace("_host_", "")
        try:
            url = fn(sample)
            why = _is_direct_mp4(url) if url.startswith("http") else f"beklenmedik cevap {url[:50]}"
        except Exception as e:
            why = f"yükleme hatası {str(e)[:150]}"
        print(f"HOSTTEST {name}: {why or 'OK'}", flush=True)
        working += not why
    return working


def publish_reel(video_path: str, caption: str, timeout_s: int = 420) -> str:
    ig_user_id, token = _get_env()

    ig_path = make_ig_compatible(video_path)
    video_url, host = upload_public(ig_path)

    # Açıklamaya otomatik olarak teknoloji, siber güvenlik, AI ve uzay/havacılık etiketlerini ekleyelim
    full_caption = caption.strip() + TECH_HASHTAGS

    r = requests.post(
        f"{API}/{ig_user_id}/media",
        data={
            "media_type": "REELS",
            "video_url": video_url,
            "caption": full_caption[:2200],
            "access_token": token,
        },
        timeout=60,
    )
    _check(r, "container", token)
    container_id = r.json()["id"]

    deadline = time.time() + timeout_s
    while time.time() < deadline:
        sr = requests.get(
            f"{API}/{container_id}",
            params={"fields": "status_code,status", "access_token": token},
            timeout=30,
        )
        _check(sr, "status", token)
        s = sr.json()
        code = s.get("status_code")
        if code == "FINISHED":
            break
        if code in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"[processing] {s} | host={host}")
        time.sleep(6)
    else:
        raise TimeoutError("IG video işleme zaman aşımı")

    p = requests.post(
        f"{API}/{ig_user_id}/media_publish",
        data={"creation_id": container_id, "access_token": token},
        timeout=60,
    )
    _check(p, "publish", token)
    return p.json()["id"]


def refresh_token() -> str:
    _, token = _get_env()
    r = requests.get(
        f"{API}/oauth/access_token",
        params={
            "grant_type": "fb_exchange_token",
            "client_id": os.environ.get("FB_APP_ID"),
            "client_secret": os.environ.get("FB_APP_SECRET"),
            "fb_exchange_token": token
        },
        timeout=30,
    )
    _check(r, "refresh", token)
    return r.json()["access_token"]


# ---------- Güvenli takip politikası ----------

def run_follow_bot():
    """Instagram Graph API keyfi hesapları takipten çıkarma/takip etme işlemlerini sunmaz.

    Eski sürüm, kullanıcı adı/şifreyle özel web uç noktalarına giriş yapıyordu.
    Bu yöntem kaldırıldı; Reels yayınlama işlevi bundan etkilenmez.
    """
    print(
        "🛡️ Instagram otomatik takip/temizlik devre dışı. "
        "Resmî Instagram API bu hesaplar arası follow/unfollow işlemlerini desteklemez. "
        "Özel web uç noktaları veya şifreyle otomasyon kullanılmayacak."
    )
