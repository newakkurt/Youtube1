"""YouTube videosunu Buffer API uzerinden X kanalina da duyurur (interaktif CTA'li)."""
import json
import os

import requests

BUFFER_URL = "https://api.buffer.com"


def _gql(query):
    key = os.getenv("BUFFER_API_KEY", "").strip()
    if not key:
        raise RuntimeError("BUFFER_API_KEY secret eksik")
    r = requests.post(BUFFER_URL, headers={
        "Content-Type": "application/json",
        "Authorization": f"Bearer {key}",
        "User-Agent": "Youtube1Bot/1.0 (+https://github.com/newakkurt/Youtube1)",
    }, json={"query": query}, timeout=30)
    if r.status_code != 200:
        raise RuntimeError(f"Buffer HTTP {r.status_code}: {r.text[:200]}")
    data = r.json()
    if data.get("errors"):
        raise RuntimeError(f"Buffer GraphQL: {str(data['errors'][:1])[:200]}")
    return data["data"]


def _x_channel_id():
    orgs = _gql("query { account { organizations { id } } }")["account"]["organizations"]
    found = []
    for org in orgs:
        q = "query { channels(input: {organizationId: %s}) { id name service } }" % json.dumps(org["id"])
        for ch in _gql(q)["channels"]:
            if str(ch.get("service", "")).lower() in ("twitter", "x"):
                found.append(ch)
    if not found:
        raise RuntimeError("Buffer hesabinda X kanali yok")
    return found[0]["id"]


def post_to_x(text, thread=None):
    """Tek gonderi ya da X thread'i paylasir; post id dondurur."""
    channel = _x_channel_id()
    first = " ".join(str(text or "").split())[:275].strip()
    if thread:
        parts = [first] + [" ".join(str(t or "").split())[:275].strip() for t in thread if t][:3]
        meta = "metadata: { twitter: { thread: [ " + " ".join(
            "{ text: %s }" % json.dumps(p, ensure_ascii=False) for p in parts) + " ] } }"
        mutation = """mutation { createPost(input: { text: %s channelId: %s schedulingType: automatic mode: shareNow %s }) {
          ... on PostActionSuccess { post { id } } ... on MutationError { message } } }""" % (
            json.dumps(first, ensure_ascii=False), json.dumps(channel), meta)
    else:
        mutation = """mutation { createPost(input: { text: %s channelId: %s schedulingType: automatic mode: shareNow }) {
          ... on PostActionSuccess { post { id } } ... on MutationError { message } } }""" % (
            json.dumps(first, ensure_ascii=False), json.dumps(channel))
    res = _gql(mutation)["createPost"]
    if res.get("post"):
        return res["post"]["id"]
    raise RuntimeError("Buffer post hatasi: " + str(res.get("message", res))[:200])


def announce_video(title, url, hook="", question="", source="field"):
    """YouTube videosunu X'te duyurur; hata YouTube akisini bozmaz. Post id veya None dondurur."""
    # X hesabı İslami bilgi sayfasına dönüştürüldü (Ocak 2027): video duyuruları varsayılan
    # olarak kapalıdır. Gerekirse X_POSTING_ENABLED=true ile geri açılabilir.
    if os.getenv("X_POSTING_ENABLED", "false").strip().lower() != "true":
        print("X_POST_SKIPPED: X duyuruları kapatıldı (hesap İslami bilgi sayfasına dönüştürüldü)", flush=True)
        return None
    try:
        tags = "#NetCmd #Cisco #Huawei #Aruba #Shorts" if source == "netcmd" else "#Network #Cybersecurity #Shorts"
        head = " ".join(str(title or "").split())[:90]
        body = " ".join(str(hook or "").split())[:100]
        q = " ".join(str(question or "").split())[:100]

        def compose(b, extra=None):
            parts = [head]
            if b:
                parts += ["", b]
            if q:
                parts += [q]
            parts += [url, tags]
            if extra:
                parts += ["", extra]
            return "\n".join(parts)

        text = compose(body)
        if len(text) > 270:
            text = compose("")
        if len(text) > 280:
            text = (head + "\n" + url + "\n" + tags)[:280]
        tid = post_to_x(text)
        print(f"X_POST_OK: id={tid}", flush=True)
        return tid
    except Exception as exc:
        print(f"X_POST_SKIPPED: {type(exc).__name__}: {str(exc)[:200]}", flush=True)
        return None
