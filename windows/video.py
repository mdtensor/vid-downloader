import json, os, queue, re, shutil, subprocess as sp, sys, tempfile, threading
from pathlib import Path
from urllib.parse import urlsplit
import tkinter as tk
from tkinter import ttk, filedialog

ROOT = Path(__file__).resolve().parent
DEFAULT = Path.home() / "Videos"
SITES = ("youtube.com", "instagram.com")

def check(url):
    u = urlsplit(url)
    if u.scheme not in ("http","https") or not u.hostname or u.username is not None or re.search(r'[\s\\\x00-\x1f"]',url):
        raise ValueError("Вставь одну полную ссылку, начинающуюся с https:// или http://")
    _ = u.port
    return u

def belongs(host, site):
    return host == site or host.endswith("." + site)

def netscape(url, cookies):
    u = check(url)
    site = next((s for s in SITES if belongs(u.hostname,s)), None)
    if not site or u.scheme != "https":
        return ""
    rows = []
    for c in cookies:
        domain = c["domain"].lower()
        if not belongs(domain.lstrip("."), site) or not belongs(u.hostname,domain.lstrip(".")):
            continue
        parts = [domain, str(domain.startswith(".")).upper(), c["path"],
                 str(bool(c["secure"])).upper(), str(int(c.get("expirationDate",0))), c["name"], c["value"]]
        if not any(re.search(r"[\r\n\t\x00]",p) for p in parts):
            rows.append("\t".join(parts))
    return "# Netscape HTTP Cookie File\n" + "\n".join(rows) + "\n" if rows else ""

def download(url, folder, cookies, emit, stop):
    u = check(url)
    exe = shutil.which("yt-dlp.exe")
    if not exe:
        raise RuntimeError("yt-dlp не найден. Запусти Install.cmd и заново открой программу.")
    folder.mkdir(parents=True,exist_ok=True)
    args = [exe,"--ignore-config","--no-plugin-dirs","--no-playlist","--playlist-end","1",
            "--no-overwrites","--windows-filenames","--trim-filenames","150","--encoding","utf-8",
            "--newline","--progress","--progress-delta","0.5","--socket-timeout","20",
            "--retries","4","--fragment-retries","5","--extractor-retries","2","--retry-sleep","exp=1:8",
            "--abort-on-unavailable-fragments","--no-simulate","--print","after_move:FILE=%(filepath)s",
            "-P",str(folder),"-o","%(title).95s [%(id).40s].%(ext)s"]
    if shutil.which("ffmpeg.exe"):
        args += ["-S","res,ext:mp4:m4a","--merge-output-format","mp4/mkv"]
    else:
        emit("Нет FFmpeg. Ищу готовый файл со звуком.")
        args += ["-f","b"]
    if not shutil.which("deno.exe") and (belongs(u.hostname,"youtube.com") or u.hostname=="youtu.be"):
        emit("Deno не найден. Для YouTube запусти Install.cmd.")
    jar = netscape(url,cookies)
    if cookies and not jar:
        emit("Подходящих cookies нет. Пробую без входа.")
    for signed in ([True,False] if jar else [False]):
        if stop.is_set():
            return "Остановлено"
        emit("Скачиваю с сессией Chrome…" if signed else "Скачиваю без входа…")
        with tempfile.TemporaryDirectory(prefix="VideoLink-") as tmp:
            opts = []
            if signed:
                fn = Path(tmp)/"session.txt"
                fn.write_text(jar,encoding="utf-8")
                opts = ["--cookies",str(fn)]
            p = sp.Popen(args+opts+["--",url],stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=sp.STDOUT,
                         encoding="utf-8",errors="replace",creationflags=sp.CREATE_NO_WINDOW)
            done = threading.Event()
            def cancel(proc, finished):
                while not finished.wait(.2):
                    if stop.is_set() and proc.poll() is None:
                        sp.run([str(Path(os.environ["SystemRoot"])/"System32/taskkill.exe"),"/T","/F","/PID",str(proc.pid)],
                               stdout=sp.DEVNULL,stderr=sp.DEVNULL,creationflags=sp.CREATE_NO_WINDOW)
                        if proc.poll() is None:
                            proc.kill()
                        return
            threading.Thread(target=cancel,args=(p,done),daemon=True).start()
            saved = None
            tail = ""
            try:
                for line in p.stdout:
                    line = line.strip()
                    if line.startswith("FILE="):
                        saved = Path(line[5:])
                    elif line:
                        tail = (tail + "\n" + line)[-4500:]
                        emit(re.sub(r'https?://\S+', '[ссылка]',line))
                rc = p.wait()
            finally:
                done.set()
                p.stdout.close()
            if stop.is_set():
                return "Остановлено"
            if rc==0 and saved and saved.is_file() and saved.stat().st_size:
                emit(str(saved))
                return "Файл готов"
            if signed:
                emit("С сессией не получилось. Повторяю без cookies.")
    if re.search("429|rate.limit|too many requests",tail,re.I):
        return "Лимит сайта. Попробуй позже."
    if re.search("sign.in|log.in|login|cookies|bot|private|restricted|403",tail,re.I):
        return "Сайт ограничил доступ. Проверь вход в Chrome и повтори через расширение."
    if re.search("resolve|timed out|getaddrinfo|network is unreachable|10013|establish a new connection",tail,re.I):
        return "Нет связи с сайтом. Проверь интернет и доступ к сайту."
    return "Скачать не удалось. Подробности выше. Можно запустить Update.cmd."

def gui(data):
    win = tk.Tk()
    win.title("VideoLink")
    win.geometry("720x490")
    win.minsize(570,420)
    style = ttk.Style()
    style.configure("TButton",padding=(10,6),font=("Segoe UI",10))
    style.configure("TLabel",font=("Segoe UI",10))
    body = ttk.Frame(win,padding=18)
    body.pack(fill="both",expand=True)
    ttk.Label(body,text="Скачать видео",font=("Segoe UI Semibold",18)).pack(anchor="w")
    link = tk.StringVar(value=data.get("url",""))
    field = ttk.Entry(body,textvariable=link,font=("Segoe UI",11))
    field.pack(fill="x",pady=(12,8),ipady=4)
    field.focus()
    folder = tk.StringVar(value=str(DEFAULT))
    def paste():
        try: link.set(win.clipboard_get().strip())
        except tk.TclError: status.set("Сначала скопируй ссылку в Chrome.")
    def choose():
        selected = filedialog.askdirectory()
        if selected: folder.set(selected)
    def open_dir():
        try:
            Path(folder.get()).mkdir(parents=True,exist_ok=True)
            os.startfile(folder.get())
        except OSError as e: status.set(str(e))
    actions = ttk.Frame(body)
    actions.pack(fill="x")
    events, stop = queue.Queue(), threading.Event()
    busy = closing = False
    status = tk.StringVar(value=data.get("notice") or "Скопируй ссылку в Chrome и нажми «Вставить».")
    def worker(url, path, cookies):
        try: msg = download(url,path,cookies,lambda s: events.put((False,s)),stop)
        except Exception as exc: msg = "Ошибка · "+str(exc)
        events.put((True,msg))
    def start(event=None):
        nonlocal busy
        if busy: return
        url = link.get().strip()
        try: check(url)
        except ValueError as e:
            status.set(str(e))
            return
        busy = True
        stop.clear()
        buttons(True)
        log.configure(state="normal")
        log.delete("1.0","end")
        log.configure(state="disabled")
        status.set("Идёт загрузка…")
        cookies = data.pop("cookies",[]) if url==data.get("url") else []
        if data.get("notice"): events.put((False,data.pop("notice")))
        threading.Thread(target=worker,args=(url,Path(folder.get()),cookies),daemon=True).start()
    def close():
        nonlocal closing
        if busy:
            closing = True
            stop.set()
            status.set("Останавливаю загрузку…")
        else: win.destroy()
    controls = []
    for label,fn in [("Вставить",paste),("Скачать",start),("Сменить папку",choose),("Открыть папку",open_dir),("Стоп",stop.set)]:
        b = ttk.Button(actions,text=label,command=fn,width=14 if "папку" in label else 9)
        b.pack(side="left",padx=(0,5))
        controls.append(b)
    def buttons(active):
        for b in controls[:3]+[field]: b.configure(state="disabled" if active else "normal")
        controls[-1].configure(state="normal" if active else "disabled")
    buttons(False)
    ttk.Label(body,textvariable=folder,foreground="#526277").pack(anchor="w",pady=8)
    log = tk.Text(body,bg="#102136",fg="#e4f1fd",font=("Consolas",10),wrap="word",padx=10,pady=10,height=7,state="disabled")
    ttk.Label(body,textvariable=status,wraplength=635).pack(side="bottom",anchor="w",pady=(10,0))
    log.pack(fill="both",expand=True)
    def poll():
        nonlocal busy
        while not events.empty():
            end,msg = events.get()
            if end:
                busy = False
                buttons(False)
                status.set(msg)
                if closing:
                    win.destroy()
                    return
            else:
                log.configure(state="normal")
                log.insert("end",msg+"\n")
                if int(log.index("end").split(".")[0])>350: log.delete("1.0","51.0")
                log.see("end")
                log.configure(state="disabled")
        win.after(100,poll)
    win.protocol("WM_DELETE_WINDOW",close)
    win.bind("<Return>",start)
    win.after(100,poll)
    if data.get("url"): win.after(150,start)
    win.mainloop()

if __name__=="__main__":
    gui(json.loads(sys.stdin.buffer.read()) if "--chrome" in sys.argv else {})
