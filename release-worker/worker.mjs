// Independent release planner. No audio files or AI services are used.
const TZ = "Europe/Moscow";
const DAY = 86400000;
export function localDate(ms=Date.now()) {
  const p = Object.fromEntries(new Intl.DateTimeFormat("en-CA",{timeZone:TZ,year:"numeric",month:"2-digit",day:"2-digit"}).formatToParts(new Date(ms)).map(x=>[x.type,x.value]));
  return p.year+"-"+p.month+"-"+p.day;
}
export function shift(date,n) { return new Date(Date.parse(date+"T00:00:00Z")+n*DAY).toISOString().slice(0,10); }
export function parseDate(input,today) {
  const text=(input||"").trim();
  const iso=text.match(/^(?:релиз\s*[:—-]?\s*)?(\d{4})-(\d{2})-(\d{2})$/iu);
  const m=text.match(/^(?:релиз\s*[:—-]?\s*)?(\d{1,2})[./](\d{1,2})(?:[./](\d{2}|\d{4}))?$/iu);
  if(!iso&&!m)return null;
  let y=iso?+iso[1]:m[3]?+m[3]+(m[3].length===2?2000:0):+today.slice(0,4);
  const mo=iso?+iso[2]:+m[2], d=iso?+iso[3]:+m[1];
  function valid(year) {
    if(year<2000||year>2100||mo<1||mo>12||d<1||d>31)return null;
    const date=new Date(Date.UTC(year,mo-1,d));
    return date.getUTCMonth()===mo-1&&date.getUTCDate()===d?date.toISOString().slice(0,10):null;
  }
  let date=valid(y);
  // Dates without a year use the next occurrence, including December -> January.
  if(!iso&&!m[3]&&(!date||date<today))date=valid(y+1);
  return date;
}
export function trackName(msg) {
  const a=msg.audio, doc=msg.document;
  if(!a&&!(doc&&(/\.mp3$/i.test(doc.file_name||"")||/^audio\//i.test(doc.mime_type||""))))return null;
  const file=a?.file_name||doc?.file_name;
  const name=file?file.replace(/\.[a-z0-9]{2,5}$/i,"").replace(/\s*\((?:TT|ТТ)\)\s*$/iu,"").trim():[a?.performer,a?.title].filter(Boolean).join(" — ");
  return name?name.slice(0,250):null;
}
const fmt=d=>d.slice(8,10)+"."+d.slice(5,7)+"."+d.slice(0,4);
const labels={pending:"🕓 Не готово",working:"⏳ В работе",done:"✅ Готово",cancelled:"❌ Отменено"};
const keyboard=(id,status)=>({inline_keyboard:[[{text:status==="done"?"↩️ Вернуть в работу":"✅ Готово",callback_data:"rel:"+(status==="done"?"pending":"done")+":"+id},{text:"⏳ В работе",callback_data:"rel:working:"+id}],[{text:"❌ Отменить",callback_data:"rel:cancelled:"+id}]]});
const allowedChat=(env,id)=>String(id)===String(env.CHAT_ID);
const owner=(env,id)=>String(id)===String(env.OWNER_ID);
const brother=(env,id)=>String(id)===String(env.BROTHER_ID);
async function tg(env,method,args) {
  let res;
  try { res=await fetch("https://api.telegram.org/bot"+env.BOT_TOKEN+"/"+method,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(args),signal:AbortSignal.timeout(12000)}); }
  catch { throw new Error("Telegram network error: "+method); }
  const data=await res.json();
  if(!data.ok){const e=new Error("Telegram "+method+": "+(data.error_code||res.status));e.code=data.error_code||res.status;throw e;}
  return data.result;
}
const query=(env,sql,...args)=>env.DB.prepare(sql).bind(...args);
const send=(env,text,extra={})=>tg(env,"sendMessage",{chat_id:env.CHAT_ID,text,...extra});
const thread=m=>m?.is_topic_message?{message_thread_id:m.message_thread_id}:{};
// Compare Unicode names without case, redundant whitespace or dash-style differences.
export function releaseKey(title) {
  return title.normalize("NFKC").toLocaleLowerCase("ru-RU").replace(/\s*[-–—]\s*/gu,"-").replace(/\s+/gu," ").trim();
}
export function sourceDate(msg) {
  const timestamp=msg.forward_origin?.date ?? msg.forward_date ?? msg.date;
  return localDate(timestamp*1000);
}
async function resolveMessage(env,id) {
  const alias=await query(env,"SELECT release_id FROM release_aliases WHERE message_id=?",id).first();
  return alias?.release_id ?? id;
}
async function sameRelease(env,name,date,exclude) {
  const {results}=await query(env,"SELECT message_id,title FROM releases WHERE release_date=? ORDER BY message_id",date).all();
  return results.find(row=>row.message_id!==exclude&&releaseKey(row.title)===releaseKey(name));
}
async function react(env,msg,emoji) {
  await tg(env,"setMessageReaction",{chat_id:env.CHAT_ID,message_id:msg.message_id,reaction:[{type:"emoji",emoji}]}).catch(()=>{});
}
async function register(env,msg,date,name,updateId) {
  const id=await resolveMessage(env,msg.message_id);
  const existing=await query(env,"SELECT message_id,source_update,release_date,title FROM releases WHERE message_id=?",id).first();
  if(existing&&existing.source_update>=updateId)return "unchanged";
  const duplicate=await sameRelease(env,name,date,id);
  if(duplicate&&!existing){
    // Retain a pointer for /status, /date and caption edits on forwarded copies.
    await query(env,"INSERT INTO release_aliases (message_id,release_id) VALUES (?,?) ON CONFLICT(message_id) DO NOTHING",msg.message_id,duplicate.message_id).run();
    await react(env,msg,"✅");
    return "duplicate";
  }
  if(duplicate&&existing){
    // Do not silently discard a distinct existing task or overwrite its status.
    return "conflict";
  }
  // An alias updates the canonical task, keeping its original message and reminder status.
  const result=await query(env,"INSERT INTO releases (message_id,title,release_date,thread_id,source_update) VALUES (?,?,?,?,?) ON CONFLICT(message_id) DO UPDATE SET title=excluded.title,release_date=excluded.release_date,thread_id=CASE WHEN ?=releases.message_id THEN excluded.thread_id ELSE releases.thread_id END,source_update=excluded.source_update,notified=CASE WHEN releases.release_date<>excluded.release_date THEN 0 ELSE releases.notified END,lease_until=CASE WHEN releases.release_date<>excluded.release_date THEN 0 ELSE releases.lease_until END WHERE excluded.source_update>releases.source_update",id,name,date,msg.is_topic_message?msg.message_thread_id:null,updateId,msg.message_id).run();
  if(result.meta.changes) await react(env,msg,"✅");
  return result.meta.changes?(existing?"saved":"added"):"unchanged";
}
// Telegram delivers each album attachment as a separate update. Only one may have a caption.
export function albumDates(rows) {
  const dates=[...new Set(rows.map(r=>r.explicit_date).filter(Boolean))];
  return rows.map(r=>({...r,release_date:r.explicit_date||(dates.length===1?dates[0]:null)}));
}
async function registerAlbum(env,msg,name,date,updateId) {
  const group=String(msg.media_group_id);
  await query(env,"INSERT INTO release_album_items (message_id,group_id,title,thread_id,explicit_date,source_update) VALUES (?,?,?,?,?,?) ON CONFLICT(message_id) DO UPDATE SET title=excluded.title,thread_id=excluded.thread_id,explicit_date=excluded.explicit_date,source_update=excluded.source_update WHERE excluded.source_update>release_album_items.source_update",msg.message_id,group,name,msg.is_topic_message?msg.message_thread_id:null,date,updateId).run();
  const {results}=await query(env,"SELECT * FROM release_album_items WHERE group_id=? ORDER BY message_id",group).all();
  const revision=Math.max(...results.map(r=>r.source_update));
  const added=[];
  for(const item of albumDates(results)){
    if(!item.release_date)continue;
    const source={message_id:item.message_id,is_topic_message:item.thread_id!=null,message_thread_id:item.thread_id};
    const result=await register(env,source,item.release_date,item.title,revision);
    if(result==="added")added.push({title:item.title,release_date:item.release_date});
  }
  if(added.length)await albumConfirmation(env,msg,group,added);
}
export function renderAdded(rows) {
  let text="<b>🏭 ТИКТОК ЗАВОД</b>\n<i>Новые релизы</i>\n\n<b>✅ Добавлено: "+rows.length+"</b>\n";
  const sorted=[...rows].sort((a,b)=>a.release_date.localeCompare(b.release_date)||a.title.localeCompare(b.title,"ru"));
  let date=null;
  for(const row of sorted){
    if(date!==row.release_date){date=row.release_date;text+="\n<b>📅 "+fmt(date)+"</b>\n";}
    const track=displayTrack(row.title);
    text+="• "+escapeHTML(track.name)+(track.version?" · <code>"+track.version+"</code>":"")+"\n";
  }
  return text+"\n<i>Напомню за день до релиза, с 10:00 МСК.</i>";
}
const addedKeyboard={inline_keyboard:[[{text:"📋 Открыть список релизов",callback_data:"list:releases:0"}]]};
async function addedConfirmation(env,msg,rows){
  return send(env,renderAdded(rows),{...thread(msg),parse_mode:"HTML",reply_markup:addedKeyboard});
}
async function albumConfirmation(env,msg,group,added){
  // Accumulate new tasks and edit a single confirmation for the whole media group.
  const prev=await query(env,"SELECT * FROM release_album_notices WHERE group_id=?",group).first();
  const rows=[...(prev?JSON.parse(prev.items_json):[]),...added];
  await query(env,"INSERT INTO release_album_notices (group_id,items_json) VALUES (?,?) ON CONFLICT(group_id) DO UPDATE SET items_json=excluded.items_json",group,JSON.stringify(rows)).run();
  if(prev?.notice_id){
    try{
      await tg(env,"editMessageText",{chat_id:env.CHAT_ID,message_id:prev.notice_id,text:renderAdded(rows),parse_mode:"HTML",reply_markup:addedKeyboard});
      return;
    }catch(e){if(e.code!==400)throw e;}
  }
  const notice=await addedConfirmation(env,msg,rows);
  await query(env,"UPDATE release_album_notices SET notice_id=? WHERE group_id=?",notice.message_id,group).run();
}
const shortcuts={"📋 Релизы":"releases","🔔 Завтра":"tomorrow","📅 7 дней":"week","⏰ Просрочено":"overdue","✅ Готово":"done","ℹ️ Помощь":"help"};
const menuCommands=[
  {command:"releases",description:"📋 Все предстоящие релизы"},
  {command:"tomorrow",description:"🔔 Релизы на завтра"},
  {command:"week",description:"📅 Релизы на 7 дней"},
  {command:"overdue",description:"⏰ Просроченные задачи"},
  {command:"done",description:"✅ Готовые видео"},
  {command:"menu",description:"🎛 Показать постоянные кнопки"},
  {command:"hidemenu",description:"Скрыть постоянные кнопки"},
  {command:"add",description:"Добавить старый трек ответом на аудио"},
  {command:"date",description:"Изменить дату ответом на аудио"},
  {command:"status",description:"Изменить статус ответом на аудио"},
  {command:"help",description:"ℹ️ Инструкция"}
];
async function showMenu(env,msg){
  await tg(env,"setMyCommands",{scope:{type:"chat",chat_id:env.CHAT_ID},commands:menuCommands});
  return send(env,"<b>🏭 ТИКТОК ЗАВОД</b>\n<i>Панель управления</i>\n\nКнопки теперь доступны внизу чата. Чтобы скрыть их, отправь /hidemenu. Команды также доступны через <code>/</code>.",{...thread(msg),parse_mode:"HTML",reply_markup:{keyboard:[["📋 Релизы","🔔 Завтра","📅 7 дней"],["⏰ Просрочено","✅ Готово","ℹ️ Помощь"]],resize_keyboard:true,is_persistent:true,input_field_placeholder:"Выбери раздел или напиши сообщение"}});
}
const LIST_PAGE=8;
const views={releases:"Предстоящие релизы",tomorrow:"Релизы на завтра",week:"Ближайшие 7 дней",overdue:"Просроченные релизы",done:"Готовые видео"};
const escapeHTML=s=>String(s).replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;");
const stateIcons={pending:"⚪",working:"🟡",done:"🟢",cancelled:"⚫"};
const stateNames={pending:"Ожидает монтажа",working:"В работе",done:"Готово",cancelled:"Отменено"};
export function displayTrack(title){
  const cleaned=title.replace(/_/g," ").replace(/\s+/g," ").trim();
  const version=cleaned.match(/(?:\s*\((?:TT|ТТ)\s*(\d+)\)|\s+(?:TT|ТТ)\s*(\d+))$/iu);
  const name=(version?cleaned.slice(0,version.index):cleaned).trim().replace(/\s+[-–—]\s+/u," — ");
  return {name,version:version?"TT"+(version[1]||version[2]):null};
}
function dateHeading(date,today){
  const d=new Date(date+"T12:00:00Z");
  const label=new Intl.DateTimeFormat("ru-RU",{timeZone:"UTC",day:"numeric",month:"long",weekday:"long"}).format(d);
  const days=Math.round((Date.parse(date+"T00:00:00Z")-Date.parse(today+"T00:00:00Z"))/DAY);
  const tag=days===0?"СЕГОДНЯ":days===1?"ЗАВТРА":days<0?"ПРОСРОЧЕНО":"Через "+days+" дн.";
  const year=date.slice(0,4)!==today.slice(0,4)?" "+date.slice(0,4):"";
  return "<b>📅 "+escapeHTML(label+year)+"</b>\n<i>"+tag+"</i>";
}
export function renderReleaseList({cmd,rows,counts,page,pages,today}){
  const total=counts.total||0,done=counts.done||0,working=counts.working||0,pending=counts.pending||0;
  const filled=total?Math.round(done/total*10):0;
  const progress="▰".repeat(filled)+"▱".repeat(10-filled);
  let text="<b>🏭 ТИКТОК ЗАВОД</b>\n<i>"+views[cmd]+"</i>\n\n";
  text+="<b>"+total+"</b> задач · <b>"+done+"/"+total+"</b> готово\n"+progress+" "+(total?Math.round(done/total*100):0)+"%\n";
  text+="⚪ "+pending+" ожидает  ·  🟡 "+working+" в работе  ·  🟢 "+done+" готово\n";
  let date=null;
  for(const row of rows){
    if(row.release_date!==date){date=row.release_date;text+="\n━━━━━━━━━━━━━━\n"+dateHeading(date,today)+"\n";}
    const track=displayTrack(row.title);
    text+="\n"+stateIcons[row.status]+" <b>"+escapeHTML(track.name)+"</b>"+(track.version?" · <code>"+track.version+"</code>":"")+"\n    <i>"+stateNames[row.status]+"</i>\n";
  }
  if(!rows.length)text+="\n<i>Здесь пока нет релизов.</i>\n";
  text+="\n━━━━━━━━━━━━━━\n<i>Страница "+(page+1)+" из "+pages+" · Москва</i>";
  return text;
}
function listKeyboard(cmd,page,pages){
  const btn=(key,label)=>({text:(key===cmd?"• ":"")+label,callback_data:"list:"+key+":0"});
  const nav=[];
  if(page>0)nav.push({text:"‹ Назад",callback_data:"list:"+cmd+":"+(page-1)});
  nav.push({text:"↻ Обновить",callback_data:"list:"+cmd+":"+page});
  if(page+1<pages)nav.push({text:"Далее ›",callback_data:"list:"+cmd+":"+(page+1)});
  return {inline_keyboard:[[btn("releases","Все"),btn("tomorrow","Завтра"),btn("week","7 дней")],[btn("overdue","Просрочено"),btn("done","Готово")],nav]};
}
async function list(env,msg,cmd,page=0,edit=false) {
  const today=localDate(), tomorrow=shift(today,1);
  const clauses={releases:["release_date>=? AND status<>'cancelled'",today],tomorrow:["release_date=? AND status<>'cancelled'",tomorrow],week:["release_date BETWEEN ? AND ? AND status<>'cancelled'",today,shift(today,6)],overdue:["release_date<? AND status NOT IN ('done','cancelled')",today],done:["status='done'"]};
  const [condition,...params]=clauses[cmd];
  const counts=await query(env,"SELECT COUNT(*) AS total, SUM(CASE WHEN status='pending' THEN 1 ELSE 0 END) AS pending, SUM(CASE WHEN status='working' THEN 1 ELSE 0 END) AS working, SUM(CASE WHEN status='done' THEN 1 ELSE 0 END) AS done FROM releases WHERE "+condition,...params).first();
  const pages=Math.max(1,Math.ceil(counts.total/LIST_PAGE));
  page=Math.min(Math.max(0,page),pages-1);
  const {results}=await query(env,"SELECT * FROM releases WHERE "+condition+" ORDER BY release_date,title,message_id LIMIT ? OFFSET ?",...params,LIST_PAGE,page*LIST_PAGE).all();
  const text=renderReleaseList({cmd,rows:results,counts,page,pages,today});
  const extra={parse_mode:"HTML",reply_markup:listKeyboard(cmd,page,pages)};
  if(edit){
    try{await tg(env,"editMessageText",{chat_id:env.CHAT_ID,message_id:msg.message_id,text,...extra});}
    catch(e){if(e.code!==400)throw e; /* Telegram returns 400 for unchanged text. */}
  }else await send(env,text,{...thread(msg),...extra});
}
async function message(env,msg,updateId,edited) {
  if(!allowedChat(env,msg.chat?.id)||msg.from?.is_bot||!msg.from)return;
  const uid=msg.from.id;
  const text=(msg.text||"").trim();
  const shortcut=Object.hasOwn(shortcuts,text)?shortcuts[text]:null;
  const command=shortcut?[text,shortcut]:text.match(/^\/([a-z]+)(?:@[\w]+)?(?:\s+([\s\S]+))?$/i);
  if(command&&!edited){
    const [,cmd,arg]=command;
    // IDs are only returned in the explicitly configured group.
    if(cmd==="id")return send(env,"Chat ID: "+msg.chat.id+"\nUser ID: "+uid,thread(msg));
    if(!owner(env,uid)&&!brother(env,uid))return;
    if(cmd==="menu"||cmd==="start")return showMenu(env,msg);
    if(cmd==="hidemenu")return send(env,"Кнопки скрыты. Вернуть: /menu.",{...thread(msg),reply_markup:{remove_keyboard:true}});
    if(["releases","tomorrow","week","overdue","done"].includes(cmd))return list(env,msg,cmd);
    if(cmd==="help")return send(env,"🏭 ТИКТОК ЗАВОД\n/re​leases — предстоящие\n/tomorrow — завтра\n/week — 7 дней\n/overdue — просроченные\n/done — готовые\n/add 23.12 — ответом на старое аудио (только владелец)\n/date 23.12 — ответом на аудио, изменить дату\n/status done — ответом на аудио; pending, working, done, cancelled\n/menu — постоянные кнопки\n/hidemenu — скрыть кнопки\n/id — идентификаторы".replace(/\u200b/g,""),thread(msg));
    if(!owner(env,uid))return;
    const original=msg.reply_to_message;
    if(["add","date","status"].includes(cmd)){
      if(!original||!trackName(original))return send(env,"Ответь этой командой на исходное аудиосообщение.",thread(msg));
      if(cmd==="status"){
        if(!Object.hasOwn(labels,arg||""))return send(env,"Статусы: pending, working, done, cancelled.",thread(msg));
        const id=await resolveMessage(env,original.message_id);
        const r=await query(env,"UPDATE releases SET status=? WHERE message_id=?",arg,id).run();
        return send(env,r.meta.changes?labels[arg]:"Трек ещё не зарегистрирован. Используй /add.",thread(msg));
      }
      const date=parseDate(arg||original.caption,arg?localDate():sourceDate(original));
      if(!date)return send(env,"Укажи корректную дату: /"+cmd+" 23.12.2026",thread(msg));
      const saved=await register(env,original,date,trackName(original),updateId);
      if(saved==="conflict")return send(env,"Такой релиз уже существует. Дата не изменена, чтобы сохранить обе задачи.",thread(msg));
      return send(env,(saved==="duplicate"?"✅ Уже в списке: ":"📅 ")+trackName(original)+" — "+fmt(date),thread(msg));
    }
    return;
  }
  if(!brother(env,uid)&&!owner(env,uid))return;
  const name=trackName(msg);
  if(!name)return;
  const date=parseDate(msg.caption,sourceDate(msg));
  if(msg.media_group_id){await registerAlbum(env,msg,name,date,updateId);return;}
  if(!date){
    if(edited||owner(env,uid))return;
    return send(env,"Не смог определить дату релиза. Укажи её в подписи к аудио: 23.12 или 23.12.2026.",{...thread(msg),reply_parameters:{message_id:msg.message_id,allow_sending_without_reply:true}});
  }
  const saved=await register(env,msg,date,name,updateId);
  if(saved==="added")await addedConfirmation(env,msg,[{title:name,release_date:date}]);
  if(saved==="conflict")await send(env,"Такой релиз уже существует. Дата не изменена, чтобы сохранить обе задачи.",{...thread(msg),reply_parameters:{message_id:msg.message_id,allow_sending_without_reply:true}});
}
async function callback(env,c) {
  const nav=(c.data||"").match(/^list:(releases|tomorrow|week|overdue|done):(\d{1,7})$/);
  if(nav){
    if(!allowedChat(env,c.message?.chat?.id)||(!owner(env,c.from?.id)&&!brother(env,c.from?.id)))return tg(env,"answerCallbackQuery",{callback_query_id:c.id,text:"Только участники проекта могут открыть список."});
    await tg(env,"answerCallbackQuery",{callback_query_id:c.id});
    return list(env,c.message,nav[1],Number(nav[2]),true);
  }
  if(!allowedChat(env,c.message?.chat?.id)||!owner(env,c.from?.id))return tg(env,"answerCallbackQuery",{callback_query_id:c.id,text:"Только владелец может менять статус."});
  const m=(c.data||"").match(/^rel:(pending|working|done|cancelled):(\d+)$/);
  if(!m)return tg(env,"answerCallbackQuery",{callback_query_id:c.id});
  const r=await query(env,"UPDATE releases SET status=? WHERE message_id=?",m[1],Number(m[2])).run();
  await tg(env,"answerCallbackQuery",{callback_query_id:c.id,text:r.meta.changes?labels[m[1]]:"Запись не найдена"});
  if(r.meta.changes)await tg(env,"editMessageReplyMarkup",{chat_id:env.CHAT_ID,message_id:c.message.message_id,reply_markup:keyboard(Number(m[2]),m[1])}).catch(()=>{});
}
export async function notify(env,now=Date.now()){
  const today=localDate(now);
  const hour=Number(new Intl.DateTimeFormat("en-GB",{timeZone:TZ,hour:"2-digit",hourCycle:"h23"}).format(new Date(now)));
  if(hour<10)return;
  const tomorrow=shift(today,1);
  // Late submissions for today's release are included; do not spam old overdue tasks.
  const {results}=await query(env,"SELECT * FROM releases WHERE release_date BETWEEN ? AND ? AND status IN ('pending','working') AND notified=0 AND lease_until<? ORDER BY release_date,message_id LIMIT 6",today,tomorrow,now).all();
  for(const row of results){
    const claim=await query(env,"UPDATE releases SET lease_until=? WHERE message_id=? AND release_date=? AND notified=0 AND status IN ('pending','working') AND lease_until<?",now+180000,row.message_id,row.release_date,now).run();
    if(!claim.meta.changes)continue;
    const caption="🏭 ТИКТОК ЗАВОД\n"+(row.release_date===today?"Сегодня релиз!":"Завтра релиз!")+"\n🎵 "+row.title+"\n📅 "+fmt(row.release_date)+"\n"+labels[row.status];
    const args={chat_id:env.CHAT_ID,...(row.thread_id?{message_thread_id:row.thread_id}:{}),reply_markup:keyboard(row.message_id,row.status)};
    try{
      try{await tg(env,"copyMessage",{...args,from_chat_id:env.CHAT_ID,message_id:row.message_id,caption});}
      catch(e){if(e.code!==400&&e.code!==403)throw e;await tg(env,"sendMessage",{...args,text:caption+"\nОригинальное аудио недоступно для копирования."});}
      await query(env,"UPDATE releases SET notified=1,lease_until=0 WHERE message_id=? AND release_date=?",row.message_id,row.release_date).run();
    }catch(e){console.error("Reminder failed",row.message_id,e.message);}
  }
}
export default {
  async fetch(req,env){
    const path=new URL(req.url).pathname;
    if(path==="/health"&&req.method==="GET")return new Response("OK");
    if(path==="/version"&&req.method==="GET")return new Response("release-worker-menu-v3");
    if(path!=="/telegram"||req.method!=="POST")return new Response("Not found",{status:404});
    if(!env.WEBHOOK_SECRET||req.headers.get("X-Telegram-Bot-Api-Secret-Token")!==env.WEBHOOK_SECRET)return new Response("Forbidden",{status:403});
    try{
      const u=await req.json();
      if(u.callback_query)await callback(env,u.callback_query);
      else if(u.message||u.edited_message)await message(env,u.message||u.edited_message,u.update_id,!!u.edited_message);
      return new Response("OK");
    }catch(e){console.error("Update failed",e.message);return new Response("Retry",{status:503});}
  },
  async scheduled(event,env,ctx){ctx.waitUntil(notify(env,event.scheduledTime));}
};
