import {predict,profile,pixels,photoVector,coach,needsReview,telemetry,economics,clamp} from './engine.mjs';
import {icon} from './icons.mjs';

const $=id=>document.getElementById(id);
const text=(id,value)=>$(id).textContent=value;
const money=v=>(v<0?'−':'')+'$'+Math.abs(v).toFixed(2);
const rm=v=>'RM '+v.toFixed(2);
const pct=v=>(v*100).toFixed(1)+'%';
const line=(name,value)=>'<div class="row"><span>'+name+'</span><b>'+value+'</b></div>';
const samples=[
  ['Milo','Petaling Jaya',110], ['Mochi','Ipoh',210], ['Kopi','Kuala Lumpur',65],
  ['Oreo','Shah Alam',150], ['Biscuit','George Town',230], ['Luna','Johor Bahru',85]
];
let pets;
let models, current, pending, request=0, flags={}, analysis, sequence=0;
const data=()=>models.provenance;
const risk=p=>predict(models.A,profile(p));
const urgent=()=>[...pets].sort((a,b)=>risk(b)-risk(a));
const eligible=(amount=0)=>urgent().find(p=>p.goal>p.raised&&p.goal-p.raised>=amount);
const photo=id=>'assets/'+id+'.jpg';
function notice(msg='') {
  text('notice',msg);$('notice').hidden=!msg;
  if(msg)$('notice').scrollIntoView({block:'nearest'});
}
function modal(title,body) {
  $('content').innerHTML='<h2 id="dialogTitle">'+title+'</h2>'+body;
  $('modal').setAttribute('aria-labelledby','dialogTitle');
  if(!$('modal').open)$('modal').showModal();
  $('modal').scrollTop=0;
  $('close').focus({preventScroll:true});
}
$('close').onclick=()=>$('modal').close();
function route(){
  const target=location.hash.slice(1).split('/')[0];
  const id=['rescue','match','lab'].includes(target)?target:'studio';
  document.querySelectorAll('section').forEach(el=>el.hidden=el.id!==id);
  document.querySelectorAll('nav a').forEach(el=>{
    if(el.hash==='#'+id)el.setAttribute('aria-current','page');else el.removeAttribute('aria-current');
  });
  if(models&&id==='rescue')renderPets();
  const selected=location.hash.split('/')[1];
  if(id==='rescue'&&/^[0-5]$/.test(selected||''))$('pet'+selected)?.scrollIntoView({block:'center'});
  else window.scrollTo(0,0);
}
window.addEventListener('hashchange',route);
route();

async function loadPhoto(pet,file){
  const ticket=++request;
  notice();
  if(file&&(!/^image\/(png|jpe?g|webp|gif|avif)$/i.test(file.type)||file.size>20000000))
    return notice('Choose a supported image up to 20 MB. Your previous photo is still here.');
  const src=file?URL.createObjectURL(file):photo(pet.id);
  const img=new Image();
  try{
    img.src=src;await img.decode();
    if(ticket!==request){if(file)URL.revokeObjectURL(src);return}
    const w=img.naturalWidth,h=img.naturalHeight;
    if(!w||!h||w*h>64000000)throw new Error('size');
    const c=document.createElement('canvas');c.width=c.height=96;
    const ctx=c.getContext('2d');ctx.imageSmoothingEnabled=false;
    ctx.drawImage(img,0,0,96,96);
    const result=pixels(ctx.getImageData(0,0,96,96).data,w,h);
    if(pending)URL.revokeObjectURL(pending);
    pending=file?src:null;
    current=pet;analysis=result;flags={};
    $('portrait').src=src;$('mini').src=src;
    $('drop').classList.toggle('custom',!!file);
    text('source',file?'Private photo':'Sample photo');
    text('petTitle',pet?.name||'Your pet');
    text('petNote',pet?pet.city+' · Malaysia':w+' × '+h+' px');
    [...$('thumbs').children].forEach((el,i)=>el.setAttribute('aria-pressed',String(i===pet?.id)));
    $('manual').open=false;
    $('flags').querySelectorAll('select').forEach(el=>el.value='');
    displayPhoto();
  }catch(err){
    if(file)URL.revokeObjectURL(src);
    if(ticket===request)notice('Could not read this photo. Try a smaller JPG or PNG under 64 megapixels.');
  }
}
function displayPhoto(){
  const {q,mean,variance,contrast,color,w,h,blank}=analysis;
  const x=photoVector(models.B,flags),score=predict(models.B,x);
  const count=Object.values(flags).filter(v=>v!=='').length;
  text('scoreLabel',blank?'No score':count?'Flag estimate':'Train mean');
  text('scoreNote',blank?'Choose another photo to continue.':count?count+' of 12 details entered. Average error with all flags was '+models.B.mae.toFixed(1)+' points.':Math.round(score)+' is the dataset average. Enter photo details below for an estimate.');
  text('score',blank?'—':Math.round(score));
  $('ring').style.setProperty('--score',(blank?0:score)+'%');
  $('bars').innerHTML=['Lighting','Contrast','Detail','Framing'].map((s,i)=>{
    const v=Math.round(q[i]*100);
    return '<div class="bar">'+s+'<progress aria-label="'+s+'" value="'+v+'" max="100"></progress><b>'+v+'</b></div>';
  }).join('');
  text('raw','Brightness '+mean.toFixed(1)+'/255 · Contrast '+contrast.toFixed(1)+' · Laplacian variance '+variance.toFixed(0)+' · Center '+pct(q[3])+' · Upper center '+pct(q[4])+' · Saturation '+pct(color)+' · Aspect '+(w/h).toFixed(2)+'.');
  $('tips').innerHTML=blank?'<p>Too little detail to score. Try a photo with a visible pet and some natural light.</p>':
    coach(q).map(t=>'<div class="tip"><i>'+icon(t.icon)+'</i><div><b>'+t.title+'</b><small>'+t.hint+'</small></div></div>').join('');
  $('card').disabled=blank;
}
function setupPhotos(){
  $('thumbs').innerHTML=pets.map(p=>'<button aria-label="Try '+p.name+'"><img alt="" src="'+photo(p.id)+'"></button>').join('');
  [...$('thumbs').children].forEach((el,i)=>el.onclick=()=>loadPhoto(pets[i]));
  $('flags').innerHTML=models.B.features.slice(0,12).map((s,i)=>'<label>'+s+'<select data-flag="'+i+'"><option value="">Unknown</option><option value="1">Yes</option><option value="0">No</option></select></label>').join('');
  $('flags').onchange=e=>{flags[e.target.dataset.flag]=e.target.value;displayPhoto()};
  $('upload').onclick=()=>$('file').click();
  $('file').onchange=e=>{const f=e.target.files[0];if(f)loadPhoto(null,f);e.target.value=''};
  document.addEventListener('dragover',e=>{e.preventDefault();if(!$('studio').hidden)$('drop').classList.add('drag')});
  document.addEventListener('dragleave',e=>{if(!e.relatedTarget)$('drop').classList.remove('drag')});
  document.addEventListener('drop',e=>{
    e.preventDefault();$('drop').classList.remove('drag');
    if($('studio').hidden||$('modal').open)return;
    const f=e.dataTransfer.files[0];if(f)loadPhoto(null,f);else notice('Drop an image file from this device.');
  });
  $('expand').onclick=()=>{modal('Full photo','<img class="photo" id="large" alt="Full pet portrait">');$('large').src=$('portrait').src};
  $('card').onclick=()=>shareCard();
  return loadPhoto(pets[0]);
}

function shareCard(){
  const match=eligible(36);
  modal('Make a share card',`<canvas id="art" width="1200" height="1500" aria-label="Card preview"></canvas>
  <div class="fields"><label>Pet name<input id="name" maxlength="25"></label>
  <label>Badge<select id="badge"><option>Rescue ally</option><option>Adopt me</option><option>Forever friend</option></select></label></div>
  <label>Campaign tag<input id="campaign" maxlength="32" value="#PawsForCare"></label>
  <button class="primary" id="download">Download PNG · 1200 × 1500</button>
  <button class="secondary" id="give" ${match?'':'disabled'}>${match?'Optional sandbox tip for '+match.name:'All eligible goals covered'}</button>`);
  $('name').value=current?.name||'My pet';
  function draw(){
    const c=$('art').getContext('2d'),img=$('portrait'),w=img.naturalWidth,h=img.naturalHeight;
    c.fillStyle='#0a5342';c.fillRect(0,0,1200,1500);
    c.save();c.beginPath();c.roundRect(50,50,1100,1000,46);c.clip();
    c.fillStyle='#f6f8ee';c.fillRect(50,50,1100,1000);
    const scale=Math.min(1100/w,1000/h);
    c.drawImage(img,600-w*scale/2,550-h*scale/2,w*scale,h*scale);c.restore();
    c.fillStyle='#deff97';c.font='bold 38px sans-serif';
    c.fillText($('badge').value.toUpperCase()+'  /  PAWYIELD',65,1138,1070);
    c.fillStyle='#fff';c.font='bold 116px sans-serif';c.fillText($('name').value.trim()||'My pet',60,1280,1080);
    c.font='46px sans-serif';c.fillText($('campaign').value.trim()||'#PawsForCare',65,1382,1060);
    c.font='28px sans-serif';c.fillText('Rescue fundraiser  ·  Sandbox campaign  ·  No real payments',65,1456);
  }
  for(const id of ['name','badge','campaign'])$(id).oninput=draw;
  draw();
  $('download').onclick=()=>$('art').toBlob(blob=>{
    if(!blob)return;
    const link=document.createElement('a');link.download='PawYield-card.png';link.href=URL.createObjectURL(blob);
    link.click();setTimeout(()=>URL.revokeObjectURL(link.href),4000);
  });
  $('give').onclick=()=>checkout(match,true);
}

function checkout(p,tip=false){
  if(!p)return;
  const amounts=tip?[2,5,10]:[25,45,120], labels=['Deworming / vaccine','Monthly kibble','Neuter voucher'];
  const amountText=v=>tip?money(v):rm(v);
  const options=amounts.map((v,i)=>({v,label:tip?money(v):'RM '+v+' · '+labels[i]}))
    .filter(o=>Math.round(o.v*90)*(tip?4:1)<=Math.round((p.goal-p.raised)*100));
  if(!options.length)return modal('Goal nearly met','<p>No remaining package fits this goal.</p>');
  modal('Sandbox checkout',`<p>Simulate a ${tip?'tip':'sponsorship'} for ${p.name}’s care fund in ${p.city}. No money changes hands.</p>
  <label>${tip?'Tip amount · USD':'Care package · MYR'}<select id="amount">${options.map(o=>'<option value="'+o.v+'">'+o.label+'</option>').join('')}</select></label>
  <div class="bill" id="split"></div><p>${tip?'Illustrative conversion at RM 4 per USD. ':''}Only the care share counts toward the goal.</p>
  <button class="primary" id="pay">Confirm simulation</button>`);
  function update(){
    const v=+$('amount').value;
    $('split').innerHTML=line('Care · 90%',amountText(v*.9))+line('PetFinder.my · 10%',amountText(v*.1))+line('Total',amountText(v));
  }
  $('amount').onchange=update;update();
  $('pay').onclick=()=>{
    const v=+$('amount').value;
    if(!options.some(o=>o.v===v))return;
    const amount=v*.9*(tip?4:1),summary=$('split').innerHTML;
    p.raised=Math.round((p.raised+amount)*100)/100;
    renderPets();
    modal('Simulated receipt',`<span class="tag">Sandbox · #${++sequence}</span><p>${p.name}’s care fund received a simulated ${rm(amount)}. No charge or transfer was made.</p>
      <div class="bill">${summary}</div><button class="primary" id="view">View rescue board</button>`);
    $('view').onclick=()=>{$('modal').close();location.hash='rescue/'+p.id;route()};
  };
}

let rotation=0;
function renderPets(){
  const list=urgent();
  if($('sort').value==='gap')list.sort((a,b)=>a.raised-b.raised);
  if($('sort').value==='rotate')list.push(...list.splice(0,rotation));
  const active=location.hash.split('/')[1];

  $('pets').innerHTML=list.map(p=>`<article class="panel profile" style="${active===String(p.id)?'outline:2px solid #197355':''}" id="pet${p.id}"><img src="${photo(p.id)}" alt="${p.name}">
    <div class="pad"><div class="row"><h2>${p.name}</h2><span class="tag">${pct(risk(p))} risk</span></div>
    <p>${p.city} · ${p.Age} months · ${p.Type===1?'Dog':'Cat'}</p>
    <small>${p.Vaccinated===1?'Vaccinated':p.Vaccinated===2?'Unvaccinated':'Vaccine status unknown'} · ${p.PhotoAmt} photos · n = ${p.cohort.toLocaleString("en-US")}</small>
    <progress aria-label="Care fund" value="${p.raised}" max="${p.goal}"></progress>
    <div class="row"><b>${rm(p.raised)}</b><small>RM ${p.goal} goal</small></div>
    <div class="row"><button class="secondary" data-edit="${p.id}">What if?</button>
    <button class="primary" data-fund="${p.id}" ${p.goal-p.raised<22.5?'disabled':''}>${p.goal-p.raised<22.5?'No package fits':'Sponsor'}</button></div>
    </div></article>`).join('');
  document.querySelectorAll('[data-fund]').forEach(el=>el.onclick=()=>checkout(pets[el.dataset.fund]));
  document.querySelectorAll('[data-edit]').forEach(el=>el.onclick=()=>simulate(pets[el.dataset.edit]));
}
function simulate(p){
  modal('What if? · '+p.name,`<p>This example combines typical traits from ${p.cohort.toLocaleString("en-US")} listings. Edits stay local.</p>
  <div class="big" id="simScore"></div><small id="difference"></small>
  <div id="edits"><div class="fields">
  <label>Age in months<input id="age" type="number" min="0" max="240" value="${p.Age}"></label>
  <label>Fee in RM<input id="fee" type="number" min="0" max="2000" value="${p.Fee}"></label>
  <label>Breed<select id="breed"><option value="307">Mixed breed</option><option value="0">Other</option></select></label>
  <label>Vaccinated<select id="vaccine"><option value="1">Yes</option><option value="2">No</option><option value="3">Unknown</option></select></label>
  </div><label>Description<textarea rows="3" maxlength="2000" id="desc"></textarea></label></div>
  <p id="caution"></p><button class="secondary" id="restore">Restore profile</button>`);
  $('breed').value=p.Breed1===307?'307':'0';$('vaccine').value=p.Vaccinated;$('desc').value=p.Description;
  const update=()=>{
    const q={...p,Age:clamp($('age').value,0,240),Fee:clamp($('fee').value,0,2000),
      Breed1:+$('breed').value,Vaccinated:+$('vaccine').value,Description:$('desc').value};
    const s=risk(q);text('simScore',pct(s));text('difference',((s-risk(p))*100).toFixed(2)+' percentage points vs original · 90-day risk');
    const bin=models.A.reliability.find(([,avg])=>Math.floor(avg*10)===Math.floor(s*10));
    text('caution',(!bin||bin[0]<100?'Few comparable validation scores. Treat as uncertain. ':'')+(q.Fee>=150?'High fee. Review manually. ':'')+(!q.Description.trim()?'Missing notes. Ask the rescuer. ':'')+
      (q.Age>=60?'The model overpredicted risk for older pets. ':q.Age>=6&&q.Age<12?'Risk was underestimated for pets aged 6–11 months. ':'')+
      'Text length affects this estimate. Always use truthful details.');
  };
  $('edits').oninput=update;$('restore').onclick=()=>simulate(p);update();
}

function setupMatch(){
  let steps,paid,held,blocked,events;
  function draw(){
    text('steps',steps+' / 3');text('matched',rm(paid));$('pot').value=paid;
    text('held',held+' quarantined');text('approved',Math.round(paid*2)+' matched');
    text('saved',rm(blocked));
    $('events').innerHTML=events.join('')||'<p>Pass a marker or run a session to see the filter in action.</p>';
  }
  $('reset').onclick=()=>{steps=paid=held=blocked=0;events=[];draw()};
  function fire(bot,source){
    const signals=bot?telemetry(Array(16).fill(37),true,true,Array(16).fill('repeat')):
      telemetry([280,900,650,1400,550,800,940,1200,310,420,910,1800,690,890,900,1100],
        false,false,Array.from({length:16},(_,i)=>i));
    const count=bot?20:1;
    const flag=needsReview(signals);
    const value=Math.min(200-paid,.5*count);
    if(flag){held+=count;if(bot)blocked+=value}else paid+=value;
    const status=flag?'Quarantined':value?'Matched':'Cap reached';
    events.unshift('<div class="entry"><div class="row"><b>'+source+'</b><span class="'+(flag?'risk':'')+'">'+status+' · '+rm(value)+'</span></div><small>Entropy '+signals[0].toFixed(2)+' · Rapid '+pct(signals[1])+' · Scroll '+signals[2]+' · Canvas '+signals[3]+' · Duplicates '+pct(signals[4])+'</small></div>');
    events=events.slice(0,8);draw();
  }
  $('reset').onclick();
  $('walk').onclick=()=>{if(++steps===3){steps=0;fire(false,'PawWalk complete')}else draw()};
  $('bot').onclick=()=>fire(true,'Bot ×20');$('human').onclick=()=>fire(false,'Supporter');
}

function setupLab(){
  function update(){
    const [rate,tip,cpm,cost]=['rate','tip','cpm','cost'].map(id=>+$(id).value);
    text('oRate',rate+'%');text('oTip',money(tip));text('oCpm',rm(cpm));text('oCost',money(cost));
    const m=economics(rate,tip,cpm,cost);
    text('gross',money(m.gross));
    $('allocation').innerHTML=['tips','board','match'].map((k,i)=>'<span style="width:'+(m.gross?m[k]/m.gross*100:0)+'%;background:'+['#156c55','#8bc598','#f4bf60'][i]+'"></span>').join('');
    $('money').innerHTML=['tips','board','match','care','fees','margin'].map((key,i)=>line(
      ['Studio tips','Board sponsorships','Sponsor matches','Care allocation','Estimated payment fees','Platform margin after costs'][i],money(m[key]))).join('');
    [...$('scenarios').children].forEach(el=>el.setAttribute('aria-pressed',String(models.scenarios[el.textContent].every((v,i)=>v===[rate,tip,cpm][i]))));
  }
  for(const [key,values] of Object.entries(models.scenarios)){
    const btn=document.createElement('button');btn.className='secondary';btn.textContent=key;
    btn.onclick=()=>{['rate','tip','cpm'].forEach((k,i)=>$(k).value=values[i]);update()};
    $('scenarios').append(btn);
  }
  for(const id of ['rate','tip','cpm','cost'])$(id).oninput=update;
  update();
  text('snippet','<script src="'+new URL('widget.js',location.href).href+'" data-pet="2"></script>');
  $('copy').onclick=async()=>{
    try{await navigator.clipboard.writeText($('snippet').textContent);text('copy','Copied')}
    catch{const range=document.createRange();range.selectNodeContents($('snippet'));getSelection().removeAllRanges();getSelection().addRange(range);text('copy','Selected · copy manually')}
  };
}
async function setup(){
  const response=await fetch(new URL('model/pawyyield_models.json',import.meta.url));
  if(!response.ok)throw new Error('model unavailable');
  models=await response.json();
  if(models.version!==2)throw new Error('model version');
  pets=samples.map(([name,city,raised],id)=>({
    ...models.showcase[id],id,name,city,raised,goal:450,
    Description:id===2?'':'Calm on quiet afternoons. Enjoys playtime and a gentle introduction to new people.'
  }));
  text('provenance',data().A+' · '+data().adoption_rows.toLocaleString('en-US')+'   /   '+data().B+' · '+data().photo_rows.toLocaleString('en-US'));
  $('about').onclick=()=>modal('About this sandbox',`<p>PawYield is an independent hackathon prototype. All pets, receipts and sponsor actions are fictional. No money moves.</p>
  <p>The browser loads trained weights once. Analysis stays on this device and resets on refresh.</p>
  <p>90-day risk · ${data().adoption_rows.toLocaleString()} ${data().A} rows<br>Photo score · ${data().photo_rows.toLocaleString()} ${data().B} rows<br>Sponsor review · fixed rules for simulated events</p>
  <p>The photo model uses annotations alone. In validation it did no better than the mean on RMSE. Image checks are separate. Rescue profiles use cohort statistics and fictional names, stories and locations.</p>`);
  $('sort').onchange=()=>{
    if($('sort').value==='rotate')rotation=rotation%(pets.length-1)+1;
    renderPets();
  };
  setupMatch();setupLab();renderPets();route();await setupPhotos();
}
setup().catch(()=>notice('The model could not load. Open the complete web folder through a local HTTP server and refresh.'));
