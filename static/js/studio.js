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
g('review-status').append(status);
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
let documentReview = null, loadVersion = 0;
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
  input.closest('label').hidden = apply.hidden = g('studio-import').hidden = check.hidden = active;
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

  review.indent ||= new Set();
  const indent=review.indent;
  const view=result.view, isPDF=view.kind==='pdf';
  const hasPages=!!view.pages?.length;
  // Discard stale responses when a different document or review is opened.
  review.cancelPreview?.();
  let controller, generation=0;
  review.cancelPreview=()=>{controller?.abort();generation++;};
  documentMode(true);
  layout.replaceChildren();layout.removeAttribute('role');
  g('paste-mode').hidden=true;
  upload.textContent='Replace resume';
  status.hidden=true;
  const rows=view.rows;
  const key=i=>rows[i].key??String(i);
  const scanned=r=>r.confidence!==undefined;
  const uncertain=r=>scanned(r)&&r.confidence<85;
  const allowed=r=>r.editable!==false;
  const bar=element(layout,'div',null,'actions');
  const fix=control(bar,'Fix My Resume',autoFix);
  fix.className='button primary';
  const undo=control(bar,'Undo',()=>{
    const state=history.pop();
    for(const k in edits)delete edits[k];
    Object.assign(edits,state.edits);
    for(const [set,list] of [[resize,state.resize],[indent,state.indent]]){
      set.clear();list.forEach(i=>set.add(i));
    }
    refresh(history.length>0);
  });
  const summary=element(layout,'div',null,'verification');
  summary.setAttribute('aria-live','polite');
  const downloads=element(layout,'div',null,'actions');
  const pdfButton=control(downloads,'Download Corrected PDF',()=>download('pdf'));
  control(downloads,'Download Corrected DOCX',()=>download('docx'));
  const grid=element(layout,'div',null,'fix-grid');
  const viewer=element(grid,'div');
  const tabs=element(viewer,'div',null,'actions');
  const original=control(tabs,'Original',()=>showPages(false));
  const corrected=control(tabs,'Corrected',()=>showPages(true));
  const pages=element(viewer,'div',null,'fix-pages');
  const side=element(grid,'div');
  element(side,'h3',result.name);
  if(result.preview_error)element(side,'p',result.preview_error);
  if(isPDF||view.image_based)element(side,'p','Word export uses page images to preserve layout. Text on those pages is not editable.');
  else element(side,'p','Word may wrap text differently. Check page breaks before sending.');
  if(view.image_based)element(side,'p','Scanned words use an approximate font. Check names, numbers and words below 85% confidence. Only clear white backgrounds can be edited.');
  const details=element(side,'details');
  element(details,'summary','Edit wording manually');
  const select=element(details,'select');
  select.setAttribute('aria-label','Choose text');
  const area=element(details,'textarea');
  area.setAttribute('aria-label','Replacement text');
  const history=[];
  const changes=element(side,'div');
  let copy=null, verifiedFiles=null;
  function showPages(active){
    original.setAttribute('aria-pressed',String(!active));
    corrected.setAttribute('aria-pressed',String(active));
    pages.replaceChildren();
    (active?copy:view.pages)?.forEach((src,i)=>{
      const img=element(pages,'img');
      img.alt=(active?'Corrected':'Original')+' page '+(i+1);
      img.src='data:image/png;base64,'+src;
    });
  }
  function remember(){
    history.push({edits:{...edits},resize:[...resize],indent:[...indent]});
  }
  function loadLine(){
    const i=Number(select.value);
    area.value=edits[key(i)]??rows[i].text;
  }
  rows.forEach((r,i)=>{
    if(r.text.trim()&&(allowed(r)||(isPDF&&!scanned(r)&&r.text===r.suggested)))
      element(select,'option',(r.page!=null?'Page '+(r.page+1)+' · ':'')+r.text).value=i;
  });
  details.hidden=!select.length;
  select.onchange=loadLine;
  control(details,'Save edit',()=>{
    if(!area.value.trim())return announce('Enter replacement text.');
    remember();
    const i=Number(select.value);
    if(area.value===rows[i].text)delete edits[key(i)];
    else edits[key(i)]=area.value;
    details.open=false;
    refresh(true);
  });
  function small(r){return !isPDF&&r.plain&&r.sizes.length===1&&r.sizes[0]<10&&r.text.trim();}
  function autoFix(){
    remember();history.at(-1).fixed=true;
    rows.forEach((r,i)=>{
      if(!allowed(r)||(uncertain(r)&&!r.corroborated)||r.fits===false)return;
      if(r.text!==r.suggested&&!(key(i) in edits))edits[key(i)]=r.suggested;
      if(small(r))resize.add(i);
      if(r.indent_target!=null)indent.add(i);
    });
    refresh(true);
  }
  async function refresh(applied){
    review.cancelPreview();
    const current=generation;
    status.hidden=true;
    downloads.hidden=true;
    undo.disabled=!history.length;
    fix.disabled=history.some(s=>s.fixed);
    copy=null;
    corrected.disabled=true;
    showPages(false);
    if(select.length)loadLine();
    changes.replaceChildren();
    let count=0;
    rows.forEach((r,i)=>{
      const value=edits[key(i)];
      const notes=[];
      if(value||r.text!==r.suggested)notes.push(value?'Selected wording':allowed(r)?'Suggested wording':'Check in the original file');
      if(r.text!==r.suggested)notes.push(...r.categories);
      if(uncertain(r))notes.push('Review OCR · '+r.confidence+'% confidence');
      if(small(r))notes.push((resize.has(i)?'Selected':'Suggested')+' font size · '+r.sizes[0]+' → 10 pt');
      if(r.indent_target!=null)notes.push((indent.has(i)?'Selected':'Align')+' left indent to '+r.indent_target+' pt');
      else notes.push(...r.tips);
      if(!notes.length)return;
      count++;
      const card=element(changes,'article',null,'studio-fix');
      element(card,'small',notes.join(' · '));
      element(card,'p',r.text);
      if(value||r.text!==r.suggested)element(card,'strong',value??r.suggested);
      if(allowed(r))control(card,'Edit',()=>{
        details.open=true;select.value=i;loadLine();area.focus();
      });
    });
    verifiedFiles=null;
    summary.textContent=count+' items to review. Fix My Resume applies safe suggestions.';
    if(!applied)return;
    controller=new AbortController();
    summary.textContent='Verifying the exported files…';
    try{
      const data=reviewForm(review);
      data.append('verify','1');
      data.append('render',hasPages?'1':'0');
      data.append('edits',JSON.stringify(edits));
      data.append('resize',JSON.stringify([...resize]));
      data.append('indent',JSON.stringify([...indent]));
      const response=await request(data,controller.signal);
      const payload=await response.json();
      if(current!==generation)return;
      summary.replaceChildren();
      element(summary,'strong','Verification · Text errors');
      for(const [format,report] of Object.entries(payload.reports)){
        const label=format.toUpperCase()+(report.ocr?' (OCR)':'');
        const counts=report.original+' original · '+(report.resolved??'unconfirmed')+' resolved · '+report.remaining+' remaining';
        element(summary,'span',label+' — '+(report.error||counts));
        if(report.missing.length)element(summary,'span','Could not confirm '+report.missing.length+' replacement(s). Check '+report.missing.slice(0,3).join(' / '));
        if(report.examples.length)element(summary,'span','Still detected · '+report.examples.join(' / '));
      }
      if(payload.warning)element(summary,'span','Edits could not be safely applied. Downloads retain the original content. '+payload.warning);
      copy=payload.pages;
      if(copy.length){
        corrected.disabled=false;
        showPages(true);
        if(copy.length!==view.pages.length)announce('Page count changed. Review wrapping or undo before downloading.');
      }
      verifiedFiles=payload.files;
      pdfButton.disabled=!verifiedFiles.pdf;
      downloads.hidden=false;
    }catch(error){
      if(current!==generation)return;
      summary.textContent='Verification failed. Undo or adjust your edit.';
      announce(error.message);
    }
  }
  function download(format){
    if(!verifiedFiles?.[format])return;
    const bytes=Uint8Array.from(atob(verifiedFiles[format]),c=>c.charCodeAt(0));
    const type=format==='pdf'?'application/pdf':'application/vnd.openxmlformats-officedocument.wordprocessingml.document';
    const link=document.createElement('a');
    link.href=URL.createObjectURL(new Blob([bytes],{type}));
    link.download='resume-corrected.'+format;
    link.click();
    setTimeout(()=>URL.revokeObjectURL(link.href),60000);
  }
  refresh(false);

  async function request(data,signal){
    const res=await fetch('/workspace/correction',{method:'POST',body:data,headers:{'X-CSRF-Token':csrfToken},signal});
    if(!res.ok){const err=await res.json().catch(()=>({}));throw Error(err.error||'Unable to prepare the document.');}
    return res;
  }
}
const picker=g('studio-file');
upload.onclick=()=>{picker.value='';picker.click();};
async function loadDocument(file=null, token=null, quiet=false) {
  const version=++loadVersion;
  documentReview?.cancelPreview?.();layout.replaceChildren();documentReview=null;documentMode(false);g('paste-mode').hidden=false;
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
    if(version!==loadVersion)return;
    if(!response.ok||!result.view) throw Error(result.error||'Unable to load the original.');
    if(file && result.review_token){
      const url=new URL(location.href);
      url.searchParams.set('review',result.review_token);
      history.replaceState(history.state,'',url);
    }
    input.value=result.text;
    documentReview?.cancelPreview?.(); documentReview={file,result,token:result.review_token,edits:{},resize:new Set()};
    renderReview();
  } catch(error) {
    if(version!==loadVersion)return;
    if(!quiet||token) announce(error.message);
    else status.hidden=true;
  } finally {
    if(version===loadVersion)check.disabled=upload.disabled=input.readOnly=g('studio-import').disabled=false;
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
      if (link === correctionLink && !documentReview) loadDocument(null,null,true);
      window.scrollTo(0, 0);
    });
  }
}
window.addEventListener('pageshow',event=>{if(event.persisted && documentReview)location.reload();});
if (new URLSearchParams(location.search).get('tab') === 'correction') {
  const token = new URLSearchParams(location.search).get('review');
  g('studio-input').value = token ? '' : (incoming.text || raw.value);
  show('correction');
  loadDocument(null,token,!token);
} else {
  show('editor');
}
})();
