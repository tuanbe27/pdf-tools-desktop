"use strict";
const assert = require("node:assert/strict");
const {suggest,project,lowConfidence} = require("../ocr/suggestions.cjs");
function corrected(s){return project(s,suggest(s));}
for (const [text,out] of [
  ["Đo điện trở 12 Q ở hai đầu.","Đo điện trở 12 Ω ở hai đầu."],
  ["Chiều dài 40 um.","Chiều dài 40 µm."],
  ["Tính độ biến thiên nhiệt độ AT.","Tính độ biến thiên nhiệt độ ΔT."],
  ["At = 10 °C","ΔT = 10 °C"],
  ["Gia tốc: 7,5 m/s°.","Gia tốc: 7,5 m/s²."],
  ["Tần số góc ký hiệu là ø.","Tần số góc ký hiệu là ω."],
  ["Quãng đường 3.5 km.","Quãng đường 3,5 km."],
]) assert.equal(corrected(text),out,text);
for (const text of [
  "Mã phiên bản 3.5; các mục 3.5.1 và 2.4.2.",
  "Địa chỉ 192.168.1.1 m",
  "Mục 3.5 m ở bảng ký hiệu đoạn văn.",
  "Phiên bản 3.5 m đang dùng.",
  "Phần 3.5 V gồm hai khái niệm.",
  "Ngày 12.03.2026 và mã x1.5V",
  "Mẫu 34 QZ; không đọc mã Q thành ôm.",
  "Ta có AT = 4.",
  "Nhãn ø là mã vùng.",
  "Hãy nói um thật rõ."
]) assert.deepEqual(suggest(text),[],text);
const makeBlocks=s=>[{paragraphs:[{lines:[{words:[{symbols:s}]}]}]}];
const syms=[{text:"đ",confidence:43},{text:"ơ",confidence:61},{text:"m",confidence:98},{text:"ũ",confidence:70}];
assert.deepEqual(lowConfidence("đơ\nmũ\n",makeBlocks(syms)),[
  {start:0,end:2,confidence:43},{start:4,end:5,confidence:70},
]);
assert.deepEqual(lowConfidence("đơ mũ x",makeBlocks(syms)),[]);
assert.deepEqual(lowConfidence("đơ mữ",makeBlocks(syms)),[]);
assert.equal(corrected("😀 3.5 km"),"😀 3,5 km");
console.log("Gợi ý theo ngữ cảnh và căn confidence: đạt kiểm tra.");
