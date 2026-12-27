"""Render the actual Qt widget on three backdrops and record a demo."""
import sys,subprocess
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from pet import W,G,C,Pet,ROOT
import imageio_ffmpeg

MEDIA = ROOT / 'media' / 'v1.3'
MEDIA.mkdir(parents=True, exist_ok=True)
app=W.QApplication([])
app.setWindowIcon(G.QIcon(str(ROOT/'Mika.ico')))
p=Pet()
p.loader.wait()
app.processEvents()
p.timer.stop()
p.open_settings()
app.processEvents()
q=p.preferences
q.grab().save(str(MEDIA/'Settings.png'))
q.tabs.setCurrentIndex(1)
q.skins.setCurrentIndex(q.skins.findData('kitty'))
app.processEvents()
q.grab().save(str(MEDIA/'Wardrobe.png'))
q.close()
p.setFixedSize(256,256)
p.hide()
skins=['classic','kitty','snow']
colors=['#eee9ff','#ffedf2','#e5f2ff']
titles=['星月礼服','猫耳睡衣','冬季斗篷']
def render(key,i,j):
    p.current=key
    p.frame=i
    p.angle=0
    tile=G.QImage(256,256,G.QImage.Format_RGB32)
    tile.fill(G.QColor(colors[j]))
    painter=G.QPainter(tile)
    painter.drawImage(0,0,p.grab().toImage())
    painter.end()
    return tile

gallery=G.QImage(1024,768,G.QImage.Format_RGB32)
pen=G.QPainter(gallery)
rows=[]
for j,skin in enumerate(skins):
    assert p.wear(skin)
    for x,(key,i) in enumerate([('idle',0),('jump',20),('tea',25),('swing',14)]):
        pen.drawImage(x*256,j*256,render(key,i,j))
    frames=[]
    for key in ('wave','jump','petting','tea','swing','meteor','sleep'):
        for i in range(len(p.data[key])):
            frames.append(render(key,i,j))
    rows.append(frames)
pen.end()
gallery.save(str(MEDIA/'Outfits.png'))
out=subprocess.Popen([imageio_ffmpeg.get_ffmpeg_exe(),'-loglevel','error','-y','-f','rawvideo','-s','768x320','-pix_fmt','bgra','-r','24','-i','-','-c:v','libx264','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart',str(MEDIA/'Mika-v1.3.mp4')],stdin=subprocess.PIPE)
for trio in zip(*rows):
    page=G.QImage(768,320,G.QImage.Format_RGB32)
    painter=G.QPainter(page)
    painter.setFont(G.QFont('Microsoft YaHei',11))
    painter.setPen(G.QColor('#493266'))
    for j,tile in enumerate(trio):
        painter.fillRect(j*256,0,256,320,G.QColor(colors[j]))
        painter.drawImage(j*256,10,tile)
        painter.drawText(C.QRect(j*256,254,256,36),C.Qt.AlignCenter,titles[j])
    painter.end()
    out.stdin.write(page.constBits().asstring(page.byteCount()))
out.stdin.close()
assert out.wait()==0
p.close()
