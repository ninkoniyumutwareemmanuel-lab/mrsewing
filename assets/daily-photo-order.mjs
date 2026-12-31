/* Deterministic presentation order only; never alters identities,views or prices. */
export function kigaliDay(now=new Date()) {return new Intl.DateTimeFormat('en-CA',{timeZone:'Africa/Kigali',year:'numeric',month:'2-digit',day:'2-digit'}).format(now);}
const rank=(key)=>{let h=2166136261;for(const c of key){h^=c.charCodeAt(0);h=Math.imul(h,16777619);}return h>>>0;};
export function dailyPhotoOrder(rows,{now=new Date(),recentDays=7}={}) {const day=kigaliDay(now),stamp=+now;const recent=r=>{const t=Date.parse(r.intakeAt||'');return Number.isFinite(t)&&t<=stamp&&stamp-t<recentDays*86400000;};return [...rows].sort((a,b)=>Number(recent(b))-Number(recent(a))||(recent(a)&&recent(b)?Date.parse(b.intakeAt)-Date.parse(a.intakeAt):rank(day+':'+a.id)-rank(day+':'+b.id))||a.id.localeCompare(b.id));}

/* Home extends the same clock only. Other gallery ordering is unchanged. */
export function kigaliDayNumber(now=new Date()){return Math.floor(Date.parse(kigaliDay(now)+'T00:00:00Z')/86400000);}
const homeStamp=(r,now)=>{const t=Date.parse(r.priorityAt||'');return Number.isFinite(t)&&t<=+now?t:0;};
export function homePhotoOrder(rows,{now=new Date(),pinNewest=true,recentDays=7}={}){
 const indexed=rows.map((r,i)=>({r,i,t:homeStamp(r,now)})),byDate=[...indexed].sort((a,b)=>b.t-a.t||(a.r.rank??a.i)-(b.r.rank??b.i)||a.r.id.localeCompare(b.r.id));
 const recent=byDate.filter(x=>x.t&&+now-x.t<recentDays*86400000),held=new Set(recent.map(x=>x.r.id));
 if(pinNewest&&!recent.length&&byDate[0]?.t){recent.push(byDate[0]);held.add(byDate[0].r.id);}
 const older=byDate.filter(x=>!held.has(x.r.id)),offset=older.length?((kigaliDayNumber(now)%older.length)+older.length)%older.length:0;
 return [...recent,...older.slice(offset),...older.slice(0,offset)].map(x=>x.r);
}
export function homePhotoChoice(pools,groups,{now=new Date(),context='',used=new Set()}={}){
 const rows=pools.map(p=>groups[p.groupId]).filter(Boolean),ordered=homePhotoOrder(rows,{now,pinNewest:false});
 for(const g of ordered){const p=pools.find(p=>p.groupId===g.id);if(!p?.photos?.length)continue;const offset=(kigaliDayNumber(now)+rank(context))%p.photos.length;const keys=[...p.photos.slice(offset),...p.photos.slice(0,offset)];const key=keys.find(x=>!used.has(x));if(key){used.add(key);return {...p,key};}}
 const g=ordered[0],p=pools.find(p=>p.groupId===g?.id);return p?.photos?.length?{...p,key:p.photos[(kigaliDayNumber(now)+rank(context))%p.photos.length]}:null;
}
export function nextKigaliMidnight(now=new Date()){return Date.parse(kigaliDay(now)+'T00:00:00Z')+22*3600000;}
