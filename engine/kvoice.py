import re, numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
_k = Kokoro('kok/model.onnx', 'kok/voices.bin')
VOICE, SPEED = 'am_michael', 1.05
def synth(text, path):
    parts = re.findall(r"[^,.?!]+[,.?!]?", text)
    audio, evmap, t, pos = [], {}, 0.0, 0
    sr = 24000
    for p in parts:
        seg = p.strip()
        if not seg: pos += len(p); continue
        s, sr = _k.create(seg, voice=VOICE, speed=SPEED, lang='en-us')
        dur = len(s) / sr
        start = text.index(seg, pos)
        words = [(m.start() + start, m.group()) for m in re.finditer(r"[A-Za-z0-9']+", seg)]
        wts = [len(w) + 1 for _, w in words]; tot = sum(wts); acc = 0
        for (cp, w), wt in zip(words, wts):
            evmap[cp + 1] = t + dur * acc / tot; acc += wt
        audio.append(s); t += dur
        pause = 0.28 if seg[-1] in '.?!' else 0.12 if seg[-1] == ',' else 0.05
        audio.append(np.zeros(int(pause * sr), np.float32)); t += pause
        pos = start + len(seg)
    a = np.concatenate(audio).astype(np.float32)
    sf.write(path, a, sr)
    return len(a) / sr, evmap
