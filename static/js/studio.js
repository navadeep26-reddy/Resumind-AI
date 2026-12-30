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
const rules=[
  [/\bI is\b/gi,'I am'], [/\bI has\b/gi,'I have'],
  [/\b(we|they|you) has\b/gi,'$1 have'], [/\b(we|they|you) is\b/gi,'$1 are'],
  [/\b(he|she|it) have\b/gi,'$1 has'], [/\b(he|she|it) are\b/gi,'$1 is'],
  [/\b([2-9]|\d{2,}) (year|month|week|project|client|user|team|report)\b/gi,'$1 $2s'],
  [/\b(a|A) (?=(?:API|engineer|intern|analyst|application|opportunity|organization|interface)\b)/g,'$1n '],
  [/\bteh\b/gi,'the'], [/\bresponsibile\b/gi,'responsible'], [/\benviroment\b/gi,'environment'],
  [/\boccured\b/gi,'occurred'], [/\bseperate\b/gi,'separate'], [/\bknowlege\b/gi,'knowledge'],
  [/\s+([,;])/g,'$1'],[/\bexperiance\b/gi,'experience'],[/\bmanagment\b/gi,'management'],[/\bdevelopement\b/gi,'development'],[/\brecieved\b/gi,'received'],[/\bsucessfully\b/gi,'successfully'],[/\bacheived\b/gi,'achieved'],[/\bprograming\b/gi,'programming'],[/\bimplimented\b/gi,'implemented'],[/\bproffesional\b/gi,'professional'],[/\ba application\b/gi,'an application'],[/\bI has\b/gi,'I have'],[/\bin order to\b/gi,'to'],[/^(\s*[-•*]?\s*)worked on /i,'$1Contributed to '],[/\b(\w+)\s+\1\b/gi,'$1']];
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
const picker = g('studio-file');
upload.onclick = () => {
  picker.value = '';
  picker.click();
};
picker.onchange = async () => {
  const file = g('studio-file').files[0];
  if (!file || file.size > 10*1024*1024) {
    alert('Choose a PDF or DOCX up to 10 MiB.');
    return;
  }
  if (input.value.trim() && !confirm('Replace the correction text with this file?')) return;
  const data = new FormData();
  data.append('resume', file);
  check.disabled = upload.disabled = input.readOnly = g('studio-import').disabled = true;
  invalidate();
  announce('Reading your resume…');
  layout.replaceChildren();
  try {
    const response = await fetch('/workspace/correction', {
      method:'POST', body:data, headers:{'X-CSRF-Token':csrfToken}
    });
    const result = await response.json().catch(()=>({}));
    if (!response.ok || !result.text) throw Error(result.error || 'Unable to read this file. Refresh and retry.');
    input.value = result.text;
    layout.replaceChildren();
    const heading = document.createElement('h3');
    heading.textContent = 'Original layout · ' + file.name;
    layout.append(heading);
    result.notes.forEach(note=>{
      const line = document.createElement('p');
      line.textContent = note;
      layout.append(line);
    });
    runCheck();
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
function runCheck() {
  invalidate();
  fixes = [];
  if (!input.value.trim()) {
    announce('Paste your resume above or select Upload resume to choose a PDF or DOCX.');
    return;
  }
  try {
    checked = input.value;
    const words = checked.trim().split(/\s+/).length;
    checked.split('\n').forEach((line,i) => {
      let after = line;
      rules.forEach(([pattern,replacement]) => after = after.replace(pattern,replacement));
      if (after === line) return;
      const item = {i,after,accept:false};
      fixes.push(item);
      const card = document.createElement('div');
      card.className = 'studio-fix';
      for (const [name,text] of [['before',line],['after',after]]) {
        const p = document.createElement('p');
        p.className = 'studio-' + name;
        p.textContent = text;
        card.append(p);
      }
      const label = document.createElement('label');
      const box = document.createElement('input');
      box.type = 'checkbox';
      box.onchange = () => item.accept = box.checked;
      label.append(box,' Accept correction');
      card.append(label);
      out.append(card);
    });
    const count = fixes.length;
    announce('Check ' + (++runs) + ' complete · ' + words + (words === 1 ? ' word' : ' words') +
      (count ? ' · ' + count + (count === 1 ? ' suggested edit' : ' suggested edits') :
      ' · No issues found by the current spelling and grammar rules.'));
    if (count) {
      const review = document.createElement('button');
      review.type = 'button';
      review.className = 'button outline';
      review.textContent = 'Review suggestions';
      review.style.margin = '6px 10px';
      review.onclick = () => out.firstElementChild.scrollIntoView({block:'center'});
      status.append(' ',review);
    }
    apply.disabled = false;
    apply.textContent = count ? 'Apply accepted corrections' : 'Open in resume editor';
  } catch (error) {
    invalidate();
    announce('Check failed. Refresh the page and try again.');
    console.error(error);
  }
}
check.onclick = runCheck;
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