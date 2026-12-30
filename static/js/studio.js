(()=>{const g=id=>document.getElementById(id);const correctionLink = g('correction-link');
const builderLink = document.querySelector('#sidebar a[href="/tools/builder"]');
function show(n){
  const correcting = n === 'correction';
  const url = new URL(location.href);
  if (correcting) url.searchParams.set('tab','correction');
  else url.searchParams.delete('tab');
  history.replaceState(history.state, '', url);
  if (correctionLink && builderLink) {
    (correcting ? builderLink : correctionLink).removeAttribute('aria-current');
    (correcting ? correctionLink : builderLink).setAttribute('aria-current','page');
    document.querySelector('header nav strong').textContent = correcting ? 'Resume Correction' : 'Resume Builder';
  }
  document.querySelectorAll('.studio-panel').forEach(p=>p.hidden=p.id!=='studio-'+n);document.querySelectorAll('[data-studio]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.studio===n)));}document.querySelectorAll('[data-studio]').forEach(b=>b.onclick=()=>show(b.dataset.studio));
const samples=[['Modern professional','Software Developer','Python, JavaScript, SQL','Web application','#4f46e5'],['ATS friendly','Software Engineer','Java, REST APIs, Git','Task manager','#111827'],['AI & ML','ML Engineer','Python, OpenCV, TensorFlow','Image classifier','#7c3aed'],['Student & fresher','Computer Science Student','Python, C++, HTML','Student portal','#059669'],['Management','Project Coordinator','Planning, Agile, Reporting','Process improvement','#1e3a8a'],['Creative portfolio','UI Designer','Figma, Prototyping, CSS','Mobile prototype','#be185d']];
samples.forEach(([name,role,skills,project,color],i)=>{const card=document.createElement('article');card.className='studio-sample';card.innerHTML='<div class="studio-sheet" style="--ink:'+color+'"><h3>Alex Morgan</h3><p>'+role+'</p><p>alex@example.com</p><h4>Summary</h4><p>Focused on practical solutions and continuous learning.</p><h4>Skills</h4><p>'+skills+'</p><h4>Projects</h4><p>'+project+'</p></div><h3>'+name+'</h3><button type="button" class="button primary">Use sample</button>';card.querySelector('button').onclick=()=>{if(!confirm('Replace current edits with fictional sample content?'))return;if(free)toggle();const styles=Object.keys(designs);populate({name,style:styles[i%styles.length],text:['Alex Morgan','alex@example.com',role,'Summary','Focused on practical solutions and continuous learning.','Technical skills',skills,'Projects',project].join('\n')});show('editor');};g('studio-grid').append(card);});
const input = g('studio-input');
const layout = g('studio-layout');
const upload = g('studio-upload');
const check = g('studio-check');
const apply = g('studio-apply');
const out = g('studio-results');
const status = document.createElement('div');
status.setAttribute('role','status');
status.style.cssText = 'padding:14px 16px;margin:12px 0;border-left:4px solid #8974ff;background:#8974ff1c;border-radius:8px;overflow-wrap:anywhere';
check.parentElement.after(status);
function announce(message) {
  status.hidden = false;
  status.textContent = message;
  status.scrollIntoView({block:'center',behavior:'instant'});
}
function invalidate() {
  status.hidden = true;
  apply.disabled = true;
  checked = null;
  g('studio-results').replaceChildren();
}
input.addEventListener('input', invalidate);
let documentReview = null;
function element(parent,tag,text,cls) {
  const node = document.createElement(tag);
  if (cls) node.className = cls;
  if (text) node.textContent = text;
  parent.append(node);
  return node;
}
function control(parent,text,fn) {
  const button = element(parent,'button',text,'button outline');
  button.type = 'button';
  button.onclick = fn;
  return button;
}
function showPriorities(parent, priorities) {
  if (!priorities?.length) return;
  element(parent,'h3','Top priorities');
  for (const [,title,tip] of priorities) {
    const card = element(parent,'article',null,'studio-fix');
    element(card,'strong',title);
    element(card,'p',tip);
  }
}
function documentMode(active) {
  input.closest('label').hidden = apply.hidden = g('studio-import').hidden = active;
  const note = g('text-mode-note');
  if (note) note.hidden = active;
  out.hidden = active;
}
function renderReview() {
  const {file,result,edits,resize} = documentReview;
  const view = result.view;
  const isPDF = view.kind === 'pdf';
  documentMode(true);
  layout.replaceChildren();
  layout.removeAttribute('role');
  element(layout,'h3',file.name);
  element(layout,'p',isPDF
    ? 'Select wording fixes below. The clean PDF applies selected edits in place. Formatting flags stay in this preview.'
    : 'Approximate Word preview · Page breaks, images, headers and complex styling may differ. The download keeps the original Word document and applies selected wording and size edits. Check page breaks in Word.');
  const bar = element(layout,'div',null,'actions');
  const toggle = control(bar,'Hide marks',()=>{
    const clean = pages.classList.toggle('rv-clean');
    toggle.textContent = clean ? 'Show marks' : 'Hide marks';
  });
  const save = control(bar,isPDF ? 'Download corrected PDF' : 'Download corrected DOCX',async()=>{
    if (isPDF && wording && !Object.keys(edits).length) {
      announce('Select “Apply wording in copy” on a suggestion before downloading.');
      return;
    }
    save.disabled = true;
    try {
      const data = new FormData();
      data.append('resume',file);
      data.append('edits',JSON.stringify(edits));
      data.append('resize',JSON.stringify([...resize]));
      const response = await fetch('/workspace/correction',{method:'POST',body:data,headers:{'X-CSRF-Token':csrfToken}});
      if (!response.ok) throw Error((await response.json()).error || 'Download failed.');
      const href = URL.createObjectURL(await response.blob());
      const a = element(bar,'a');
      a.href = href;
      a.download = 'resume-corrected.'+view.kind;
      a.click();
      a.remove();
      setTimeout(()=>URL.revokeObjectURL(href),60000);
    } catch (e) { announce(e.message); }
    finally { save.disabled = false; }
  });
  save.className = 'button primary';
  if (isPDF) {
    control(bar,'Select all wording fixes',()=>{
      feedback.querySelectorAll('input[type=checkbox]').forEach(box=>{
        if (!box.checked) box.click();
      });
    });
  }
  control(bar,'Find roles',()=>{
    const form = element(document.body,'form');
    form.method = 'post';
    form.action = '/tools/matcher';
    form.enctype = 'multipart/form-data';
    form.hidden = true;
    for (const [name,value] of [['csrf',csrfToken],['source','upload']]) {
      const field = element(form,'input');
      field.name = name;
      field.value = value;
    }
    const files = new DataTransfer();
    files.items.add(file);
    const resume = element(form,'input');
    resume.type = 'file';
    resume.name = 'resume';
    resume.files = files.files;
    form.target = '_blank';
    form.rel = 'noopener';
    form.submit();
    form.remove();
  });
  control(bar,'Close document',()=>{
    if ((Object.keys(edits).length || resize.size) && !confirm('Close this review and discard your selections?')) return;
    documentReview = null;
    documentMode(false);
    invalidate();
    layout.replaceChildren();
    picker.value = '';
  });
  element(layout,'p','Amber · wording      /      Violet · formatting      /      Select a marked line to review it.');
  const grid = element(layout,'div',null,'rv-grid');
  const pages = element(grid,'div',null,'rv-pages');
  const feedback = element(grid,'div',null,'rv-feedback');
  element(feedback,'h3','Layout & margins');
  result.notes.forEach(note=>element(feedback,'p',note));
  const sizes = [...new Set(view.rows.flatMap(r=>r.sizes))].sort((a,b)=>a-b);
  element(feedback,'p',sizes.length ? 'Detected sizes · '+sizes.slice(0,16).join(', ')+' pt' : 'Font sizes unavailable for this file.');
  const cards = element(feedback,'div');
  let wording = 0, formatting = 0, manual = 0;
  const marks = {};
  if (isPDF) {
    view.pages.forEach((img,i)=>{
      const page = element(pages,'div',null,'rv-page');
      const image = element(page,'img');
      image.src = 'data:image/png;base64,'+img;
      image.alt = 'Original page '+(i+1);
    });
  } else {
    const page = element(pages,'div',null,'rv-page');
    const unit = pt => (100*pt/Math.max(1,view.width))+'cqw';
    page.style.minHeight = unit(view.height);
    page.style.padding = view.padding.map(unit).join(' ');
    function paragraph(parent,i) {
      const r = view.rows[i];
      const line = marks[i] = element(parent,'div',null,'rv-wordline');
      Object.assign(line.style,{textAlign:r.align,marginLeft:unit(r.left),marginBottom:unit(r.after),fontSize:unit(11)});
      r.runs.forEach(run=>{
        const span = element(line,'span',run.text);
        span.dataset.size = run.size || 11;
        Object.assign(span.style,{fontSize:unit(run.size||11),fontFamily:run.name||'Calibri, Arial, sans-serif',
          fontWeight:run.bold?'bold':'normal',fontStyle:run.italic?'italic':'normal',color:run.color?'#'+run.color:'#161616'});
      });
    }
    for (const block of view.blocks) {
      if (typeof block === 'number') paragraph(page,block);
      else block.forEach(row=>{
        const tr = element(page,'div',null,'rv-table');
        row.forEach(cell=>{
          const td = element(tr,'div');
          cell.forEach(i=>paragraph(td,i));
        });
      });
    }
  }
  view.rows.forEach((row,i)=>{
    const after = row.suggested;
    const change = after !== row.text;
    if (!change && !row.tips.length && !row.advice.length) return;
    if (!change && row.advice.length) manual++;
    if (change) wording++;
    formatting += row.tips.length;
    const label = (isPDF?'Page '+(row.page+1):'Paragraph '+(i+1))+
        (row.sizes.length?' · '+row.sizes.join('/')+' pt':'')+
        (isPDF?' · '+row.left+' pt from left':' · '+row.align);
    const card = element(cards,'article',null,'studio-fix');
    let mark = marks[i];
    if (isPDF) {
      mark = element(pages.children[row.page],'button',null,'rv-mark');
      mark.type='button';
      const [left,top,width,height] = row.box.map(n=>n*100+'%');
      Object.assign(mark.style,{left,top,width,height});
    } else {
      mark.tabIndex = 0;
      mark.setAttribute('role','button');
      mark.onkeydown = e=>{if(e.key==='Enter')mark.click();};
    }
    mark.classList.add(change?'rv-grammar':'rv-style');
    mark.title = label+' · '+row.text;
    mark.setAttribute('aria-label',mark.title);
    function select(target) {
      pages.classList.remove('rv-clean');
      toggle.textContent = 'Hide marks';
      grid.querySelectorAll('.rv-active,.rv-selected').forEach(n=>n.classList.remove('rv-active','rv-selected'));
      mark.classList.add('rv-selected');
      card.classList.add('rv-active');
      target.scrollIntoView({block:'center'});
    }
    mark.onclick = ()=>select(card);
    control(card,label,()=>select(mark));
    element(card,'p',row.text,change?'studio-before':'');
    function refreshWord() {
      if (isPDF) return;
      const spans = [...mark.children];
      let start = 0, end = 0;
      if (i in edits) {
        while (start < row.text.length && row.text[start] === after[start]) start++;
        while (end < Math.min(row.text.length,after.length)-start &&
               row.text[row.text.length-end-1] === after[after.length-end-1]) end++;
      }
      let offset = 0;
      spans.forEach((span,n)=>{
        const original = row.runs[n].text;
        const size = Number(span.dataset.size);
        span.style.fontSize = (100*(resize.has(i)?Math.max(10,size):size)/Math.max(view.width,1))+'cqw';
        const limit = offset + original.length;
        let value = original;
        if (i in edits) {
          const prefix = original.slice(0,Math.max(0,start-offset));
          const insert = (offset<=start && (start<limit || n===spans.length-1)) ? after.slice(start,after.length-end) : '';
          const suffix = original.slice(Math.max(0,row.text.length-end-offset));
          value = prefix+insert+suffix;
        }
        span.textContent = value;
        offset = limit;
      });
    }
    if (change) {
      element(card,'p',after,'studio-after');
      const accept = element(card,'label');
      const box = element(accept,'input');
      box.type = 'checkbox';
      box.checked = i in edits;
      box.onchange = ()=>{if(box.checked) edits[i]=after; else delete edits[i]; refreshWord();};
      accept.append('Apply wording in copy');
    }
    row.advice.forEach(note=>element(card,'p',note));
    row.tips.forEach(tip=>element(card,'p',tip));
    if (!isPDF && row.sizes.some(size=>size<10)) {
      const label = element(card,'label');
      const box = element(label,'input');
      box.type = 'checkbox';
      box.checked = resize.has(i);
      box.onchange = ()=>{if(box.checked) resize.add(i); else resize.delete(i); refreshWord();};
      label.append('Raise text below 10 pt to 10 pt');
    }
    refreshWord();
  });
  if (!view.rows.some(r=>r.text.trim())) {
    element(feedback,'p','No selectable text. Layout checks are limited. Review the OCR suggestions below against the original scan.');
    for (const edit of result.scan_edits) {
      manual++;
      element(feedback,'p',edit.before,'studio-before');
      if (edit.after && edit.after!==edit.before) element(feedback,'p',edit.after,'studio-after');
      element(feedback,'p',edit.notes.join(' '));
    }
    save.disabled = true;
    element(feedback,'p','Scanned image only. Direct PDF editing needs a PDF with selectable text.');
  }
  showPriorities(feedback,result.priorities);
  announce('Check '+(++runs)+' complete · Wording edits: '+wording+' · Manual review: '+manual+' · Formatting flags: '+formatting);
  if (cards.firstElementChild || result.priorities.length) {
    control(status,'Review suggestions',()=> (cards.firstElementChild || feedback.lastElementChild).scrollIntoView({block:'center'}));
  }
}

const picker = g('studio-file');
upload.onclick = () => {
  picker.value = '';
  picker.click();
};
picker.onchange = async () => {
  const file = g('studio-file').files[0];
  if(check.disabled) return;
  if (!file || file.size > 10*1024*1024) {
    alert('Choose a PDF or DOCX up to 10 MiB.');
    return;
  }
  if (documentReview && !confirm('Replace the current document review?')) return;
  const data = new FormData();
  data.append('resume', file);
  check.disabled = upload.disabled = input.readOnly = g('studio-import').disabled = true;
  invalidate();
  announce('Reading your resume…');
  try {
    const response = await fetch('/workspace/correction', {
      method:'POST', body:data, headers:{'X-CSRF-Token':csrfToken}
    });
    const result = await response.json().catch(()=>({}));
    if (!response.ok || !result.text) throw Error(result.error || 'Unable to read this file. Refresh and retry.');
    if (!result.view) throw Error('Restart Resumind AI to enable document review.');
    documentReview = {file,result,edits:{},resize:new Set()};
    renderReview();
  } catch (error) {
    announce(error.message);
  } finally {
    check.disabled = upload.disabled = input.readOnly = g('studio-import').disabled = false;
  }
};
let checked = null, fixes = [], runs = 0;
invalidate();
g('studio-import').onclick = () => {
  sync();
  const text = raw.value || incoming.text;
  if (!text) return announce('No current resume to import. Upload a PDF or DOCX, or paste your text.');
  if (input.value.trim() && input.value !== text && !confirm('Replace the correction text with your current resume?')) return;
  layout.replaceChildren();
  input.value = text;
  invalidate();
  announce('Resume imported. Select Check resume to review it.');
};
async function runCheck() {
  invalidate();
  fixes = [];
  const text = input.value;
  if (!text.trim()) {
    announce('Paste your resume above or select Upload resume to choose a PDF or DOCX.');
    return;
  }
  check.disabled = upload.disabled = g('studio-import').disabled = true;
  announce('Checking your resume…');
  try {
    const response = await fetch('/workspace/check-text',{
      method:'POST',headers:{'X-CSRF-Token':csrfToken},body:new URLSearchParams({text})
    });
    if (input.value !== text) return;
    if (response.status === 403) throw Error('Session expired. Refresh and check again.');
    const data = await response.json().catch(()=>({}));
    if (!response.ok || !data.edits) throw Error(data.error || 'Unable to check the resume. Restart the updated app and refresh.');
    checked = text;
    const words = text.trim().split(/\s+/).length;
    for (const edit of data.edits) {
      const card = element(out,'article',null,'studio-fix');
      const changed = edit.before !== edit.after;
      element(card,'strong','Line '+edit.line+' · '+(changed?'Suggested edit':'Manual review'));
      element(card,'p',edit.notes.join(' '));
      element(card,'p',edit.before,changed?'studio-before':'');
      if (!changed) continue;
      element(card,'p',edit.after || 'Remove this repeated line if it is redundant.','studio-after');
      const item = {i:edit.line-1,after:edit.after,accept:false};
      fixes.push(item);
      const label = element(card,'label');
      const box = element(label,'input');
      box.type = 'checkbox';
      box.onchange = () => item.accept = box.checked;
      label.append(' Accept correction');
    }
    showPriorities(out,data.priorities);
    const count = fixes.length;
    const manual = data.edits.length-count;
    announce('Check '+(++runs)+' complete · '+words+' words · '+count+' suggested '+(count===1?'edit':'edits')+
      ' · '+manual+' for manual review · '+data.priorities.length+' priorities');
    if (out.firstElementChild) {
      control(status,'Review suggestions',()=>out.firstElementChild.scrollIntoView({block:'center'}));
      out.firstElementChild.scrollIntoView({block:'nearest'});
    } else {
      status.append(' · No issues found by the current checks.');
    }
    apply.disabled = false;
    apply.textContent = count ? 'Apply accepted corrections' : 'Open in resume editor';
  } catch (error) {
    invalidate();
    announce(error.message || 'Check failed. Refresh and try again.');
  } finally {
    check.disabled = upload.disabled = g('studio-import').disabled = false;
  }
}
check.onclick = () => documentReview ? renderReview() : runCheck();
g('studio-apply').onclick=()=>{if(checked===null||checked!==g('studio-input').value||!checked.trim()){alert('Check the current text first.');return;}if(!confirm('Replace builder text with reviewed resume?'))return;const lines=checked.split('\n');fixes.forEach(f=>{if(f.accept)lines[f.i]=f.after;});if(free)toggle();populate({name:g('name').value,style:design.value,text:lines.join('\n')});show('editor');};
if (correctionLink && builderLink) {
  for (const link of [correctionLink, builderLink]) {
    link.addEventListener('click', event => {
      if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      if (link === correctionLink && !input.value) input.value = raw.value || incoming.text || '';
      show(link === correctionLink ? 'correction' : 'editor');
      window.scrollTo(0, 0);
    });
  }
}
if (new URLSearchParams(location.search).get('tab') === 'correction') {
  g('studio-input').value = incoming.text || raw.value;
  show('correction');
} else {
  show('editor');
}
})();