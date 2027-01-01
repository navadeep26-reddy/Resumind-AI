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
  review.rejected ||= new Set();
  review.indent ||= new Set();
  const indent=review.indent;
  const rejected = review.rejected, view=result.view, isPDF=view.kind==='pdf';
  const hasPages=!!view.pages?.length;
  // Discard stale responses when a different document or review is opened.
  review.cancelPreview?.();
  let timer, controller, generation=0, busy=false, filtered='All';
  review.cancelPreview=()=>{clearTimeout(timer);controller?.abort();generation++;};
  documentMode(true);
  layout.replaceChildren();layout.removeAttribute('role');
  const head=element(layout,'div',null,'review-heading');
  element(head,'h3',result.name || review.file?.name || 'Current resume');
  element(head,'p',isPDF?'PDF · Only safe in-place edits are applied.':'DOCX · Original styles, tables and margins are retained. Changes may affect wrapping.');
  if(result.preview_error)element(head,'p',result.preview_error,'error');
  const bar=element(layout,'div',null,'actions review-actions');
  const selection=element(layout,'p',null,'selection-status');
  selection.setAttribute('aria-live','polite');
  const eligible=[],cards=[];
  const all=control(bar,'Apply All',()=>applyAll());
  all.className='button primary';
  const save=control(bar,isPDF?'Download PDF':'Download DOCX',()=>download(view.kind));
  const savePDF=!isPDF&&hasPages?control(bar,'Download PDF',()=>download('pdf')):null;
  if(isPDF)element(layout,'p','DOCX export requires a Word original; converting PDF to Word would rebuild the layout.','review-note');
  const grid=element(layout,'div',null,'rv-grid rv-v51');
  const previewPanel=element(grid,'div',null,'rv-original');
  const paneHead=element(previewPanel,'div',null,'review-pane-head');
  element(paneHead,'h3','Document preview');
  const tabs=element(paneHead,'div',null,'review-filter');
  const originalPane=element(previewPanel,'div',null,'rv-pages');
  const correctedPane=element(previewPanel,'div',null,'rv-pages');
  const previewStatus=element(previewPanel,'p',null,'review-note');
  previewStatus.setAttribute('aria-live','polite');
  const originalTab=control(tabs,'Original',()=>switchPane(false));
  const correctedTab=control(tabs,'Corrected',()=>switchPane(true));
  const zoom=control(tabs,'Zoom in',()=>{
    const on=originalPane.classList.toggle('rv-zoom');
    correctedPane.classList.toggle('rv-zoom',on);
    zoom.textContent=on?'Fit width':'Zoom in';
  });
  let showingCorrected=false;
  function switchPane(corrected){
    showingCorrected=corrected;originalPane.hidden=corrected;correctedPane.hidden=!corrected;
    originalTab.setAttribute('aria-pressed',String(!corrected));
    correctedTab.setAttribute('aria-pressed',String(corrected));
  }
  function paint(parent,images,label){
    parent.replaceChildren();
    images.forEach((src,i)=>{
      const page=element(parent,'div',null,'rv-page');
      const img=element(page,'img');img.src='data:image/png;base64,'+src;img.alt=label+' page '+(i+1);
    });
  }
  if(hasPages){
    paint(originalPane,view.pages,'Original');paint(correctedPane,view.pages,'Corrected');
  }else{
    element(originalPane,'p','Original page rendering unavailable. DOCX download still preserves document structure.');
    element(correctedPane,'p','Install LibreOffice to render the corrected Word document.');
  }
  switchPane(false);
  const compare=hasPages?control(tabs,'Preview corrected copy',()=>{switchPane(true);schedulePreview(true);}):null;
  const feedback=element(grid,'div',null,'rv-feedback');
  element(feedback,'h3','Corrections');
  const summary=element(feedback,'p',null,'review-note');
  const filters=element(feedback,'div',null,'review-filter');
  const listing=element(feedback,'div');
  const manual=element(feedback,'details',null,'review-manual');
  const manualTitle=element(manual,'summary','Manual checks');
  const manualList=element(manual,'div');
  let manualCount=0;
  function card(parent,row,i,category,before,after,why){
    const box=element(parent,'article',null,'studio-fix review-card');
    box.dataset.category=category;
    const top=element(box,'div',null,'review-card-top');
    element(top,'span',category,'chip');
    element(top,'small',row.page!==undefined?'Page '+(row.page+1):'Paragraph '+(i+1));
    if(before!==null){
      element(box,'small','Original','review-label');
      element(box,'p',before,'studio-before');
    }
    if(after!==null){
      element(box,'small','Suggested correction','review-label');
      element(box,'p',after,'studio-after');
    }
    element(box,'p',why,'review-explanation');
    return box;
  }
  function selected(item){return item.type==='text'?item.i in edits:(item.type==='size'?resize:indent).has(item.i);}
  function set(item,state,refresh=true){
    rejected.delete(item.key);
    if(item.type==='text'){
      if(state==='accepted')edits[item.i]=item.value;else delete edits[item.i];
    }else{
      const group=item.type==='size'?resize:indent;
      if(state==='accepted')group.add(item.i);else group.delete(item.i);
    }
    if(state==='rejected')rejected.add(item.key);
    if(refresh){update();schedulePreview();}
  }
  function actionable(row,i,type,category,before,after,why){
    const box=card(listing,row,i,category,before,after,why);
    const item={i,type,key:type+':'+i,value:type==='text'&&i in edits?edits[i]:after,box,category};
    eligible.push(item);cards.push(item);
    const buttons=element(box,'div',null,'actions review-card-actions');
    item.accept=control(buttons,'Accept',()=>set(item,'accepted'));
    item.reject=control(buttons,'Reject',()=>set(item,'rejected'));
    item.undo=control(buttons,'Undo',()=>set(item,'pending'));
    item.state=element(box,'p',null,'review-state');

    if(hasPages&&row.box&&originalPane.children[row.page]){
      const mark=element(originalPane.children[row.page],'button',null,'rv-mark '+(type==='text'?'rv-grammar':'rv-style'));
      mark.type='button';const [left,top,width,height]=row.box.map(n=>n*100+'%');
      Object.assign(mark.style,{left,top,width,height});
      mark.setAttribute('aria-label','Review '+row.text);mark.title=category;
      mark.onclick=()=>{filtered='All';update();box.scrollIntoView({block:'center'});};
    }
    return item;
  }
  function manualCard(row,i,category,before,after,why){
    manualCount++;
    card(manualList,row,i,category,before,after,why);
  }
  for(const [i,row] of view.rows.entries()){
    const changed=row.suggested!==row.text;
    const category=(row.categories||[]).join(' / ')||'Wording';
    const why=row.advice.join(' ')||'Improve clarity while preserving the original meaning.';
    if(changed&&row.editable!==false)actionable(row,i,'text',category,row.text,row.suggested,why);
    else if(changed)manualCard(row,i,category,row.text,row.suggested,why);
    else if(row.advice.length)manualCard(row,i,'Content',row.text,null,why);
    if(!isPDF&&row.editable!==false&&row.sizes.some(size=>size<10)){
      actionable(row,i,'size','Formatting',row.sizes.join(' / ')+' pt','Raise smaller text to 10 pt','Improve readability; keep the existing font family and paragraph alignment.');
    }
    if(!isPDF&&row.indent_target!==undefined){
      actionable(row,i,'indent','Formatting',row.left+' pt left indent',row.indent_target+' pt left indent','Match the left indentation of other paragraphs with the same style.');
    }
    for(const tip of row.tips){
      if(row.indent_target!==undefined&&tip.startsWith('Alignment'))continue;
      if(!isPDF&&row.editable!==false&&row.sizes.some(s=>s<10)&&tip.startsWith('Font size'))continue;
      manualCard(row,i,'Formatting',row.text,null,tip);
    }
  }
  for(const edit of result.manual_edits||[]){
    manualCard({},edit.line-1,(edit.categories||[]).join(' / ')||'Spelling',edit.before,edit.after,edit.notes.join(' '));
  }
  // Consolidate general advice instead of repeating it on every bullet.
  const guide=element(manualList,'div',null,'review-guide');
  element(guide,'p','Only add a result or metric when you can verify it. No achievements, skills, or numbers are generated.');
  for(const note of result.notes||[])element(guide,'p',note);
  manualTitle.textContent='Manual checks ('+manualCount+') · not applied automatically';
  for(const tag of ['All','Spelling','Grammar','Professional wording','Formatting','Accepted','Rejected']){
    const b=control(filters,tag,()=>{filtered=tag;update();});b.dataset.filter=tag;
  }
  if(view.image_based){
    const banner=element(feedback,'p','Image-based resume: most content cannot be edited in place. The manual checks below are based on OCR. Use the editable source document for automatic corrections.','review-warning');
    feedback.insertBefore(banner,filters);
  }
  if(!eligible.length)manual.open=true;
  const editableRows=view.rows.map((row,i)=>({row,i})).filter(({row})=>row.text.trim().length>2&&
    (isPDF? !view.image_based && row.page!==undefined : row.editable!==false));
  if(editableRows.length){
    const custom=element(feedback,'details',null,'review-manual');
    element(custom,'summary','Make your own wording correction');
    element(custom,'p','Choose an original line or paragraph, edit its wording, then accept. PDF replacements must pass font and space checks.');
    const label=element(custom,'label','Original text');
    const choices=element(label,'select');
    for(const {row,i} of editableRows){
      const option=element(choices,'option',row.text.slice(0,100));option.value=String(i);
    }
    const editLabel=element(custom,'label','Your corrected wording');
    const area=element(editLabel,'textarea');area.rows=4;area.maxLength=5000;
    function loadCustom(){const i=Number(choices.value);area.value=edits[i]??view.rows[i].text;}
    choices.onchange=loadCustom;loadCustom();
    control(custom,'Accept custom correction',()=>{
      const i=Number(choices.value),row=view.rows[i],value=area.value;
      if(!value.trim()||value===row.text){announce('Enter a change to the original text.');return;}
      if((value.match(/[\t\n]/g)||[]).join('')!==(row.text.match(/[\t\n]/g)||[]).join('')){
        announce('Keep the original tabs and line breaks.');return;
      }
      let item=eligible.find(x=>x.type==='text'&&x.i===i);
      if(!item)item=actionable(row,i,'text','Custom wording',row.text,value,'Your own wording. Verify all details before export.');
      item.value=value;
      item.box.querySelector('.studio-after').textContent=value;
      filtered='All';set(item,'accepted');
    });
  }
  const extra=element(feedback,'div',null,'actions');
  control(extra,'Clear selections',()=>{eligible.forEach(item=>set(item,'pending',false));update();schedulePreview();});
  control(extra,'Close document',()=>{
    if((Object.keys(edits).length||resize.size||indent.size)&&!confirm('Close this review and discard your selections?'))return;
    review.cancelPreview();documentReview=null;documentMode(false);invalidate();layout.replaceChildren();picker.value='';
  });
  const emptyNotice=element(listing,'p','No safe automatic edits were found. Review the manual checks or make a custom correction where editable text is available.','review-note');
  function update(){
    const accepted=eligible.filter(selected).length, declined=eligible.filter(x=>rejected.has(x.key)).length;
    emptyNotice.hidden=eligible.length>0;
    summary.textContent=eligible.length+' actionable corrections · '+manualCount+' manual checks';
    selection.textContent=accepted+' accepted · '+declined+' rejected · '+(eligible.length-accepted-declined)+' to review';
    all.disabled=busy||!eligible.some(x=>!selected(x)&&!rejected.has(x.key));
    save.disabled=busy;if(savePDF)savePDF.disabled=busy;
    [...filters.children].forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.filter===filtered)));
    for(const item of cards){
      const accepted=selected(item),declined=rejected.has(item.key);
      item.state.textContent=accepted?'Accepted':declined?'Rejected':'Ready to apply';
      item.box.dataset.state=accepted?'accepted':declined?'rejected':'pending';
      item.accept.disabled=accepted;item.reject.disabled=declined;item.undo.hidden=!accepted&&!declined;
      item.box.hidden=filtered==='Accepted'?!accepted:filtered==='Rejected'?!declined:filtered!=='All'&&!item.category.includes(filtered);
    }
  }
  function applyAll(){
    eligible.forEach(item=>{if(!rejected.has(item.key))set(item,'accepted',false);});
    update();schedulePreview(true);
  }
  function form(format,preview=false){
    const data=reviewForm(review);data.append('edits',JSON.stringify(edits));
    data.append('resize',JSON.stringify([...resize]));data.append('indent',JSON.stringify([...indent]));data.append('format',format);
    if(preview)data.append('preview','1');return data;
  }
  async function request(data,signal){
    const res=await fetch('/workspace/correction',{method:'POST',body:data,headers:{'X-CSRF-Token':csrfToken},signal});
    if(!res.ok){const err=await res.json().catch(()=>({}));throw Error(err.error||'Unable to prepare the document.');}
    return res;
  }
  function schedulePreview(immediate=false){
    review.cancelPreview();if(!hasPages)return;
    switchPane(true);
    if(!Object.keys(edits).length&&!resize.size&&!indent.size){
      paint(correctedPane,view.pages,'Corrected');previewStatus.textContent='No edits accepted — identical to the original.';return;
    }
    previewStatus.textContent='Updating corrected preview…';
    const current=generation;
    timer=setTimeout(async()=>{
      controller=new AbortController();
      try{
        const res=await request(form('pdf',true),controller.signal), data=await res.json();
        if(current!==generation||documentReview!==review)return;
        paint(correctedPane,data.pages,'Corrected');
        previewStatus.textContent='Corrected preview updated. Check the layout before downloading.';
      }catch(error){
        if(error.name==='AbortError'||current!==generation)return;
        correctedPane.replaceChildren();element(correctedPane,'p','Preview unavailable. Undo the last change or review the error below.');
        previewStatus.textContent=error.message;
      }
    },immediate?0:450);
  }
  async function download(format){
    if(busy)return;busy=true;update();
    try{
      const res=await request(form(format));
      const href=URL.createObjectURL(await res.blob());
      const a=element(bar,'a');a.href=href;a.download='resume-corrected.'+format;a.click();a.remove();
      setTimeout(()=>URL.revokeObjectURL(href),60000);
      announce(format.toUpperCase()+' download started'+(Object.keys(edits).length||resize.size||indent.size?'. No review marks included.':' (no corrections selected).'));
    }catch(error){announce(error.message);}
    finally{busy=false;update();}
  }
  update();
  previewStatus.textContent='Accept a correction to update the preview automatically.';
  announce('Review ready. Accept individual changes or use Apply All. Rejected corrections stay excluded.');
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