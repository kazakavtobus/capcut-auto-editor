import test from "node:test";
import assert from "node:assert/strict";
import {parseDate,localDate,shift,trackName,releaseKey,sourceDate} from "./worker.mjs";
test("release dates from chat and New Year",()=>{
 assert.equal(parseDate("23.12","2026-12-15"),"2026-12-23");
 assert.equal(parseDate("06.01","2026-12-15"),"2027-01-06");
 assert.equal(parseDate("13.01","2026-12-15"),"2027-01-13");
 assert.equal(parseDate("30.02","2026-12-15"),null);
 assert.equal(parseDate("31.04.2027","2026-12-15"),null);
 assert.equal(parseDate("2026-12-10","2026-12-15"),"2026-12-10");
 assert.equal(parseDate("Релиз: 28.12","2026-12-15"),"2026-12-28");
 assert.equal(parseDate("тут нет даты","2026-12-15"),null);
});
test("Moscow date and calendar shift",()=>{
 assert.equal(localDate(Date.parse("2026-12-31T21:00:00Z")),"2027-01-01");
 assert.equal(shift("2026-12-31",1),"2027-01-01");
});
test("audio and finished video filtering",()=>{
 assert.equal(trackName({audio:{file_name:"Маджи - Малышка (TT).mp3"}}),"Маджи - Малышка");
 assert.equal(trackName({document:{file_name:"Ночной Хулиган - Тайны (ТТ).mp3"}}),"Ночной Хулиган - Тайны");
 assert.equal(trackName({document:{file_name:"finished.mp4",mime_type:"video/mp4"}}),null);
});

test("forwarded track name and original date",()=>{
 assert.equal(releaseKey("Маджи — Малышка"),releaseKey("  МАДЖИ -  Малышка  "));
 assert.notEqual(releaseKey("Маджи — Малышка"),releaseKey("Маджи — Дурманит"));
 const msg={date:Date.parse("2027-01-02T10:00:00Z")/1000,forward_origin:{date:Date.parse("2026-12-15T10:00:00Z")/1000}};
 assert.equal(parseDate("23.12",sourceDate(msg)),"2026-12-23");
 assert.equal(parseDate("06.01",sourceDate(msg)),"2027-01-06");
 assert.equal(sourceDate({date:msg.date}),"2027-01-02");
});
