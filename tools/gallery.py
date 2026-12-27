from preview import *
from extra import lengths
MEDIA = ROOT / 'media' / 'archive'
MEDIA.mkdir(parents=True, exist_ok=True)
keys=['wave','walkL','runR','flyL','grab','fall','land','sit','left','right','stretch','hair','stare','pat','shy','angry','type','read','think','win','tea','cake','game','moon']
out=subprocess.Popen([FF,'-loglevel','error','-y','-f','rawvideo','-s','960x540','-pix_fmt','bgr24','-r','24','-i','-','-c:v','libx264','-pix_fmt','yuv420p','-crf','17','-movflags','+faststart',str(MEDIA/'Showcase.mp4')],stdin=subprocess.PIPE)
pages=[]
for start in range(0,len(keys),6):
    cells=[]
    for k in keys[start:start+6]:
        frames=[]
        for f in read(k):
            a=f[:,:,3]
            assert max(a[0].max(),a[-1].max(),a[:,0].max(),a[:,-1].max())<16,k
            bg=np.full((576,576,3),([83,47,51] if len(cells)%2==0 else [255,241,246]),np.uint8)
            frames.append(cv.resize(blend(f,bg)[45:531],(320,270),interpolation=cv.INTER_AREA))
        cells.append(frames)
    for t in range(108):
        page=np.vstack([np.hstack([c[t%len(c)] for c in cells[j:j+3]]) for j in (0,3)])
        if t==23:pages.append(cv.resize(page,(480,270),interpolation=cv.INTER_AREA))
        out.stdin.write(page.tobytes())
out.stdin.close()
assert out.wait()==0
cv.imwrite(str(MEDIA/'Gallery.png'),np.vstack([np.hstack(pages[:2]),np.hstack(pages[2:])]))
