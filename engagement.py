"""YouTube etkilesimi: yeni yorumlara yanit verir, videolara soru yorumu birakir."""
import json

from config import ROOT

STATE = ROOT / "engagement_state.json"


def _load():
    try:
        return json.loads(STATE.read_text(encoding="utf-8"))
    except Exception:
        return {"answered": []}


def _save(st):
    STATE.write_text(json.dumps(st, ensure_ascii=False, indent=1), encoding="utf-8")


def ask_question(video_id, question):
    """Yeni videonun altina izleyiciyi konusturan bir soru yorumu birakir."""
    try:
        import youtube
        cid = youtube.add_comment(video_id, question)
        print(f"YOUTUBE_QUESTION_OK: comment={cid}", flush=True)
        return cid
    except Exception as exc:
        body = getattr(exc, "content", b"")
        if isinstance(body, bytes):
            body = body.decode("utf-8", "replace")
        print(f"YOUTUBE_QUESTION_SKIPPED: {type(exc).__name__}: {str(exc)[:180]} | {str(body)[:600]}", flush=True)
        return None


def reply_to_comments(limit=6):
    """Son videolardaki yanitlanmamis izleyici yorumlarina kisa, yardimci yanit yazar."""
    import script_gen
    import youtube
    import tg
    st = _load()
    answered = set(st.get("answered", []))
    try:
        threads = youtube.recent_comments(answered, limit=limit * 3)
    except Exception as exc:
        body = getattr(exc, "content", b"")
        if isinstance(body, bytes):
            body = body.decode("utf-8", "replace")
        print(f"ENGAGE_FETCH_FAILED: {type(exc).__name__}: {str(exc)[:180]} | {str(body)[:600]}", flush=True)
        return 0
    count = 0
    for c in threads:
        if count >= limit:
            break
        if not c.get("needs_reply"):
            continue
        try:
            reply = script_gen.comment_reply(c.get("text", ""), c.get("video_title", ""))
        except Exception as exc:
            print(f"ENGAGE_REPLY_GEN_FAILED: {str(exc)[:150]}", flush=True)
            break
        if not reply:
            continue
        try:
            youtube.reply_comment(c["comment_id"], reply)
            answered.add(c["comment_id"])
            count += 1
            tg.send(f"💬 YouTube yorumuna yanıt verildi: {c.get('author', '?')} → {c.get('text', '')[:70]}")
        except Exception as exc:
            print(f"ENGAGE_REPLY_POST_FAILED: {type(exc).__name__}: {str(exc)[:180]}", flush=True)
            break
    st["answered"] = list(answered)[-500:]
    _save(st)
    print(f"ENGAGE_REPLIED: {count}", flush=True)
    return count
