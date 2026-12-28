
// Use the pinned Workshop grammar, generator and VM for every prediction.
const template='<!doctype html>\n'+document.documentElement.outerHTML;
const initial=readJSON($('activity').textContent);
let base,ref,preview,entry,completed,grade,mode='a',published=false,sequence=0,practicing=false;
const line=n=>Number(n.toPrecision(8)).toString();
const copy=v=>JSON.parse(JSON.stringify(v));
const last=()=>base.editions.at(-1);
const equal=(a,b)=>{
  if(a===b)return true;
  if(!a||!b||typeof a!=='object'||typeof b!=='object'||Array.isArray(a)!==Array.isArray(b))return false;
  const ka=Object.keys(a),kb=Object.keys(b);
  return ka.length===kb.length&&ka.every(k=>Object.hasOwn(b,k)&&equal(a[k],b[k]))
};
function act(fn){
  return async()=>{
    const id=++sequence;
    $('error').hidden=true;
    try{fail(vm&&base,'Wait for the exercise to start.');await fn(id)}
    catch(e){if(id===sequence){showError(e);$('error').scrollIntoView({block:'nearest'})}}
  }
}
function setup(doc,allow){
  validate(doc);
  const ed=doc.editions.at(-1),rows=doc.rows;
  fail(doc.editions.length<8&&rows.length>=2&&rows.length===ed.start&&rows.length+ed.offers.length<=60,
    'Use two or more starting readings and leave room for a prediction. The latest edition must have no later readings.');
  fail(ed.offers.every(([x])=>!rows.some(r=>r[0]===x)),'Choose new coordinates for this exercise.');
  const data=replay(doc);
  base=copy(doc);ref=data.editions.at(-1);published=allow;practicing=false;
  $('title').textContent=doc.title;
  $('description').textContent=ed.reason;
  $('reference').textContent='A   '+ed.a+'\nB   '+ed.b+'\n\n'+doc.x_unit+' / '+doc.y_unit+'\n'+csv(rows);
  $('fileHelp').textContent='Use x,y. Expected x values in order: '+ed.offers.map(r=>dec(r[0])).join(', ')+'.';
  reset()
}
function stage(){
  $('stage').textContent=(practicing?'Practice · ':'')+base.rows.length+' initial readings · '+last().offers.length+' predictions';
  $('decision').textContent=grade?'03 / Inspect the errors':entry?'02 / Check the prediction':'01 / Choose a model';
  $('graphTitle').textContent=grade?'All readings':'Before the test';
  $('writing').hidden=!!entry;
  $('frozen').hidden=!entry;
  $('lock').hidden=!!entry;
  $('results').hidden=!grade;
  $('again').hidden=!entry;
  $('restore').hidden=!!entry;
  $('reveal').hidden=!published||!!grade;
  $('chooseReadings').hidden=!!grade;
  $('fileHelp').hidden=!!grade;
  for(const k of ['A','B','C']){
    const button=$('pick'+k);
    button.setAttribute('aria-pressed',String(mode===k.toLowerCase()));
    button.disabled=!!entry
  }
  $('mineKey').hidden=mode!=='c'||!preview;
  $('previewRule').hidden=mode!=='c'||!!entry;
  $('equation').readOnly=mode!=='c'||!!entry;
  $('syntax').textContent=mode==='c'?'Use x, decimal constants, binary + - * /, or unary abs, exp, log, sqrt, sin and cos.':'Choose My rule to write a new equation in x.';
  if(entry)$('receipt').textContent='Prediction fixed for this attempt. '+entry.editions.at(-1).reason;
  $('tip').textContent=grade?'After seeing the readings, treat further attempts as practice.':'Work stays on this device. Save your prediction before looking at the readings.'
}
function plot(){
  const dots=base.rows.concat(grade?grade.rows.map(([x,y])=>[x,y]):[]);
  const xs=dots.map(r=>r[0]).concat(ref.choices.map(r=>r[0]));
  const ys=dots.map(r=>r[1]).concat(...ref.rows.map(r=>[r[2],r[3]]),...ref.choices.map(r=>[r[2],r[3]]));
  if(mode==='c'&&preview)ys.push(...preview.choices.map(r=>r[3]));
  const minX=Math.min(...xs),maxX=Math.max(...xs),low=Math.min(...ys),high=Math.max(...ys);
  const dx=maxX-minX||1,dy=high-low||1;
  const x=v=>88+(v-minX)*520/dx, y=v=>high===low?139:252-(v-low)*219/dy;
  const lastOld=Math.max(...base.rows.map(r=>r[0])),firstNew=Math.min(...ref.choices.map(r=>r[0]));
  let s='';
  if(firstNew>lastOld){
    const start=(x(lastOld)+x(firstNew))/2;
    s+='<rect x="'+start+'" y="13" width="'+(628-start)+'" height="253" rx="6" fill="#f3e9da"/>'
  }
  for(const v of new Set([low,low+dy/3,low+dy*2/3,high].filter(v=>v<=high))){
    s+='<path stroke="#dae3df" d="M85 '+y(v)+'H624"/><text text-anchor="end" fill="#436461" x="76" y="'+(y(v)+5)+'" font-size="14">'+Number(v.toPrecision(4))+'</text>'
  }
  const points=[...ref.rows,...ref.choices].sort((a,b)=>a[0]-b[0]);
  for(const i of [2,3]){
    const c=i===2?'#006858':'#a2421f';
    s+='<polyline fill="none" stroke="'+c+'" stroke-width="3" '+(i===3?'stroke-dasharray="6 5"':'')+' points="'+points.map(r=>x(r[0])+','+y(r[i])).join(' ')+'"/>';
    for(const r of ref.choices)s+='<circle cx="'+x(r[0])+'" cy="'+y(r[i])+'" r="'+(i===2?7:4)+'" fill="#fff" stroke-width="2" stroke="'+c+'"/>'
  }
  if(mode==='c'&&preview)for(const r of preview.choices){
    s+='<path d="M'+(x(r[0])-6)+' '+y(r[3])+'h12 M'+x(r[0])+' '+(y(r[3])-6)+'v12" stroke="#63558b" stroke-width="3"/>';
  }
  for(const [t,z] of dots)s+='<circle cx="'+x(t)+'" cy="'+y(z)+'" r="4.8" fill="#123238" stroke="#fff" stroke-width="1.2"/>';
  s+='<text x="85" y="286" font-size="15">'+dec(minX)+'</text><text x="615" y="286" font-size="15" text-anchor="end">'+dec(maxX)+'</text>';
  $('chart').innerHTML=s;
  $('chart').setAttribute('aria-label','Input in '+base.x_unit+', level in '+base.y_unit+'. Values are in the tables.')
}
function present(){
  stage();plot();
  $('targetLabel').textContent='Input in '+base.x_unit+' · predictions in '+base.y_unit;
  const headings=['Input','A','B'];
  if(mode==='c')headings.push('Yours');
  if(grade)headings.push('Measured');
  const tr=document.createElement('tr');
  for(const text of headings){const th=document.createElement('th');th.textContent=text;tr.append(th)}
  $('heads').replaceChildren(tr);
  $('targets').replaceChildren(...ref.choices.map((r,i)=>{
    const row=[dec(r[0]),line(r[2]),line(r[3])];
    if(mode==='c')row.push(preview?line(preview.choices[i][3]):'—');
    if(grade)row.push(dec(grade.rows[i][1]));
    return cell(document.createElement('tr'),row)
  }));
  $('precision').textContent=ref.pick<0?'At ±'+dec(last().limit)+' '+base.y_unit+' the two error bands overlap at every proposed input. Both models could pass.':
    'The clearest separation per unit of cost is at '+dec(ref.choices[ref.pick][0])+' '+base.x_unit+'. The error allowance is ±'+dec(last().limit)+' '+base.y_unit+'.';
  $('predicted').textContent=preview?'Your prediction · '+preview.choices.map(r=>line(r[3])).join(', ')+' '+base.y_unit:'';
}
function reset(){
  mode='a';entry=null;grade=null;completed=null;
  $('reason').value='';$('equation').value=last().a;$('error').hidden=true;
  preview=refAsChoice('a');present()
}
function refAsChoice(id){
  return {choices:ref.choices.map(r=>[r[0],r[1],r[2],r[id==='a'?2:3]])}
}
function validateEntry(doc){
  validate(doc);
  const student=doc.editions.at(-1);
  const original={...doc,editions:doc.editions.slice(0,-1)};
  fail(equal(base,original),'The starting measurements or original edition changed. Open the matching exercise.');
  for(const k of ['a','start','offers','limit'])fail(equal(last()[k],student[k]),'Test coordinates, limits and the reference rule must stay fixed.');
}
function freeze(doc){
  validateEntry(doc);
  const trial=replay(doc);
  preview=trial.editions.at(-1);entry=doc;
  const student=entry.editions.at(-1);
  mode=student.b===last().a?'a':student.b===last().b?'b':'c';
  $('reason').value=student.reason;$('equation').value=student.b;
  present()
}
function reveal(text){
  fail(entry&&!grade,'Commit a prediction before opening readings.');
  const [header,...lines]=text.replace(/^\uFEFF/,'').replace(/\r\n?/g,'\n').replace(/\n$/,'').split('\n');
  fail(header==='x,y'||(header==='time_s,position_m'&&base.x_unit==='s'&&base.y_unit==='m'),'Use the x,y header and the original units.');
  const rows=lines.map(l=>l.split(',').map(number));
  fail(rows.length===last().offers.length&&rows.every((r,i)=>r.length===2&&r[0]===last().offers[i][0]),
    'Use each proposed input exactly once in the original order.');
  const observed={...copy(entry),rows:entry.rows.concat(rows)};
  const data=replay(observed);
  const a=data.editions.at(-2),b=data.editions.at(-1),n=rows.length;
  for(const [pred,scored] of [[ref,a],[preview,b]]){
    fail(pred.choices.every((r,i)=>equal(r.slice(0,4),scored.choices[i].slice(0,4))),'The recorded prediction changed.');
  }
  fail(n===a.later[0]&&n===b.later[0],'Unexpected number of scored rows.');
  completed=observed;
  grade={schema:'eshkol.study-check/1',count:n,unit:base.y_unit,
    mae:{a:a.later[1],b:a.later[2],submitted:b.later[2]},
    misses:{a:a.later[3],b:a.later[4],submitted:b.later[4]},
    rows:a.rows.slice(-n).map((r,i)=>[r[0],r[1],r[2],r[3],b.rows[base.rows.length+i][3]])};
  present();
  $('errUnit').textContent='Error ('+base.y_unit+')';
  $('grades').replaceChildren(...['a','b','submitted'].map((k,i)=>cell(document.createElement('tr'),
    [['Model A','Model B','Your rule'][i],line(grade.mae[k]),grade.misses[k]+' / '+n])));
  $('finding').textContent='Your mean absolute error was '+line(grade.mae.submitted)+' '+base.y_unit+'. '+(grade.misses.submitted?'At least one reading fell outside the limit.':'Every reading was within the limit.')+
    ' One exercise cannot establish a general winner.';
  $('results').scrollIntoView({block:'nearest'})
}
for(const k of ['A','B','C']){
  $('pick'+k).onclick=act(()=>{
    mode=k.toLowerCase();
    $('equation').value=last()[mode==='c'?'b':mode];
    preview=refAsChoice(mode==='c'?'b':mode);
    present();
    if(mode==='c')$('equation').focus()
  })
}
$('previewRule').onclick=act(()=>{
  const ed={...last(),b:$('equation').value.trim(),reason:'Preview only'};
  const trial={...base,editions:[...base.editions,ed]};
  validateEntry(trial);
  preview=replay(trial).editions.at(-1);
  present()
});
$('equation').oninput=()=>{sequence++;preview=null;present()};
$('reason').oninput=()=>{sequence++};
$('lock').onclick=act(()=>{
  fail(!entry,'This attempt has already been saved.');
  const ed={...copy(last()),b:$('equation').value.trim(),reason:$('reason').value.trim()};
  fail(ed.reason,'Write a reason for your prediction first.');
  freeze({...copy(base),editions:[...base.editions,ed]})
});
$('again').onclick=act(()=>{practicing=practicing||!!grade;reset()});
$('save').onclick=()=>save('prediction.json',JSON.stringify(entry,null,2)+'\n','application/json');
$('export').onclick=()=>save('prediction.esk',codeFor(entry,entry.editions.at(-1)));
$('completed').onclick=()=>save('observed.json',JSON.stringify(completed,null,2)+'\n','application/json');
$('resultFile').onclick=()=>save('scores.json',JSON.stringify(grade,null,2)+'\n','application/json');
$('baseFile').onclick=()=>save('exercise.json',JSON.stringify(base,null,2)+'\n','application/json');
$('handout').onclick=()=>{
  const text=JSON.stringify({base,published:false}).replace(/</g,'\\u003c');
  const page=template.replace(/(<script id="activity" type="application\/json">)[^<]*/,(_,s)=>s+text);
  save('exercise.html',page,'text/html')
};
for(const [button,input,fn] of [['chooseReadings','csv',reveal],['restore','saved',s=>freeze(readJSON(s))],
  ['importBase','newBase',s=>setup(readJSON(s),false)]]){
  $(button).onclick=()=>$(input).click();
  $(input).onchange=act(async id=>{
    const text=await read($(input),65536);
    if(id===sequence&&text!==null)fn(text)
  })
}
$('reveal').onclick=act(async id=>{
  fail(published&&entry&&!grade,'This copy needs the teacher’s CSV.');
  const r=await fetch('readings.csv',{cache:'no-store',credentials:'omit',redirect:'error'});
  fail(r.ok,'Use the CSV supplied with your exercise.');
  const data=await r.text();
  fail(data.length<=65536,'The answer file exceeds 64 KiB.');
  if(id===sequence)reveal(data)
});
(async()=>{
  try{
    await boot();
    setup(initial.base,initial.published&&['http:','https:'].includes(location.protocol));
  }catch(e){showError(e);$('engine').textContent='Could not open the lesson'}
})();
