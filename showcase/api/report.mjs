import {snapshotId,pdf,csv} from "../lib/reliability-export.mjs";
export default async function handler(req,res){
if(req.method!=='GET'){res.setHeader('Allow','GET');return res.status(405).end();}
try{
const token=process.env.REPORT_READ_TOKEN;
const upstream='https://raw.githubusercontent.com/rafiasimran/robotriage/main/docs/data.json';
const response=await fetch(upstream,{headers:{Accept:'application/json',...(token?{Authorization:'Bearer '+token}:{})},signal:AbortSignal.timeout(8000),redirect:'error'});
if(!response.ok)throw Error('upstream unavailable');
const d=await response.json();
const number=v=>typeof v==='number'&&Number.isFinite(v)&&v>=0;
if(typeof d.source!=='string'||!/(^|[\\/])simulated\.log$/.test(d.source))throw Error('unapproved dataset');
if(typeof d.period!=='string'||!/^\d{2} [A-Za-z]{3} \d{4} [–-] \d{2} [A-Za-z]{3} \d{4}$/.test(d.period)||![d.lines_ok,d.n_stops,d.downtime_min].every(number)||!Array.isArray(d.issues)||!d.stops_per_day)throw Error('invalid report');
const labels={'E-GRIP-01':'Gripper vacuum','E-PWR-01':'Supply voltage','E-JNT-03':'Joint temperature','E-SAFE-01':'Safety interruption','E-COMM-02':'Communication fault','E-CONV-01':'Conveyor interruption'};
const issues=d.issues.slice(0,3).filter(x=>x&&number(x.total_min)).map((x,i)=>({label:labels[x.code]||'Equipment fault '+(i+1),minutes:x.total_min}));
const days=Object.entries(d.stops_per_day).filter(([k,v])=>/^\d{4}-\d{2}-\d{2}$/.test(k)&&number(v)).sort(([a],[b])=>a.localeCompare(b)).slice(-7);
res.setHeader('Cache-Control','public, s-maxage=300, stale-while-revalidate=60');
const report={period:d.period,lines:d.lines_ok,stops:d.n_stops,minutes:d.downtime_min,issues,days,checkedAt:new Date().toISOString()};
const id=snapshotId(report);const format=req.query?.format;
if(format!==undefined){
res.setHeader('Cache-Control','no-store');
if(!['pdf','csv','json'].includes(format))return res.status(400).json({error:'Unsupported format'});
if(req.query?.id!==id)return res.status(409).json({error:'Report changed; refresh before downloading'});
res.setHeader('Content-Type',format==='pdf'?'application/pdf':format==='csv'?'text/csv; charset=utf-8':'application/json');
res.setHeader('Content-Disposition','attachment; filename="robotriage-reliability-'+id.slice(0,12)+'.'+format+'"');
return res.status(200).send(format==='pdf'?pdf(report,id):format==='csv'?csv(report,id):JSON.stringify({...report,evidenceId:id},null,2));
}
return res.status(200).json({...report,evidenceId:id});
}catch{
res.setHeader('Cache-Control','no-store');
return res.status(502).json({error:'Report unavailable'});
}
}

