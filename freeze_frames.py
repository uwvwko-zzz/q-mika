"""Prepare the portable animation bank from the original transparent clips."""

import zipfile, json, hashlib
import numpy as np
import sys
from pet import ROOT, LABELS, decode, G, C
sys.excepthook = sys.__excepthook__

with zipfile.ZipFile("Mika.tmp", "w") as z:
    seen = set()
    for key in LABELS:
        seq = []
        previous = None
        for frame in decode(key, raw=True):
            raw = frame.constBits().asstring(frame.byteCount())
            pixels = np.frombuffer(raw, dtype=np.uint8)
            # Suppress VP9 noise during holds. Keep any visible contour change.
            if previous is not None:
                delta = np.abs(pixels.astype(np.int16) - previous)
                if delta.max() < 36 and delta.mean() < 0.15:
                    seq.append(seq[-1])
                    continue
            previous = pixels
            h = hashlib.sha256(raw).hexdigest()
            seq.append(h)
            if h in seen:
                continue
            seen.add(h)
            buf = C.QBuffer()
            buf.open(C.QIODevice.WriteOnly)
            if not frame.save(buf, "WEBP", 94):
                raise RuntimeError("Qt WebP encoder unavailable")
            z.writestr(h, bytes(buf.data()))
        z.writestr(key + ".json", json.dumps(seq))
    print(len(seen), "unique frames")
(ROOT / "Mika.tmp").replace(ROOT / "Mika-v12.dat")
