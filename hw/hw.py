#!/usr/bin/env python3
"""학생별 과제 데이터 관리. 학생 이름은 저장소에 글자로 남기지 않는다. (이름 자리에 파일 이름 앞부분을 써도 된다)
  hw.py add 이름 "주제" 개념.json            학생 추가. 개념.json = ["작은 개념", ...]  레벨 1에서 시작
  hw.py topic 이름 "주제" 개념.json          주제 바꾸기 (지난 과제는 그대로 남는다)
  hw.py order 이름 "개념이나 문제" [레벨] [문항수]   선생님이 따로 주문한 것. 맞힐 때까지 매번 맨 앞에 출제 (기본 레벨 1, 3문항)
  hw.py show 이름                            상태 보기
  hw.py plan 이름 날짜                       그 날짜에 낼 10문제의 개념, 레벨, 피할 유형과 지난 문장
  hw.py day 이름 파일.json                   하루치 넣기 {date,title,qs[10]}. plan과 맞는지 검사한다
  hw.py result 이름 날짜 "8 / 10" "시트의 틀린 문제 칸"   제출완료 기록 + 개념별 레벨 조절
  hw.py stack 이름|전체 off|on               off: 미완료 과제를 더 쌓지 않는다. on: 그때부터 다시 쌓는다
  hw.py clear 이름|전체                      미응시(미완료) 과제를 모두 지운다. 제출한 과제와 레벨은 남는다
  hw.py check                                전체 검사
"""
import sys,json,hashlib,unicodedata,re,pathlib,collections,datetime
D=pathlib.Path(__file__).parent
TYPES=["규칙","뜻","해석","가리키는 말","어법","고쳐 쓰기","바꿔 쓰기","두 문장 비교","빈칸","우리말 영작","개수","상황"]
H=lambda t:hashlib.sha256(("eq-hw|"+t).encode()).hexdigest()
N=lambda s:re.sub(r"\s+","",unicodedata.normalize("NFC",s))
def P(n):
    if re.fullmatch(r"[0-9a-f]{6,20}(\.json)?",n):
        m=list(D.glob(n.replace(".json","")+"*.json"))
        if len(m)==1: return m[0]
    return D/(H(N(n))[:20]+".json")
def rd(n):
    if not P(n).exists(): sys.exit("등록되지 않은 학생")
    return json.loads(P(n).read_text())
def wr(n,d): P(n).write_text(json.dumps(d,ensure_ascii=False,indent=1)+"\n")
def tr(d,i): return next((t for t in d["tracks"] if t["id"]==i),None)
def newid(d): return max([t["id"] for t in d["tracks"]]+[q["tr"] for x in d["days"] for q in x["qs"]]+[0])+1
def concepts(f):
    c=json.loads(open(f).read())
    if not c or not all(isinstance(x,str) and x.strip() for x in c): sys.exit("개념.json은 비어 있지 않은 문자열 목록")
    return c
def asked(d,i,before):
    return [(x["date"],q) for x in d["days"] if x["date"]<before for q in x["qs"] if q["tr"]==i]
def plan(d,date):
    """[(track, 문항수)] 주문한 개념 먼저, 그다음 틀린 개념, 안 낸 개념, 오래된 개념 순"""
    ts=[t for t in d["tracks"] if not t.get("off")]
    if not ts: sys.exit("출제할 개념이 없음")
    last=lambda t:(asked(d,t["id"],date) or [("",0)])[-1][0]
    pr=sorted([t for t in ts if t.get("prio")],key=lambda t:(last(t),t["id"]))[:10]
    n=collections.OrderedDict((t["id"],1) for t in pr); left=10-len(n)
    while left and any(n[t["id"]]<t["prio"] for t in pr):
        for t in pr:
            if left and n[t["id"]]<t["prio"]: n[t["id"]]+=1; left-=1
    rest=sorted([t for t in ts if not t.get("prio")],key=lambda t:(t.get("ok") is not False,last(t),t["id"])) or pr
    while left:
        for t in rest:
            if left: n[t["id"]]=n.get(t["id"],0)+1; left-=1
    return [(tr(d,i),k) for i,k in n.items()]
def lasttypes(d,i,date):
    a=asked(d,i,date); return {q["t"] for x,q in a if x==a[-1][0]} if a else set()
def errs(day):
    e=[]
    if not re.fullmatch(r"\d{4}-\d\d-\d\d",day.get("date","")): e.append("date 형식")
    if not day.get("title"): e.append("title 없음")
    if len(day["qs"])!=10: e.append(f"{len(day['qs'])}문제 (10문제여야 함)")
    for i,q in enumerate(day["qs"],1):
        if q.get("k")!="ox": e.append(f"{i}번 OX가 아님"); continue
        if q.get("ans") not in (1,2): e.append(f"{i}번 정답 번호")
        if not isinstance(q.get("tr"),int): e.append(f"{i}번 tr(개념 번호) 없음")
        if q.get("lv") not in range(1,6): e.append(f"{i}번 lv는 1~5")
        if q.get("t") not in TYPES: e.append(f"{i}번 유형 t는 {TYPES} 중 하나")
        for f in("tag","prompt","exp"):
            if not q.get(f): e.append(f"{i}번 {f} 없음")
        for lab,ph,hint,o in q.get("ev",[]):
            if ph not in ("\n".join(q["s"]) if q.get("s") else q["prompt"]): e.append(f"{i}번 ev '{ph}' 가 본문에 없음")
    return e
def fits(d,day):
    e=[]
    if datetime.date.fromisoformat(day["date"]).weekday()>4: e.append("주말에는 출제하지 않음")
    pl=plan(d,day["date"]); cnt=collections.Counter(q["tr"] for q in day["qs"])
    want={t["id"]:k for t,k in pl}
    if dict(cnt)!=want: e.append(f"개념별 문항 수가 plan과 다름: 필요 {want} / 지금 {dict(cnt)}")
    npr=sum(k for t,k in pl if t.get("prio"))
    if any(not (tr(d,q["tr"]) or {}).get("prio") for q in day["qs"][:npr]): e.append(f"선생님이 주문한 개념이 1~{npr}번에 와야 함")
    for t,k in pl:
        qs=[q for q in day["qs"] if q["tr"]==t["id"]]
        if any(q["lv"]!=t["lv"] for q in qs): e.append(f"개념 {t['id']}는 레벨 {t['lv']}로 내야 함")
        bad=lasttypes(d,t["id"],day["date"])&{q["t"] for q in qs}
        if bad: e.append(f"개념 {t['id']}가 지난번과 같은 유형: {bad}")
        if len({q["t"] for q in qs})<len(qs): e.append(f"개념 {t['id']}의 문제끼리 유형이 같음")
    old={(q["prompt"],*q.get("s",[])) for x in d["days"] if x["date"]!=day["date"] for q in x["qs"]}
    for i,q in enumerate(day["qs"],1):
        if (q["prompt"],*q.get("s",[])) in old: e.append(f"{i}번이 지난 과제와 똑같음")
    o=sum(q["ans"]==1 for q in day["qs"])
    if not 4<=o<=6: e.append(f"O가 {o}개 (4~6개여야 함)")
    if re.search(r"(.)\1{3}","".join(str(q["ans"]) for q in day["qs"])): e.append("같은 답이 4번 이어짐")
    return e
def result(d,date,score,wrong):
    x=next((y for y in d["days"] if y["date"]==date),None)
    if not x: sys.exit("그 날짜의 과제가 없음")
    if x.get("done"): sys.exit("이미 반영한 날짜")
    m=re.fullmatch(r"\s*(\d+)\s*/\s*(\d+)\s*",score)
    bad={int(n) for n in re.findall(r"(\d+)번\([OX]→[OX]\)",wrong)}
    if not m or int(m[2])!=len(x["qs"]) or int(m[2])-int(m[1])!=len(bad): sys.exit(f"점수({score})와 틀린 문제 {sorted(bad)}가 맞지 않음. 반영하지 않음")
    by=collections.OrderedDict()
    for i,q in enumerate(x["qs"],1): by.setdefault(q["tr"],[]).append((q["lv"],i not in bad))
    for i,r in by.items():
        t=tr(d,i)
        if not t: continue
        lv=max(l for l,_ in r); ok=all(k for _,k in r); old=t["lv"]; newer=date>=t.get("d","")
        if ok:
            t["lv"]=min(5,max(t["lv"],lv+1) if not newer else lv+1)
            if newer: t["win"]=t.get("win",0)+1 if lv==5 else 0
            if t.pop("prio",None): print(f"  주문 개념 {i} 맞힘: 우선 출제 끝, 일반 개념으로 계속 출제")
        else:
            if newer: t["lv"]=lv
            t["win"]=0
        if newer or not ok: t["ok"]=ok
        if newer: t["d"]=date
        print(f"  개념 {i} {'맞힘' if ok else '틀림'} Lv.{old} → Lv.{t['lv']}"+("  ★5레벨을 두 번 연속 맞힘" if t.get("win",0)>=2 else "")+f"  {t['concept']}")
    x["done"]=f"{m[1]} / {m[2]}"
def main(a):
    if not a: sys.exit(__doc__)
    c,a=a[0],a[1:]
    if c=="add":
        if P(a[0]).exists(): sys.exit("이미 있는 학생")
        wr(a[0],{"active":True,"stack":True,"topic":a[1],"tracks":[{"id":i,"concept":x,"lv":1} for i,x in enumerate(concepts(a[2]),1)],"days":[]})
    elif c=="topic":
        d=rd(a[0]); n=newid(d); d["topic"]=a[1]
        d["tracks"]=[t for t in d["tracks"] if t.get("prio")]+[{"id":i,"concept":x,"lv":1} for i,x in enumerate(concepts(a[2]),n)]; wr(a[0],d)
    elif c=="order":
        d=rd(a[0]); lv=int(a[2]) if len(a)>2 else 1; k=int(a[3]) if len(a)>3 else 3
        if lv not in range(1,6) or k not in range(1,11): sys.exit("레벨 1~5, 문항수 1~10")
        i=newid(d); d["tracks"].append({"id":i,"concept":a[1],"lv":lv,"prio":k}); wr(a[0],d); print(f"주문 개념 {i} 등록")
    elif c=="show":
        d=rd(a[0]); print(P(a[0]).name,"| 주제",d["topic"],"| 자동 출제",d["active"],"| 누적",d.get("stack",True))
        for t in d["tracks"]: print(f"  개념 {t['id']} Lv.{t['lv']} {'[주문]' if t.get('prio') else ''}{ {True:'맞힘',False:'틀림'}.get(t.get('ok'),'결과 없음')} {t['concept']}")
        for x in d["days"]: print(" ",x["date"],x["title"],x.get("done","마감" if x.get("skip") else "미완료"))
    elif c=="plan":
        d=rd(a[0]); print("유형:",TYPES)
        for t,k in plan(d,a[1]):
            print(f"\n개념 {t['id']} × {k}문제, Lv.{t['lv']} {'[선생님 주문: 맨 앞에]' if t.get('prio') else ''}{ {True:'지난번 맞힘',False:'지난번 틀림: 같은 난이도로 다시'}.get(t.get('ok'),'')}\n  {t['concept']}\n  쓰면 안 되는 유형: {sorted(lasttypes(d,t['id'],a[1])) or '없음'}")
            for x,q in asked(d,t["id"],a[1])[-6:]: print(f"  지난 문제 {x} Lv.{q['lv']} [{q['t']}] {q['prompt']} | {' / '.join(q.get('s',[]))} | {'OX'[q['ans']-1]}")
    elif c=="day":
        d=rd(a[0]); x=json.loads(open(a[1]).read()); y=next((y for y in d["days"] if y["date"]==x["date"]),None)
        if y and y.get("done"): sys.exit("이미 제출한 날짜는 바꿀 수 없음")
        e=errs(x) or fits(d,x)
        if e: sys.exit("\n".join(e))
        d["days"]=sorted([y for y in d["days"] if y["date"]!=x["date"]]+[x],key=lambda y:y["date"]); wr(a[0],d)
    elif c=="result": d=rd(a[0]); result(d,a[1],a[2],a[3] if len(a)>3 else ""); wr(a[0],d)
    elif c=="stack":
        for f in ([P(a[0])] if a[0]!="전체" else sorted(D.glob("*.json"))):
            d=rd(f.name)
            if a[1]=="on" and not d.get("stack",True):
                for x in d["days"][:-1]:
                    if not x.get("done"): x["skip"]=True
            d["stack"]={"on":True,"off":False}[a[1]]; wr(f.name,d)
    elif c=="clear":
        for f in ([P(a[0])] if a[0]!="전체" else sorted(D.glob("*.json"))):
            d=rd(f.name); gone=[x["date"] for x in d["days"] if not x.get("done")]
            d["days"]=[x for x in d["days"] if x.get("done")]; wr(f.name,d); print(f.name,"지움:",gone)
    elif c=="check":
        bad=0
        for f in D.glob("*.json"):
            d=json.loads(f.read_text())
            if len({x["date"] for x in d["days"]})!=len(d["days"]): bad=1; print(f.name,"날짜 중복")
            for x in d["days"]:
                for e in errs(x): bad=1; print(f.name,x["date"],e)
        print("문제 있음" if bad else "이상 없음"); sys.exit(bad)
    else: sys.exit(__doc__)
if __name__=="__main__": main(sys.argv[1:])
