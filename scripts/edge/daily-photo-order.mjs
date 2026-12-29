/* Deterministic presentation order only; never alters identities,views or prices. */
export function kigaliDay(now=new Date()) {return new Intl.DateTimeFormat('en-CA',{timeZone:'Africa/Kigali',year:'numeric',month:'2-digit',day:'2-digit'}).format(now);}
const rank=(key)=>{let h=2166136261;for(const c of key){h^=c.charCodeAt(0);h=Math.imul(h,16777619);}return h>>>0;};
export function dailyPhotoOrder(rows,{now=new Date(),recentDays=7}={}) {const day=kigaliDay(now),stamp=+now;const recent=r=>{const t=Date.parse(r.intakeAt||'');return Number.isFinite(t)&&t<=stamp&&stamp-t<recentDays*86400000;};return [...rows].sort((a,b)=>Number(recent(b))-Number(recent(a))||(recent(a)&&recent(b)?Date.parse(b.intakeAt)-Date.parse(a.intakeAt):rank(day+':'+a.id)-rank(day+':'+b.id))||a.id.localeCompare(b.id));}
