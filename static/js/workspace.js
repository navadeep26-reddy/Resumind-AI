const $ = s => document.querySelector(s);
const deletedOwner = document.body.dataset.deleted;
if(deletedOwner){
  localStorage.removeItem('draft4:'+deletedOwner);
  Object.keys(localStorage).filter(key=>key.startsWith('step:'+deletedOwner+':')).forEach(key=>localStorage.removeItem(key));
}
const csrfToken = $('meta[name=csrf]').content;
document.querySelectorAll('form[method=post]').forEach(form=>{
  const csrf=document.createElement('input');
  csrf.type='hidden';csrf.name='csrf';csrf.value=csrfToken;
  form.append(csrf);
});
function toast(msg) {
  $('#toast').textContent = msg;
  $('#toast').hidden = false;
  clearTimeout(toast.timer);
  toast.timer = setTimeout(() => $('#toast').hidden = true, 3400);
}
$('#menu').onclick = () => document.body.classList.toggle('fold');
$('#shade').onclick = () => document.body.classList.remove('fold');
document.addEventListener('click', e => {
  if ($('.profile') && !e.target.closest('.profile')) $('.profile').open = false;
});
setTimeout(() => document.querySelectorAll('.toast').forEach(n => n.remove()), 4500);
document.querySelectorAll('form[data-busy]').forEach(form => form.onsubmit = () => {
  form.querySelector('button[type=submit]').classList.add('busy');
});
window.addEventListener('pageshow', () => document.querySelectorAll('.busy').forEach(n=>n.classList.remove('busy')));

document.querySelectorAll('[data-step]').forEach(box=>{
  const key='step:'+document.body.dataset.owner+':'+box.dataset.step;
  box.checked=localStorage.getItem(key)==='yes';
  box.onchange=()=>{localStorage.setItem(key,box.checked?'yes':'no');toast('Checklist updated');};
});

if($('#copy')) $('#copy').onclick=async()=>{
  try {await navigator.clipboard.writeText($('#copytext').value);toast('Copied');}
  catch {$('#copytext').select();toast('Text selected. Use Ctrl+C to copy.');}
};
if($('#edits')){
  const edits=JSON.parse($('#edits').textContent);
  document.querySelectorAll('[data-choice]').forEach(btn=>btn.onclick=()=>{
    const row=btn.closest('[data-line]'), i=Number(row.dataset.line);
    const lines=$('#copytext').value.split('\n');
    if(![edits[i].before,edits[i].after].includes(lines[i])){
      toast('This line changed. Review it manually to preserve your edits.');return;
    }
    lines[i]=edits[i][btn.dataset.choice];
    $('#copytext').value=lines.join('\n');
    row.querySelectorAll('input').forEach(box=>box.checked=true);
    toast(btn.dataset.choice==='after'?'Edit applied':'Original kept');
  });
}

document.querySelectorAll('[data-confirm]').forEach(btn=>btn.onclick=()=>confirm(btn.dataset.confirm));
if($('#filter')){
  function filterRows(){
    const q=$('#search').value.toLowerCase(), state=$('#filter').value;
    document.querySelectorAll('.entry').forEach(r=>r.hidden=!!((state&&state!==r.dataset.status)||!r.dataset.query.toLowerCase().includes(q)));
    $('#empty').hidden=!!$('.entry:not([hidden])');
  }
  $('#search').oninput=$('#filter').onchange=filterRows;
  document.querySelectorAll('.filter').forEach(b=>b.onclick=()=>{$('#filter').value=b.dataset.status;filterRows();});
}

document.querySelectorAll('[data-info]').forEach(bar=>bar.onclick=()=>{
  bar.closest('.plot').querySelector('.readout').textContent=bar.dataset.info;
});
if($('#comparison')){
  function compare(){
    const [a,b]=[...document.querySelectorAll('.compare')].map(s=>s.value.split(',').map(Number));
    $('#comparison').replaceChildren();
    ['Resume score','ATS estimate','Skills'].forEach((name,i)=>{
      const line=document.createElement('article');
      const delta=b[i]-a[i], max=i===2?Math.max(1,a[i],b[i]):100;
      line.textContent=name+' · '+a[i]+' → '+b[i]+' ('+(delta>0?'+':'')+delta+')';
      for(const value of [a[i],b[i]]){
        const rail=document.createElement('div'),fill=document.createElement('i');
        rail.className='bar';fill.style.width=value/max*100+'%';
        if(!line.childElementCount)fill.style.background='var(--muted)';
        rail.append(fill);line.append(rail);
      }
      $('#comparison').append(line);
    });
  }
  compare();
  document.querySelectorAll('.compare').forEach(s=>s.onchange=compare);
}

const mobile=matchMedia('(max-width:1120px)');
function menuState(){
  const visible=document.body.classList.contains('fold')===mobile.matches;
  $('#sidebar').inert=!visible;
  $('#menu').setAttribute('aria-expanded',String(visible));
}
$('#menu').onclick=()=>{
  document.body.classList.toggle('fold');menuState();
  if(mobile.matches && !$('#sidebar').inert)$('#sidebar a').focus();
};
function closeMobile(){
  if(mobile.matches){document.body.classList.remove('fold');menuState();}
}
$('#shade').onclick=closeMobile;
document.querySelectorAll('#sidebar a').forEach(a=>a.onclick=closeMobile);
mobile.onchange=()=>{document.body.classList.remove('fold');menuState();};
document.addEventListener('keydown',e=>{
  if(e.key==='Escape'){
    closeMobile();if($('.profile'))$('.profile').open=false;
  }
});
menuState();
if($('#account')){
  $('#open-account').onclick=()=>{$('.profile').open=false;$('#account').showModal();};
  $('#dismiss').onclick=()=>$('#account').close();
  if(location.hash==='#account')$('#account').showModal();
}
if($('#steps')){
  let queue=Promise.resolve();
  $('#steps').onchange=()=>{
    const data=new FormData($('#steps'));
    queue=queue.then(async()=>{
      const response=await fetch('/workspace/checklist',{method:'POST',body:data});
      if(!response.ok)throw Error();
      toast('Step updated');
    }).catch(()=>toast('Could not save this step. Refresh and retry.'));
  };
}
if($('#matchform')){
  const form=$('#matchform');
  form.addEventListener('reset',()=>{
    if($('#match-output'))$('#match-output').hidden=true;
  });
  function chooseSource(){
    for(const [id,type] of [['#match-file','upload'],['#match-text','paste']]){
      const box=$(id), control=box.querySelector('input,textarea');
      box.hidden=control.disabled=$('#source').value!==type;
      control.required=!box.hidden;
    }
  }
  chooseSource();
  $('#source').onchange=chooseSource;
  let pending, revision=0;
  form.addEventListener('submit',()=>{clearTimeout(pending);revision++;});
  form.addEventListener('input',event=>{
    if(event.target.name==='save')return;
    const ticket=++revision;
    clearTimeout(pending);
    if($('#match-output')){
      $('#match-output').hidden=true;
      if(form.elements.jd.value.trim() && $('#source').value!=='upload'){
        pending=setTimeout(async()=>{
          const data=new FormData(form);
          data.delete('save');
          try{
            const response=await fetch('/tools/matcher',{method:'POST',body:data});
            const doc=new DOMParser().parseFromString(await response.text(),'text/html');
            if(ticket!==revision)return;
            const output=doc.querySelector('#match-output');
            if(!response.ok || !output)throw Error();
            $('#match-output').replaceWith(output);
            toast('Comparison updated');
          }catch{if(ticket===revision)toast('Check the resume source and compare again.');}
        },600);
      }
    }
    form.querySelector('[type=submit]').textContent='Compare job →';
  });
  if($('#match-output'))$('#match-output').scrollIntoView({block:'start'});
}

