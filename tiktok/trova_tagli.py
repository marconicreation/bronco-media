#!/usr/bin/env python3
"""Trova l'istante preciso di un cambio scena vicino a un secondo approssimato.
Uso: python3 trova_tagli.py video.mp4 SECONDO [SECONDO...]
Per ogni SECONDO N cerca il salto più grande tra N-1.2 e N+0.2 (30 fotogrammi al secondo)."""
import subprocess, sys
import numpy as np

def frames(path, t0, dur, w=108, h=192):
    cmd = ["ffmpeg", "-v", "error", "-ss", f"{max(t0,0):.3f}", "-i", path, "-t", f"{dur:.3f}",
           "-vf", f"fps=30,scale={w}:{h}", "-f", "rawvideo", "-pix_fmt", "gray", "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    a = np.frombuffer(raw, np.uint8).reshape(-1, h, w).astype(np.int16)
    return a

def taglio(path, n):
    t0 = max(n - 1.2, 0)
    a = frames(path, t0, 1.4)
    d = np.abs(np.diff(a, axis=0)).mean(axis=(1, 2))
    i = int(d.argmax())
    return round(t0 + (i + 1) / 30, 3), float(d[i])

if __name__ == "__main__":
    p = sys.argv[1]
    for s in sys.argv[2:]:
        print(s, *taglio(p, float(s)))
