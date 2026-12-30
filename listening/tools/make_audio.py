"""세트 음원 만들기: python3 make_audio.py <세트ID> [...]   예) t01-s2
sets/<세트ID>/set.json 의 대본(sc)을 읽어 q01.mp3, q02.mp3 … 를 만든다.
또렷한 성우: 여자(W)=af_nova 속도 0.95, 남자(M)=am_eric 속도 0.87, en-us
aud 가 있는 문항(세트형)은 같은 번호끼리 음원을 함께 쓰고, 담화를 두 번 들려준다.
필요: pip install kokoro-onnx soundfile, ffmpeg, 그리고 현재 폴더에
kokoro-v1.0.onnx, voices-v1.0.bin (github.com/thewh1teagle/kokoro-onnx 의 model-files-v1.0)"""
import sys,re,json,subprocess,pathlib,tempfile,numpy as np,soundfile as sf
from kokoro_onnx import Kokoro
base=pathlib.Path(__file__).resolve().parent.parent/'sets'
k=Kokoro('kokoro-v1.0.onnx','voices-v1.0.bin');V={"W":("af_nova",.95),"M":("am_eric",.87)}
SAY=[(r'usually bow\b','usually bough'),(r'\$1\b(?! ?(?:coupon|gift))','1 dollar'),(r'\$(\d+)(?= (?:coupon|gift))',r'\1 dollar'),(r'\$(\d+)',r'\1 dollars'),(r'\bDr\.','Doctor'),(r'\bMs\.','Miz'),(r'\bMrs\.','Missus'),(r'\bMr\.','Mister'),(r'\bMt\.','Mount')]
CLEAN='highpass=f=70,equalizer=f=4200:t=q:w=0.9:g=2.5,equalizer=f=260:t=q:w=1:g=-1.5,loudnorm=I=-17:TP=-1.5:LRA=11'
def norm(x): return x*(0.09/np.sqrt(np.mean(x[np.abs(x)>.01]**2)))
def sil(s): return np.zeros(int(24000*s),np.float32)
for sid in sys.argv[1:]:
    d=base/sid; done=set()
    for i,q in enumerate(json.load(open(d/'set.json',encoding='utf8'))['questions'],1):
        a=q.get('aud',i)
        if a in done: continue
        done.add(a); one=[]; mono=len({l[0] for l in q['sc']})==1
        for w,e,_ in q['sc']:
            e=re.sub('[{}]','',e)
            for x,y in SAY: e=re.sub(x,y,e)
            v,s=V[w]; x,sr=k.create(e,voice=v,speed=s,lang='en-us'); assert sr==24000
            one+=[norm(x),sil(.3 if mono else .4)]
        out=[sil(.5)]+one
        if 'aud' in q: out+=[sil(2)]+one
        with tempfile.NamedTemporaryFile(suffix='.wav') as t:
            sf.write(t.name,np.clip(np.concatenate(out),-.99,.99),24000,subtype='PCM_16')
            subprocess.run(['ffmpeg','-y','-loglevel','error','-i',t.name,'-af',CLEAN,'-ar','24000','-ac','1','-b:a','96k',str(d/f'q{a:02d}.mp3')],check=True)
        print(sid,a,round(sum(map(len,out))/24000),'s',flush=True)
