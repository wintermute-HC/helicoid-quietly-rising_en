# words → Claude proposes the "sequence of rotations" of five tiers → the preview is drawn and shown to Claude → Claude looks and revises, repeated
# (The tower axis is kept vertical. Overhangs and tilts do not suit the work's aesthetics and are not used: the artist's decision, 9/29)
import os as _os, sys as _sys; _R = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # import path after splitting into folders (sim/learning/compose/film/archive)
_sys.path[1:1] = [_p for _p in (_os.path.join(_R, _d) for _d in ("sim", "learning", "compose", "film", "archive")) if _p not in _sys.path]
import os, re, json
from verify import check
from preview import render, png_b64
MODEL = os.environ.get("COMPOSER_MODEL", "claude-opus-5-5")
# The prompt below is the one used for the work and is kept in Japanese. English translation, for reference:
#   You are a sculptor's collaborator and design the "composition" of a five-tier marble tower that a robot stacks.
#   The work: instead of a pedestal, a white marble ring is laid on the ground, and at its centre five 50 mm cubes are stacked
#   vertically. Colours from the bottom are fixed: black, white, black, white, black.
#   The robot carries the stones from outside the ring one by one and stacks them as you compose. The tower axis is always
#   vertical; stones are never offset or tilted.
#   You decide only the rotation of each tier:
#     rel_deg: for tier 1 the orientation relative to the main camera (degrees, -45 to 45); from tier 2 on, "the rotation
#     relative to the tier just below" (-45 to 45). A cube repeats its shape every 90°, so ±45° is the maximum twist;
#     0° aligns the faces with the tier below.
#   Idea of the work: the circle encloses nothing; it only distinguishes inside from outside. The tower rises while turning
#   little by little, inscribing the difference between itself and its environment.
#   Approach: translate the meaning and feeling of the given words into a sequence of rotations (rhythm, acceleration,
#   reversal, stillness).
#   After every proposal, two preview images of that composition come back (left: the main camera filming the work, obliquely
#   from above; right: low from the side). Always look at the images, critique for yourself whether the words appear as form,
#   and revise if they do not. When you are satisfied by looking, add "final": true.
#   Return only the following JSON, enclosed in ```json ```:
#   {"title": short title, "concept": how the words were translated into the rotations (2–3 sentences),
#    "critique": self-critique after seeing the previous preview (may be empty the first time),
#    "levels": [{"rel_deg": 0}, {"rel_deg": 18}, ... 5 tiers], "final": false}
SYSTEM = """あなたは彫刻家の協働者として、ロボットが積む5段の大理石の塔の「構成」を設計します。
作品: 台座の代わりに白大理石の円環を地に置き、その中央に一辺50mmの立方体を5個、垂直に積む。色は下から 黒・白・黒・白・黒 で固定。
ロボットは円環の外にある石を1個ずつ運び込み、あなたの構成どおりに積む。塔の軸は常に垂直で、石をずらしたり傾けたりはしない。
あなたが決めるのは各段の回転だけ:
  rel_deg: 1段目は主カメラに対する向き(度、-45〜45)、2段目以降は「すぐ下の段に対する回転角」(-45〜45)
  立方体は90°ごとに同じ形になるので、±45°が最大のねじれ。0°は下の段と面がそろう。
作品の思想: 円は何も閉ざさず、内と外を区別するだけ。塔はわずかずつ向きを変えながら立ち上がり、自らと環境との差異を刻む。
方針: 与えられた言葉の意味と情感を、回転の並び(リズム・加速・反転・静止)に翻訳すること。
提案のたびに、その構成の完成予想図が2枚返ってくる(左: 作品を撮る主カメラ=斜め上から、右: 低い横から)。
必ず画像を見て、言葉が形として立ち現れているかを自分で批評し、足りなければ修正すること。見て納得できたら "final": true を付ける。
出力は次のJSONだけを ```json ``` で囲んで返す:
{"title": "短い作品名", "concept": "言葉をどう回転の並びに翻訳したか(2〜3文)", "critique": "前の予想図を見ての自己批評(初回は空でよい)",
 "levels": [{"rel_deg": 0}, {"rel_deg": 18}, ... 5段], "final": false}"""
def _parse(text):
    m = re.search(r"```json\s*(\{.*?\})\s*```", text, re.S) or re.search(r"(\{.*\})", text, re.S)
    d = json.loads(m.group(1)); lv = d["levels"]; assert len(lv) == 5, "not 5 tiers"
    d["levels"] = [dict(color=c, rel_deg=max(-45.0, min(45.0, float(l["rel_deg"]))), dx_mm=0.0, dy_mm=0.0) for l, c in zip(lv, "BWBWB")]
    return d
def claude_propose(messages):
    import anthropic
    r = anthropic.Anthropic().messages.create(model=MODEL, max_tokens=8000, system=SYSTEM, messages=messages)
    return "".join(b.text for b in r.content if b.type == "text")      # take only the text, without thinking blocks
def compose(words, propose=claude_propose, max_iter=5, log_path=None, img_dir=None):
    msgs = [{"role": "user", "content": f"言葉: 「{words}」\nこの言葉から5段の回転の並びを提案してください。"}]; trace = []
    for it in range(1, max_iter + 1):
        text = propose(msgs); msgs.append({"role": "assistant", "content": text})
        try: d = _parse(text)
        except Exception as e:
            msgs.append({"role": "user", "content": f"JSONを読み取れませんでした({e})。形式どおりに出し直してください。"}); continue
        v = check(d["levels"], 0.0)                       # vertical stacking, so only a safety check (no collision with the ring, does not fall)
        img = render(d["levels"])
        if img_dir:
            from PIL import Image; os.makedirs(img_dir, exist_ok=True); Image.fromarray(img).save(f"{img_dir}/iter{it:02d}.png")
        trace.append(dict(iter=it, title=d.get("title"), concept=d.get("concept"), critique=d.get("critique"),
                          rel_deg=[l["rel_deg"] for l in d["levels"]], final=d.get("final", False), physics_ok=v["ok"]))
        print(f"[{it}] {d.get('title')} | rotations {[round(l['rel_deg']) for l in d['levels']]} | physics {'OK' if v['ok'] else 'NG'} | final={d.get('final', False)}", flush=True)
        if d.get("critique"): print("    self-critique:", d["critique"], flush=True)
        if log_path: json.dump(dict(words=words, model=MODEL, trace=trace), open(log_path, "w"), ensure_ascii=False, indent=1)
        if d.get("final") and v["ok"]: return d, trace
        msgs.append({"role": "user", "content": [
            {"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": png_b64(img)}},
            {"type": "text", "text": ("この構成の完成予想図です(左: 主カメラ、右: 低い横から)。" if v["ok"] else "物理的に立たない構成でした。") +
             "言葉と照らして批評し、修正案を出すか、納得できれば同じ構成に final: true を付けて返してください。"}]})
    return (trace and dict(levels=[dict(color=c, rel_deg=r, dx_mm=0.0, dy_mm=0.0) for c, r in zip("BWBWB", trace[-1]["rel_deg"])],
                           title=trace[-1]["title"], concept=trace[-1]["concept"])), trace
