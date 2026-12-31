const root = document.documentElement;
const theme = document.querySelector("#theme");
function setTheme(dark) {
  root.classList.toggle("dark", dark);
  theme.setAttribute("aria-pressed", String(dark));
}
try { setTheme(localStorage.getItem("theme") === "dark"); } catch {}
theme.onclick = () => {
  setTheme(!root.classList.contains("dark"));
  try { localStorage.setItem("theme", root.classList.contains("dark") ? "dark" : "light"); } catch {}
};

const input = document.querySelector("#resume");
if (input) {
  const drop = document.querySelector("#drop");
  const submit = document.querySelector("#submit");
  const initial = submit.innerHTML;
  const notice = document.querySelector("#notice");
  const preview = document.createElement('section');
  preview.hidden = true;
  preview.style.cssText = 'margin:16px 0;text-align:left';
  const heading = document.createElement('h3');
  heading.textContent = 'Original resume preview';
  const message = document.createElement('p');
  message.setAttribute('role','status');
  const pages = document.createElement('div');
  pages.style.cssText = 'max-height:65vh;overflow:auto;background:#8882;padding:8px';
  const zoom = document.createElement('button');
  zoom.type = 'button'; zoom.className = 'button outline'; zoom.textContent = 'Zoom in';
  let enlarged = false;
  zoom.onclick = () => {
    enlarged = !enlarged;
    zoom.textContent = enlarged ? 'Fit width' : 'Zoom in';
    pages.querySelectorAll('img').forEach(img => img.style.width = enlarged ? '160%' : '100%');
  };
  preview.append(heading,message,zoom,pages);
  notice.before(preview);
  let controller, lastFile;
  async function showPreview(file) {
    if (file === lastFile) return;
    lastFile = file;
    if (controller) controller.abort();
    pages.replaceChildren();
    preview.hidden = !file;
    zoom.hidden = true;
    if (!file) return;
    controller = new AbortController();
    const signal = controller.signal;
    message.textContent = 'Rendering original document…';
    const data = new FormData();
    data.append('resume',file);
    try {
      const token = document.querySelector('meta[name="csrf-token"]')?.content || input.form.querySelector('[name="csrf"]')?.value || '';
      const response = await fetch('/workspace/preview',{method:'POST',body:data,signal,headers:{'X-CSRF-Token':token}});
      const result = await response.json();
      if (signal.aborted) return;
      if (!response.ok) throw Error(result.error || 'Preview unavailable.');
      result.pages.forEach((image,i)=>{
        const img = document.createElement('img');
        img.src = 'data:image/png;base64,'+image;
        img.alt = 'Original resume page '+(i+1);
        img.style.cssText = 'display:block;width:100%;max-width:none;margin-bottom:8px';
        pages.append(img);
      });
      enlarged = false; zoom.textContent = 'Zoom in'; zoom.hidden = false;
      message.textContent = result.pages.length+' page(s) · Original document layout';
    } catch(error) {
      if (!signal.aborted) message.textContent = error.message+' You can still analyze your resume.';
    }
  }
  function refresh() {
    const file = input.files[0];
    notice.textContent = "";
    if (file && (!/\.(pdf|docx)$/i.test(file.name) || file.size > 10 * 1024 ** 2 || !file.size)) {
      input.value = "";
      notice.textContent = "Choose a nonempty PDF or DOCX up to 10 MB.";
    }
    document.querySelector(".selection").hidden = !input.files.length;
    document.querySelector("#selected").textContent = input.files.length ?
      file.name + " · " + (file.size / 1024).toFixed(1) + " KB" : "";
    showPreview(input.files[0]);
  }
  input.onchange = refresh;
  document.querySelector("#remove").onclick = () => { input.value = ""; refresh(); };
  drop.ondragover = event => { event.preventDefault(); drop.classList.add("over"); };
  drop.ondragleave = () => drop.classList.remove("over");
  drop.ondrop = event => {
    event.preventDefault();
    drop.classList.remove("over");
    if (event.dataTransfer.files.length !== 1) {
      notice.textContent = "Drop one file at a time.";
      return;
    }
    input.files = event.dataTransfer.files;
    refresh();
  };
  input.form.onsubmit = () => {
    document.querySelector('#analyzing').hidden=false;
    submit.disabled = true;
    submit.classList.add("busy");
    submit.textContent = "Analyzing resume…";
  };
  window.addEventListener("pageshow", () => {
    document.querySelector('#analyzing').hidden=true;
    submit.disabled = false;
    submit.classList.remove("busy");
    submit.innerHTML = initial;
    refresh();
  });
}

const applyAll = document.querySelector('#apply-all-pdf');
if (applyAll) {
  applyAll.addEventListener('click', () => {
    const message = document.querySelector('#pdf-review[open] #review-status') || document.querySelector('#pdf-download-status');
    try {
      const binary = atob(document.querySelector('#corrected-pdf-data').textContent.trim());
      const bytes = new Uint8Array(binary.length);
      for (let i=0; i<binary.length; i++) bytes[i] = binary.charCodeAt(i);
      const url = URL.createObjectURL(new Blob([bytes], {type:'application/pdf'}));
      const link = document.createElement('a');
      link.href = url;
      link.download = 'resume-corrected.pdf';
      document.body.append(link);
      link.click();
      link.remove();
      setTimeout(() => URL.revokeObjectURL(url), 60000);
      message.textContent = 'Download started. Only edits marked “Included in PDF” were applied.';
    } catch {
      message.textContent = 'Download failed. Keep this page open and try again.';
    }
  });
}

const pdfReview = document.querySelector('#pdf-review');
if (pdfReview) {
  const pages = pdfReview.querySelector('.rv-pages');
  const toggle = pdfReview.querySelector('#toggle-marks');
  const marks = new Map([...pages.querySelectorAll('[data-target]')].map(mark=>[mark.dataset.target,mark]));
  document.querySelector('#open-review').onclick = () => pdfReview.showModal();
  pdfReview.querySelector('#close-review').onclick = () => pdfReview.close();
  const zoom = pdfReview.querySelector('#zoom-review');
  zoom.onclick = () => {
    const ratio = pages.scrollTop / pages.scrollHeight;
    zoom.textContent = pages.classList.toggle('rv-zoom') ? 'Fit width' : 'Zoom in';
    pages.scrollTop = ratio * pages.scrollHeight;
  };
  toggle.onclick = () => {
    toggle.textContent = pages.classList.toggle('rv-clean') ? 'Show marks' : 'Hide marks';
  };
  const download = pdfReview.querySelector('#review-apply');
  if (download) download.onclick = () => applyAll.click();
  pdfReview.addEventListener('click', event => {
    const button = event.target.closest('[data-target],[data-show]');
    if (!button) return;
    const key = button.dataset.target || button.dataset.show;
    const mark = marks.get(key);
    const card = button.dataset.show ? button.closest('article') : document.getElementById(key);
    if (!mark || !card) return;
    if (pages.classList.contains('rv-clean')) toggle.click();
    pdfReview.querySelectorAll('.rv-active,.rv-selected').forEach(el=>el.classList.remove('rv-active','rv-selected'));
    mark.classList.add('rv-selected');
    card.classList.add('rv-active');
    const target = button.dataset.target ? card : mark;
    const pane = target.closest('.rv-pages,.rv-feedback');
    if (target === mark) {
      pane.scrollLeft += mark.getBoundingClientRect().left - pane.getBoundingClientRect().left - 18;
    }
    pane.scrollTop += target.getBoundingClientRect().top - pane.getBoundingClientRect().top -
      Math.max(0,(pane.clientHeight-target.offsetHeight)/2);
  });
}
