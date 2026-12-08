'use strict';
const $=id=>document.getElementById(id), names={paper:'Paper baseline',uniform:'Uniform donor',degree:'Highest degree',collision:'Collision-aware'};
const num=x=>x[0]/x[1], frac=x=>`${x[0]}/${x[1]}`,pct=x=>(100*num(x)).toFixed(4)+'%';
let study,current,outcome=0,timer=null,loading=0;
const edges=Array.from({length:5},(_,a)=>Array.from({length:4-a},(_,i)=>[a,a+i+1])).flat();
const params=new URLSearchParams(location.search);let selected=Number(params.get('case')||147);
$('method').value=Object.hasOwn(names,params.get('method'))?params.get('method'):'collision';
function stop(){clearInterval(timer);timer=null;$('play').textContent='Play outcomes';}
function message(s){$('status').textContent=s;}
function fail(s){$('error').textContent=s;$('error').hidden=false;$('retry').hidden=false;}
function clearError(){$('error').hidden=true;$('retry').hidden=true;}
function available(){return study.cases.filter(c=>{if(!String(c.id).includes($('search').value.trim()))return false;let d=num(c.methods.collision.success)-num(c.methods.uniform.success);return $('filter').value==='all'||($('filter').value==='loss'?d<0:$('filter').value==='gain'?d>0:d===0);});}
function syncUrl(){let u=new URL(location.href);u.searchParams.set('case',current.id);u.searchParams.set('method',$('method').value);u.searchParams.set('outcome',outcome);history.replaceState(null,'',u);}
function draw(){
 const method=$('method').value, record=current.methods[method], o=record.outcomes[outcome];
 $('outcome-note').textContent=`Outcome ${outcome+1} of ${record.outcomes.length}: matching ${o.matching} of optimum ${current.optimum}; probability ${frac(o.probability)} (${pct(o.probability)}). This is a marginalized outcome, not a recorded pivot history.`;
 const positions=[[200,42],[340,140],[287,286],[113,286],[60,140]];let lines='';
 for(let i=0;i<edges.length;i++){let [a,b]=edges[i];if(!current.edges.some(e=>e[0]===a&&e[1]===b))continue;let sampled=Boolean(o.edges&(1<<i));lines+=`<line x1="${positions[a][0]}" y1="${positions[a][1]}" x2="${positions[b][0]}" y2="${positions[b][1]}" stroke="${sampled?'#a43640':'#8c9f9f'}" stroke-width="${sampled?6:2}"/>`;}
 const nodes=positions.map(([x,y],i)=>`<circle cx="${x}" cy="${y}" r="22" fill="#f7f8f4" stroke="#243d43" stroke-width="2"/><text x="${x}" y="${y+7}" text-anchor="middle" fill="#243d43" font-size="22" font-family="monospace">${i}</text>`).join('');
 $('graph').innerHTML=`<title id="graph-label">Graph ${current.id}, ${names[method]}, outcome ${outcome+1}. Sampled edges in red; full text below.</title>${lines}${nodes}`;
 let es=edges.filter((e,i)=>o.edges&(1<<i)).map(e=>e.join('–')).join(', ')||'None';
 $('outcome-row').innerHTML=`<tr><td>${es}</td><td>${o.matching}</td><td>${o.requests}</td><td>${frac(o.probability)}</td></tr>`;
 $('outcome').value=outcome;syncUrl();
}
function populate(){stop();let os=current.methods[$('method').value].outcomes;
 $('outcome').innerHTML=os.map((o,i)=>`<option value="${i}">${i+1}: matching ${o.matching}, ${o.requests} requests, p=${frac(o.probability)}</option>`).join('');outcome=Math.max(0,Math.min(outcome,os.length-1));draw();}
function render(){
 $('graph-title').textContent=`Graph ${current.id}`;$('optimum').textContent=`Maximum matching: ${current.optimum}`;$('edge-list').textContent='Original edges: '+current.edges.map(e=>e.join('–')).join(', ');
 $('comparison').innerHTML=Object.entries(current.methods).map(([m,r])=>`<div class="barrow"><span>${names[m]}</span><div class="track" aria-hidden="true"><div class="bar ${m}" style="width:${100*num(r.success)}%"></div></div><span>${pct(r.success)}</span></div>`).join('');
 $('metrics').innerHTML=Object.entries(current.methods).map(([m,r])=>`<tr><th scope="row">${names[m]}</th><td>${frac(r.success)}</td><td>${num(r.expected_size).toFixed(4)}</td><td>${num(r.requests).toFixed(4)}</td></tr>`).join('');
 let d=100*(num(current.methods.collision.success)-num(current.methods.uniform.success));$('difference').textContent=`Collision-aware ${d<0?'loses':d>0?'gains':'ties at'} ${Math.abs(d).toFixed(4)} percentage points versus uniform allocation on this graph.`;
 $('case-id').value=current.id;$('workspace').hidden=false;populate();let list=available();message(`${list.length} graphs match this filter. Open graph ${current.id}; all probabilities are exact fractions.`);
}
async function open(id){
 stop();clearError();if(!Number.isInteger(id)||id<1||id>1023){fail('Enter a whole graph ID from 1 to 1023.');$('retry').hidden=true;return;}
 let token=++loading;message(`Loading graph ${id}…`);
 try{const response=await fetch(`data/cases/${String(id).padStart(4,'0')}.json`);if(!response.ok)throw Error('Case response '+response.status);let row=await response.json();if(row.id!==id||!row.methods?.collision?.outcomes?.length)throw Error('Invalid saved case');if(token!==loading)return;current=row;selected=id;render();}
 catch(e){if(token===loading)fail('The saved case could not be loaded. Retry to recover.');}
}
async function load(){clearError();message('Loading saved graph index…');try{let r=await fetch('data/index.json');if(!r.ok)throw Error();study=await r.json();if(study.cases.length!==1023)throw Error();await open(selected);}catch(e){fail('The study index could not be loaded. Retry to recover.');}}
$('open').onclick=()=>{outcome=0;open(Number($('case-id').value));};$('case-id').onkeydown=e=>{if(e.key==='Enter')$('open').click();};
function filterCases(){stop();clearError();let list=available();if(!list.length){$('workspace').hidden=true;message('No graphs match. Choose another filter.');return;}outcome=0;open(list[0].id);}
$('filter').onchange=filterCases;$('search').oninput=filterCases;
function step(d){let list=available();if(!list.length)return;let i=list.findIndex(c=>c.id===current?.id);outcome=0;open(list[(i+d+list.length)%list.length].id);}
$('previous').onclick=()=>step(-1);$('next').onclick=()=>step(1);$('method').onchange=()=>{outcome=0;populate();};$('outcome').onchange=()=>{stop();outcome=Number($('outcome').value);draw();};
$('play').onclick=()=>{if(timer){stop();return;}if(matchMedia('(prefers-reduced-motion: reduce)').matches){$('export-status').textContent='Reduced motion is enabled. Select outcomes manually.';return;}$('play').textContent='Pause outcomes';timer=setInterval(()=>{if(outcome>=current.methods[$('method').value].outcomes.length-1){stop();return;}outcome++;draw();},900);};
function download(data,name,type){let u=URL.createObjectURL(new Blob([data],{type}));let a=document.createElement('a');a.href=u;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(u),1000);$('export-status').textContent=`Exported ${name}`;}
$('export-json').onclick=()=>download(JSON.stringify({source:study.source,seal_commit:study.seal_commit,selected_method:$('method').value,selected_outcome:outcome,case:current},null,2)+'\n',`spare-edge-${current.id}.json`,'application/json');
$('export-csv').onclick=()=>{let m=$('method').value;let rows=current.methods[m].outcomes.map((o,i)=>[current.id,m,i,o.edges,o.matching,o.requests,...o.probability].join(','));download('graph_id,method,outcome_index,sampled_edge_mask,matching_size,requests,probability_numerator,probability_denominator\n'+rows.join('\n')+'\n',`spare-edge-${current.id}-${m}.csv`,'text/csv');};
$('retry').onclick=()=>study?open(selected):load();
outcome=Number.isInteger(Number(params.get('outcome')))?Number(params.get('outcome')):0;load();
