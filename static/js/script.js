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
    const message = document.querySelector('#pdf-download-status');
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
