(()=>{const g=id=>document.getElementById(id);const correctionLink = g('correction-link');
const builderLink = document.querySelector('#sidebar a[href="/tools/builder"]');
function show(n){
  const correcting = n === 'correction';
  g('tool-heading').textContent = correcting ? 'Resume Correction' : 'Resume Builder';
  document.title = (correcting ? 'Resume Correction' : 'Resume Builder') + ' · Resumind AI';
  document.querySelector('.studio-hero').hidden = correcting;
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
function reviewForm(review) {
  const data = new FormData();
  if (review.token) data.append('review',review.token);
  else data.append('resume',review.file);
  return data;
}
function renderReview() {
  const review = documentReview;
  const {result,edits,resize} = review;
  const view = result.view;
  const isPDF = view.kind === 'pdf';
  const hasPages = !!view.pages?.length;
  documentMode(true);
  layout.replaceChildren();
  layout.removeAttribute('role');
  element(layout,'h3',result.name || review.file?.name || 'Current resume');
  element(layout,'p',isPDF
    ? 'Original PDF pages — wording edits are applied only where the original layout can be preserved.'
    : 'Original Word document rendered as PDF using LibreOffice. The corrected DOCX retains the original file structure; edits may change line wrapping.');
  if (result.preview_error) element(layout,'p',result.preview_error,'error');
  const bar = element(layout,'div',null,'actions review-actions');
  const selection = element(layout,'p','No changes selected','selection-status');
  let busy = false;
  function updateSelection() {
    selection.textContent = Object.keys(edits).length+' wording edits · '+resize.size+' font adjustments selected';
    save.disabled = busy || (!Object.keys(edits).length && !resize.size);
    if (savePDF) savePDF.disabled = save.disabled;
    if (compare) compare.disabled = save.disabled;
    if (applyAll) applyAll.disabled = busy || !eligible.length;
  }
  async function exportFile(format, all=false, preview=false) {
    if (busy) return;
    if (all) eligible.forEach(box=>{if(!box.checked) box.click();});
    if (!Object.keys(edits).length && !resize.size) return announce('Select an eligible correction first.');
    busy = true; updateSelection();
    announce(preview?'Rendering corrected document…':'Preparing clean corrected '+format.toUpperCase()+'…');
    try {
      const data = reviewForm(review);
      data.append('edits',JSON.stringify(edits));
      data.append('resize',JSON.stringify([...resize]));
      data.append('format',format);
      if(preview) data.append('preview','1');
      const response = await fetch('/workspace/correction',{method:'POST',body:data,headers:{'X-CSRF-Token':csrfToken}});
      if (!response.ok) {
        const err = await response.json().catch(()=>({}));
        throw Error(err.error || 'Unable to prepare a corrected copy. Try fewer edits.');
      }
      if (preview) {
        const result = await response.json();
        correctedPages.replaceChildren();
        result.pages.forEach((src,i)=>{
          const image = element(correctedPages,'img');
          image.src='data:image/png;base64,'+src;
          image.alt='Corrected page '+(i+1);
        });
        comparison.hidden=false;
        comparison.scrollIntoView({block:'start'});
        announce('Corrected preview generated. Check that the layout is still correct.');
      } else {
        const href = URL.createObjectURL(await response.blob());
        const a = element(bar,'a'); a.href=href; a.download='resume-corrected.'+format;
        a.click(); a.remove(); setTimeout(()=>URL.revokeObjectURL(href),60000);
        announce('Corrected '+format.toUpperCase()+' download started.');
      }
    } catch (error) { announce(error.message); }
    finally { busy=false; updateSelection(); }
  }
  const eligible = [];
  const save = control(bar,isPDF?'Download selected PDF':'Download selected DOCX',()=>exportFile(view.kind));
  const savePDF = !isPDF && hasPages ? control(bar,'Download selected PDF',()=>exportFile('pdf')) : null;
  const applyAll = control(bar,'Apply all & download '+(hasPages?'PDF':'DOCX'),()=>exportFile(hasPages?'pdf':view.kind,true));
  applyAll.className = 'button primary'; bar.prepend(applyAll);
  const compare = hasPages ? control(bar,'Preview corrected copy',()=>exportFile('pdf',false,true)) : null;
  control(bar,'Find roles',()=>{
    const form = element(document.body,'form');
    form.method='post'; form.action='/tools/matcher'; form.enctype='multipart/form-data'; form.hidden=true;
    for (const [name,value] of [['csrf',csrfToken],['source',review.token?'current':'upload']]) {
      const field=element(form,'input'); field.name=name; field.value=value;
    }
    if (!review.token) {
      const files=new DataTransfer(); files.items.add(review.file);
      const resume=element(form,'input'); resume.type='file'; resume.name='resume'; resume.files=files.files;
    }
    form.submit();
  });
  control(bar,'Close document',()=>{
    if ((Object.keys(edits).length || resize.size) && !confirm('Close this review and discard your selections?')) return;
    documentReview=null; documentMode(false); invalidate(); layout.replaceChildren(); picker.value='';
  });
  const grid=element(layout,'div',null,'rv-grid');
  const previewPanel=element(grid,'div',null,'rv-original');
  const paneHead=element(previewPanel,'div',null,'row pane-head');
  element(paneHead,'h3','Original resume');
  const controls=element(paneHead,'div',null,'actions');
  const pages=element(previewPanel,'div',null,'rv-pages');
  const toggle=hasPages?control(controls,'Hide marks',()=>{
    toggle.textContent=pages.classList.toggle('rv-clean')?'Show marks':'Hide marks';
  }):null;
  const zoom=hasPages?control(controls,'Zoom in',()=>{
    zoom.textContent=pages.classList.toggle('rv-zoom')?'Fit width':'Zoom in';
  }):null;
  if (hasPages) {
    view.pages.forEach((img,i)=>{
      const page=element(pages,'div',null,'rv-page');
      const image=element(page,'img'); image.src='data:image/png;base64,'+img; image.alt='Original page '+(i+1);
    });
  } else {
    element(pages,'p','Original page preview is unavailable. No reconstructed layout is shown. You can still inspect the suggestions and download an edited DOCX.');
  }
  const feedback=element(grid,'div',null,'rv-feedback');
  element(feedback,'h3','Recommended changes');
  element(feedback,'p','Amber marks: wording · Violet marks: layout. Select a marked line to jump to its suggestion.');
  const filters=element(feedback,'div',null,'review-filter');
  const labels=['All','Wording','Layout','Manual'];
  const cards=element(feedback,'div');
  for(const label of labels) {
    const button=control(filters,label,()=>{
      [...filters.children].forEach(b=>b.setAttribute('aria-pressed',String(b===button)));
      cards.querySelectorAll('article[data-types]').forEach(c=>c.hidden=label!=='All'&&!c.dataset.types.includes(label));
    });
    button.setAttribute('aria-pressed',String(label==='All'));
  }
  let wording=0, formatting=0, manual=0;
  for(const [i,row] of view.rows.entries()) {
    const after=row.suggested;
    const change=after!==row.text;
    if (!change&&!row.tips.length&&!row.advice.length) continue;
    const canEdit=change&&row.editable!==false;
    if (change) wording++;
    if ((!canEdit&&row.advice.length)||(!canEdit&&change)) manual++;
    formatting+=row.tips.length;
    const locationLabel=(row.page!==undefined?'Page '+(row.page+1):'Paragraph '+(i+1))+(row.sizes.length?' · '+row.sizes.join('/')+' pt':'');
    const card=element(cards,'article',null,'studio-fix');
    card.dataset.types=[change?'Wording':'',row.tips.length?'Layout':'',!canEdit?'Manual':''].join(' ');
    let mark;
    if (hasPages&&row.box&&pages.children[row.page]) {
      mark=element(pages.children[row.page],'button',null,'rv-mark '+(change?'rv-grammar':'rv-style'));
      mark.type='button';const [left,top,width,height]=row.box.map(n=>n*100+'%');
      Object.assign(mark.style,{left,top,width,height});mark.title=locationLabel+' · '+row.text;
      mark.setAttribute('aria-label','Review '+row.text);
      function select(target) {
        pages.classList.remove('rv-clean');if (toggle) toggle.textContent='Hide marks';
        grid.querySelectorAll('.rv-active,.rv-selected').forEach(n=>n.classList.remove('rv-active','rv-selected'));
        card.hidden=false;mark.classList.add('rv-selected');card.classList.add('rv-active');
        target.scrollIntoView({block:'center',inline:'nearest'});
      }
      mark.onclick=()=>select(card);
      control(card,locationLabel,()=>select(mark));
    } else element(card,'strong',locationLabel);
    element(card,'span',canEdit?' Automatic wording': ' Manual review','chip');
    element(card,'p',row.text,change?'studio-before':'');
    if (change) element(card,'p',after||'Review this repeated line before removing it.','studio-after');
    row.advice.forEach(note=>element(card,'p',note));
    row.tips.forEach(tip=>element(card,'p',tip));
    if (canEdit) {
      const label=element(card,'label');const box=element(label,'input');
      box.type='checkbox';box.checked=i in edits;eligible.push(box);
      box.onchange=()=>{if(box.checked) edits[i]=after; else delete edits[i];comparison.hidden=true;updateSelection();};
      label.append(' Apply wording in copy');
    }
    if (!isPDF&&row.sizes.some(size=>size<10)) {
      const label=element(card,'label');const box=element(label,'input');box.type='checkbox';
      box.checked=resize.has(i);eligible.push(box);
      box.onchange=()=>{if(box.checked)resize.add(i);else resize.delete(i);comparison.hidden=true;updateSelection();};
      label.append(' Raise text below 10 pt to 10 pt');
    }
  }
  for (const edit of result.manual_edits||result.scan_edits||[]) {
    manual++;
    const card=element(cards,'article',null,'studio-fix');card.dataset.types='Manual Wording';
    element(card,'strong','Manual review · extracted text line '+edit.line);
    element(card,'p',edit.before,'studio-before');
    if(edit.after&&edit.after!==edit.before)element(card,'p',edit.after,'studio-after');
    element(card,'p',edit.notes.join(' '));
  }
  if (!cards.children.length) element(cards,'p','No corrections were found by the current checks.');
  control(filters,'Select all eligible',()=>eligible.forEach(box=>{if(!box.checked)box.click();}));
  control(filters,'Clear selections',()=>eligible.forEach(box=>{if(box.checked)box.click();}));
  element(feedback,'h3','Layout & margins');
  result.notes.forEach(note=>element(feedback,'p',note));
  const sizes=[...new Set(view.rows.flatMap(r=>r.sizes))].sort((a,b)=>a-b);
  element(feedback,'p',sizes.length?'Detected sizes · '+sizes.slice(0,16).join(', ')+' pt':'Font sizes unavailable for this file.');
  showPriorities(feedback,result.priorities);
  const comparison=element(layout,'section',null,'corrected-comparison card');comparison.hidden=true;
  element(comparison,'h3','Corrected document preview');
  const correctedPages=element(comparison,'div',null,'rv-pages');
  updateSelection();
  announce('Review ready · '+wording+' wording suggestions · '+manual+' manual checks · '+formatting+' formatting flags');
}

const picker=g('studio-file');
upload.onclick=()=>{picker.value='';picker.click();};
async function loadDocument(file=null, token=null, quiet=false) {
  check.disabled=upload.disabled=input.readOnly=g('studio-import').disabled=true;
  invalidate();announce('Reading the original resume…');
  try {
    let response;
    if(file) {
      const data=new FormData();data.append('resume',file);
      response=await fetch('/workspace/correction',{method:'POST',body:data,headers:{'X-CSRF-Token':csrfToken}});
    } else {
      response=await fetch('/workspace/correction/current'+(token?'?review='+encodeURIComponent(token):''),{cache:'no-store'});
    }
    const result=await response.json().catch(()=>({}));
    if(!response.ok||!result.view) throw Error(result.error||'Unable to load the original.');
    documentReview={file,result,token:result.review_token,edits:{},resize:new Set()};
    renderReview();
  } catch(error) {
    if(!quiet||token) announce(error.message);
    else status.hidden=true;
  } finally {
    check.disabled=upload.disabled=input.readOnly=g('studio-import').disabled=false;
  }
}
picker.onchange=async()=>{
  const file=picker.files[0];
  if(!file||check.disabled) return;
  if(file.size>10*1024*1024){announce('Choose a PDF or DOCX up to 10 MiB.');return;}
  if(documentReview&&!confirm('Replace the current document review?'))return;
  await loadDocument(file);
};
let checked = null, fixes = [], runs = 0;
invalidate();
g('studio-import').onclick = async () => {
  if (incoming.text) { await loadDocument(); if (documentReview) return; }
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
      if (link === correctionLink && !documentReview && incoming.text) loadDocument(null,null,true);
      window.scrollTo(0, 0);
    });
  }
}
if (new URLSearchParams(location.search).get('tab') === 'correction') {
  const token = new URLSearchParams(location.search).get('review');
  g('studio-input').value = token ? '' : (incoming.text || raw.value);
  show('correction');
  if (token || incoming.text) loadDocument(null,token,!token);
} else {
  show('editor');
}
})();