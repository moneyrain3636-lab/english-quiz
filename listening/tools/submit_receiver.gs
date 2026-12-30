/**
 * @OnlyCurrentDoc
 * 듣기평가 과제 제출 받기 (구글 시트 "듣기평가 과제 제출"의 확장 프로그램 > Apps Script에 붙여 넣은 코드)
 */
const HEAD = ['제출 시각', '학생 이름', '듣기 날짜', '유형', '세트', '맞은 개수', '전체 문항', '틀린 개수', '틀린 문제 (고른 답→정답)', 'Easy 모드', '제출 횟수'];

function doGet() { return out_({ ok: true, app: 'listening' }); }

function doPost(e) {
  const lock = LockService.getScriptLock();
  try {
    lock.waitLock(20000);
    const d = JSON.parse(e.postData.contents);
    if (d.kind !== 'listening' || !d.name || !/^\d{4}-\d{2}-\d{2}$/.test(d.day)) throw new Error('잘못된 제출');
    const sh = SpreadsheetApp.getActiveSpreadsheet().getSheets()[0];
    if (sh.getRange(1, HEAD.length).getValue() !== HEAD[HEAD.length - 1]) {
      sh.getRange(1, 1, 1, HEAD.length).setValues([HEAD]).setFontWeight('bold').setBackground('#1f3a68').setFontColor('#ffffff');
      sh.setFrozenRows(1);
      [150, 100, 100, 210, 70, 80, 80, 80, 360, 220, 80].forEach((w, i) => sh.setColumnWidth(i + 1, w));
    }
    const name = t_(d.name, 30), type = t_(d.type, 60), set = t_(d.set, 20);
    const last = sh.getLastRow();
    const n = last < 2 ? 1 : sh.getRange(2, 2, last - 1, 4).getDisplayValues()
      .filter(r => r[0] === name && r[1] === d.day && r[2] === type && r[3] === set).length + 1;
    const now = Utilities.formatDate(new Date(), 'Asia/Seoul', 'yyyy-MM-dd HH:mm:ss');
    const row = sh.getRange(last + 1, 1, 1, HEAD.length);
    row.setNumberFormat('@');
    row.setValues([[now, name, d.day, type, set, String(Number(d.score) || 0), String(Number(d.total) || 0), String(Number(d.wrongCount) || 0), t_(d.wrong, 500), t_(d.easy, 200), String(n)]]);
    return out_({ ok: true, count: n });
  } catch (err) {
    return out_({ ok: false, error: String(err.message || err) });
  } finally { lock.releaseLock(); }
}

function t_(v, max) { return String(v == null ? '' : v).slice(0, max).replace(/^[=+\-@]/, "'$&"); }
function out_(o) { return ContentService.createTextOutput(JSON.stringify(o)).setMimeType(ContentService.MimeType.JSON); }
