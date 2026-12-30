# 듣기평가 달력

학생 주소: https://moneyrain3636-lab.github.io/english-quiz/listening/

- `index.html` 달력, `quiz.html` 문제 화면 (공통, 매주 바꾸지 않음)
- `schedule.json` 날짜별 배정. `password`는 모든 학생의 해설 암호
- `sets/<세트ID>/` `set.json`(문제·대본)과 `q01.mp3`…(음원). 세트ID: `t<유형 두 자리>-s<세트 번호>`

- `version` `quiz.html`을 고치면 이 값도 바꾼다 (학생 브라우저에 저장된 옛 화면이 열리는 것을 막음)
- `submitUrl` 제출을 받는 Apps Script 웹 앱 주소. 구글 시트 "듣기평가 과제 제출"로만 저장된다 (코드: `tools/submit_receiver.gs`)

## 매주 변형문제 넣기
1. 유형은 `cycle.start`부터 평일(월~금)마다 하나씩 01→12→01 순서로 끊김 없이 이어지고, 한 바퀴 돌 때마다 SET 번호가 1씩 오른다 (달력의 옅은 글씨가 배정 순서). 같은 유형의 직전 세트 `set.json`과 같은 구조로 새 세트를 만든다 (소재·정답 이유·정답 번호를 바꾸고, 발문 형식과 문항 수는 유지).
2. `ev`의 구절은 대본(`s`)에 글자 그대로 있어야 한다. `sc`의 { }는 외울 표현 표시.
3. `tools/make_audio.py <세트ID>`로 음원을 만든다.
4. `schedule.json`의 다음 주 평일 5일에 세트를 추가하고 main에 올린다. 지난 날짜와 이미 배정된 세트는 고치지 않는다.
