"""Decode finished clips with libvpx, validate their alpha, make a demo."""
import subprocess
import cv2 as cv
import numpy as np
from build import ROOT,FF,S,FPS,tracks

def read(name):
    p=subprocess.Popen([FF,'-loglevel','error','-c:v','libvpx-vp9','-i',
        str(ROOT/'clips'/(name+'.webm')),'-pix_fmt','bgra','-f','rawvideo','-'],stdout=subprocess.PIPE)
    while data:=p.stdout.read(S*S*4):
        yield np.frombuffer(data,np.uint8).reshape(S,S,4)
    assert p.wait()==0

def blend(img,bg):
    a=img[:,:,3:4].astype(np.uint16)
    return ((a*img[:,:,:3]+(255-a)*bg+127)//255).astype(np.uint8)

MEDIA = ROOT / 'media' / 'archive'
MEDIA.mkdir(parents=True, exist_ok=True)
if __name__=='__main__':
    out=subprocess.Popen([FF,'-y','-loglevel','error','-f','rawvideo','-s','576x576',
        '-pix_fmt','bgr24','-r','24','-i','-','-c:v','libx264','-crf','16','-pix_fmt','yuv420p',
        '-movflags','+faststart',str(MEDIA/'Mika-preview.mp4')],stdin=subprocess.PIPE)
    y,x=np.mgrid[0:S,0:S]
    r=np.clip(np.hypot(x-288,y-276)/414,0,1)[:,:,None]
    bg=np.uint8((1-r)*[115,69,74]+r*[55,28,30])
    rnd=np.random.default_rng(152)
    for _ in range(70):
        i,j=rnd.integers(0,S,2)
        cv.circle(bg,(int(i),int(j)),int(rnd.integers(1,3)),(158,123,124),-1,cv.LINE_AA)
    cv.ellipse(bg,(288,490),(104,10),0,0,360,(55,30,39),-1,cv.LINE_AA)
    rows=[]
    for name,ids in dict(idle=[0,15,27,29],wave=[6,11,15,20],jump=[10,14,19,27],
                         star=[16,31,49,82],sleep=[35,55,85,120]).items():
        tiles=[]
        spill=0
        for t,f in enumerate(read(name)):
            a=f[:,:,3]
            assert a.max()==255 and max(a[0].max(),a[-1].max(),a[:,0].max(),a[:,-1].max())<16
            b,g,r=cv.split(f[:,:,:3])
            spill=max(spill,np.count_nonzero((a>80)&(cv.subtract(g,np.maximum(r,b))>30)))
            out.stdin.write(blend(f,bg).tobytes())
            if t in ids:
                surface = bg if len(tiles)%2==0 else np.full_like(bg,243)
                tiles.append(cv.resize(blend(f,surface),(200,200),interpolation=cv.INTER_AREA))
        assert t+1==tracks[name][-1][0]
        print(name,t+1,'green spill max pixels',spill,flush=True)
        rows.append(np.hstack(tiles))
    out.stdin.close()
    assert out.wait()==0
    cv.imwrite(str(MEDIA/'contact.png'),np.vstack(rows))
