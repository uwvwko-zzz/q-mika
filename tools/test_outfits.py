"""Exercise 61 actions in each outfit, including the settings persistence path."""
import os,sys,tempfile
from pathlib import Path
os.environ["QT_QPA_PLATFORM"]="offscreen"
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from pet import Pet,C,W,LABELS,ROOT

app=W.QApplication([])
with tempfile.TemporaryDirectory() as tmp:
    pet=Pet()
    pet.loader.wait()
    app.processEvents()
    pet.timer.stop()
    pet.cfg=C.QSettings(tmp+'/prefs.ini',C.QSettings.IniFormat)
    pet.open_settings()
    panel=pet.preferences
    for skin in ['kitty','snow','classic']:
        panel.load()
        panel.skins.setCurrentIndex(panel.skins.findData(skin))
        panel.commit()
        assert pet.cfg.value('skin')==skin
        for key in LABELS:
            pet.play(key)
            n=len(pet.data[key])
            for i in [0,n//3,n//2,n-1]:
                pet.frame=i
                frame=pet.grab().toImage()
                assert frame.pixelColor(0,0).alpha()==0,(key,skin)
                if i==0:assert frame.pixelColor(frame.rect().center()).alpha()>0,(key,skin)
    for tossed in [True,False]:
        pet.move(100,pet.floor()-5)
        pet.fall()
        pet.toss=tossed
        pet.velocity=1200
        pet.step_fall(.02)
        assert pet.current == ('dizzy' if tossed else 'land')
        assert pet.y() == pet.floor() and pet.velocity == 0
    pet.close()
    print("183 outfit/action pairs, settings and first-contact landing OK")
