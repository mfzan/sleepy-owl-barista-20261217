# Sleepy owl barista pouring a crooked latte-art heart: one fat lobe, one skinny lobe.
import math, os, struct, zlib

S = 2
W = 1024 * S
buf = bytearray(W * W * 3)

def _span(y, x0, x1, col):
    if y < 0 or y >= W:
        return
    x0 = max(0, int(x0)); x1 = min(W - 1, int(x1))
    if x1 < x0:
        return
    i = (y * W + x0) * 3
    buf[i:i + (x1 - x0 + 1) * 3] = bytes(col) * (x1 - x0 + 1)

def rect(x, y, w, h, col):
    for yy in range(int(y * S), int((y + h) * S)):
        _span(yy, x * S, (x + w) * S, col)

def ell(cx, cy, rx, ry, col):
    for yy in range(int((cy - ry) * S), int((cy + ry) * S) + 1):
        t = ((yy / S - cy) / ry) ** 2
        if t >= 1:
            continue
        dx = rx * math.sqrt(1 - t)
        _span(yy, (cx - dx) * S, (cx + dx) * S, col)

def ring(cx, cy, r, wdt, col):
    ro, ri = r + wdt / 2, r - wdt / 2
    for yy in range(int((cy - ro) * S), int((cy + ro) * S) + 1):
        dy = yy / S - cy
        if abs(dy) >= ro:
            continue
        dxo = math.sqrt(ro * ro - dy * dy)
        if abs(dy) < ri:
            dxi = math.sqrt(ri * ri - dy * dy)
            _span(yy, (cx - dxo) * S, (cx - dxi) * S, col)
            _span(yy, (cx + dxi) * S, (cx + dxo) * S, col)
        else:
            _span(yy, (cx - dxo) * S, (cx + dxo) * S, col)

def poly(pts, col):
    ys = [p[1] for p in pts]
    for yy in range(int(min(ys) * S), int(max(ys) * S) + 1):
        y = yy / S
        xs = []
        for i in range(len(pts)):
            x1, y1 = pts[i]; x2, y2 = pts[(i + 1) % len(pts)]
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            _span(yy, xs[i] * S, xs[i + 1] * S, col)

def line(x1, y1, x2, y2, wdt, col):
    dx, dy = x2 - x1, y2 - y1
    n = math.hypot(dx, dy) or 1
    px, py = -dy / n * wdt / 2, dx / n * wdt / 2
    poly([(x1 + px, y1 + py), (x2 + px, y2 + py), (x2 - px, y2 - py), (x1 - px, y1 - py)], col)
    ell(x1, y1, wdt / 2, wdt / 2, col)
    ell(x2, y2, wdt / 2, wdt / 2, col)

def arc(cx, cy, r, a0, a1, wdt, col, ry=None):
    steps = max(12, int(abs(a1 - a0) * r / 6))
    prev = None
    for i in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * i / steps)
        p = (cx + r * math.cos(a), cy + (ry or r) * math.sin(a))
        if prev:
            line(prev[0], prev[1], p[0], p[1], wdt, col)
        prev = p

def bez(p0, p1, p2, p3, wdt, col):
    prev = p0
    for i in range(1, 41):
        t = i / 40; u = 1 - t
        p = (u**3*p0[0] + 3*u*u*t*p1[0] + 3*u*t*t*p2[0] + t**3*p3[0],
             u**3*p0[1] + 3*u*u*t*p1[1] + 3*u*t*t*p2[1] + t**3*p3[1])
        line(prev[0], prev[1], p[0], p[1], wdt, col)
        prev = p

def heart(cx, cy, size, col, tilt=0.0, bend=0.0):
    pts = []
    for i in range(72):
        t = 2 * math.pi * i / 72
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2*t) - 2 * math.cos(3*t) - math.cos(4*t)
        # crooked: left lobe swells, tip bends sideways
        if x < 0:
            x *= 1.35; y *= 1.08
        else:
            x *= 0.72
        x += bend * max(0.0, -y) / 17.0
        a = math.radians(tilt)
        xr = x * math.cos(a) - (-y) * math.sin(a)
        yr = x * math.sin(a) + (-y) * math.cos(a)
        pts.append((cx + xr * size / 17.0, cy + yr * size / 17.0))
    poly(pts, col)

def star(cx, cy, r, col):
    pts = []
    for i in range(8):
        a = math.pi / 2 + i * math.pi / 4
        rr = r if i % 2 == 0 else r * 0.32
        pts.append((cx + rr * math.cos(a), cy - rr * math.sin(a)))
    poly(pts, col)

def save(path):
    out = bytearray(1024 * 1024 * 3)
    for y in range(1024):
        r0 = (2 * y) * W * 3; r1 = r0 + W * 3; o = y * 1024 * 3
        for x in range(1024):
            i0 = r0 + 6 * x; i1 = r1 + 6 * x; j = o + 3 * x
            out[j] = (buf[i0] + buf[i0+3] + buf[i1] + buf[i1+3]) // 4
            out[j+1] = (buf[i0+1] + buf[i0+4] + buf[i1+1] + buf[i1+4]) // 4
            out[j+2] = (buf[i0+2] + buf[i0+5] + buf[i1+2] + buf[i1+5]) // 4
    raw = b''.join(b'\x00' + bytes(out[y*3072:(y+1)*3072]) for y in range(1024))
    def chunk(tag, data):
        c = struct.pack('>I', len(data)) + tag + data
        return c + struct.pack('>I', zlib.crc32(tag + data) & 0xffffffff)
    png = (b'\x89PNG\r\n\x1a\n'
           + chunk(b'IHDR', struct.pack('>IIBBBBB', 1024, 1024, 8, 2, 0, 0, 0))
           + chunk(b'IDAT', zlib.compress(raw, 9))
           + chunk(b'IEND', b''))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'wb') as f:
        f.write(png)
    os.chmod(path, 0o644)

# --- Sleepy owl barista: the crooked-heart pour ---
CREAM=(250,232,196); WALL=(246,214,160); WOOD=(150,94,52); DARK=(74,46,28)
BROWN=(138,90,51); DBROWN=(102,64,36); FACE=(252,240,214); TEAL=(38,128,128)
CORAL=(224,84,64); COFFEE=(91,52,32); MILK=(255,250,238); ORANGE=(240,150,44)
STEEL=(196,206,214); DSTEEL=(120,134,146); PINK=(244,160,140)

rect(0,0,1024,1024,CREAM)
rect(0,0,1024,700,WALL)
# morning window, left
ell(185,255,150,185,(255,244,205)); rect(35,255,300,300,(255,244,205))
ell(185,255,128,163,(255,214,130)); rect(57,255,256,278,(255,214,130))
ell(150,215,52,52,(255,176,66))
line(185,80,185,535,14,WOOD); line(45,330,325,330,14,WOOD)
arc(185,255,150,180,360,16,WOOD,ry=185)
# shelf with cups, right
rect(730,205,260,16,WOOD)
for cx,col in [(775,CORAL),(845,TEAL),(915,ORANGE)]:
    poly([(cx-30,150),(cx+30,150),(cx+24,205),(cx-24,205)],col)
    arc(cx+38,178,17,-80,80,8,col)
# hanging lamp
line(655,0,655,80,8,DARK)
poly([(595,145),(715,145),(680,80),(630,80)],TEAL)
ell(655,152,30,14,(255,214,110))

# owl body
ell(415,520,235,275,BROWN)
# ruffled ear tufts
poly([(245,330),(205,215),(300,270),(285,190),(355,265)],DBROWN)
poly([(585,330),(630,215),(535,270),(555,190),(480,265)],DBROWN)
# belly + apron
ell(415,650,165,185,FACE)
poly([(300,545),(530,545),(575,850),(255,850)],TEAL)
rect(300,545,230,26,(30,104,104))
line(330,545,300,455,20,TEAL); line(500,545,530,455,20,TEAL)
rect(365,700,100,80,(30,104,104))
ell(415,625,16,16,CORAL)
# face disc
ell(415,400,185,165,FACE)
ell(335,385,92,105,(255,248,228)); ell(495,385,92,105,(255,248,228))
# left eye: half-shut, heavy lid
ell(335,390,52,58,(255,255,255))
ell(340,405,24,27,DARK); ell(348,395,8,8,(255,255,255))
ell(335,355,56,36,(240,218,182))              # drooping lid
line(288,372,382,366,9,DBROWN)
# right eye: fully shut, sleepy arc
arc(495,385,48,15,165,13,DARK,ry=34)
line(530,405,552,418,9,DARK); line(505,415,518,432,9,DARK)
# brows, beak, cheeks
arc(335,318,46,200,330,11,DBROWN,ry=26)
arc(495,318,46,210,340,11,DBROWN,ry=26)
poly([(415,440),(382,412),(448,412)],ORANGE)
ell(272,455,34,20,PINK); ell(558,455,34,20,PINK)
# ruffled chest feathers
for fx,fy in [(320,520),(415,535),(510,520)]:
    arc(fx,fy,30,20,160,7,(214,178,128),ry=20)
# sleep bubbles
for bx,by,br in [(620,250,16),(665,205,24),(725,150,34)]:
    ring(bx,by,br,7,(190,160,120))

# wing reaching to the jug
bez((560,600),(660,560),(700,520),(745,500),64,BROWN)
bez((560,600),(660,560),(700,520),(745,500),30,DBROWN)
# steel milk jug, tilted, spout toward mug
poly([(700,430),(830,405),(855,545),(725,575)],STEEL)
poly([(700,430),(830,405),(838,455),(708,482)],DSTEEL)
poly([(700,430),(655,465),(705,490)],DSTEEL)          # spout
arc(862,480,42,-95,95,16,DSTEEL)                      # handle
ell(765,425,66,17,MILK)
# milk stream into the mug
bez((662,478),(640,560),(655,630),(668,692),13,MILK)
bez((662,478),(640,560),(655,630),(668,692),5,(255,255,255))

# counter
rect(0,845,1024,179,WOOD)
rect(0,845,1024,22,(176,116,66))
for gx in range(60,1024,150):
    line(gx,885,gx+70,885,6,(128,78,42))
# scattered beans
for bx,by in [(120,930),(210,965),(905,945),(960,905)]:
    ell(bx,by,20,13,COFFEE); arc(bx,by,13,-60,60,4,(60,34,20),ry=8)

# the mug, foreground: crooked heart on top
ell(680,905,250,42,(236,220,190))                     # saucer
ring(892,790,62,34,CORAL)                              # handle
poly([(478,700),(882,700),(845,900),(515,900)],CORAL)
ell(680,900,165,30,CORAL)
poly([(478,700),(882,700),(875,745),(485,745)],(198,64,48))
ell(680,702,202,64,(255,246,230))                     # rim
ell(680,702,182,52,COFFEE)                            # coffee surface
poly([(588,688),(738,682),(676,742)],MILK)
ell(628,680,46,21,MILK); ell(706,672,32,17,MILK)  # fat left lobe, skinny right: crooked heart
ell(585,688,20,8,MILK); ell(775,716,15,6,MILK)         # stray foam blobs
# steam curls
for sx in (545,845):
    bez((sx,655),(sx-26,622),(sx+26,595),(sx-5,558),13,(255,252,244))
# owl foot peeking on counter
ell(300,858,42,16,ORANGE)
for tx in (272,300,328):
    line(tx,850,tx,868,7,DBROWN)

ell(165,900,18,12,COFFEE)  # one more bean by the saucer
# Final output: downsampled 1024x1024 PNG of the owl and crooked-heart mug.
assert len(buf) == W * W * 3, "frame buffer size mismatch"
save('/output/entry.png')
