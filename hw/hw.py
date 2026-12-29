#!/usr/bin/env python3
"""학생별 과제 데이터 관리. 학생 이름과 비밀번호는 저장소에 글자로 남기지 않는다.
  hw.py add 이름 비번 "주제"      학생 추가
  hw.py pw 이름 새비번            비밀번호 변경
  hw.py show 이름                 상태 보기
  hw.py topic 이름 "주제" 레벨    주제, 레벨(1~5) 변경 (points는 JSON에서 직접 수정)
  hw.py day 이름 파일.json        하루치 과제 넣기 {date,title,level,qs[]} (같은 날짜는 교체)
  hw.py done 이름 날짜 "8 / 10"   제출완료 기록
  hw.py check                     전체 검사
"""
import sys,json,hashlib,unicodedata,re,pathlib
D=pathlib.Path(__file__).parent
H=lambda t:hashlib.sha256(("eq-hw|"+t).encode()).hexdigest()
N=lambda s:re.sub(r"\s+","",unicodedata.normalize("NFC",s))
P=lambda n:D/(H(N(n))[:20]+".json")
def rd(n):
    if not P(n).exists(): sys.exit("등록되지 않은 학생")
    return json.loads(P(n).read_text())
def wr(n,d): P(n).write_text(json.dumps(d,ensure_ascii=False,indent=1)+"\n")
def errs(day):
    e=[]
    if not re.fullmatch(r"\d{4}-\d\d-\d\d",day.get("date","")): e.append("date 형식")
    if day.get("level") not in range(1,6): e.append("level은 1~5")
    if not day.get("title"): e.append("title 없음")
    if len(day["qs"])!=10: e.append(f"{len(day['qs'])}문제 (10문제여야 함)")
    for i,q in enumerate(day["qs"],1):
        n=2 if q["k"]=="ox" else len(q.get("opts",[]))
        if q["k"] not in("ox","mc") or (q["k"]=="mc" and n!=5): e.append(f"{i}번 보기 수 {n}")
        if q["ans"] not in range(1,n+1): e.append(f"{i}번 정답 번호")
        if q["k"]=="mc" and len(set(q["opts"]))!=n: e.append(f"{i}번 보기 중복")
        for f in("tag","prompt","exp"):
            if not q.get(f): e.append(f"{i}번 {f} 없음")
        if q.get("oexp") and len(q["oexp"])!=n: e.append(f"{i}번 oexp 수")
        for lab,ph,hint,o in q.get("ev",[]):
            t=q["opts"][o-1] if o else ("\n".join(q["s"]) if q.get("s") else q["prompt"])
            if ph not in t: e.append(f"{i}번 ev '{ph}' 가 본문에 없음")
    return e
def main(a):
    if not a: sys.exit(__doc__)
    c,a=a[0],a[1:]
    if c=="add":
        if P(a[0]).exists(): sys.exit("이미 있는 학생")
        wr(a[0],{"pwh":H(N(a[0])+"|"+a[1].strip()),"active":True,"level":1,"topic":a[2],"points":[],"days":[]})
    elif c=="pw": d=rd(a[0]); d["pwh"]=H(N(a[0])+"|"+a[1].strip()); wr(a[0],d)
    elif c=="topic": d=rd(a[0]); d["topic"]=a[1]; d["level"]=int(a[2]); wr(a[0],d)
    elif c=="show":
        d=rd(a[0]); print(P(a[0]).name,"| 주제",d["topic"],"| Lv",d["level"],"| active",d["active"])
        for x in d["days"]: print(x["date"],x["title"],"Lv",x["level"],x.get("done","미완료"))
    elif c=="day":
        d=rd(a[0]); x=json.loads(open(a[1]).read()); e=errs(x)
        if e: sys.exit("\n".join(e))
        d["days"]=sorted([y for y in d["days"] if y["date"]!=x["date"]]+[x],key=lambda y:y["date"]); wr(a[0],d)
    elif c=="done":
        d=rd(a[0]); hit=[x for x in d["days"] if x["date"]==a[1]]
        if not hit: sys.exit("그 날짜의 과제가 없음")
        hit[0]["done"]=a[2]; wr(a[0],d)
    elif c=="check":
        bad=0
        for f in D.glob("*.json"):
            for x in json.loads(f.read_text())["days"]:
                for e in errs(x): bad=1; print(f.name,x["date"],e)
        print("문제 있음" if bad else "이상 없음"); sys.exit(bad)
    else: sys.exit(__doc__)
main(sys.argv[1:])
