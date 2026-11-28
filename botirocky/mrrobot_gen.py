import gzip
import io
import math
import pathlib
import random
import shutil

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, ImageOps

GYOKER = pathlib.Path(__file__).resolve().parent.parent
CEL = GYOKER / "assets" / "packs" / "MrRobot"
MISC = pathlib.Path("/usr/share/fonts/misc")
U8G2 = GYOKER / "lib" / "u8g2" / "u8g2_fonts.c"
BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]
ANIMOK = []


def betu(nev, meret):
    return ImageFont.truetype(io.BytesIO(gzip.open(MISC / f"{nev}.pcf.gz").read()), meret)


F4 = betu("4x6-ISO8859-1", 6)
F5 = betu("5x8-ISO8859-1", 8)
F6 = betu("6x10-ISO8859-1", 10)
FB = betu("6x13B-ISO8859-1", 13)


def uj(w=128, h=64):
    im = Image.new("1", (w, h), 1)
    return im, ImageDraw.Draw(im)


def maszk(im, rajz):
    m = Image.new("1", im.size, 0)
    rajz(ImageDraw.Draw(m))
    return m


def raszter(im, m, s, eltol=0):
    px, mp = im.load(), m.load()
    for y in range(im.height):
        for x in range(im.width):
            if mp[x, y] and BAYER[y % 4][(x + eltol) % 4] < s * 16:
                px[x, y] = 0


def forditott(im):
    return ImageOps.invert(im.convert("L")).convert("1")


def szelesseg(s, f):
    return f.getbbox(s)[2] if s else 0


def nagy(im, xy, s, f=F4, k=2, szin=0):
    w, h = max(1, int(szelesseg(s, f))), int(f.getbbox("Ag")[3]) + 1
    m = Image.new("1", (w, h), 0)
    ImageDraw.Draw(m).text((0, 0), s, font=f, fill=1)
    m = m.resize((w * k, h * k), Image.Resampling.NEAREST)
    im.paste(szin, (xy[0], xy[1], xy[0] + m.width, xy[1] + m.height), m)
    return m.width


def glitch(im, rnd, savok=4, tol=6, inv=0.25, y0=0, y1=None):
    ki = im.copy()
    y1 = y1 or im.height
    for _ in range(savok):
        y = rnd.randrange(y0, y1 - 1)
        sav = im.crop((0, y, im.width, min(y + rnd.randint(1, 4), y1)))
        if rnd.random() < inv:
            sav = forditott(sav)
        ki.paste(1, (0, y, im.width, y + sav.height))
        ki.paste(sav, (rnd.choice([-1, 1]) * rnd.randint(2, tol), y))
    return ki


def kapucnis(im, cx, top, h, szem="ok", szaj=False, s=None, szemuveg=False):
    d = ImageDraw.Draw(im)
    r = h * 0.35
    fej = (cx - r, top, cx + r, top + h * 0.66)
    vall = [
        (cx - r * 0.8, top + h * 0.42),
        (cx - h * 0.54, top + h + 1),
        (cx + h * 0.54, top + h + 1),
        (cx + r * 0.8, top + h * 0.42),
    ]
    d.polygon(vall, fill=1)
    raszter(im, maszk(im, lambda m: m.polygon(vall, fill=1)), 0.5)
    d.polygon(vall, outline=0)
    csucs = [(cx - r * 0.55, top + h * 0.1), (cx + r * 0.1, top - h * 0.05), (cx + r * 0.62, top + h * 0.12)]
    d.ellipse(fej, fill=1)
    d.polygon(csucs, fill=1)
    arny = (fej[0] - h * 0.15, fej[1] + h * 0.03, fej[2] - h * 0.15, fej[3])

    def arnyek(m):
        m.ellipse(fej, fill=1)
        m.polygon(csucs, fill=1)
        m.ellipse(arny, fill=0)

    raszter(im, maszk(im, arnyek), 0.4)
    d.arc(fej, 0, 360, fill=0)
    d.line([csucs[0], csucs[1], csucs[2]], fill=0)
    d.ellipse(fej, outline=None)
    d.ellipse((cx - h * 0.22, top + h * 0.15, cx + h * 0.22, top + h * 0.6), fill=0)
    d.polygon([(cx - h * 0.2, top + h * 0.45), (cx, top + h * 0.8), (cx + h * 0.2, top + h * 0.45)], fill=0)
    d.line([(cx, top + h * 0.8), (cx, top + h)], fill=0)
    if h >= 30:
        for sx in (-1, 1):
            x0, y0 = cx + sx * h * 0.13, top + h * 0.62
            x1, y1 = x0 + sx * h * 0.03, top + h * 0.86
            d.line([(x0, y0), (x1, y1)], fill=1)
            d.rectangle([x1 - 1, y1, x1, y1 + 1], fill=0)
    s = s or (1 if h < 40 else 2)
    ey, ex = round(top + h * 0.36), max(2, round(h * 0.09))
    if szemuveg:
        d.rectangle([cx - ex - s - 2, ey - 1, cx + ex + s + 2, ey + s], fill=1)
        d.line([(cx - 1, ey - 1), (cx + 1, ey - 1)], fill=0)
        d.line([(cx - ex - s, ey), (cx - ex - s + 2, ey)], fill=0)
        d.line([(cx + ex - s, ey), (cx + ex - s + 2, ey)], fill=0)
    for sx in (-1, 1):
        x = round(cx + sx * ex)
        fajta = szem
        if szem == "rossz":
            fajta = "x" if sx < 0 else "ok"
        if szemuveg:
            break
        if fajta == "ok" or fajta == "sir":
            w = s + 1
            d.rectangle([x - w // 2, ey, x - w // 2 + w - 1, ey + s - 1], fill=1)
            if fajta == "sir" and sx < 0:
                d.line([(x, ey + s + 1), (x, ey + s + 1 + round(h * 0.12))], fill=1)
        elif fajta == "boldog":
            d.line([(x - s, ey + s), (x, ey), (x + s, ey + s)], fill=1)
        elif fajta == "csukott":
            d.line([(x - s, ey + 1), (x + s, ey + 1)], fill=1)
        elif fajta == "x":
            d.line([(x - s, ey - s + 1), (x + s, ey + s + 1)], fill=1)
            d.line([(x - s, ey + s + 1), (x + s, ey - s + 1)], fill=1)
        elif fajta == "duhos":
            d.line([(x - s, ey + (0 if sx < 0 else s)), (x + s, ey + (s if sx < 0 else 0))], fill=1)
    if szaj:
        my = ey + max(3, round(h * 0.13))
        d.rectangle([cx - s, my, cx + s, my + max(0, s - 1)], fill=1)


def anim(nev, kepek, fps, ido=600):
    mappa = CEL / "Anims" / nev
    mappa.mkdir(parents=True)
    for i, k in enumerate(kepek):
        assert k.size == (128, 64) and k.mode == "1", nev
        k.save(mappa / f"frame_{i}.png")
    n = len(kepek)
    (mappa / "meta.txt").write_text(
        "Filetype: Flipper Animation\nVersion: 1\n\nWidth: 128\nHeight: 64\n"
        f"Passive frames: {n}\nActive frames: 0\nFrames order: {' '.join(map(str, range(n)))}\n"
        f"Active cycles: 0\nFrame rate: {fps}\nDuration: {ido}\nActive cooldown: 0\n\nBubble slots: 0\n"
    )
    ANIMOK.append(nev)


def ikon(kat, nev, im):
    meret = nev.rsplit("_", 1)[-1]
    if "x" in meret and meret.split("x")[0].isdigit():
        assert im.size == tuple(map(int, meret.split("x"))), nev
    mappa = CEL / "Icons" / kat
    mappa.mkdir(parents=True, exist_ok=True)
    im.save(mappa / f"{nev}.png")


def terminal():
    sorok = ["$ nmap -sS 10.0.0.0/24", "22/tcp   open  ssh", "$ ssh root@10.0.0.13", "password: ********"]
    lepesek = [(0, 7), (0, 15), (0, 99), (1, 99), (2, 9), (2, 99), (3, 10), (3, 99)]
    kepek = []

    def alap(sor, db):
        im, d = uj()
        for i in range(sor + 1):
            d.text((2, 1 + i * 9), sorok[i][: db if i == sor else 99], font=F5, fill=0)
        return im, d

    for sor, db in lepesek:
        im, d = alap(sor, db)
        y = 1 + sor * 9
        x = 2 + szelesseg(sorok[sor][:db], F5) + 1
        d.rectangle([x, y, x + 4, y + 7], fill=0)
        kepek.append(im)
    for i in range(6):
        im, d = alap(3, 99)
        if i % 2 == 0 or i > 3:
            d.rectangle([2, 38, 125, 47], fill=0)
            w = szelesseg("ACCESS GRANTED", F5)
            d.text(((128 - w) // 2, 39), "ACCESS GRANTED", font=F5, fill=1)
        d.text((2, 52), "root@target:~#", font=F5, fill=0)
        if i % 2 == 1:
            d.rectangle([78, 52, 82, 59], fill=0)
        kepek.append(im)
    anim("MR_TERMINAL", kepek, 3)


def kapucni_monitor():
    kod = [
        "> inject 0x7f", "nc -lvp 4444", "[+] shell ok", "while true;do", " ping -c1 gw", "done",
        "rm -rf /logs", "[OK] uid=0", "chmod +s bash", "> wipe trail", "ssh -D 9050", "[!] ids quiet",
        "echo $((1337))", "> keylog on", "tar czf x.tgz", "[+] exfil 4M",
    ]
    kepek = []
    for i in range(10):
        im, d = uj()
        d.rectangle([60, 4, 125, 47], outline=0)
        d.rectangle([62, 6, 123, 45], fill=0)
        for j in range(6):
            d.text((64, 8 + j * 6), kod[(i + j) % len(kod)][:14], font=F4, fill=1)
        if i % 2 == 0:
            d.rectangle([64 + szelesseg(kod[(i + 5) % len(kod)][:14], F4) + 1, 38, 67 + szelesseg(kod[(i + 5) % len(kod)][:14], F4), 42], fill=1)
        d.rectangle([89, 48, 96, 52], fill=0)
        d.rectangle([80, 53, 105, 54], fill=0)
        d.line([(50, 56), (127, 56)], fill=0)
        kb = [(64, 58), (116, 58), (112, 62), (60, 62)]
        d.polygon(kb, outline=0, fill=1)
        raszter(im, maszk(im, lambda m: m.polygon([(66, 59), (114, 59), (111, 61), (63, 61)], fill=1)), 0.5, i)
        fenycsik = [(46, 18), (62, 8), (62, 44), (46, 40)]
        raszter(im, maszk(im, lambda m: m.polygon(fenycsik, fill=1)), 0.08)
        kapucnis(im, 26, 10, 56, "csukott" if i == 6 else "ok", szaj=(i % 4 == 1))
        kepek.append(im)
    anim("MR_KAPUCNI", kepek, 3)


def hello():
    szoveg = "hello, friend"
    rnd = random.Random(3)
    x0, y0 = 10, 24
    kepek = []

    def kep(db, kurzor, felirat=False):
        im, d = uj()
        w = nagy(im, (x0, y0), szoveg[:db]) if db else 0
        if kurzor:
            d.rectangle([x0 + w + 1, y0, x0 + w + 7, y0 + 12], fill=0)
        if felirat:
            d.text((x0, y0 + 18), "// connection established", font=F4, fill=0)
        d.line([(x0, 6), (x0 + 6, 6)], fill=0)
        d.line([(x0, 6), (x0, 12)], fill=0)
        d.line([(117, 57), (111, 57)], fill=0)
        d.line([(117, 57), (117, 51)], fill=0)
        return im

    for db in range(len(szoveg) + 1):
        kepek.append(kep(db, True))
    for i in range(4):
        kepek.append(kep(len(szoveg), i % 2 == 0))
    for i in range(3):
        kepek.append(glitch(kep(len(szoveg), True), rnd, savok=5, tol=8, inv=0.4))
    for i in range(6):
        kepek.append(kep(len(szoveg), i % 2 == 0, True))
    anim("MR_HELLO", kepek, 5)


def zaj():
    rnd = random.Random(11)
    kepek = []
    for i in range(10):
        im, d = uj()
        szem = "csukott" if i == 2 else ("duhos" if i in (5, 6) else "ok")
        kapucnis(im, 64, 3, 120, szem, szaj=(i in (0, 1, 8, 9)), s=3)
        if 3 <= i <= 8:
            im = glitch(im, rnd, savok=2 + i, tol=4 + i, inv=0.3)
            d = ImageDraw.Draw(im)
            if i % 2:
                d.rectangle([84, 55, 125, 62], fill=0)
                d.text((86, 56), "NO CARRIER", font=F4, fill=1)
        if i == 7:
            im = forditott(im)
        kepek.append(im)
    anim("MR_ZAJ", kepek, 4)


def raspi(im, x, y, villog):
    d = ImageDraw.Draw(im)
    w, h = 56, 34
    d.rounded_rectangle([x, y, x + w, y + h], radius=3, outline=0, fill=1)
    d.rectangle([x + 5, y + 1, x + 43, y + 5], fill=0)
    for i in range(19):
        d.point((x + 7 + i * 2, y + 2), fill=1)
        d.point((x + 7 + i * 2, y + 4), fill=1)
    for hx, hy in ((x + 2, y + 2), (x + 2, y + h - 4), (x + w - 4, y + 2), (x + w - 4, y + h - 4)):
        d.ellipse([hx, hy, hx + 2, hy + 2], outline=0)
    d.rectangle([x + 16, y + 12, x + 29, y + 25], outline=0)
    raszter(im, maszk(im, lambda m: m.rectangle([x + 18, y + 14, x + 27, y + 23], fill=1)), 0.5)
    d.rectangle([x + 33, y + 14, x + 40, y + 21], fill=0)
    for py in (y + 8, y + 18):
        d.rectangle([x + w - 9, py, x + w + 2, py + 7], outline=0, fill=1)
        d.line([(x + w - 7, py + 3), (x + w, py + 3)], fill=0)
    d.rectangle([x + w - 11, y + 27, x + w + 2, y + h - 1], fill=0)
    d.rectangle([x + 5, y + h - 6, x + 7, y + h - 4], fill=0)
    d.rectangle([x + 10, y + h - 6, x + 12, y + h - 4], fill=0 if villog else 1, outline=0)


def termosztat():
    homok = [21, 21, 23, 26, 30, 35, 41, 48, 56, 65, 72, 72]
    utvonal = [(42, 20), (42, 10), (66, 10), (66, 30), (76, 30)]
    pontok = []
    for a, b in zip(utvonal, utvonal[1:]):
        n = max(abs(b[0] - a[0]), abs(b[1] - a[1]))
        pontok += [(a[0] + (b[0] - a[0]) * t // n, a[1] + (b[1] - a[1]) * t // n) for t in range(n)]
    kepek = []
    for i, t in enumerate(homok):
        im, d = uj()
        raspi(im, 4, 20, i % 2 == 0)
        d.line(utvonal, fill=0)
        for k in range(3):
            px, py = pontok[(i * 9 + k * 25) % len(pontok)]
            d.rectangle([px - 1, py - 1, px + 1, py + 1], fill=0)
        d.rounded_rectangle([76, 4, 123, 59], radius=6, outline=0, fill=1)
        d.rounded_rectangle([77, 5, 122, 58], radius=5, outline=0)
        lcd = [82, 10, 117, 32]
        riaszt = i >= 9
        d.rectangle(lcd, fill=0 if not (riaszt and i % 2) else 1, outline=0)
        szin = 1 if not (riaszt and i % 2) else 0
        sz = f"{t}"
        w = szelesseg(sz, F4) * 3
        nagy(im, (lcd[0] + 3, lcd[1] + 3), sz, F4, 3, szin)
        d.ellipse([lcd[0] + 5 + w, lcd[1] + 3, lcd[0] + 8 + w, lcd[1] + 6], outline=szin)
        d.text((lcd[0] + 5 + w, lcd[1] + 10), "C", font=F4, fill=szin)
        d.rectangle([82, 37, 117, 42], outline=0)
        d.rectangle([84, 39, 84 + round(31 * (t - 20) / 52), 40], fill=0)
        d.text((82, 45), "HEAT", font=F4, fill=0)
        for bx in (104, 112):
            d.ellipse([bx, 45, bx + 5, 50], outline=0)
        if riaszt and i % 2 == 0:
            d.polygon([(100, 52), (95, 61), (105, 61)], fill=1)
        if riaszt:
            d.polygon([(69, 42), (63, 54), (75, 54)], outline=0, fill=1 if i % 2 else 0)
            d.line([(69, 46), (69, 50)], fill=0 if i % 2 else 1)
            d.point((69, 52), fill=0 if i % 2 else 1)
        kepek.append(im)
    anim("MR_TERMOSZTAT", kepek, 2)


def ora():
    cx, cy, r = 34, 32, 27
    kepek = []
    for i in range(12):
        im, d = uj()
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=0)
        d.ellipse([cx - r + 2, cy - r + 2, cx + r - 2, cy + r - 2], outline=0)
        for k in range(60):
            a = math.radians(k * 6 - 90)
            belso = r - (7 if k % 15 == 0 else 5 if k % 5 == 0 else 3)
            if k % 5 == 0 or k % 2 == 0:
                d.line([(cx + belso * math.cos(a), cy + belso * math.sin(a)), (cx + (r - 3) * math.cos(a), cy + (r - 3) * math.sin(a))], fill=0, width=2 if k % 15 == 0 else 1)
        mp = 48 + i
        for szog, hossz, vast in ((11.98 * 30, r * 0.5, 3), (59.8 * 6, r * 0.78, 2), (mp * 6, r * 0.86, 1)):
            a = math.radians(szog - 90)
            d.line([(cx, cy), (cx + hossz * math.cos(a), cy + hossz * math.sin(a))], fill=0, width=vast)
        d.ellipse([cx - 2, cy - 2, cx + 2, cy + 2], fill=0)
        d.text((70, 8), f"23:59:{mp:02d}", font=F6, fill=0)
        d.line([(70, 20), (124, 20)], fill=0)
        d.text((70, 26), "T-MINUS", font=F4, fill=0)
        hatra = 12 - i
        kor = [68, 34, 125, 52]
        if hatra <= 3 and i % 2:
            d.rectangle(kor, fill=0)
        nagy(im, (71, 37), f"00:{hatra:02d}", F4, 2, 1 if hatra <= 3 and i % 2 else 0)
        kepek.append(im)
    anim("MR_ORA", kepek, 1)


def torles():
    rnd = random.Random(5)
    sorok = [f"0x{0x3f00 + k * 8:04X} " + " ".join(f"{rnd.randrange(256):02x}" for _ in range(6)) for k in range(40)]
    kepek = []
    for i in range(16):
        im, d = uj()
        d.rectangle([0, 0, 127, 7], fill=0)
        d.text((2, 1), "WIPE  //ledger.db", font=F4, fill=1)
        d.text((100, 1), f"{i * 7 % 60:02d}s", font=F4, fill=1)
        for j in range(7):
            s = sorok[(i * 2 + j) % len(sorok)]
            d.text((2, 10 + j * 6), s, font=F4, fill=0)
            if j < i % 7:
                d.line([(2, 13 + j * 6), (2 + szelesseg(s, F4), 13 + j * 6)], fill=0)
        p = round(i / 15 * 100)
        d.rectangle([2, 54, 98, 62], outline=0)
        raszter(im, maszk(im, lambda m: m.rectangle([4, 56, 4 + round(92 * p / 100), 60], fill=1)), 0.75, i)
        d.text((102, 55), f"{p}%", font=F5, fill=0)
        if i == 15:
            d.rectangle([34, 22, 93, 40], fill=0)
            nagy(im, (44, 25), "DONE", F4, 3, 1)
        kepek.append(im)
    anim("MR_TORLES", kepek, 4)


def neon():
    betuk = "ARCADE"
    kepek = []
    for i in range(8):
        im, d = uj()
        d.rounded_rectangle([6, 4, 121, 43], radius=5, outline=0)
        kerulet = []
        for x in range(10, 118, 4):
            kerulet += [(x, 7), (x, 40)]
        for y in range(11, 39, 4):
            kerulet += [(9, y), (118, y)]
        for k, (px, py) in enumerate(kerulet):
            if (k // 2 + i) % 3 == 0:
                d.rectangle([px - 1, py - 1, px, py], fill=0)
            else:
                d.point((px, py), fill=0)
        x = 16
        for b, c in enumerate(betuk):
            m = Image.new("L", (24, 30), 0)
            md = ImageDraw.Draw(m)
            md.text((0, 0), c, font=FB, fill=255)
            m = m.resize((48, 60), Image.Resampling.NEAREST).crop((0, 0, 20, 30))
            gyuru = ImageChops.subtract(m.filter(ImageFilter.MaxFilter(3)), m).convert("1")
            if (b == 3 and i in (2, 5)) or i == 6:
                r = Image.new("1", (20, 30), 1)
                raszter(r, gyuru, 0.3)
                im.paste(r, (x, 12), gyuru)
            else:
                im.paste(0, (x, 12, x + 20, 42), gyuru)
            x += 16
        d.line([(30, 44), (30, 50)], fill=0)
        d.line([(97, 44), (97, 50)], fill=0)
        felirat = "OPEN  24/7" if i != 6 else "OPEN  24/"
        d.text((64 - szelesseg("OPEN  24/7", F5) // 2, 53), felirat, font=F5, fill=0)
        for px, py in ((8, 54), (118, 52), (20, 60), (110, 61)):
            if (px + i) % 3:
                d.point((px, py), fill=0)
        kepek.append(im)
    anim("MR_ARCADE", kepek, 4)


def kamera():
    szogek = [150, 145, 140, 138, 140, 147, 155, 162, 166, 160]
    pv = (106, 15)
    kepek = []
    for i, a in enumerate(szogek):
        im, d = uj()
        u = (math.cos(math.radians(a)), math.sin(math.radians(a)))
        n = (-u[1], u[0])
        lencse = (pv[0] + u[0] * 30, pv[1] + u[1] * 30)
        kup = [lencse, (lencse[0] + u[0] * 120 + n[0] * 60, lencse[1] + u[1] * 120 + n[1] * 60), (lencse[0] + u[0] * 120 - n[0] * 60, lencse[1] + u[1] * 120 - n[1] * 60)]
        raszter(im, maszk(im, lambda m: m.polygon(kup, fill=1)), 0.1)
        cel = (30, 34)
        talalat = 140 <= a <= 147
        figura = Image.new("1", (128, 64), 1)
        kapucnis(figura, cel[0], cel[1], 26, "ok")
        im.paste(figura, (0, 0), forditott(figura))
        if talalat:
            for sx, sy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
                bx, by = cel[0] + sx * 17, cel[1] + 13 + sy * 15
                d.line([(bx, by), (bx - sx * 5, by)], fill=0)
                d.line([(bx, by), (bx, by - sy * 5)], fill=0)
            d.rectangle([50, 44, 87, 50], fill=1)
            d.text((51, 44), "MATCH 97%", font=F4, fill=0)
        test = [(pv[0] + u[0] * 4 + n[0] * 6, pv[1] + u[1] * 4 + n[1] * 6), (pv[0] + u[0] * 26 + n[0] * 6, pv[1] + u[1] * 26 + n[1] * 6), (pv[0] + u[0] * 26 - n[0] * 6, pv[1] + u[1] * 26 - n[1] * 6), (pv[0] + u[0] * 4 - n[0] * 6, pv[1] + u[1] * 4 - n[1] * 6)]
        orr = [(pv[0] + u[0] * 26 + n[0] * 7, pv[1] + u[1] * 26 + n[1] * 7), (pv[0] + u[0] * 31 + n[0] * 7, pv[1] + u[1] * 31 + n[1] * 7), (pv[0] + u[0] * 31 - n[0] * 7, pv[1] + u[1] * 31 - n[1] * 7), (pv[0] + u[0] * 26 - n[0] * 7, pv[1] + u[1] * 26 - n[1] * 7)]
        d.polygon(test, fill=1, outline=0)
        raszter(im, maszk(im, lambda m: m.polygon(test[:2] + [((test[1][0] + test[2][0]) / 2, (test[1][1] + test[2][1]) / 2), ((test[0][0] + test[3][0]) / 2, (test[0][1] + test[3][1]) / 2)], fill=1)), 0.5)
        d.polygon(test, outline=0)
        d.polygon(orr, fill=0)
        d.rectangle([110, 2, 125, 6], fill=0)
        d.line([(117, 6), pv], fill=0, width=2)
        d.ellipse([pv[0] - 2, pv[1] - 2, pv[0] + 2, pv[1] + 2], fill=0)
        if i % 2 == 0:
            d.ellipse([4, 3, 8, 7], fill=0)
        d.text((11, 2), "REC", font=F4, fill=0)
        d.rectangle([0, 56, 66, 63], fill=1)
        d.text((2, 57), f"CAM-03  03:14:{i * 3:02d}", font=F4, fill=0)
        d.line([(126, 55), (126, 62), (119, 62)], fill=0)
        kepek.append(im)
    anim("MR_KAMERA", kepek, 3)


def szintlepes():
    mappa = CEL / "Icons" / "Animations" / "Levelup_128x64"
    mappa.mkdir(parents=True)
    kepek = []
    sorok = ["$ sudo -i", "[sudo] password: ****"]
    for i in range(11):
        im, d = uj()
        if i <= 4:
            d.text((2, 2), sorok[0][: (5 if i == 0 else 99)], font=F5, fill=0)
            if i >= 2:
                d.text((2, 11), sorok[1][: (17 if i == 2 else 99)], font=F5, fill=0)
            if i >= 4:
                d.text((2, 20), "uid=1000 -> 0", font=F5, fill=0)
                d.rectangle([2, 32, 125, 40], outline=0)
                raszter(im, maszk(im, lambda m: m.rectangle([4, 34, 123, 38], fill=1)), 0.75)
        elif i == 5:
            im = forditott(im)
        else:
            kapucnis(im, 104, 18, 46, "boldog", szaj=True)
            hatter = Image.new("1", (128, 64), 1)
            ImageDraw.Draw(hatter).rectangle([0, 6, 80, 28], fill=0)
            if i % 2 == 0:
                im.paste(hatter, (0, 0), forditott(hatter))
            nagy(im, (4, 9), "LEVEL UP", F4, 2, 1 if i % 2 == 0 else 0)
            d = ImageDraw.Draw(im)
            d.text((4, 34), "uid=0(root)", font=F5, fill=0)
            d.text((4, 44), "# _" if i % 2 else "#", font=F5, fill=0)
        kepek.append(im)
    for i, k in enumerate(kepek):
        k.save(mappa / f"frame_{i:02d}.png")
    (mappa / "frame_rate").write_text("2\n")


def utlevel():
    im, d = uj()
    d.rounded_rectangle([0, 0, 127, 63], radius=4, outline=0)
    d.rectangle([10, 1, 57, 51], outline=0)
    for x in range(60, 124, 2):
        d.point((x, 13), fill=0)
        d.point((x, 25), fill=0)
    d.rectangle([59, 45, 123, 49], fill=0)
    d.rectangle([58, 44, 124, 50], outline=0)
    d.text((4, 55), "ROOT//ACCESS", font=F4, fill=0)
    rnd = random.Random(2)
    x = 92
    while x < 124:
        w = rnd.choice([1, 1, 2])
        d.rectangle([x, 54, x + w - 1, 60], fill=0)
        x += w + rnd.choice([1, 2])
    ikon("Passport", "passport_128x64", im)
    for nev, szem, glt in (("passport_happy_46x49", "boldog", False), ("passport_okay_46x49", "ok", False), ("passport_bad_46x49", "rossz", True)):
        p = Image.new("1", (46, 49), 1)
        raszter(p, Image.new("1", p.size, 1), 0.25)
        kapucnis(p, 23, 6, 44, szem, szaj=(szem == "boldog"))
        if glt:
            p = glitch(p, random.Random(9), savok=5, tol=4, inv=0.3, y0=8, y1=40)
        ikon("Passport", nev, p)


def zarkep():
    im, d = uj()
    rnd = random.Random(4)
    for _ in range(18):
        x, y = rnd.randrange(30, 126), rnd.randrange(2, 24)
        d.point((x, y), fill=0)
    d.ellipse([8, 4, 24, 20], fill=0)
    d.ellipse([12, 2, 28, 18], fill=1)
    x = 78
    tetok = []
    while x < 128:
        w = rnd.randint(7, 13)
        h = rnd.randint(22, 46)
        d.rectangle([x, 64 - h, x + w, 63], fill=0)
        for wy in range(64 - h + 3, 62, 4):
            for wx in range(x + 2, x + w - 1, 3):
                if rnd.random() < 0.3:
                    d.point((wx, wy), fill=1)
        tetok.append((x, w, 64 - h))
        x += w + 1
    x, w, t = max(tetok, key=lambda e: -e[2])
    d.line([(x + w // 2, t), (x + w // 2, t - 8)], fill=0)
    d.point((x + w // 2, t - 9), fill=0)
    figura = Image.new("1", (128, 64), 1)
    x2, w2, t2 = tetok[1]
    kapucnis(figura, x2 + w2 // 2, t2 - 15, 16, "ok")
    im.paste(figura, (0, 0), forditott(figura))
    ikon("Interface", "Lockscreen", im)


def pipa(d, x, y, m):
    d.rounded_rectangle([x, y, x + m, y + m], radius=3, outline=0)
    d.line([(x + m * 0.22, y + m * 0.52), (x + m * 0.42, y + m * 0.74), (x + m * 0.8, y + m * 0.25)], fill=0, width=2)


def hullam(d, x, y, irany, db=3, r0=4):
    for k in range(db):
        r = r0 + k * 4
        if irany > 0:
            d.arc([x - r, y - r, x + r, y + r], -45, 45, fill=0)
        else:
            d.arc([x - r, y - r, x + r, y + r], 135, 225, fill=0)


def chip(im, x, y, m):
    d = ImageDraw.Draw(im)
    d.rectangle([x, y, x + m, y + m], outline=0, fill=1)
    raszter(im, maszk(im, lambda mm: mm.rectangle([x + 3, y + 3, x + m - 3, y + m - 3], fill=1)), 0.5)
    for k in range(x + 3, x + m - 1, 3):
        d.line([(k, y - 2), (k, y - 1)], fill=0)
        d.line([(k, y + m + 1), (k, y + m + 2)], fill=0)
    for k in range(y + 3, y + m - 1, 3):
        d.line([(x - 2, k), (x - 1, k)], fill=0)
        d.line([(x + m + 1, k), (x + m + 2, k)], fill=0)


def szikra(d, x, y, r):
    for k in range(8):
        a = math.radians(k * 45)
        d.line([(x + r * 0.5 * math.cos(a), y + r * 0.5 * math.sin(a)), (x + r * math.cos(a), y + r * math.sin(a))], fill=0)


def kulcs(d, x, y):
    d.ellipse([x, y, x + 8, y + 8], outline=0)
    d.line([(x + 4, y + 9), (x + 4, y + 22)], fill=0)
    d.line([(x + 4, y + 17), (x + 7, y + 17)], fill=0)
    d.line([(x + 4, y + 21), (x + 8, y + 21)], fill=0)


def jelenetek():
    im, d = uj(80, 58)
    kapucnis(im, 26, 4, 54, "boldog", szaj=True)
    pipa(d, 56, 8, 20)
    ikon("Dolphin", "DolphinDone_80x58", im)

    im, d = uj(119, 62)
    kapucnis(im, 30, 4, 58, "ok", szemuveg=True)
    d.polygon([(70, 22), (108, 22), (104, 46), (66, 46)], outline=0, fill=0)
    d.text((74, 26), "$ ./x", font=F4, fill=1)
    d.rectangle([75, 34, 79, 38], fill=1)
    d.polygon([(62, 47), (110, 47), (116, 53), (56, 53)], outline=0, fill=1)
    raszter(im, maszk(im, lambda m: m.polygon([(64, 48), (108, 48), (112, 52), (60, 52)], fill=1)), 0.5)
    ikon("Dolphin", "DolphinMafia_119x62", im)

    im, d = uj(59, 63)
    kapucnis(im, 26, 6, 56, "boldog", szaj=True)
    szikra(d, 50, 8, 7)
    ikon("Dolphin", "DolphinReadingSuccess_59x63", im)

    im, d = uj(92, 58)
    d.rectangle([2, 26, 26, 50], outline=0)
    d.rectangle([7, 26, 21, 34], fill=0)
    d.rectangle([16, 28, 19, 32], fill=1)
    d.rectangle([6, 39, 22, 50], outline=0)
    d.line([(8, 42), (20, 42)], fill=0)
    d.line([(8, 45), (18, 45)], fill=0)
    kapucnis(im, 62, 4, 54, "boldog", szaj=True)
    ikon("Dolphin", "DolphinSaved_92x58", im)

    im, d = uj(91, 55)
    kapucnis(im, 26, 3, 52, "boldog", szaj=True)
    chip(im, 66, 20, 14)
    szikra(d, 73, 27, 15)
    ikon("Dolphin", "DolphinSuccess_91x55", im)

    im, d = uj(59, 54)
    kapucnis(im, 24, 4, 50, "csukott")
    d.polygon([(46, 4), (56, 4), (46, 18), (56, 18)], outline=0)
    d.line([(46, 4), (56, 4)], fill=0)
    d.line([(46, 18), (56, 18)], fill=0)
    d.polygon([(49, 15), (53, 15), (51, 12)], fill=0)
    ikon("Dolphin", "DolphinWait_59x54", im)

    im, d = uj(45, 42)
    kapucnis(im, 18, 4, 38, "ok")
    d.rectangle([38, 6, 41, 24], fill=0)
    d.rectangle([38, 28, 41, 31], fill=0)
    ikon("Dolphin", "WarningDolphin_45x42", im)
    ikon("Dolphin", "WarningDolphinFlip_45x42", ImageOps.mirror(im))

    im, d = uj(49, 54)
    kapucnis(im, 24, 4, 50, "sir")
    ikon("Settings", "dolph_cry_49x54", im)

    im, d = uj(51, 64)
    kapucnis(im, 22, 6, 58, "ok")
    for k in range(3):
        r = 4 + k * 4
        d.arc([38 - r, 12 - r, 38 + r, 12 + r], -90, 0, fill=0)
    ikon("NFC", "NFC_dolphin_emulation_51x64", im)

    for nev, irany in (("RFIDDolphinReceive_97x61", -1), ("RFIDDolphinSend_97x61", 1)):
        im, d = uj(97, 61)
        kapucnis(im, 26, 3, 58, "ok")
        hullam(d, 60 if irany < 0 else 50, 22, irany)
        chip(im, 74, 14, 15)
        ikon("RFID", nev, im)

    im, d = uj(123, 52)
    kapucnis(im, 22, 2, 50, "ok")
    pts = [(44 + t * 56 / 20 + 0, 44 - (t / 20) ** 0.6 * 38) for t in range(21)]
    d.line(pts, fill=0, width=1)
    d.line([(44, 45), (50, 36)], fill=0, width=2)
    d.line([pts[-1], (pts[-1][0], 30)], fill=0)
    d.arc([pts[-1][0] - 3, 28, pts[-1][0] + 3, 34], 0, 180, fill=0)
    hullam(d, 104, 24, 1)
    ikon("SubGhz", "Fishing_123x52", im)

    im, d = uj(123, 52)
    kapucnis(im, 22, 2, 50, "ok")
    d.line([(46, 26), (100, 26)], fill=0, width=1)
    d.line([(52, 26), (48, 44)], fill=0, width=2)
    for k, x in enumerate(range(56, 100, 8)):
        hh = 12 - k
        d.line([(x, 26 - hh), (x, 26 + hh)], fill=0)
    hullam(d, 104, 26, 1)
    ikon("SubGhz", "Scanning_123x52", im)

    im, d = uj(92, 55)
    kapucnis(im, 26, 3, 52, "boldog", szaj=True)
    d.ellipse([62, 14, 78, 30], outline=0)
    d.ellipse([65, 17, 75, 27], fill=0)
    d.rectangle([68, 30, 72, 44], outline=0)
    szikra(d, 70, 22, 18)
    ikon("iButton", "iButtonDolphinVerySuccess_92x55", im)

    for nev, rajz in (
        ("Auth_62x31", lambda d: kulcs(d, 44, 4)),
        ("Connect_me_62x31", lambda d: (d.rectangle([42, 4, 52, 12], outline=0), d.rectangle([44, 0, 46, 3], fill=0), d.rectangle([48, 0, 50, 3], fill=0), d.line([(47, 13), (47, 22), (54, 26), (60, 26)], fill=0))),
        ("Connected_62x31", lambda d: pipa(d, 40, 4, 18)),
        ("Error_62x31", lambda d: (d.line([(42, 6), (56, 20)], fill=0, width=2), d.line([(42, 20), (56, 6)], fill=0, width=2))),
    ):
        im, d = uj(62, 31)
        kapucnis(im, 16, 2, 34, "rossz" if nev.startswith("Error") else "ok")
        rajz(d)
        ikon("U2F", nev, im)

    im, d = uj(128, 31)
    d.rounded_rectangle([2, 8, 40, 22], radius=3, outline=0)
    for bx in range(6, 30, 4):
        d.point((bx, 12), fill=0)
        d.point((bx, 17), fill=0)
    d.rectangle([33, 12, 36, 17], fill=0)
    hullam(d, 42, 15, 1, 3, 3)
    d.rounded_rectangle([62, 1, 126, 29], radius=4, outline=0)
    d.polygon([(62, 12), (57, 15), (62, 18)], fill=1, outline=0)
    d.line([(62, 13), (62, 17)], fill=1)
    for k, hgt in enumerate([4, 9, 14, 7, 18, 11, 5, 15, 8]):
        d.rectangle([66 + k * 4, 24 - hgt, 67 + k * 4, 24], fill=0)
    kapucnis(im, 112, 3, 22, "ok")
    ikon("Infrared", "InfraredLearnShort_128x31", im)

    im, d = uj()
    kapucnis(im, 106, 24, 44, "ok")
    d.rounded_rectangle([36, 34, 52, 62], radius=2, outline=0)
    d.rectangle([38, 37, 50, 56], fill=0)
    bx, by = 70, 44
    d.line([(bx - 4, by - 5), (bx + 4, by + 4), (bx, by + 8), (bx, by - 8), (bx + 4, by - 4), (bx - 4, by + 5)], fill=0)
    hullam(d, 56, 48, 1, 2, 3)
    hullam(d, 86, 48, -1, 2, 3)
    ikon("BLE", "BLE_Pairing_128x64", im)


def fontok():
    forras = U8G2.read_text()
    mappa = CEL / "Fonts"
    mappa.mkdir(parents=True)
    for nev, font in (("Primary", "u8g2_font_t0_12b_tr"), ("Secondary", "u8g2_font_5x8_tr")):
        i = forras.index(f"const uint8_t {font}[")
        eleje = forras.rindex("/*", 0, i)
        vege = forras.index(";\n", i) + 2
        (mappa / f"{nev}.c").write_text(forras[eleje:vege])


def manifest():
    blokkok = [f"Name: {n}\nMin butthurt: 0\nMax butthurt: 18\nMin level: 1\nMax level: 30\nWeight: 3\n" for n in ANIMOK]
    (CEL / "Anims" / "manifest.txt").write_text("Filetype: Flipper Animation Manifest\nVersion: 1\n\n" + "\n".join(blokkok))


if __name__ == "__main__":
    if CEL.exists():
        shutil.rmtree(CEL)
    for f in (terminal, kapucni_monitor, hello, zaj, termosztat, ora, torles, neon, kamera):
        f()
    manifest()
    szintlepes()
    utlevel()
    zarkep()
    jelenetek()
    fontok()
    db = sum(1 for _ in CEL.rglob("*.png"))
    print(f"{CEL}: {len(ANIMOK)} animáció, {db} png")
