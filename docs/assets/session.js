/* Shared report lifecycle. The server replays authoritative inputs on export. */
"use strict";
window.RTSession=(()=>{
  const node=(name,text,cls)=>Object.assign(document.createElement(name),{textContent:text||"",className:cls||""});
  function reports(lab,anchor){
    const panel=node("section","","card rt-report");panel.setAttribute("aria-label","Session report");
    const top=node("div","","rt-report-top"),info=node("div");info.append(node("h2","Session report"),node("p","Run or record an exercise to generate a report.","rt-report-note"));
    const note=info.lastChild,id=node("span","No session","rt-report-id");top.append(info,id);
    const row=node("div","","rt-report-actions"),status=node("p","","rt-report-status");status.setAttribute("role","status");
    const buttons=["pdf","csv","json"].map(format=>{const b=node("button",format==="pdf"?"Download PDF":format==="csv"?"Download CSV":"Evidence JSON");b.type="button";b.dataset.format=format;b.disabled=true;row.append(b);return b});
    panel.append(top,row,status);anchor.before(panel);
    let snapshot=null,busy=false,controller=null,serial=0;
    const sync=()=>buttons.forEach(b=>b.disabled=!snapshot||busy);
    function cancel(){serial++;controller?.abort();controller=null;busy=false}
    function clear(){cancel();snapshot=null;id.textContent="No session";note.textContent="Run or record an exercise to generate a report.";status.textContent="";sync()}
    function update(next,summary){cancel();snapshot=structuredClone(next);id.textContent="ID "+next.expected_id.slice(0,12);note.textContent=summary;status.textContent="Current evidence • PDF summary, full CSV and JSON";panel.classList.remove("rt-update");requestAnimationFrame(()=>panel.classList.add("rt-update"));sync()}
    async function download(format){if(!snapshot||busy)return;const current=snapshot,seq=++serial;controller=new AbortController();busy=true;sync();status.textContent="Generating current "+format.toUpperCase()+" report…";
      try{const r=await fetch("/api/session_report",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({...current,lab,format}),signal:controller.signal});if(!r.ok){const err=await r.json();throw Error(err.error||"Report generation failed")}
        const blob=await r.blob();if(seq!==serial||current!==snapshot)return;
        const url=URL.createObjectURL(blob),a=node("a");a.href=url;a.download="robotriage-"+lab+"-"+current.expected_id.slice(0,12)+"."+format;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);status.textContent=format.toUpperCase()+" report prepared for download.";
      }catch(e){if(seq===serial&&e.name!=="AbortError")status.textContent=e.message}finally{if(seq===serial){busy=false;controller=null;sync()}}
    }
    buttons.forEach(b=>b.onclick=()=>download(b.dataset.format));
    return {clear,update,lock(){cancel();busy=true;sync()},unlock(){busy=false;sync()},panel};
  }
  function controls(anchor,items){const row=node("div","","rt-session-controls");for(const item of items){const b=node("button",item.label);b.id=item.id;b.type="button";b.onclick=item.action;row.append(b)}anchor.after(row);return row;}
  function progress(anchor,value){let bar=anchor.nextElementSibling;if(!bar||!bar.classList.contains("rt-progress")){bar=node("div","","rt-progress");bar.append(node("i"));bar.setAttribute("aria-hidden","true");anchor.after(bar)}bar.firstChild.style.width=Math.max(0,Math.min(100,value))+"%"}
  function playback(slider,button,render){let timer=null;const stop=()=>{clearInterval(timer);timer=null;button.textContent="Play replay"};button.addEventListener("click",()=>{if(timer){stop();return}if(slider.disabled||Number(slider.max)===0)return;slider.value=0;render();button.textContent="Pause replay";timer=setInterval(()=>{let x=Number(slider.value)+1;if(x>Number(slider.max)){stop();return}slider.value=x;render()},450)});return stop}
  // A restored browser-history page must never resurrect a previous session.
  window.addEventListener("pageshow",event=>{if(event.persisted)location.reload()});
  return {reports,controls,progress,playback};
})();
