let eventSource = null;
let timerHandle = null;
let startedAt = 0;
let lastData = null;
const conversationId = localStorage.getItem('velora_conversation_id') || (crypto.randomUUID ? crypto.randomUUID() : String(Date.now()));
localStorage.setItem('velora_conversation_id', conversationId);

const agents = [
  ['01','Understand'],['02','Web Research'],['03','Competitors'],['04','Pricing'],['05','Verify'],['06','Reason'],['07','Answer']
];

const $ = id => document.getElementById(id);

window.addEventListener('DOMContentLoaded', () => {
  setupInput(); setupSuggestions(); setupHeader();
  $('howBtn')?.addEventListener('click', () => $('howItWorks')?.scrollIntoView({behavior:'smooth'}));
  $('attachBtn')?.addEventListener('click', () => toast('File attachments are ready for the next connector update. Live web research is active now.'));
  $('deepBtn')?.addEventListener('click', () => toast('Deep research mode uses the same evidence-first pipeline with live web verification.'));
  $('copyBtn')?.addEventListener('click', copyAnswer);
  $('saveBtn')?.addEventListener('click', saveAnswer);
  checkHealth();
});

function setupInput(){
  const input = $('question'); if(!input) return;
  input.addEventListener('input',()=>{ $('charCount').textContent = `${input.value.length} / 3000`; autoGrow(input); });
  input.addEventListener('keydown',e=>{ if(e.key==='Enter' && !e.shiftKey){e.preventDefault(); startResearch();} });
  $('researchBtn')?.addEventListener('click', startResearch);
}
function autoGrow(el){ el.style.height='auto'; el.style.height=Math.min(Math.max(el.scrollHeight,72),180)+'px'; }
function setupSuggestions(){ document.querySelectorAll('.suggestions button').forEach(b=>b.addEventListener('click',()=>{ $('question').value=b.dataset.q||b.textContent; $('question').dispatchEvent(new Event('input')); $('question').focus(); })); }
function setupHeader(){
  $('loginBtn')?.addEventListener('click',()=>authModal('Log in'));
  $('signupBtn')?.addEventListener('click',()=>authModal('Create your account'));
  $('historyBtn')?.addEventListener('click',showHistory);
  document.querySelectorAll('[data-close]').forEach(x=>x.addEventListener('click',()=>closeModal()));
}
function authModal(mode){
  const title=mode==='Log in'?'Welcome back':'Create your Velora account';
  $('modalContent').innerHTML=`<h2>${title}</h2><p>Keep your research history and saved answers in this browser.</p><input class="auth-input" id="authName" placeholder="Your name" autocomplete="name"><input class="auth-input" id="authEmail" type="email" placeholder="Email address" autocomplete="email"><input class="auth-input" id="authPassword" type="password" placeholder="Password" autocomplete="current-password"><button class="modal-primary" id="authSubmit">${mode}</button>`;
  $('authSubmit').onclick=()=>{const name=$('authName').value.trim()||'Researcher';const email=$('authEmail').value.trim();if(!email){toast('Enter an email address.');return}localStorage.setItem('velora_user',JSON.stringify({name,email}));closeModal();toast(`${mode} complete for ${email}.`);};
  openModal();
}
async function showHistory(){
  try{const r=await fetch(`/api/research/history?limit=12`);const d=await r.json();const items=d.history||[]; $('modalContent').innerHTML=`<h2>Research history</h2><p>Your latest server-side research runs.</p><ol class="history-list">${items.length?items.map(x=>`<li><strong>${escapeHtml(x.goal||x.user_goal||'Research')}</strong><br>${escapeHtml(x.created_at||'')}</li>`).join(''):'<li>No history yet.</li>'}</ol>`;openModal();}
  catch{toast('History is unavailable while the API is offline.');}
}
function openModal(){ $('modal')?.classList.remove('hidden'); }
function closeModal(){ $('modal')?.classList.add('hidden'); }
function toast(message){const t=$('toast');if(!t)return;t.textContent=message;t.classList.add('show');clearTimeout(t._timer);t._timer=setTimeout(()=>t.classList.remove('show'),3200);}
function checkHealth(){fetch('/api/health').then(r=>r.json()).then(d=>{if(d.status!=='healthy') toast('API health check returned an unexpected status.');}).catch(()=>toast('Start FastAPI to enable live research.'));}

function renderAgents(active=-1, done=false){
  const track=$('agentTrack'); if(!track)return;
  track.innerHTML=agents.map((a,i)=>`<div class="agent-node ${i<active||done?'done':''} ${i===active&&!done?'active':''}" data-agent="${i}"><b>${a[0]}</b><span>${a[1]}</span></div>`).join('');
}
function startTimer(){startedAt=Date.now();clearInterval(timerHandle);timerHandle=setInterval(()=>{const s=Math.floor((Date.now()-startedAt)/1000);$('stageTimer').textContent=`${String(Math.floor(s/60)).padStart(2,'0')}:${String(s%60).padStart(2,'0')}`;},250);}
function stopTimer(){clearInterval(timerHandle);timerHandle=null;}
function setStage(status,title='Researching your question'){ $('stageStatus').textContent=status;$('stageTitle').textContent=title; }

function startResearch(){
  const goal=$('question').value.trim(); if(!goal){toast('Ask a question first.');$('question').focus();return;}
  if(eventSource) eventSource.close();
  $('researchStage').classList.remove('hidden'); $('answerLayout').classList.add('hidden'); $('insightGrid').classList.add('hidden'); $('businessDashboard').classList.add('hidden');
  $('researchBtn').disabled=true; $('researchBtn').querySelector('.send-arrow').classList.add('hidden'); $('researchBtn').querySelector('.spinner').classList.remove('hidden');
  $('questionEcho').textContent=goal; renderAgents(0); startTimer(); setStage('Connecting to live sources…','Researching your question');
  $('researchStage').scrollIntoView({behavior:'smooth',block:'start'});
  const url=`/api/research/stream?goal=${encodeURIComponent(goal)}&conversation_id=${encodeURIComponent(conversationId)}&max_iterations=8`;
  eventSource=new EventSource(url);
  let active=0;
  eventSource.onmessage=e=>{try{const d=JSON.parse(e.data); handleEvent(d,goal,active); if(d.event==='tool_call'||d.event==='observation'||d.event==='reasoning') active=Math.min(6,Math.max(active, mapEventToAgent(d))); if(d.event==='final_answer'){finishResearch(d,goal);}}catch(err){console.error(err);}};
  eventSource.onerror=()=>{if(eventSource){eventSource.close();eventSource=null;} stopTimer(); resetResearchButton(); setStage('Connection failed','Research unavailable'); toast('Could not connect to FastAPI research stream.');};
}
function mapEventToAgent(d){const t=String(d.tool_name||d.agent||'').toLowerCase();if(t.includes('tavily'))return 1;if(t.includes('competitor')||t.includes('maps'))return 2;if(t.includes('pricing'))return 3;if(t.includes('scrape')||t.includes('verify'))return 4;if(d.event==='self_evaluation')return 5;if(d.event==='final_answer')return 6;return 0;}
function handleEvent(d,goal){
  if(d.event==='goal_received'){setStage('Understanding intent…');renderAgents(0);}
  else if(d.event==='reasoning'){setStage(d.thought||'Planning research…');renderAgents(Math.min(1,(d.step_number||1)-1));}
  else if(d.event==='tool_call'){const a=mapEventToAgent(d);renderAgents(a);setStage(`Using ${prettyTool(d.tool_name)}…`);}
  else if(d.event==='observation'){setStage('Checking returned evidence…');}
  else if(d.event==='evidence_collected'){setStage(`${d.sources||0} sources collected. Verifying…`);renderAgents(4);}
  else if(d.event==='self_evaluation'){setStage('Evaluating confidence and conflicts…');renderAgents(5);}
  else if(d.event==='replanning'){setStage('Evidence was not strong enough. Replanning…');renderAgents(1);}
  else if(d.event==='error'){toast(d.message||'Research failed.');}
}
function prettyTool(t){return String(t||'research').replaceAll('_',' ').replace(/\b\w/g,c=>c.toUpperCase());}
function finishResearch(data,goal){
  lastData=data; stopTimer(); if(eventSource){eventSource.close();eventSource=null;} resetResearchButton(); setStage('Verified answer ready','Research complete'); renderAgents(7,true); renderAnswer(data,goal); $('answerLayout').classList.remove('hidden'); $('insightGrid').classList.remove('hidden'); renderInsights(data); renderDashboard(data.business_dashboard||{}); setTimeout(()=>$('answerLayout').scrollIntoView({behavior:'smooth',block:'start'}),200);
}
function resetResearchButton(){$('researchBtn').disabled=false;$('researchBtn').querySelector('.send-arrow').classList.remove('hidden');$('researchBtn').querySelector('.spinner').classList.add('hidden');}

function renderAnswer(data,goal){
  $('questionEcho').textContent=goal;
  const text=data.final_answer||'No final answer returned.'; $('answerBody').innerHTML=markdownToHtml(text);
  const findings=data.verified_findings||data.key_findings||[]; const sources=data.source_records||data.sources||[];
  $('sourceCount').textContent=sources.length;
  const confidence=Math.max(0,Math.min(100,Math.round((data.uncertainty?.level==='low'?92:data.uncertainty?.level==='medium'?74:55)+(Math.min(findings.length,5)-3)*2)));
  $('confidenceValue').textContent=`${confidence}%`; $('confidenceBar').style.width=confidence+'%'; $('confidenceNote').textContent=`${findings.length} verified finding${findings.length===1?'':'s'} across ${new Set(findings.map(x=>x.source_domain).filter(Boolean)).size||sources.length} source domain${sources.length===1?'':'s'}.`;
  const list=$('sourcesList'); list.innerHTML=sources.length?sources.slice(0,10).map((s,i)=>{const u=s.url||s.source_url||s.link||'';const title=s.title||s.source_title||u;let domain=s.domain||s.source_domain||'';try{if(!domain&&u)domain=new URL(u).hostname.replace('www.','')}catch{};return `<div class="source-item"><a href="${safeUrl(u)}" target="_blank" rel="noopener noreferrer">${i+1}. ${escapeHtml(title)}</a><div class="source-domain">${escapeHtml(domain)}</div><div class="source-snippet">${escapeHtml(s.snippet||s.content||'Verified source')}</div></div>`}).join(''):'<div class="source-item">No sources returned.</div>';
}
function renderInsights(data){
  const findings=data.verified_findings||data.key_findings||[]; const insights=data.ai_insights||data.prioritized_insights||[]; const recs=data.recommendations||[];
  fillList('findingsList',findings.map(x=>x.evidence||x.claim||x.finding||x)); fillList('insightsList',insights.map(x=>x.insight||x.summary||x)); fillList('recommendationsList',recs.map(x=>x.recommendation||x));
}
function fillList(id,items){const el=$(id);el.innerHTML=(items.length?items.slice(0,6):['No additional verified information returned.']).map(x=>`<p>${escapeHtml(String(x))}</p>`).join('');}
function renderDashboard(d){if(!d||(!d.opportunity_score&&!d.pricing&&!d.swot))return;$('businessDashboard').classList.remove('hidden');$('opportunityScore').textContent=d.opportunity_score!=null?`${d.opportunity_score}/10`:'—';$('decisionBadge').textContent=d.decision||'INSUFFICIENT DATA';$('scoreSummary').textContent=d.score_summary||'—';const p=d.pricing||{};$('pricingRec').textContent=p.recommended!=null?`${p.currency==='INR'?'₹':'$'}${p.recommended}`:'—';$('pricingMeta').textContent=p.margin_pct!=null?`Estimated margin ${p.margin_pct}%`:'Pricing not verified';const s=d.swot||{};$('swotStrength').textContent=s.strength||'—';$('swotWeakness').textContent=s.weakness||'—';$('swotOpportunity').textContent=s.opportunity||'—';$('swotThreat').textContent=s.threat||'—';drawChart(d.market_opportunity?.values||[]);}
function drawChart(values){const c=$('marketChart');if(!c||!values.length)return;const ctx=c.getContext('2d'),w=c.clientWidth||500,h=120,r=devicePixelRatio||1;c.width=w*r;c.height=h*r;ctx.scale(r,r);const max=Math.max(...values,1),step=w/Math.max(values.length-1,1);ctx.strokeStyle='rgba(88,181,255,.75)';ctx.lineWidth=2;ctx.beginPath();values.forEach((v,i)=>{const x=i*step,y=h-15-(v/max)*(h-30);i?ctx.lineTo(x,y):ctx.moveTo(x,y)});ctx.stroke();}
function markdownToHtml(md){let s=escapeHtml(String(md||''));s=s.replace(/^### (.*)$/gm,'<h3>$1</h3>').replace(/^## (.*)$/gm,'<h2>$1</h2>').replace(/^# (.*)$/gm,'<h1>$1</h1>').replace(/^> (.*)$/gm,'<blockquote>$1</blockquote>').replace(/\*\*(.*?)\*\*/g,'<strong>$1</strong>').replace(/\[(.*?)\]\((https?:\/\/[^)]+)\)/g,'<a href="$2" target="_blank" rel="noopener noreferrer">$1</a>');s=s.replace(/^(?:- |• )(.*)$/gm,'<li>$1</li>');s=s.replace(/(<li>.*<\/li>)/gs,'<ul>$1</ul>');s=s.split(/\n\n+/).map(x=>/^(<h|<ul>|<blockquote>)/.test(x.trim())?x:`<p>${x.replace(/\n/g,'<br>')}</p>`).join('');return s;}
function escapeHtml(v){return String(v??'').replace(/[&<>'"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;',"'":'&#39;','"':'&quot;'}[c]));}
function safeUrl(url){try{const u=new URL(url);return ['http:','https:'].includes(u.protocol)?u.href:'#'}catch{return '#'}}
function copyAnswer(){if(!lastData?.final_answer)return toast('No answer to copy yet.');navigator.clipboard?.writeText(lastData.final_answer).then(()=>toast('Answer copied.')).catch(()=>toast('Copy is unavailable in this browser.'));}
function saveAnswer(){if(!lastData)return toast('Run a research query first.');const saved=JSON.parse(localStorage.getItem('velora_saved')||'[]');saved.unshift({query:$('question').value,answer:lastData.final_answer,at:new Date().toISOString()});localStorage.setItem('velora_saved',JSON.stringify(saved.slice(0,20)));toast('Answer saved locally.');}
