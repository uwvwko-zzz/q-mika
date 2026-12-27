import sys,subprocess
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from pet import ROOT,decode,archive
import numpy as np, cv2 as cv
from imageio_ffmpeg import get_ffmpeg_exe
MEDIA = ROOT / 'media' / 'archive'
MEDIA.mkdir(parents=True, exist_ok=True)
groups=['climb perch peek chase petting dizzy','swing meteor portal blink spark bubbles','orbit oops catch nap morning dance','bashful grumpy snack study coding victory']
out=subprocess.Popen([get_ffmpeg_exe(),'-loglevel','error','-y','-f','rawvideo','-s','768x512','-pix_fmt','bgr24','-r','24','-i','-','-c:v','libx264','-pix_fmt','yuv420p','-crf','16','-movflags','+faststart',str(MEDIA/'Mika-v1.1.mp4')],stdin=subprocess.PIPE)
pages=[]
for names in groups:
    clips=[decode(k) for k in names.split()]
    for t in range(112):
        tiles=[]
        for i,c in enumerate(clips):
            data=archive().read(c.ids[t%len(c)])
            f=cv.imdecode(np.frombuffer(data,np.uint8),-1)
            bg=np.full((256,256,3),[78,42,47] if i%2==0 else [255,240,246],np.uint8)
            if f.shape[2]==4:
                a=f[:,:,3:4].astype(np.uint16)
                bg=((a*f[:,:,:3]+(255-a)*bg)//255).astype('uint8')
            tiles.append(bg)
        page=np.vstack([np.hstack(tiles[:3]),np.hstack(tiles[3:])])
        if t==22:pages.append(cv.resize(page,(384,256),interpolation=cv.INTER_AREA))
        out.stdin.write(page.tobytes())
out.stdin.close()
assert out.wait()==0
cv.imwrite(str(MEDIA/'Mika-v1.1.png'),np.vstack([np.hstack(pages[:2]),np.hstack(pages[2:])]))
