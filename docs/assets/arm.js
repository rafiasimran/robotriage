"use strict";
const $=id=>document.getElementById(id),buttons=[...document.querySelectorAll("[data-cmd]")];let episode=null,commands=[],busy=false;
const report=RTSession.reports("arm",document.querySelector(".layout section .card:nth-child(2)"));
const stopReplay=RTSession.playback($("replay"),$("playReplay"),()=> $("replay").oninput());
RTSession.controls($("status"),[{id:"undo",label:"Undo last command",action:async()=>{if(!busy&&commands.length){stopReplay();commands.pop();await execute()}}}]);
function sync(){buttons.forEach(b=>b.disabled=busy||!episode||episode.state.task_success||commands.length>=120);$("reset").disabled=busy;$("scenario").disabled=busy;$("undo").disabled=busy||!commands.length;$("playReplay").disabled=busy||!commands.length}
function draw(points,obj,held,missing=false){
 const c=$("scene"),g=c.getContext("2d"),W=c.width,H=c.height,S=570,ox=270,oy=H-78;g.clearRect(0,0,W,H);g.fillStyle="#121b1e";g.fillRect(0,0,W,H);
 const p=(x,y)=>[ox+x*S,oy-y*S];g.strokeStyle="#29393f";g.lineWidth=1;
 for(let i=-4;i<=8;i++){let x=p(i/10,0)[0];g.beginPath();g.moveTo(x,30);g.lineTo(x,oy);g.stroke()}
 for(let i=0;i<=9;i++){let y=p(0,i/10)[1];g.beginPath();g.moveTo(24,y);g.lineTo(W-24,y);g.stroke();g.fillStyle="#809095";g.font="12px system-ui";g.fillText((i/10).toFixed(1)+" m",25,y-5)}
 g.strokeStyle="#64777d";g.lineWidth=3;g.beginPath();g.moveTo(25,oy);g.lineTo(W-25,oy);g.stroke();
 if(!episode)return;
 const m=episode.model;let [dx,dy]=p(...m.drop_m);g.fillStyle="#315c4d";g.fillRect(dx-22,dy-22,44,44);g.strokeStyle="#85d3ac";g.strokeRect(dx-22,dy-22,44,44);g.font="15px system-ui";g.fillStyle="#b9d9ca";g.fillText("DELIVERY",dx+30,dy+5);
 let [px,py]=p(...m.pickup_m);g.strokeStyle="#7096a5";g.setLineDash([5,4]);g.strokeRect(px-20,py-20,40,40);g.setLineDash([]);g.fillStyle="#90aab3";g.fillText("PICKUP",px+25,py+6);
 if(m.obstacle){let [x,y]=p(m.obstacle[0],m.obstacle[1]);g.fillStyle="#566e79";g.beginPath();g.arc(x,y,m.obstacle[2]*S,0,Math.PI*2);g.fill()}
 if(missing){g.fillStyle="#eab86e";g.textAlign="center";g.font="18px system-ui";g.fillText("MISSING SAMPLE · NO POSE RECONSTRUCTED",W/2,40);g.textAlign="start";return}
 let xy=points.map(v=>p(...v));g.strokeStyle="#eab86e";g.lineWidth=18;g.lineCap="round";g.beginPath();g.moveTo(...xy[0]);g.lineTo(...xy[1]);g.lineTo(...xy[2]);g.stroke();for(let i=0;i<3;i++){g.beginPath();g.arc(...xy[i],i===2?9:13,0,Math.PI*2);g.fillStyle="#27363b";g.fill();g.strokeStyle="#f3c989";g.lineWidth=3;g.stroke()}
 g.fillStyle="#edf0ec";g.font="15px system-ui";g.fillText("J1",xy[0][0]-27,xy[0][1]-20);g.fillText("J2",xy[1][0]-24,xy[1][1]-20);
 let o=p(...obj);g.fillStyle=held?"#85d3ac":"#7096a5";g.fillRect(o[0]-11,o[1]-11,22,22);g.fillStyle="#edf0ec";g.font="12px system-ui";g.fillText(held?"HELD":"OBJECT",o[0]-22,o[1]+30);
}
function pose(q){let a=q[0]*Math.PI/180,b=q[1]*Math.PI/180,L=episode.model.link_m,e=[L[0]*Math.cos(a),L[0]*Math.sin(a)];return [[0,0],e,[e[0]+L[1]*Math.cos(a+b),e[1]+L[1]*Math.sin(a+b)]]}
function render(){let s=episode.state,q=episode.quality;for(let i=0;i<2;i++){ $("q"+(i+1)).textContent=s.joint_deg[i].toFixed(1)+"°";let t=Math.abs(s.holding_torque_nm[i]);$("t"+(i+1)).textContent=t.toFixed(2)+" N·m";$("b"+(i+1)).style.width=Math.min(t*10,100)+"%"}
 $("mass").textContent=episode.model.payload_kg+" kg";$("hold").textContent=s.holding?"Holding":"Open";$("outcome").textContent=s.task_success?"Complete":"In progress";$("coverage").textContent=q.coverage_pct===null?"—":q.coverage_pct+"%";$("counts").textContent=q.expected+" / "+q.received;$("rejects").textContent=episode.metrics.rejected_commands;
 $("quality").textContent=q.expected?(q.pass?"PASS · all samples present":"FAIL · missing samples: "+q.missing_steps.join(", ")):"No samples yet";$("quality").className="status "+(q.expected?(q.pass?"pass":"fail"):"");$("status").textContent="Command "+commands.length+" / 120 · "+(s.task_success?"Delivery complete":s.holding?"Object held":"Ready");
 $("events").textContent=episode.events.map(e=>"#"+e.step+" "+e.type.replaceAll("_"," ")).join("\n")||"No events";$("replay").max=commands.length;$("replay").value=commands.length;$("replay").disabled=!commands.length;$("replayLabel").textContent="Current arm state";$("frame").textContent=commands.length?JSON.stringify(episode.records.find(r=>r.step===commands.length)??{missing:true,step:commands.length},null,2):"No captured samples";draw(s.points_m,s.object_m,s.holding);sync();
}
async function execute(){stopReplay();busy=true;report.lock();sync();$("error").textContent="";try{let r=await fetch("/api/arm",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({scenario:$("scenario").value,commands})});let x=await r.json();if(!r.ok)throw Error(x.error||"Request failed");episode=x;render();if(commands.length){report.update({inputs:{scenario:episode.scenario,commands:episode.commands},expected_id:episode.episode_id},"Task "+(episode.state.task_success?"complete":"in progress")+" · "+episode.quality.received+"/"+episode.quality.expected+" captured · QA "+(episode.quality.pass?"pass":"fail"))}else report.clear();RTSession.progress($("status"),100*commands.length/120)}catch(e){commands=episode?.commands.slice()||[];$("error").textContent=e.message}finally{busy=false;report.unlock();sync()}}
async function reset(){stopReplay();report.clear();commands=[];episode=null;$("frame").textContent="No captured samples";$("events").textContent="No events";$("replay").value=0;await execute()}
buttons.forEach(b=>b.onclick=async()=>{if(!busy){commands.push(b.dataset.cmd);await execute()}});$("scenario").onchange=reset;$("reset").onclick=reset;$("live").onclick=()=>{stopReplay();if(episode)render()};
$("replay").oninput=()=>{if(!episode)return;let step=Number($("replay").value),r=episode.records.find(x=>x.step===step);$("replayLabel").textContent="Recorded step "+step+(step&&!r?" · missing sample":"");$("frame").textContent=r?JSON.stringify(r,null,2):step?"Missing capture; no pose reconstructed":"Initial state";if(step===0)draw(pose([85,-70]),episode.model.pickup_m,false);else draw(r?pose(r.joint_deg):null,r?.object_m,r?.holding,!r)};
reset();
