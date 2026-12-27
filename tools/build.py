"""Build green masters and chroma-keyed WebM files from Mika's four cel sheets."""
from pathlib import Path
import math, subprocess, sys
import imageio_ffmpeg
import cv2 as cv
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
FF = imageio_ffmpeg.get_ffmpeg_exe()
FPS, S, FLOOR = 24, 576, 490
GREEN = (0,255,0)
cv.setNumThreads(2)

def matte(bgr):
    b,g,r = cv.split(bgr.astype(np.int16))
    diff = g - np.maximum(b,r)
    alpha = np.clip((239-diff)*1.12, 0, 255).astype(np.uint8)
    # Untint anti-aliased ink without losing yellow, white, or violet.
    g = np.minimum(g, np.maximum(b,r))
    return cv.merge([b.astype('uint8'),g.astype('uint8'),r.astype('uint8'),alpha])

def cuts(name):
    im=cv.imread(str(ROOT/'source'/(name+'.png')))
    a=matte(im)[:,:,3]
    boxes=cv.connectedComponentsWithStats((a>128).astype('uint8'))[2][1:]
    rects=sorted([tuple(map(int,r[:4])) for r in boxes if r[4]>30000],
                 key=lambda r: ((r[1]+r[3]/2)>im.shape[0]/2,r[0]))
    assert len(rects)==8
    for i,(x,y,w,h) in enumerate(rects):
        sub=im[y-3:y+h+3,x-3:x+w+3]
        scale=374/rects[0][3]
        # Pin the shoes, including the leaning poses.
        feet=a[y+h-10:y+h,x:x+w]
        anchor=np.where(feet>128)[1].mean()+3
        M=np.array([[scale,0,S/2-scale*anchor],[0,scale,FLOOR-scale*(h+3)]])
        yield cv.warpAffine(sub,M,(S,S),borderValue=GREEN)

def pose(track,t):
    return next(k for end,k in track if t<end)

def sparkle(frame,x,y,r,angle):
    if r<1: return
    pts=[]
    for j in range(8):
        a=angle+j*math.pi/4
        length=r*(.32 if j%2 else 1)
        pts.append([round(x+length*math.cos(a)),round(y+length*math.sin(a))])
    pts=np.int32(pts)
    cv.fillPoly(frame,[pts],(90,222,255),cv.LINE_AA)
    cv.polylines(frame,[pts],True,(47,84,148),1,cv.LINE_AA)
    cv.circle(frame,(round(x),round(y)),int(r/5),(232,255,255),-1,cv.LINE_AA)

def spark_ring(frame,u,count=9):
    if not 0<u<1: return
    for j in range(count):
        a=2*math.pi*j/count+.25
        d=(65+155*(1-(1-u)**3))*(.86+.14*(j%2))
        sparkle(frame,288+d*math.cos(a),285+d*math.sin(a)-35*u,
                (10+5*(j%3))*math.sin(math.pi*u),u*1.3+j*.7)

tracks={
 'idle':[(27,0),(28,1),(30,2),(31,1),(86,0),(87,1),(90,2),(91,1),(120,0)],
 'wave':[(4,0),(7,1),(10,2),(14,3),(18,4),(22,5),(26,4),(30,3),(34,4),
         (40,5),(44,4),(48,3),(51,2),(54,6),(57,1),(62,0)],
 'jump':[(5,0),(8,1),(12,2),(15,3),(24,4),(29,5),(32,6),(35,1),(42,7),
         (45,2),(48,3),(55,4),(59,5),(62,6),(65,1),(72,7),(77,0)],
 'sleep':[(5,0),(14,1),(19,2),(23,1),(28,3),(45,4),(51,3),(61,5),
          (71,6),(95,7),(105,6),(129,7),(136,6),(141,5),(146,3),(153,1),(160,0)],
 'star':[(5,0),(10,1),(24,2),(30,3),(40,4),(64,5),(80,6),(86,7),(92,1),(98,0)]
}

def draw(name,t,cels):
    track=tracks[name]
    k=pose(track,t)
    f=cels['sleep' if name=='idle' else name][k].copy()
    if t<3 or t>=track[-1][0]-3: f=cels['sleep'][0].copy()
    dy=0
    if name=='jump':
        for start,span,h in [(12,16,93),(45,13,68)]:
            u=(t-start)/span
            if 0<=u<=1: dy=round(-4*h*u*(1-u))
    if name=='wave' and 10<=t<=49:
        for j in range(3):
            sparkle(f,91+19*j,302-35*j,12*max(0,math.sin(t*.4-j)),j+.2*t)
    if name=='star':
        spark_ring(f,(t-24)/30)
        spark_ring(f,(t-76)/21,12)
        if 40<=t<80:
            for j in range(5):
                a=t*.049+j*math.pi*.4
                sparkle(f,288+170*math.cos(a),290+163*math.sin(a),
                        10+6*math.sin(t*.36+j),t*.09)
    if name=='sleep' and 62<t<139:
        for j in range(3):
            p=((t-62+j*16)%48)/48
            if t-62<(48-j*16)%48: continue
            x,y=445+round(49*p),245-round(146*p)
            z=math.sin(p*math.pi)*min(1,(139-t)/9)
            if z>.12:
                for color,thick in [((63,34,56),5),((247,210,197),2)]:
                    cv.putText(f,'z' if j else 'Z',(x,y),cv.FONT_HERSHEY_DUPLEX,z,color,thick,cv.LINE_AA)
    if name=='idle':
        # Move the head + shoulders a few pixels with the breathing cycle.
        # The hem covers the top of the stationary stockings.
        lift=round(4*math.sin(2*math.pi*t/120)**2)
        if lift:
            f[:438-lift]=f[lift:438].copy()
    if dy: f=cv.warpAffine(f,np.float32([[1,0,0],[0,1,dy]]),(S,S),borderValue=GREEN)
    if name=='jump':
        for start in (12,45): spark_ring(f,(t-start)/22,8)
    return f

def pipe(args):
    return subprocess.Popen([FF,'-loglevel','error','-y','-f','rawvideo','-s',f'{S}x{S}',
        '-r',str(FPS),*args],stdin=subprocess.PIPE)

def encode(name):
    (ROOT/'green').mkdir(exist_ok=True)
    (ROOT/'clips').mkdir(exist_ok=True)
    master=ROOT/'green'/(name+'.mp4')
    p=pipe(['-pix_fmt','bgr24','-i','-','-vf','pad=1024:576:224:0:color=0x00FF00',
            '-c:v','libx264rgb','-preset','veryfast','-crf','0',str(master)])
    for i in range(tracks[name][-1][0]):
        p.stdin.write(draw(name,i,cels).tobytes())
    p.stdin.close()
    assert p.wait()==0
    reader=subprocess.Popen([FF,'-loglevel','error','-i',str(master),'-vf','crop=576:576',
        '-f','rawvideo','-pix_fmt','bgr24','-'],stdout=subprocess.PIPE)
    out=pipe(['-pix_fmt','bgra','-i','-','-c:v','libvpx-vp9','-pix_fmt','yuva420p',
        '-auto-alt-ref','0','-cpu-used','4','-threads','4','-b:v','0','-crf','17',
        str(ROOT/'clips'/(name+'.webm'))])
    count=0
    while data:=reader.stdout.read(S*S*3):
        f=matte(np.frombuffer(data,np.uint8).reshape(S,S,3))
        out.stdin.write(f.tobytes())
        count+=1
    out.stdin.close()
    assert reader.wait()==0 and out.wait()==0 and count==tracks[name][-1][0]
    print(name,count,flush=True)

if __name__=='__main__':
    cels={k:list(cuts(k)) for k in ('wave','jump','sleep','star')}
    for name in sys.argv[1:] or tracks: encode(name)
