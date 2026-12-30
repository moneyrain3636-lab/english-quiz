"""세트 음원 만들기: python3 make_audio.py <세트ID>   예) t01-s2
sets/<세트ID>/set.json 의 대본(sc)을 읽어 q01.mp3, q02.mp3 … 를 만든다.
젊은 성우: 여자(W)=af_bella, 남자(M)=am_fenrir, 속도 0.95, en-us
필요: pip install kokoro-onnx soundfile, ffmpeg, 그리고 현재 폴더에
kokoro-v1.0.onnx, voices-v1.0.bin (github.com/thewh1teagle/kokoro-onnx 의 model-files-v1.0)"""
import sys,re,json,subprocess,pathlib,tempfile,numpy as np,soundfile as sf
from kokoro_onnx import Kokoro
d=pathlib.Path(__file__).resolve().parent.parent/'sets'/sys.argv[1]
Q=json.load(open(d/'set.json',encoding='utf8'))['questions']
k=Kokoro('kokoro-v1.0.onnx','voices-v1.0.bin');V={"W":"af_bella","M":"am_fenrir"}
def norm(x): return np.clip(x*(0.09/np.sqrt(np.mean(x[np.abs(x)>.01]**2))),-.97,.97)
for i,q in enumerate(Q,1):
    out=[np.zeros(12000,np.float32)]
    for w,e,_ in q["sc"]:
        x,sr=k.create(re.sub('[{}]','',e),voice=V[w],speed=.95,lang='en-us')
        out+=[norm(x),np.zeros(int(sr*.4),np.float32)]
    with tempfile.NamedTemporaryFile(suffix='.wav') as t:
        sf.write(t.name,np.concatenate(out),24000)
        subprocess.run(['ffmpeg','-y','-loglevel','error','-i',t.name,'-ac','1','-b:a','48k',str(d/f'q{i:02d}.mp3')],check=True)
    print(i,'ok')
