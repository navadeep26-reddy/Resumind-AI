const designs=JSON.parse($('#styles').textContent);
const initial=JSON.parse($('#initial').textContent);
const incoming=JSON.parse($('#incoming').textContent);
const sections=$('#sections'), raw=$('#raw'), design=$('#design'),paper=$('#paper');
const defaults=['Personal information','Profile links','Summary','Education','Technical skills','Projects','Experience','Internships','Certifications','Achievements','Leadership','Languages'];
const aliases=['Referees','Interests','About Me','Key Skills','Work History','Skills','Contact','Contact information','Links','Professional summary','Work experience','Personal projects','Academic projects','Certifications and awards'];
let free=false;
function parse(text){
  const result=[['Personal information','']];
  const known=[...defaults,...aliases];
  for(const line of text.split(/\r?\n/)){
    const label=line.trim().replace(/:$/,'');
    if(known.some(n=>n.toLowerCase()===label.toLowerCase()) || /^#{2} /.test(label)){
      result.push([label.replace(/^## /,''),'']);
    }else{
      const tail=result.at(-1);
      tail[1]+=(tail[1]?'\n':'')+line;
    }
  }
  return result;
}
function row(name='',value=''){
  const item=document.createElement('details');
  item.className='section';
  item.innerHTML='<summary></summary><label>Section name<input name="section" maxlength="80"></label><label>Entries · one per line<textarea name="content" maxlength="60000"></textarea></label><div class="inline"><button type="button">Move up</button><button type="button">Move down</button><button type="button">Remove</button></div>';
  item.querySelector('input').value=name;
  item.querySelector('textarea').value=value;
  item.open=!name||!sections.children.length;
  const [up,down,remove]=item.querySelectorAll('button');
  up.onclick=()=>{if(item.previousElementSibling)sections.insertBefore(item,item.previousElementSibling);sync();};
  down.onclick=()=>{if(item.nextElementSibling)sections.insertBefore(item.nextElementSibling,item);sync();};
  remove.onclick=()=>{item.remove();sync();};
  sections.append(item);
}
// The example is only passed to the renderer, never to the form.
const exampleRows = [
  ['Personal information', 'Maya Rao\nSoftware Engineer  |  Hyderabad  |  maya@example.com'],
  ['Summary', 'Backend developer focused on reliable Python services and accessible web tools for students.'],
  ['Technical skills', 'Python, Flask, JavaScript, SQL, Git, Docker'],
  ['Experience', 'Software Engineering Intern  |  Northstar Labs  |  2025\nBuilt a Flask API for course registration and added 24 automated tests.\nReduced duplicate requests by adding client-side validation.'],
  ['Projects', 'Campus Library  |  Python, SQLite\nCreated a searchable catalogue with loan reminders and exportable reports.\n\nTransit Map  |  JavaScript\nDesigned a mobile route planner with keyboard navigation.'],
  ['Education', 'B.Tech in Computer Science  |  Example Institute  |  2022–2026'],
  ['Achievements', 'Presented the library project at the campus technology showcase.']
];
const previewLabel = paper.parentElement.querySelector('.eyebrow');
const printPages=$('#print-pages'), printStatus=$('#print-status'), printButton=$('#print-preview');
let previewRequest;
function resetPrint(){
  if(previewRequest) previewRequest.abort();
  printPages.hidden=true; paper.hidden=false; printStatus.textContent='';
  printButton.disabled=false; printButton.textContent='Print preview';
}
printButton.onclick=async()=>{
  if(!printPages.hidden){resetPrint();return;}
  if(free)toggle();
  sync();
  if(!raw.value.trim()) return toast('Enter your own resume content first.');
  previewRequest=new AbortController();const signal=previewRequest.signal;
  printButton.disabled=true; printStatus.textContent='Rendering the exported PDF…';
  try{
    const data=new FormData($('#builder'));
    const response=await fetch('/workspace/builder-preview',{method:'POST',body:data,signal,headers:{'X-CSRF-Token':csrfToken}});
    const result=await response.json();
    if(!response.ok)throw Error(result.error||'Print preview unavailable.');
    printPages.replaceChildren();
    result.pages.forEach((src,i)=>{const img=document.createElement('img');img.src='data:image/png;base64,'+src;img.alt='Exported resume page '+(i+1);printPages.append(img);});
    paper.hidden=true;printPages.hidden=false;printStatus.textContent='PDF export preview · '+result.pages.length+' page(s)';printButton.textContent='Live preview';
  }catch(error){if(!signal.aborted)printStatus.textContent=error.message;}
  finally{if(!signal.aborted)printButton.disabled=false;}
};
let renderTimer, liveController;
async function renderDesign(target,rows,style,signal){
  const data=new FormData();
  data.set('style',style);
  for(const [name,value] of rows){data.append('section',name);data.append('content',value);}
  try{
    const response=await fetch('/workspace/builder-preview',{method:'POST',body:data,signal,headers:{'X-CSRF-Token':csrfToken}});
    const result=await response.json();
    if(!response.ok)throw Error(result.error);
    if(signal?.aborted)return;
    target.replaceChildren(...result.pages.map((src,i)=>{
      const img=new Image();img.alt=style+' page '+(i+1);img.src='data:image/png;base64,'+src;
      img.style.cssText='display:block;width:100%;height:auto';return img;
    }));
  }catch(e){if(!signal?.aborted)target.textContent='Preview unavailable. Please try again.';}
}
function draw(rows){
  resetPrint();
  const sample = !rows.some(([,content])=>content.trim());
  if (sample) rows = exampleRows;
  if (previewLabel) previewLabel.textContent = sample
    ? 'Sample preview · A4 · Start typing to see your resume'
    : 'Live preview · A4';
  const [color,font,,center,layout='classic']=designs[design.value];
  clearTimeout(renderTimer);
  liveController?.abort();
  $('#word-options').hidden=layout==='classic';
  paper.dataset.layout=layout;
  paper.style.padding=layout==='classic'?'':'0';
  if(layout!=='classic'){
    liveController=new AbortController();
    const signal=liveController.signal;
    renderTimer=setTimeout(()=>renderDesign(paper,rows,design.value,signal),150);
    return;
  }
  paper.style.setProperty('--template-ink','#'+color);
  paper.style.fontFamily=font+',sans-serif';
  paper.replaceChildren();
  const sections=rows.filter(([,content])=>content.trim()).map(([name,content])=>{
    const lines=content.trim().split('\n');
    const personal=name==='Personal information';
    const block=document.createElement('section');block.className='paper-section';
    const header=document.createElement(personal?'h1':'h2');
    header.textContent=personal?(lines.shift()||'My Resume'):name;
    if(personal&&center)header.style.textAlign='center';
    if(personal){const subtitle=document.createElement('p');subtitle.className='paper-subtitle';subtitle.textContent=lines.shift()||'';block.append(header,subtitle);}
    else block.append(header);
    if(lines.length){const body=document.createElement('p');body.className='paper-body';body.textContent=lines.join('\n');block.append(body);}
    block.dataset.section=name.toLowerCase();return block;
  });
  paper.append(...sections);
}
function sync(){
  if(free){draw(parse(raw.value));return;}
  const rows=[...sections.children].map(el=>{
    const name=el.querySelector('input').value.trim();
    el.querySelector('summary').textContent=name||'New section';
    return [name,el.querySelector('textarea').value];
  });
  raw.value=rows.filter(([,s])=>s.trim()).map(([k,v])=>{
    if(!k||k==='Personal information')return v;
    const known=[...defaults,...aliases].some(n=>n.toLowerCase()===k.toLowerCase());
    return (known?'':'## ')+k+'\n'+v;
  }).join('\n');
  draw(rows);
}
function populate(data={}){
  $('#name').value=data.name||'My resume';
  design.value=Object.hasOwn(designs,data.style)?data.style:Object.keys(designs)[0];
  const rows=data.rows||(data.text?parse(data.text):[]);
  sections.replaceChildren();
  rows.forEach(([name,value])=>row(name,value));
  for(const name of defaults)if(!rows.some(r=>r[0].toLowerCase()===name.toLowerCase()))row(name);
  sync();
}
function toggle(){
  if(free){
    const values=parse(raw.value);
    sections.replaceChildren();
    values.forEach(pair=>row(...pair));
  }
  free=!free;
  $('#rawlabel').hidden=!free;
  sections.hidden=free;
  $('#add').hidden=free;
  $('#toggle').textContent=free?'Edit sections':'Edit as text';
  sync();
}
$('#toggle').onclick=toggle;
$('#builder').oninput=sync;
design.onchange=sync;
$('#builder').onsubmit=e=>{
  if(free)toggle();
  sync();
  if(!raw.value.trim()||raw.value.length>60000){
    e.preventDefault();toast('Enter resume content up to 60,000 characters.');
  }
};
$('#add').onclick=()=>{row();sync();sections.lastChild.querySelector('input').focus();};
$('#reset').onclick=()=>{if(confirm('Clear the current edits? Saved versions will remain.')){if(free)toggle();populate();}};
if($('#import'))$('#import').onclick=()=>{if(free)toggle();populate(incoming);};
if($('#versions'))$('#versions').onchange=e=>{if(e.target.value)location.href='/tools/builder?version='+encodeURIComponent(e.target.value);};
populate(new URLSearchParams(location.search).has('import')?incoming:initial);
