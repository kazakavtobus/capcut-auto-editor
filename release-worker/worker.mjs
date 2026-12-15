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
async function register(env,msg,date,name,updateId) {
  const result=await query(env,"INSERT INTO releases (message_id,title,release_date,thread_id,source_update) VALUES (?,?,?,?,?) ON CONFLICT(message_id) DO UPDATE SET title=excluded.title,release_date=excluded.release_date,thread_id=excluded.thread_id,source_update=excluded.source_update,notified=CASE WHEN releases.release_date<>excluded.release_date THEN 0 ELSE releases.notified END,lease_until=CASE WHEN releases.release_date<>excluded.release_date THEN 0 ELSE releases.lease_until END WHERE excluded.source_update>releases.source_update",msg.message_id,name,date,msg.is_topic_message?msg.message_thread_id:null,updateId).run();
  if(result.meta.changes) await tg(env,"setMessageReaction",{chat_id:env.CHAT_ID,message_id:msg.message_id,reaction:[{type:"emoji",emoji:"✅"}]}).catch(()=>{});
}
async function list(env,msg,cmd) {
  const today=localDate(), tomorrow=shift(today,1);
  const clauses={releases:["release_date>=? AND status NOT IN ('done','cancelled')",today],tomorrow:["release_date=? AND status<>'cancelled'",tomorrow],week:["release_date BETWEEN ? AND ? AND status<>'cancelled'",today,shift(today,6)],overdue:["release_date<? AND status NOT IN ('done','cancelled')",today],done:["status='done'"]};
  const [condition,...params]=clauses[cmd];
  const {results}=await query(env,"SELECT * FROM releases WHERE "+condition+" ORDER BY release_date,message_id LIMIT 41",...params).all();
  if(!results.length)return send(env,"🏭 ТИКТОК ЗАВОД\nНет релизов в этом списке.",thread(msg));
  // Send in manageable chunks; no HTML escaping needed.
  let text="🏭 ТИКТОК ЗАВОД · Релизы\n";
  for(const row of results.slice(0,40)){
    const line="\n"+fmt(row.release_date)+" · "+row.title+" · "+labels[row.status];
    if(text.length+line.length>3500){await send(env,text,thread(msg));text="";}
    text+=line;
  }
  if(results.length>40)text+="\n\nПоказаны первые 40 записей.";
  if(text)await send(env,text,thread(msg));
}
async function message(env,msg,updateId,edited) {
  if(!allowedChat(env,msg.chat?.id)||msg.from?.is_bot||!msg.from)return;
  const uid=msg.from.id;
  const text=(msg.text||"").trim();
  const command=text.match(/^\/([a-z]+)(?:@[\w]+)?(?:\s+([\s\S]+))?$/i);
  if(command&&!edited){
    const [,cmd,arg]=command;
    // IDs are only returned in the explicitly configured group.
    if(cmd==="id")return send(env,"Chat ID: "+msg.chat.id+"\nUser ID: "+uid,thread(msg));
    if(!owner(env,uid)&&!brother(env,uid))return;
    if(["releases","tomorrow","week","overdue","done"].includes(cmd))return list(env,msg,cmd);
    if(cmd==="help")return send(env,"🏭 ТИКТОК ЗАВОД\n/re​leases — предстоящие\n/tomorrow — завтра\n/week — 7 дней\n/overdue — просроченные\n/done — готовые\n/add 23.12 — ответом на старое аудио (только владелец)\n/date 23.12 — ответом на аудио, изменить дату\n/status done — ответом на аудио; pending, working, done, cancelled\n/id — идентификаторы".replace(/\u200b/g,""),thread(msg));
    if(!owner(env,uid))return;
    const original=msg.reply_to_message;
    if(["add","date","status"].includes(cmd)){
      if(!original||!trackName(original))return send(env,"Ответь этой командой на исходное аудиосообщение.",thread(msg));
      if(cmd==="status"){
        if(!Object.hasOwn(labels,arg||""))return send(env,"Статусы: pending, working, done, cancelled.",thread(msg));
        const r=await query(env,"UPDATE releases SET status=? WHERE message_id=?",arg,original.message_id).run();
        return send(env,r.meta.changes?labels[arg]:"Трек ещё не зарегистрирован. Используй /add.",thread(msg));
      }
      const date=parseDate(arg||original.caption,localDate());
      if(!date)return send(env,"Укажи корректную дату: /"+cmd+" 23.12.2026",thread(msg));
      await register(env,original,date,trackName(original),updateId);
      return send(env,"📅 "+trackName(original)+" — "+fmt(date),thread(msg));
    }
    return;
  }
  if(!brother(env,uid))return;
  const name=trackName(msg);
  if(!name)return;
  const date=parseDate(msg.caption,localDate(msg.date*1000));
  if(!date){
    if(edited)return;
    return send(env,"Не смог определить дату релиза. Укажи её в подписи к аудио: 23.12 или 23.12.2026.",{...thread(msg),reply_parameters:{message_id:msg.message_id,allow_sending_without_reply:true}});
  }
  await register(env,msg,date,name,updateId);
}
async function callback(env,c) {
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
