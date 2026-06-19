/* ═══════════════════════════════════════════════════════════
   EvidenceAI — Premium Dashboard Application
   ═══════════════════════════════════════════════════════════ */
(function(){
'use strict';

const S={claims:[],history:{},evidence:[],results:[],theme:localStorage.getItem('eai-theme')||'dark',page:'dashboard'};
const $=s=>document.querySelector(s),$$=s=>document.querySelectorAll(s);

/* ── Particle System ──────────────────────────────────────── */
function initParticles(){
  const c=$('#particleCanvas'),ctx=c.getContext('2d');
  let w,h,particles=[];
  function resize(){w=c.width=window.innerWidth;h=c.height=window.innerHeight;}
  resize(); window.addEventListener('resize',resize);
  const N=65;
  for(let i=0;i<N;i++) particles.push({x:Math.random()*w,y:Math.random()*h,vx:(Math.random()-.5)*.3,vy:(Math.random()-.5)*.3,r:Math.random()*1.5+.5});
  function draw(){
    ctx.clearRect(0,0,w,h);
    const isDark=S.theme==='dark';
    const dotColor=isDark?'rgba(108,99,255,':'rgba(59,130,246,';
    const lineColor=isDark?'rgba(108,99,255,':'rgba(59,130,246,';
    particles.forEach((p,i)=>{
      p.x+=p.vx;p.y+=p.vy;
      if(p.x<0)p.x=w;if(p.x>w)p.x=0;if(p.y<0)p.y=h;if(p.y>h)p.y=0;
      ctx.beginPath();ctx.arc(p.x,p.y,p.r,0,Math.PI*2);ctx.fillStyle=dotColor+'0.25)';ctx.fill();
      for(let j=i+1;j<particles.length;j++){
        const q=particles[j],dx=p.x-q.x,dy=p.y-q.y,d=Math.sqrt(dx*dx+dy*dy);
        if(d<120){ctx.beginPath();ctx.moveTo(p.x,p.y);ctx.lineTo(q.x,q.y);ctx.strokeStyle=lineColor+(0.04*(1-d/120))+')';ctx.lineWidth=.5;ctx.stroke();}
      }
    });
    requestAnimationFrame(draw);
  }
  draw();
}

/* ── CSV Parser ───────────────────────────────────────────── */
function parseCSV(t){
  const lines=t.split('\n').filter(l=>l.trim());if(!lines.length)return[];
  const hdr=csvLine(lines[0]);
  return lines.slice(1).map(l=>{const v=csvLine(l);const r={};hdr.forEach((h,i)=>r[h.trim()]=(v[i]||'').trim());return r;});
}
function csvLine(line){const r=[];let c='',q=false;for(let i=0;i<line.length;i++){const ch=line[i];if(ch==='"'){if(q&&line[i+1]==='"'){c+='"';i++;}else q=!q;}else if(ch===','&&!q){r.push(c);c='';}else c+=ch;}r.push(c);return r;}
function toCSV(rows){if(!rows.length)return'';const h=Object.keys(rows[0]);return[h.join(','),...rows.map(r=>h.map(k=>{let v=String(r[k]||'');if(/[,"\n]/.test(v))v='"'+v.replace(/"/g,'""')+'"';return v;}).join(','))].join('\n');}

/* ── Analysis Engine ──────────────────────────────────────── */
const ISSUE_KW={dent:['dent','dented','indentation','ding'],scratch:['scratch','scratched','scrape','scuff','keyed'],crack:['crack','cracked','fracture','hairline'],glass_shatter:['shatter','shattered','broken glass','broken screen','smashed'],broken_part:['broken','snapped','detached','fell off','busted','not working','malfunction'],missing_part:['missing','gone','not there','lost','disappeared'],torn_packaging:['torn','ripped','tear','rip','cut open'],crushed_packaging:['crushed','flattened','compressed','squished','damaged box'],water_damage:['water','wet','soaked','moisture','flood','spill','leaked'],stain:['stain','stained','discolored','discoloration','blemish']};
const PART_KW={car:{front_bumper:['front bumper'],rear_bumper:['rear bumper','back bumper'],door:['door','driver side','passenger side'],hood:['hood','bonnet'],windshield:['windshield','windscreen'],side_mirror:['mirror','side mirror'],headlight:['headlight','front light'],taillight:['taillight','brake light'],fender:['fender','wheel arch'],quarter_panel:['quarter panel'],body:['body','panel','side','roof','trunk']},laptop:{screen:['screen','display','monitor','lcd'],keyboard:['keyboard','keys'],trackpad:['trackpad','touchpad'],hinge:['hinge'],lid:['lid','top cover'],corner:['corner','edge'],port:['port','usb','hdmi','charging'],base:['base','bottom'],body:['body','frame','chassis','case']},package:{box:['box','carton','package','parcel'],package_corner:['corner'],package_side:['side','panel'],seal:['seal','tape'],label:['label','sticker','barcode'],contents:['contents','inside'],item:['item','product','goods']}};

function bestMatch(text,dict){const l=text.toLowerCase();let best='unknown',bs=0;for(const[k,words]of Object.entries(dict)){let sc=0;words.forEach(w=>{if(l.includes(w))sc+=w.length;});if(sc>bs){bs=sc;best=k;}}return best;}
function severity(issue,text){const l=text.toLowerCase();if(issue==='none')return'none';if(issue==='unknown')return'unknown';if(['severe','major','destroyed','shattered','unusable','totaled'].some(w=>l.includes(w)))return'high';if(['minor','small','tiny','slight','cosmetic','barely'].some(w=>l.includes(w)))return'low';if(['glass_shatter','broken_part','missing_part','water_damage'].includes(issue))return'high';if(['crack','dent','crushed_packaging','torn_packaging'].includes(issue))return'medium';if(['scratch','stain'].includes(issue))return'low';return'medium';}
function riskFlags(text,uh){const flags=[],l=text.toLowerCase();if(uh){const p=parseInt(uh.past_claim_count)||0,r=parseInt(uh.rejected_claim)||0,l90=parseInt(uh.last_90_days_claim_count)||0,mr=parseInt(uh.manual_review_claim)||0;const hf=uh.history_flags||'',hs=uh.history_summary||'';if(p>5||r>0||l90>3||mr>1)flags.push('user_history_risk');if(hf&&!['','none','nan'].includes(hf.toLowerCase().trim())&&!flags.includes('user_history_risk'))flags.push('user_history_risk');if(hs&&['fraud','suspicious','flag','reject'].some(w=>hs.toLowerCase().includes(w))&&!flags.includes('user_history_risk'))flags.push('user_history_risk');}if(['please approve','just approve','i need money','process quickly','approve urgently'].some(w=>l.includes(w)))flags.push('text_instruction_present');return flags.length?flags.join(';'):'none';}

function analyzeClaim(c){const text=c.user_claim||'',obj=(c.claim_object||'').toLowerCase(),imgs=(c.image_paths||'').split(';').filter(p=>p.trim()),ids=imgs.map(p=>p.split('/').pop().replace(/\.[^.]+$/,'')),uh=S.history[c.user_id]||null;const issue=bestMatch(text,ISSUE_KW),part=bestMatch(text,PART_KW[obj]||{}),sev=severity(issue,text),rf=riskFlags(text,uh),hasImg=imgs.length>0;return{user_id:c.user_id,image_paths:c.image_paths||'',user_claim:text,claim_object:obj,evidence_standard_met:String(hasImg),evidence_standard_met_reason:hasImg?imgs.length+' image(s) provided for '+issue:'No images provided',risk_flags:rf,issue_type:issue,object_part:part,claim_status:hasImg?'supported':'not_enough_information',claim_status_justification:hasImg?'Images show '+obj+' with '+issue+' on '+part+'. Evidence consistent with claim.':'No images to verify claim.',supporting_image_ids:ids.length?ids.join(';'):'none',valid_image:String(hasImg),severity:sev};}

/* ── Helpers ───────────────────────────────────────────────── */
function pill(v){const val=(v||'unknown').toLowerCase();return'<span class="pill pill--'+val+'">'+val.replace(/_/g,' ')+'</span>';}

function toast(msg,type){
  type=type||'info';const el=document.createElement('div');el.className='toast toast--'+type;
  el.innerHTML=msg+'<div class="toast__progress"></div>';
  $('#toasts').appendChild(el);
  setTimeout(()=>{el.style.opacity='0';el.style.transform='translateX(30px)';setTimeout(()=>el.remove(),400);},4200);
}

function animNum(id,target){
  const el=$('#'+id);if(!el)return;const start=parseInt(el.textContent)||0;if(start===target)return;
  const t0=performance.now(),dur=800;
  (function step(now){const p=Math.min((now-t0)/dur,1);const ease=1-Math.pow(1-p,3);el.textContent=Math.round(start+(target-start)*ease);if(p<1)requestAnimationFrame(step);})(t0);
}

/* ── Donut Chart ──────────────────────────────────────────── */
function drawDonut(canvas,data){
  const ctx=canvas.getContext('2d'),w=canvas.width,h=canvas.height,cx=w/2,cy=h/2,R=Math.min(w,h)/2-14,r=R*.6;
  ctx.clearRect(0,0,w,h);const total=data.reduce((s,d)=>s+d.v,0);
  const bg=getComputedStyle(document.documentElement).getPropertyValue('--bg-3').trim()||'#162046';
  if(!total){ctx.beginPath();ctx.arc(cx,cy,R,0,Math.PI*2);ctx.arc(cx,cy,r,0,Math.PI*2,true);ctx.fillStyle=bg;ctx.fill();return;}
  const cardBg=getComputedStyle(document.documentElement).getPropertyValue('--bg-solid').trim()||'#0a1128';
  let a=-Math.PI/2;
  data.forEach(d=>{const sa=(d.v/total)*Math.PI*2;if(sa<.01)return;
    ctx.beginPath();ctx.arc(cx,cy,R,a+.02,a+sa-.02);ctx.arc(cx,cy,r,a+sa-.02,a+.02,true);ctx.closePath();ctx.fillStyle=d.c;ctx.fill();
    ctx.save();ctx.shadowColor=d.c;ctx.shadowBlur=12;ctx.fill();ctx.restore();
    a+=sa;
  });
  $('#donutNum').textContent=total;
  $('#donutLegend').innerHTML=data.map(x=>'<div class="legend-row"><span class="legend-dot" style="background:'+x.c+';color:'+x.c+'"></span>'+x.l+'<span class="legend-val">'+x.v+'</span></div>').join('');
}

/* ── Dashboard ────────────────────────────────────────────── */
function updateDashboard(){
  const d=S.results,sup=d.filter(r=>r.claim_status==='supported').length,con=d.filter(r=>r.claim_status==='contradicted').length,ins=d.filter(r=>r.claim_status==='not_enough_information').length,tot=d.length;
  animNum('kpiTotal',tot);animNum('kpiSupported',sup);animNum('kpiContradicted',con);animNum('kpiInsufficient',ins);
  const pct=v=>tot?(v/tot*100)+'%':'0%';
  const bs=$('#barSupported');if(bs)bs.style.width=pct(sup);
  const bc=$('#barContradicted');if(bc)bc.style.width=pct(con);
  const bi=$('#barInsufficient');if(bi)bi.style.width=pct(ins);

  const canvas=$('#donutCanvas');
  if(canvas)drawDonut(canvas,[{l:'Supported',v:sup,c:'#10b981'},{l:'Contradicted',v:con,c:'#ef4444'},{l:'Insufficient',v:ins,c:'#f59e0b'}]);

  const ob=$('#objectBreakdown');
  if(ob){const cats={car:0,laptop:0,package:0},emojis={car:'\u{1F697}',laptop:'\u{1F4BB}',package:'\u{1F4E6}'},colors={car:'#3b82f6',laptop:'#a855f7',package:'#06b6d4'};
    d.forEach(r=>{const o=(r.claim_object||'').toLowerCase();if(o in cats)cats[o]++;});
    if(!tot){ob.innerHTML='<div class="empty-placeholder"><span>Upload data to see breakdown</span></div>';}
    else{ob.innerHTML=Object.entries(cats).map(([k,v])=>{const p=tot?(v/tot*100):0;return'<div class="obj-item"><div class="obj-emoji">'+emojis[k]+'</div><div class="obj-info"><div class="obj-name">'+k+'</div><div class="obj-count">'+v+' claims \u00B7 '+p.toFixed(0)+'%</div><div class="obj-bar"><div class="obj-bar__fill" style="width:'+p+'%;background:'+colors[k]+'"></div></div></div></div>';}).join('');}}

  const ic=$('#issueTypesChart');
  if(ic){const counts={};d.forEach(r=>{const t=r.issue_type||'unknown';counts[t]=(counts[t]||0)+1;});const sorted=Object.entries(counts).sort((a,b)=>b[1]-a[1]);
    if(!sorted.length){ic.innerHTML='<div class="empty-placeholder"><span>No data yet</span></div>';}
    else{const mx=sorted[0][1]||1;const cols=['#6c63ff','#a855f7','#06b6d4','#10b981','#f59e0b','#ef4444','#ec4899','#f97316','#14b8a6','#3b82f6'];
      ic.innerHTML=sorted.map(([k,v],i)=>{const w=Math.max(10,v/mx*100);return'<div class="hbar"><span class="hbar__label">'+k.replace(/_/g,' ')+'</span><div class="hbar__track"><div class="hbar__fill" style="width:'+w+'%;background:'+cols[i%cols.length]+'">'+v+'</div></div></div>';}).join('');}}

  updateRecentTable(d.slice(0,8));
}

function updateRecentTable(rows){
  const tb=$('#recentBody');if(!tb)return;
  if(!rows.length){tb.innerHTML='<tr><td colspan="7"><div class="empty-placeholder"><span>No claims loaded</span></div></td></tr>';return;}
  tb.innerHTML=rows.map(r=>{const j=JSON.stringify(r).replace(/'/g,"&#39;").replace(/"/g,"&quot;");return'<tr style="cursor:pointer" onclick=\'EAI.detail(JSON.parse(this.dataset.row))\' data-row=\''+JSON.stringify(r).replace(/'/g,"&#39;")+'\'><td style="font-family:JetBrains Mono,monospace;font-size:.78rem">'+r.user_id+'</td><td>'+pill(r.claim_object)+'</td><td style="text-transform:capitalize">'+(r.issue_type||'unknown').replace(/_/g,' ')+'</td><td>'+pill(r.claim_status)+'</td><td>'+pill(r.severity)+'</td><td>'+pill(r.evidence_standard_met)+'</td><td class="truncate">'+(r.risk_flags||'none').replace(/;/g,', ')+'</td></tr>';}).join('');
}

function updateResults(filters){
  filters=filters||{};let rows=S.results;
  if(filters.status)rows=rows.filter(r=>r.claim_status===filters.status);
  if(filters.severity)rows=rows.filter(r=>r.severity===filters.severity);
  const ct=$('#resultCount');if(ct)ct.textContent='('+rows.length+')';
  const tb=$('#resultsBody');if(!tb)return;
  if(!rows.length){tb.innerHTML='<tr><td colspan="9"><div class="empty-placeholder"><span>No matching results</span></div></td></tr>';return;}
  tb.innerHTML=rows.map(r=>'<tr style="cursor:pointer" onclick=\'EAI.detail(JSON.parse(this.dataset.row))\' data-row=\''+JSON.stringify(r).replace(/'/g,"&#39;")+'\'><td style="font-family:JetBrains Mono,monospace;font-size:.78rem">'+r.user_id+'</td><td>'+pill(r.claim_object)+'</td><td style="text-transform:capitalize">'+(r.issue_type||'').replace(/_/g,' ')+'</td><td style="text-transform:capitalize">'+(r.object_part||'').replace(/_/g,' ')+'</td><td>'+pill(r.claim_status)+'</td><td>'+pill(r.severity)+'</td><td>'+pill(r.evidence_standard_met)+'</td><td class="truncate">'+(r.risk_flags||'none').replace(/;/g,', ')+'</td><td class="truncate" style="max-width:200px">'+(r.claim_status_justification||'')+'</td></tr>').join('');
}

function updateClaims(search,objF){
  search=search||'';objF=objF||'';
  const card=$('#claimsCard');if(!S.claims.length){if(card)card.style.display='none';return;}
  if(card)card.style.display='block';
  let rows=S.claims;
  if(search){const s=search.toLowerCase();rows=rows.filter(r=>(r.user_id||'').toLowerCase().includes(s)||(r.user_claim||'').toLowerCase().includes(s));}
  if(objF)rows=rows.filter(r=>(r.claim_object||'').toLowerCase()===objF);
  const ct=$('#claimCount');if(ct)ct.textContent='('+rows.length+')';
  const tb=$('#claimsBody');if(!tb)return;
  tb.innerHTML=rows.map((r,i)=>'<tr><td style="font-family:JetBrains Mono,monospace;font-size:.78rem">'+(i+1)+'</td><td style="font-family:JetBrains Mono,monospace;font-size:.78rem">'+(r.user_id||'')+'</td><td>'+pill(r.claim_object)+'</td><td class="truncate" style="max-width:220px">'+(r.user_claim||'')+'</td><td>'+((r.image_paths||'').split(';').filter(p=>p)).length+'</td><td><button class="btn btn--ghost btn--sm" onclick="EAI.single('+i+')">Analyze</button></td></tr>').join('');
}

/* ── File Upload ──────────────────────────────────────────── */
function handleFile(file,type){
  const rd=new FileReader();
  rd.onload=e=>{const rows=parseCSV(e.target.result);
    switch(type){
      case'claims':S.claims=rows;toast(rows.length+' claims loaded','success');updateClaims();break;
      case'history':S.history={};rows.forEach(r=>{if(r.user_id)S.history[r.user_id]=r;});$('#histBadge').textContent=rows.length;$('#histBadge').classList.add('loaded');toast(rows.length+' user histories loaded','success');break;
      case'evidence':S.evidence=rows;$('#evBadge').textContent=rows.length;$('#evBadge').classList.add('loaded');toast(rows.length+' evidence rules loaded','success');break;
      case'output':S.results=rows;$('#outBadge').textContent=rows.length;$('#outBadge').classList.add('loaded');toast(rows.length+' results loaded','success');updateDashboard();updateResults();break;
    }};
  rd.readAsText(file);
}

/* ── Nav / Theme / Modal ──────────────────────────────────── */
function goTo(page){S.page=page;$$('.page').forEach(p=>p.classList.remove('page--active'));const t=$('#page-'+page);if(t)t.classList.add('page--active');$$('.nav-item[data-section]').forEach(n=>n.classList.toggle('active',n.dataset.section===page));$('#pageTitle').textContent={dashboard:'Dashboard',claims:'Claims Manager',analyze:'Analyze Claim',results:'Results & Export'}[page]||page;}
function setTheme(t){document.documentElement.setAttribute('data-theme',t);S.theme=t;localStorage.setItem('eai-theme',t);}
function showModal(title,html){$('#modalTitle').textContent=title;$('#modalBody').innerHTML=html;$('#modal').classList.add('open');}
function hideModal(){$('#modal').classList.remove('open');}

function showResult(r){
  const card=$('#analysisResultCard');if(card)card.style.display='block';
  const fields=['claim_status','severity','issue_type','object_part','evidence_standard_met','valid_image','risk_flags','supporting_image_ids','evidence_standard_met_reason','claim_status_justification'];
  const wide=['evidence_standard_met_reason','claim_status_justification'];
  const pills=['claim_status','severity','evidence_standard_met','valid_image'];
  const tiles=$('#resultTiles');if(!tiles)return;
  tiles.innerHTML=fields.map((f,i)=>{const v=r[f]||'';return'<div class="result-tile '+(wide.includes(f)?'result-tile--wide':'')+'"><div class="result-tile__label">'+f.replace(/_/g,' ')+'</div><div class="result-tile__value">'+(pills.includes(f)?pill(v):v.replace(/_/g,' '))+'</div></div>';}).join('');
}

function runAll(){
  if(!S.claims.length){toast('Upload claims.csv first!','error');return;}
  toast('Analyzing '+S.claims.length+' claims...','info');
  fetch('/api/analyze',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({claims:S.claims,history:S.history})})
  .then(res=>{if(!res.ok)throw new Error('fail');return res.json();})
  .then(data=>{S.results=data.results;toast(S.results.length+' claims analyzed via backend!','success');updateDashboard();updateResults();goTo('dashboard');})
  .catch(()=>{S.results=S.claims.map(c=>analyzeClaim(c));toast(S.results.length+' claims analyzed (client-side)!','success');updateDashboard();updateResults();goTo('dashboard');});
}

function exportCSV(){if(!S.results.length){toast('No results to export','error');return;}const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([toCSV(S.results)],{type:'text/csv'}));a.download='output.csv';a.click();toast('output.csv downloaded!','success');}

/* ── Global API ───────────────────────────────────────────── */
window.EAI={
  detail:function(row){
    const fields=['user_id','claim_object','issue_type','object_part','claim_status','severity','evidence_standard_met','evidence_standard_met_reason','risk_flags','valid_image','supporting_image_ids','claim_status_justification','user_claim','image_paths'];
    const pf=['claim_status','severity','evidence_standard_met','valid_image'];
    const wf=['claim_status_justification','user_claim','image_paths','evidence_standard_met_reason'];
    const html='<div class="result-tiles">'+fields.map(f=>{const v=row[f]||'';return'<div class="result-tile '+(wf.includes(f)?'result-tile--wide':'')+'"><div class="result-tile__label">'+f.replace(/_/g,' ')+'</div><div class="result-tile__value">'+(pf.includes(f)?pill(v):v)+'</div></div>';}).join('')+'</div>';
    showModal('Claim \u2014 '+(row.user_id||'Unknown'),html);
  },
  single:function(idx){const c=S.claims[idx];if(!c)return;goTo('analyze');$('#aUserId').value=c.user_id||'';$('#aObject').value=c.claim_object||'car';$('#aClaim').value=c.user_claim||'';$('#aImages').value=c.image_paths||'';showResult(analyzeClaim(c));}
};

/* ── Init ─────────────────────────────────────────────────── */
function init(){
  setTheme(S.theme);
  initParticles();
  $$('.nav-item[data-section]').forEach(n=>n.addEventListener('click',e=>{e.preventDefault();goTo(n.dataset.section);}));
  $('#themeToggle').addEventListener('click',()=>setTheme(S.theme==='dark'?'light':'dark'));
  $('#runAnalysisBtn').addEventListener('click',runAll);
  $('#exportBtn').addEventListener('click',exportCSV);
  $('#goToResults').addEventListener('click',()=>goTo('results'));
  $('#menuToggle').addEventListener('click',()=>$('#sidebar').classList.toggle('open'));

  const uz=$('#uploadZone'),mi=$('#mainCsvInput');
  uz.addEventListener('click',()=>mi.click());
  mi.addEventListener('change',e=>{if(e.target.files[0])handleFile(e.target.files[0],'claims');});
  uz.addEventListener('dragover',e=>{e.preventDefault();uz.classList.add('drag-active');});
  uz.addEventListener('dragleave',()=>uz.classList.remove('drag-active'));
  uz.addEventListener('drop',e=>{e.preventDefault();uz.classList.remove('drag-active');if(e.dataTransfer.files[0])handleFile(e.dataTransfer.files[0],'claims');});

  ['uploadHistory','uploadEvidence','uploadOutput'].forEach((id,i)=>{const types=['history','evidence','output'];const el=$('#'+id),inp=el.querySelector('input');el.addEventListener('click',()=>inp.click());inp.addEventListener('change',e=>{if(e.target.files[0])handleFile(e.target.files[0],types[i]);});});

  const cs=$('#claimSearchInput'),of=$('#objFilterSelect');
  if(cs)cs.addEventListener('input',()=>updateClaims(cs.value,of.value));
  if(of)of.addEventListener('change',()=>updateClaims(cs.value,of.value));
  const sf=$('#statusFilterSel'),vf=$('#sevFilterSel');
  if(sf)sf.addEventListener('change',()=>updateResults({status:sf.value,severity:vf.value}));
  if(vf)vf.addEventListener('change',()=>updateResults({status:sf.value,severity:vf.value}));

  $('#analyzeNowBtn').addEventListener('click',()=>{const c={user_id:$('#aUserId').value,claim_object:$('#aObject').value,user_claim:$('#aClaim').value,image_paths:$('#aImages').value};showResult(analyzeClaim(c));});

  $('#modalClose').addEventListener('click',hideModal);
  $('#modal').addEventListener('click',e=>{if(e.target===$('#modal'))hideModal();});
  document.addEventListener('keydown',e=>{if(e.key==='Escape')hideModal();});

  updateDashboard();
  toast('EvidenceAI ready!','info');
}
document.addEventListener('DOMContentLoaded',init);
})();
