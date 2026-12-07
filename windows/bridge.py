import json, struct, os, sys, subprocess as sp, winreg, msvcrt
from pathlib import Path
BASE = Path(__file__).resolve().parent
NAME = "local.videolink.chrome"
ORIGIN = "chrome-extension://hdmojaejlihglodcgnoljngpcjoejbpb/"
REG = "Software\\Google\\Chrome\\NativeMessagingHosts\\" + NAME

def register():
    dest = BASE/"native.json"
    dest.write_text(json.dumps(dict(name=NAME,description="VideoLink",path=str(BASE/"Host.cmd"),
                                     type="stdio",allowed_origins=[ORIGIN])),encoding="utf-8")
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER,REG) as key:
        winreg.SetValueEx(key,"",0,winreg.REG_SZ,str(dest))
    print("Chrome integration registered. Load this folder in chrome://extensions")
    print(BASE/"Chrome")

def remove():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,REG) as key:
            if winreg.QueryValueEx(key,"")[0]!=str(BASE/"native.json"):
                print("This copy is not registered.")
                return
        winreg.DeleteKey(winreg.HKEY_CURRENT_USER,REG)
    except FileNotFoundError: pass
    print("Chrome integration removed.")

def receive():
    if sys.argv[1:2]!=[ORIGIN]: raise ValueError()
    n,=struct.unpack("<I",sys.stdin.buffer.read(4))
    if not 0<n<=524288: raise ValueError()
    data=json.loads(sys.stdin.buffer.read(n))
    if not isinstance(data.get("url"),str) or not data["url"].startswith(("http://","https://")): raise ValueError()
    return json.dumps(data).encode()

def launch(payload):
    for flags in (sp.CREATE_NO_WINDOW | sp.CREATE_BREAKAWAY_FROM_JOB, sp.CREATE_NO_WINDOW):
        try:
            p = sp.Popen([sys.executable,"-I",str(BASE/"video.py"),"--chrome"],cwd=BASE,
                         stdin=sp.PIPE,stdout=sp.DEVNULL,stderr=sp.DEVNULL,creationflags=flags)
            break
        except PermissionError:
            if flags==sp.CREATE_NO_WINDOW: raise
    with p.stdin:
        p.stdin.write(payload)

if __name__=="__main__":
    if sys.argv[1:2]==["--register"]: register()
    elif sys.argv[1:2]==["--remove"]: remove()
    else:
        for stream in (sys.stdin,sys.stdout):
            msvcrt.setmode(stream.fileno(),os.O_BINARY)
        try:
            launch(receive())
            msg=b'{"ok":true}'
        except Exception:
            msg=b'{"ok":false}'
        sys.stdout.buffer.write(struct.pack("<I",len(msg))+msg)
        sys.stdout.buffer.flush()
