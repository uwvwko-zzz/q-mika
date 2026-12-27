"""Windows smoke test. Only launches and closes the extracted test copy."""
import os,sys,ctypes,tempfile,time,zipfile,subprocess,psutil
from pathlib import Path
from ctypes import wintypes as w
api=ctypes.windll.user32
path=Path(sys.argv[1])
with tempfile.TemporaryDirectory() as tmp:
    with zipfile.ZipFile(path) as z:z.extractall(tmp)
    root=Path(tmp)/'Mika'
    (root/'settings.ini').write_text('[General]\nrandom=false\nroam=false\n')
    env={k:v for k,v in os.environ.items() if not k.startswith(('PYTHON','CONDA','QT_'))}
    env['PATH']=r'C:\Windows\System32;C:\Windows'
    exe=str(root/'Mika.exe')
    start=time.perf_counter()
    p=subprocess.Popen([exe],env=env,cwd=root)
    seen=[]
    @ctypes.WINFUNCTYPE(w.BOOL,w.HWND,w.LPARAM)
    def visit(h,_):
        pid=w.DWORD()
        api.GetWindowThreadProcessId(w.HWND(h),ctypes.byref(pid))
        if pid.value==p.pid and api.IsWindowVisible(w.HWND(h)):seen.append(h)
        return True
    try:
        while not seen and time.perf_counter()-start<10:
            api.EnumWindows(visit,0)
            time.sleep(.01)
        assert seen
        elapsed=time.perf_counter()-start
        proc=psutil.Process(p.pid)
        time.sleep(3)
        cpu=proc.cpu_percent(8)
        print('MiB, launch seconds, RSS MiB, CPU (1 core)',path.stat().st_size/2**20,elapsed,proc.memory_info().rss/2**20,cpu)
    finally:
        p.terminate()
        p.wait()
    subprocess.run([exe,'--check'],cwd=root,env=env,check=True,timeout=40)
