import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { Workbook, SpreadsheetFile } from '@oai/artifact-tool';

// Run with the bundled @oai/artifact-tool dependency, from any directory.
const out = path.dirname(fileURLToPath(import.meta.url));
const book = Workbook.create();
const sheet = book.worksheets.add('Chi phí');
const cell = address => sheet.getRange(address);
const put = (address, value) => { cell(address).values = [[value]]; };
const formula = (address, value) => { cell(address).formulas = [['=' + value]]; };
function band(row, title) {
  const range = cell('A' + row + ':H' + row);
  range.merge();
  range.values = [[title]];
  range.format.fill = '#144942';
  range.format.font.bold = true;
  range.format.font.color = '#FFFFFF';
}
function heading(row, labels) {
  const range = cell('A' + row + ':H' + row);
  range.values = [labels];
  range.format.fill = '#CEE7DF';
  range.format.font.bold = true;
}
function validate(range, rule, message) {
  cell(range).dataValidation = {
    allowBlank: true, rule,
    errorAlert: { style: 'stop', title: 'Kiểm tra đầu vào', message },
  };
}
const nonnegativeRule = { type: 'decimal', operator: 'greaterThanOrEqual', formula1: 0 };
for (const range of ['B6', 'C15:D24', 'E27:E31', 'B35']) {
  validate(range, nonnegativeRule, 'Nhập số từ 0 trở lên. Để trống nếu chưa biết.');
}
validate('B5', { type: 'custom', formula1: 'AND(ISNUMBER(B5),B5>0,B5<=$B$4)' },
  'Nhập số phút lớn hơn 0 và tối đa 90.');
validate('C35', { type: 'decimal', operator: 'between', formula1: 0, formula2: 1 },
  'Nhập tỷ lệ từ 0% đến 100%.');

band(1, 'Một công việc Marketing  /  Đối soát công và chi phí • VND');
for (const [address, value] of Object.entries({
  A3: 'Mã việc / revision', A4: 'Trần phút công đề xuất', B4: 90,
  A5: 'Trần phút PO duyệt (≤90)', A6: 'Trần PO duyệt (VND)', A7: 'Tổng phút đã ghi',
  A8: 'VND đã ghi (gồm phân bổ)', A9: 'Tổng VND đã đối soát', D3: 'Phút còn lại',
  D4: 'VND còn lại', D5: 'Kiểm thời gian', D6: 'Kiểm tiền', D7: 'Chứng từ / đầu vào',
  D8: 'Kiểm phân bổ', D9: 'Kiểm giá trị số',
})) put(address, value);

// ISBLANK distinguishes missing inputs from pasted empty-string formulas.
// Paste can bypass Excel entry validation, so calculations check each input again.
const invalidNumber = (a, extra = '') =>
  'IFERROR(AND(NOT(ISBLANK(' + a + ')),OR(NOT(ISNUMBER(' + a + ')),' + a + '<0' + extra + ')),TRUE)';
const meaningfulText = a =>
  'IFERROR(AND(ISTEXT(' + a + '),LEN(TRIM(CLEAN(SUBSTITUTE(' + a + ',CHAR(160)," "))))>0),FALSE)';
function rowStatus(row, numericAddresses, textAddresses, extraBounds = {}) {
  const invalid = numericAddresses.map(a => invalidNumber(a, extraBounds[a])).join(',');
  const present = [...numericAddresses.map(a => 'ISNUMBER(' + a + ')'), ...textAddresses.map(meaningfulText)].join(',');
  formula('H' + row, 'IF(OR(' + invalid + '),"SAI SỐ",IF(AND(' + present + '),"ĐỦ","CHƯA ĐỦ"))');
}
band(11, 'Nhập vào ô xanh. Dừng cấp thêm việc khi chưa duyệt trần, hết dư hoặc vượt trần.');
band(13, 'Công của ca này • cộng phút của từng người, kể cả khi làm đồng thời');
heading(14, ['Hạng mục','Ngày / mã vai','Phút thực','VND / giờ','', 'Thành tiền VND','Mã căn cứ riêng tư','Kiểm dòng']);
const labor = ['Giao brief / điều phối','Quyền nguồn / consent','Editor · chuẩn bị bản đầu của ca',
  'QA · đọc và duyệt lần đầu','Practitioner · sử dụng','Observer · quan sát','Editor · rework',
  'QA · kiểm lại sau sửa','Người nhận · quyết định','Đối soát và bàn giao'];
labor.forEach((label, i) => {
  const n = i + 15;
  put('A' + n, label);
  rowStatus(n, ['C' + n, 'D' + n], ['G' + n]);
  formula('F' + n, 'IF(AND(H' + n + '<>"SAI SỐ",COUNT(C' + n + ':D' + n + ')=2),C' + n + '*D' + n + '/60,"")');
});
heading(26, ['Khoản trực tiếp','Ngày / mã khoản','','','Số tiền VND','Thành tiền VND','Mã căn cứ riêng tư','Kiểm dòng']);
['Bồi dưỡng ngoài đơn giá','Vật liệu','Compute / provider','Lưu trữ / giao nhận','Chi trực tiếp khác'].forEach((label, i) => {
  const n = i + 27;
  put('A' + n, label);
  rowStatus(n, ['E' + n], ['G' + n]);
  formula('F' + n, 'IF(AND(H' + n + '<>"SAI SỐ",ISNUMBER(E' + n + ')),E' + n + ',"")');
});
band(33, 'Phân bổ bản đầu đã tạo từ trước • loại phần đã tính ở ca này');
heading(34, ['Tài sản / revision gốc','Giá gốc VND','Tỷ lệ phân bổ','Cơ sở phân bổ','','Phần tính vào ca','Mã sổ / chứng từ','Kiểm dòng']);
rowStatus(35, ['B35','C35'], ['A35','D35','G35'], { C35: ',C35>1' });
formula('F35', 'IF(AND(H35<>"SAI SỐ",COUNT(B35:C35)=2),B35*C35,"")');
formula('E8', 'H35');
const wrongCap = 'OR(' + invalidNumber('B5', ',B5=0,B5>B4') + ',' + invalidNumber('B6') + ')';
formula('E9', 'IF(OR(' + wrongCap + ',COUNTIF(H15:H24,"SAI SỐ")+COUNTIF(H27:H31,"SAI SỐ")>0,H35="SAI SỐ"),"SAI SỐ",IF(COUNT(B5:B6,C15:D24,E27:E31,B35:C35)=0,"CHƯA NHẬP","SỐ ĐÃ NHẬP HỢP LỆ"))');
formula('E7', 'IF(E9="SAI SỐ","SAI SỐ",IF(AND(' + meaningfulText('B3') +
  ',ISNUMBER(B5),ISNUMBER(B6),COUNTIF(H15:H24,"ĐỦ")=10,COUNTIF(H27:H31,"ĐỦ")=5,H35="ĐỦ"),"ĐỦ","CHƯA ĐỦ"))');
formula('B7', 'IF(OR(E9="SAI SỐ",COUNT(C15:C24)=0),"",SUM(C15:C24))');
formula('B8', 'IF(OR(E9="SAI SỐ",COUNT(F15:F24,F27:F31,F35)=0),"",SUM(F15:F24,F27:F31,F35))');
formula('B9', 'IF(E7="ĐỦ",B8,"")');
formula('E3', 'IF(AND(E7="ĐỦ",ISNUMBER(B7)),B5-B7,"")');
formula('E4', 'IF(AND(E7="ĐỦ",ISNUMBER(B8)),B6-B8,"")');
function budgetStatus(total, cap) {
  return 'IF(ISBLANK(' + cap + '),"CHỜ PO",IF(NOT(ISNUMBER(' + total + ')),"CHƯA ĐO",IF(' + total + '>' + cap +
    ',"VƯỢT TRẦN",IF(' + total + '=' + cap + ',"HẾT DƯ",IF(E7="ĐỦ","CÒN DƯ","TẠM TÍNH")))))';
}
formula('E5', 'IF(E9="SAI SỐ","SAI SỐ",IF(AND(ISNUMBER(B7),B7>B4),"VƯỢT 90 PHÚT",' + budgetStatus('B7','B5') + '))');
formula('E6', 'IF(E9="SAI SỐ","SAI SỐ",' + budgetStatus('B8','B6') + ')');
band(37, 'Giá gốc gồm công và chi trực tiếp của bản lịch sử. Kiểm tổng tỷ lệ qua các ca trong sổ tài sản ≤100%.');
band(38, 'Để trống số chưa biết. Mỗi số 0 cần căn cứ. B8 cộng các khoản đã ghi. B9 cần trần đã duyệt và đủ 16 khoản có căn cứ.');
band(39, 'SAI SỐ khóa tổng và số dư. CHƯA ĐỦ giữ số đã ghi để phát hiện vượt trần sớm. Chỉ dùng mã chứng từ trong bản riêng tư.');
for (const [column, width] of Object.entries({ A:36,B:22,C:16,D:26,E:23,F:22,G:32,H:17 })) {
  cell(column + '1:' + column + '39').format.columnWidth = width;
}
cell('A1:H39').format.rowHeight = 21;
for (const range of ['B3','B5:B6','B15:D24','G15:G24','B27:B31','E27:E31','G27:G31','A35:D35','G35']) cell(range).format.fill = '#E6F2FA';
cell('C35').setNumberFormat('0.0%');
for (const range of ['B6','B8:B9','E4','D15:D24','E27:F31','F15:F24','B35','F35']) {
  cell(range).setNumberFormat('#,##0.00;[Red](#,##0.00);0.00');
}
// Write the public template before applying any synthetic test inputs.
const xlsx = await SpreadsheetFile.exportXlsx(book);
await xlsx.save(path.join(out, '06-CHI-PHI.xlsx'));
const preview = await book.render({sheetName:'Chi phí',range:'A1:H39',format:'png',scale:0.8});
await fs.writeFile(path.join(out, 'preview.png'), new Uint8Array(await preview.arrayBuffer()));
const cases = [];
function test(name, run) {
  run();
  cases.push({ name, result: 'PASS' });
}
const check = (a, expected) => assert.equal(cell(a).values[0][0], expected, a);
function fillComplete() {
  put('B3','synthetic-revision'); put('B5',90); put('B6',150000);
  for (let n = 15; n <= 24; n++) {
    put('C' + n,9); put('D' + n,60000); put('G' + n,'synthetic');
  }
  for (let n = 27; n <= 31; n++) { put('E' + n,1000); put('G' + n,'synthetic'); }
  put('A35','synthetic-revision'); put('B35',100000); put('C35',0.5);
  put('D35','synthetic'); put('G35','synthetic');
}
test('empty template', () => { check('E5','CHỜ PO'); check('E6','CHỜ PO'); check('E7','CHƯA ĐỦ'); check('E9','CHƯA NHẬP'); check('B9',''); });
test('partial ledger flags existing overspend', () => {
  put('B5',90); put('B6',150000); put('C21',91); put('D21',120000);
  check('E5','VƯỢT 90 PHÚT'); check('E6','VƯỢT TRẦN'); check('E7','CHƯA ĐỦ'); check('E4','');
});
test('partial ledger under cap', () => { put('C21',1); check('E5','TẠM TÍNH'); check('E6','TẠM TÍNH'); check('E3',''); });
fillComplete();
test('complete allocation and cumulative labor including rework', () => {
  check('F21',9000); check('F22',9000); check('B7',90); check('F35',50000); check('B9',145000);
  check('E5','HẾT DƯ'); check('E6','CÒN DƯ'); check('E4',5000);
});
test('signed headroom after actual overrun', () => {
  put('B5',80); put('B6',100000); check('E5','VƯỢT TRẦN'); check('E6','VƯỢT TRẦN');
  check('E3',-10); check('E4',-45000);
});
fillComplete();
for (const [a,bad,good] of [
  ['B5',0,90],['B5',91,90],['B5',-1,90],['B6',-1,150000],['C21',-9,9],['D22',-10,60000],
  ['E31',-1,1000],['B35',-100,100000],['C35',-0.1,0.5],['C35',1.01,0.5],
  ['C15','abc',9],['D15',' ',60000],['E27',true,1000],['B35','unknown',100000],
]) {
  test(a + ' rejects ' + JSON.stringify(bad), () => {
    put(a,bad); check('E9','SAI SỐ'); check('E7','SAI SỐ'); check('B7',''); check('B8','');
    check('B9',''); check('E3',''); check('E4',''); check('E5','SAI SỐ'); check('E6','SAI SỐ');
    put(a,good); check('B9',145000);
  });
}
for (const input of ['"75"','1/0','""']) {
  test('pasted formula ' + input, () => { formula('C21',input); check('E9','SAI SỐ'); check('B9',''); put('C21',9); });
}
for (const [a,value] of [['G22','  '],['G27',true],['G35',0],['D35','\u00a0'],['B3',' ']]) {
  test(a + ' requires meaningful reference', () => {
    put(a,value); check('E7','CHƯA ĐỦ'); check('B9',''); check('E4',''); put(a,'synthetic'); check('B9',145000);
  });
}
test('zero is legitimate with receipts', () => {
  for (let n = 15; n <= 24; n++) { put('C' + n,0); put('D' + n,0); }
  for (let n = 27; n <= 31; n++) put('E' + n,0);
  put('B6',0); put('B35',0); put('C35',0); check('E6','HẾT DƯ'); check('B9',0);
});
await fs.writeFile(path.join(out, 'cost-tests.json'), JSON.stringify({ cases, total:cases.length }, null, 2) + '\n');
console.log(cases.length + ' cost scenarios passed');
