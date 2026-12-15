import test from "node:test";
import assert from "node:assert/strict";
import {parseDate,localDate,shift,trackName,releaseKey,sourceDate,albumDates,displayTrack,renderReleaseList,renderAdded} from "./worker.mjs";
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

test("album caption applies to all attachments in either order",()=>{
 const a={message_id:1,explicit_date:null},b={message_id:2,explicit_date:"2026-12-28"},c={message_id:3,explicit_date:null};
 assert.deepEqual(albumDates([a,b,c]).map(x=>x.release_date),Array(3).fill("2026-12-28"));
 assert.deepEqual(albumDates([b,a,c]).map(x=>x.release_date),Array(3).fill("2026-12-28"));
 assert.equal(albumDates([a,c])[0].release_date,null);
 assert.equal(albumDates([a,b,{explicit_date:"2026-12-29"}])[0].release_date,null);
});

test("release list presentation, escaping and version labels",()=>{
 assert.deepEqual(displayTrack("Арчик_Твоя_красота_твоё_оружие_TT4"),{name:"Арчик Твоя красота твоё оружие",version:"TT4"});
 assert.deepEqual(displayTrack("Арчик - Ты моя (ТТ2)"),{name:"Арчик — Ты моя",version:"TT2"});
 const html=renderReleaseList({cmd:"releases",today:"2026-12-15",page:0,pages:1,counts:{total:2,done:1,pending:1},rows:[{title:"A & B <demo>",release_date:"2026-12-16",status:"pending"},{title:"Another (TT1)",release_date:"2026-12-16",status:"done"}]});
 assert.ok(html.includes("A &amp; B &lt;demo&gt;"));
 assert.ok(html.includes("ЗАВТРА"));
 assert.equal((html.match(/📅/g)||[]).length,1);
 assert.ok(html.includes("50%"));
 assert.ok(html.includes("<code>TT1</code>"));
});

test("confirmation groups by date, escapes HTML, includes version",()=>{
 const html=renderAdded([{title:"Artist <X> (TT2)",release_date:"2026-12-28"},{title:"Artist & Y (TT1)",release_date:"2026-12-28"}]);
 assert.ok(html.includes("Добавлено: 2"));
 assert.ok(html.includes("Artist &lt;X&gt;"));
 assert.ok(html.includes("Artist &amp; Y"));
 assert.ok(html.includes("<code>TT2</code>"));
 assert.equal((html.match(/📅/g)||[]).length,1);
});
