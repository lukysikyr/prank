# -*- coding: utf-8 -*-
"""
PC NIGHTMARE 2.0 - neskodny Windows prank
-----------------------------------------
Vsechno je JEN VIZUALNI. Aplikace:
  - nic nemaze, nesifruje, nectе osobni data
  - nema pristup k siti
  - se nespousti pri startu Windows
  - neblokuje klavesnici ani mys
Klavesa Q (kdykoli) = okamzity konec. Bez Q prank bezi porad dokola.
(Cte se pouze stav klavesy Q, zadne jine klavesy, nic se neuklada.)
"""
import io
import math
import os
import random
import struct
import wave
import threading
import ctypes
import tkinter as tk

try:
    import winsound
except ImportError:          # ne-Windows: bez zvuku
    winsound = None

try:
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
except Exception:
    pass

root = tk.Tk()
root.withdraw()
SW, SH = root.winfo_screenwidth(), root.winfo_screenheight()
alive = True
wins = []


# ----------------------------------------------------------------- utility
def quit_all(event=None):
    global alive
    alive = False
    try:
        root.destroy()
    except Exception:
        pass
    os._exit(0)


def sched(ms, fn, *args):
    def run():
        if alive:
            try:
                fn(*args)
            except tk.TclError:
                pass
    root.after(ms, run)


def track(w):
    wins.append(w)
    return w


def cleanup():
    for w in wins:
        try:
            w.destroy()
        except Exception:
            pass
    wins.clear()


def beep(kind="error"):
    if not winsound:
        return
    try:
        winsound.MessageBeep(
            winsound.MB_ICONHAND if kind == "error" else winsound.MB_ICONEXCLAMATION)
    except Exception:
        pass


def tone_seq(seq):
    if not winsound:
        return

    def run():
        for f, d in seq:
            if not alive:
                return
            try:
                winsound.Beep(f, d)
            except Exception:
                return
    threading.Thread(target=run, daemon=True).start()



def build_roar(dur=2.0, sr=22050):
    """Vygeneruje zvuk RVANI (syntetizovane, zadny externi soubor)."""
    n = int(dur * sr)
    phase = 0.0
    frames = bytearray()
    for i in range(n):
        t = i / sr
        f = 150.0 - 75.0 * (t / dur) + 12.0 * math.sin(2 * math.pi * 9 * t)
        phase = (phase + f / sr) % 1.0
        saw = 2.0 * phase - 1.0
        noise = random.uniform(-1.0, 1.0)
        am = 0.55 + 0.45 * math.sin(2 * math.pi * 26 * t)
        x = math.tanh((saw * 0.8 + noise * 0.6) * am * 3.2)
        if t < 0.06:
            env = t / 0.06
        elif t > dur - 0.6:
            env = max(0.0, (dur - t) / 0.6)
        else:
            env = 1.0
        frames += struct.pack("<h", int(x * env * 30000))
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(bytes(frames))
    return buf.getvalue()


def play_roar():
    if not winsound:
        return

    def run():
        try:
            data = build_roar()
            if alive:
                winsound.PlaySound(data, winsound.SND_MEMORY)
        except Exception:
            pass
    threading.Thread(target=run, daemon=True).start()


def poll_esc():
    """Globalni Q: cte jen stav klavesy Q (0x51)."""
    try:
        if ctypes.windll.user32.GetAsyncKeyState(0x51) & 0x8000:
            quit_all()
    except Exception:
        pass
    root.after(40, poll_esc)


def make_exit_panel():
    p = tk.Toplevel(root)
    p.overrideredirect(True)
    p.attributes("-topmost", True)
    p.geometry(f"190x46+{SW - 210}+{SH - 120}")
    tk.Button(p, text="\u25A0 EXIT  (ESC)", command=quit_all, bg="#b00000",
              fg="white", font=("Segoe UI", 12, "bold"), relief="flat",
              activebackground="#ff2222", activeforeground="white"
              ).pack(fill="both", expand=True)

    def keep():
        if alive:
            p.attributes("-topmost", True)
            p.lift()
            root.after(300, keep)
    keep()


# -------------------------------------------------------- falesna okna
ERRORS = [
    ("Windows Defender \u2013 Nalezena hrozba",
     "Byl detekov\u00e1n trojan Win32/NightmareX.A. Syst\u00e9mov\u00e9 soubory jsou infikov\u00e1ny."),
    ("Chyba souborov\u00e9ho syst\u00e9mu",
     "Kritick\u00e1 chyba disku C:\\ (0x80070570). Soubor nebo adres\u00e1\u0159 je po\u0161kozen a ne\u010diteln\u00fd."),
    ("Spr\u00e1vce pam\u011bti",
     "Pam\u011b\u0165 RAM je po\u0161kozena na adrese 0x00007FF8A3C21000. Hroz\u00ed ztr\u00e1ta dat."),
    ("Pr\u016fzkumn\u00edk Windows",
     "Program Explorer.exe p\u0159estal fungovat a bude ukon\u010den."),
    ("Syst\u00e9m Windows \u2013 kritick\u00e1 chyba",
     "Soubor ntoskrnl.exe nebyl nalezen. Syst\u00e9m bude nestabiln\u00ed."),
    ("Disk C: \u2013 SMART varov\u00e1n\u00ed",
     "Pevn\u00fd disk selh\u00e1v\u00e1. Odhadovan\u00fd zb\u00fdvaj\u00edc\u00ed \u010das: 00:00:42."),
    ("Registr syst\u00e9mu",
     "Kl\u00ed\u010d HKEY_LOCAL_MACHINE\\SYSTEM byl po\u0161kozen. Obnova nen\u00ed mo\u017en\u00e1."),
    ("Zabezpe\u010den\u00ed Windows",
     "Firewall byl vypnut nezn\u00e1m\u00fdm procesem (PID 4812)."),
    ("Ovlada\u010d grafiky",
     "Ovlada\u010d zobrazen\u00ed p\u0159estal reagovat a nelze jej obnovit."),
    ("Teplota procesoru",
     "Kritick\u00e1 teplota CPU: 112 \u00b0C! Okam\u017eit\u011b vypn\u011bte po\u010d\u00edta\u010d."),
    ("Windows Update",
     "Aktualizace KB5000000 selhala. Syst\u00e9m nelze obnovit."),
    ("Spr\u00e1vce \u00faloh",
     "Nezn\u00e1m\u00fd proces nightmare.exe vyu\u017e\u00edv\u00e1 100 % syst\u00e9mov\u00fdch prost\u0159edk\u016f."),
]
_err_idx = {"i": 0}


def error_dialog():
    title, msg = ERRORS[_err_idx["i"] % len(ERRORS)]
    _err_idx["i"] += 1
    w = track(tk.Toplevel(root))
    w.title(title)
    w.resizable(False, False)
    w.attributes("-topmost", True)
    w.configure(bg="white")
    top = tk.Frame(w, bg="white")
    top.pack(padx=18, pady=(18, 10))
    c = tk.Canvas(top, width=44, height=44, bg="white", highlightthickness=0)
    c.pack(side="left", padx=(0, 14))
    c.create_oval(2, 2, 42, 42, fill="#d11", outline="")
    c.create_line(14, 14, 30, 30, fill="white", width=5)
    c.create_line(30, 14, 14, 30, fill="white", width=5)
    tk.Label(top, text=msg, bg="white", font=("Segoe UI", 10),
             justify="left", wraplength=340).pack(side="left")
    bar = tk.Frame(w, bg="#f0f0f0")
    bar.pack(fill="x")
    tk.Button(bar, text="OK", width=10, command=w.destroy
              ).pack(side="right", padx=12, pady=10)
    w.update_idletasks()
    ww, wh = w.winfo_reqwidth(), w.winfo_reqheight()
    x = random.randint(0, max(1, SW - ww))
    y = random.randint(0, max(1, SH - wh - 90))
    w.geometry(f"+{x}+{y}")
    beep()


def terminal(title, lines, geo, delay=(30, 110), color="#33ff33"):
    w = track(tk.Toplevel(root))
    w.title(title)
    w.geometry(geo)
    w.configure(bg="black")
    w.attributes("-topmost", True)
    t = tk.Text(w, bg="black", fg=color, insertbackground=color,
                font=("Consolas", 10), bd=0, highlightthickness=0, wrap="word")
    t.pack(fill="both", expand=True)
    st = {"i": 0}

    def step():
        if not alive or not w.winfo_exists():
            return
        if st["i"] >= len(lines):
            return
        t.insert("end", lines[st["i"]] + "\n")
        t.see("end")
        st["i"] += 1
        root.after(random.randint(*delay), step)
    step()


TERM1 = (
    ["Microsoft Windows [Version 10.0.19045]", "C:\\Windows\\System32> nightmare.exe /silent",
     "[+] Inicializace payloadu ........ OK",
     "[+] Obchazeni Windows Defender ... OK",
     "[+] Z\u00edsk\u00e1v\u00e1n\u00ed opr\u00e1vn\u011bn\u00ed SYSTEM ... OK",
     "C:\\Windows\\System32> takeown /f C:\\Windows\\* /r",
     "C:\\Windows\\System32> del /f /s /q C:\\Windows\\System32\\drivers\\*"]
    + [f"Deleting: C:\\Windows\\System32\\{n}" for n in
       ["ntfs.sys", "tcpip.sys", "win32k.sys", "hal.dll", "ci.dll", "storport.sys",
        "volmgr.sys", "disk.sys", "acpi.sys", "pci.sys", "wdf01000.sys"]]
    + ["[!] CRITICAL: kernel integrity check FAILED", "[!] Syst\u00e9m se zhroutil..."]
)

TERM2 = (
    ["C:\\> sfc /scannow", "Prob\u00edh\u00e1 kontrola syst\u00e9mu... ",
     "Windows Resource Protection nalezla po\u0161kozen\u00e9 soubory a NEMOHLA je opravit."]
    + [f"[{random.randint(10,99)}%] Soubor po\u0161kozen: C:\\Windows\\WinSxS\\{random.randint(1000,9999)}.dll"
       for _ in range(14)]
    + ["C:\\> chkdsk C: /f", "Nalezeno 48 213 po\u0161kozen\u00fdch sektor\u016f.", "Disk C: nelze opravit."]
)

FILES = [r"C:\Windows\System32\kernel32.dll", r"C:\Windows\System32\user32.dll",
         r"C:\Windows\System32\config\SAM", r"C:\Users\Public\Documents\data.db",
         r"C:\Windows\explorer.exe", r"C:\Windows\System32\drivers\etc\hosts",
         r"C:\ProgramData\Microsoft\Windows\system.dat", r"C:\Windows\Fonts\segoeui.ttf",
         r"C:\Windows\System32\shell32.dll", r"C:\Windows\System32\ntdll.dll",
         r"C:\Windows\SysWOW64\msvcrt.dll", r"C:\Windows\Boot\bootmgr"]


def delete_window(geo):
    w = track(tk.Toplevel(root))
    w.title("Windows \u2013 Odstra\u0148ov\u00e1n\u00ed soubor\u016f")
    w.geometry(geo)
    w.configure(bg="#1b1b1b")
    w.attributes("-topmost", True)
    tk.Label(w, text="ODSTRA\u0147OV\u00c1N\u00cd SYSTEMOV\u00ddCH SOUBOR\u016e", fg="#ff4040",
             bg="#1b1b1b", font=("Segoe UI", 13, "bold")).pack(pady=(14, 4))
    cur = tk.Label(w, text="", fg="white", bg="#1b1b1b", font=("Consolas", 9))
    cur.pack()
    bar = tk.Canvas(w, width=420, height=26, bg="#333", highlightthickness=0)
    bar.pack(pady=10)
    pct_l = tk.Label(w, text="0 %", fg="#ff4040", bg="#1b1b1b",
                     font=("Segoe UI", 22, "bold"))
    pct_l.pack()
    st = {"p": 0.0}

    def tick():
        if not alive or not w.winfo_exists():
            return
        st["p"] = min(100.0, st["p"] + random.uniform(0.3, 1.6))
        bar.delete("all")
        bar.create_rectangle(0, 0, 420 * st["p"] / 100, 26, fill="#e01010", outline="")
        pct_l.config(text=f"{int(st['p'])} %")
        cur.config(text="Odstra\u0148uji: " + random.choice(FILES))
        if st["p"] < 100:
            root.after(70, tick)
        else:
            cur.config(text="Hotovo. Syst\u00e9m je nefunk\u010dn\u00ed.")
            beep()
    tick()


def red_flash(text="!!! VIRUS DETECTED !!!", times=9):
    w = track(tk.Toplevel(root))
    w.overrideredirect(True)
    w.geometry(f"{SW}x{SH}+0+0")
    w.attributes("-topmost", True)
    w.attributes("-alpha", 0.55)
    lab = tk.Label(w, text=text, fg="white", font=("Arial Black", 54, "bold"))
    lab.place(relx=.5, rely=.5, anchor="center")

    def tick(n=0):
        if not alive:
            return
        if n >= times * 2:
            try:
                w.destroy()
            except Exception:
                pass
            return
        col = "#e00000" if n % 2 == 0 else "#300000"
        w.configure(bg=col)
        lab.configure(bg=col)
        if n % 2 == 0:
            beep("warn")
        root.after(140, tick, n + 1)
    tick()


# ------------------------------------------------------------------- BSOD
def bsod():
    w = track(tk.Toplevel(root))
    w.overrideredirect(True)
    w.geometry(f"{SW}x{SH}+0+0")
    w.attributes("-topmost", True)
    w.configure(bg="#0078D7")
    box = tk.Frame(w, bg="#0078D7")
    box.place(x=SW // 8, y=SH // 8)
    tk.Label(box, text=":(", fg="white", bg="#0078D7",
             font=("Segoe UI", 110)).pack(anchor="w")
    tk.Label(box, text="Na va\u0161em po\u010d\u00edta\u010di se vyskytl probl\u00e9m a je pot\u0159eba\n"
                       "jej restartovat. Prob\u00edh\u00e1 shroma\u017e\u010fov\u00e1n\u00ed informac\u00ed o chyb\u00e1ch.",
             fg="white", bg="#0078D7", font=("Segoe UI", 20), justify="left"
             ).pack(anchor="w", pady=20)
    pct = tk.Label(box, text="0 % dokon\u010deno", fg="white", bg="#0078D7",
                   font=("Segoe UI", 20))
    pct.pack(anchor="w", pady=10)
    row = tk.Frame(box, bg="#0078D7")
    row.pack(anchor="w", pady=20)
    qr = tk.Canvas(row, width=110, height=110, bg="white", highlightthickness=0)
    qr.pack(side="left", padx=(0, 20))
    for i in range(11):
        for j in range(11):
            if random.random() < 0.5:
                qr.create_rectangle(i * 10, j * 10, i * 10 + 10, j * 10 + 10,
                                    fill="black", outline="")
    tk.Label(row, text="Dal\u0161\u00ed informace: https://www.windows.com/stopcode\n\n"
                       "Zastavovac\u00ed k\u00f3d: CRITICAL_PROCESS_DIED\nSelhav\u0161\u00ed proces: nightmare.sys",
             fg="white", bg="#0078D7", font=("Segoe UI", 12), justify="left").pack(side="left")
    st = {"p": 0.0}

    def tick():
        if not alive or not w.winfo_exists():
            return
        st["p"] = min(100.0, st["p"] + random.uniform(0.4, 2.5))
        pct.config(text=f"{int(st['p'])} % dokon\u010deno")
        if st["p"] < 100:
            root.after(random.randint(90, 260), tick)
        else:
            sched(900, black_then_jumpscare)
    tick()


def black_then_jumpscare():
    cleanup()
    w = track(tk.Toplevel(root))
    w.overrideredirect(True)
    w.geometry(f"{SW}x{SH}+0+0")
    w.attributes("-topmost", True)
    w.configure(bg="black")
    sched(1600, jumpscare)


# -------------------------------------------------------------- jumpscare
def draw_face(c, cx, cy, s):
    """Vlastni kreslena fialova opice (zadna autorska postava)."""
    c.delete("all")

    def o(x0, y0, x1, y1, **k):
        c.create_oval(cx + x0 * s, cy + y0 * s, cx + x1 * s, cy + y1 * s, **k)

    def r(x0, y0, x1, y1, **k):
        c.create_rectangle(cx + x0 * s, cy + y0 * s, cx + x1 * s, cy + y1 * s, **k)

    def ln(x0, y0, x1, y1, **k):
        c.create_line(cx + x0 * s, cy + y0 * s, cx + x1 * s, cy + y1 * s, **k)
    o(-245, -70, -140, 45, fill="#7b4bb5", outline="black", width=3)
    o(140, -70, 245, 45, fill="#7b4bb5", outline="black", width=3)
    o(-175, -175, 175, 175, fill="#7b4bb5", outline="black", width=4)
    o(-115, -5, 115, 160, fill="#d9c3ee", outline="black", width=3)
    o(-95, -90, -15, -5, fill="white", outline="black", width=3)
    o(15, -90, 95, -5, fill="white", outline="black", width=3)
    o(-70, -70, -35, -30, fill="red", outline="black")
    o(35, -70, 70, -30, fill="red", outline="black")
    ln(-110, -120, -10, -85, fill="black", width=max(2, int(9 * s)))
    ln(110, -120, 10, -85, fill="black", width=max(2, int(9 * s)))
    o(-80, 55, 80, 140, fill="#400000", outline="black", width=3)
    for i in range(-3, 3):
        r(i * 22 + 2, 58, i * 22 + 22, 85, fill="white", outline="black")


def jumpscare():
    cleanup()
    w = track(tk.Toplevel(root))
    w.overrideredirect(True)
    w.geometry(f"{SW}x{SH}+0+0")
    w.attributes("-topmost", True)
    w.configure(bg="black")
    c = tk.Canvas(w, bg="black", highlightthickness=0)
    c.pack(fill="both", expand=True)
    play_roar()
    base = SH / 560.0

    def zoom(n=0):
        if not alive or not w.winfo_exists():
            return
        if n > 16:
            sched(900, final)
            return
        bg = "#c00000" if n % 2 else "black"
        c.configure(bg=bg)
        draw_face(c, SW / 2, SH / 2, base * (0.25 + n * 0.08))
        root.after(70, zoom, n + 1)

    def final():
        c.delete("all")
        c.configure(bg="black")
        c.create_text(SW / 2, SH * 0.30, text="TO BYL JEN PRANK!", fill="#ffe600",
                      font=("Arial Black", max(30, SH // 11), "bold"))
        c.create_text(SW / 2, SH * 0.48,
                      text="Tv\u016fj po\u010d\u00edta\u010d je v po\u0159\u00e1dku.\n"
                           "Nic nebylo smaz\u00e1no, za\u0161ifrov\u00e1no ani po\u0161kozeno.",
                      fill="white", font=("Segoe UI", max(14, SH // 30)), justify="center")
        tone_seq([(880, 150), (1100, 150), (1320, 250)])
        sched(6000, restart)
    zoom()


# --------------------------------------------------------------- hlavni
def positions():
    return (random.randint(0, max(1, SW - 700)), random.randint(0, max(1, SH - 420)))


def geo_term(wd=680, ht=340):
    x, y = positions()
    return f"{wd}x{ht}+{x}+{y}"


def sequence():
    _err_idx["i"] = 0
    at = sched
    at(400, error_dialog)
    at(1500, error_dialog)
    at(2600, terminal, "C:\\Windows\\System32\\cmd.exe", TERM1, geo_term())
    at(3600, error_dialog)
    at(4600, error_dialog)
    at(5600, red_flash)
    at(7300, delete_window, geo_term(460, 190))
    at(7800, error_dialog)
    at(8800, error_dialog)
    at(9800, error_dialog)
    at(10600, terminal, "Administrator: Command Prompt", TERM2, geo_term(620, 320), (30, 90), "#e8e8e8")
    at(11800, error_dialog)
    at(12600, error_dialog)
    at(13300, error_dialog)
    at(14000, error_dialog)
    at(15000, red_flash, "!!! SYSTEM FAILURE !!!", 8)
    at(17500, error_dialog)
    at(18200, error_dialog)
    at(19500, bsod)


def restart():
    cleanup()
    sequence()


def main():
    root.bind_all("<q>", quit_all)
    root.bind_all("<Q>", quit_all)
    poll_esc()
    sequence()
    root.mainloop()


if __name__ == "__main__":
    main()
