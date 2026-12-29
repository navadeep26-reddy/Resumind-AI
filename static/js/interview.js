const bank = JSON.parse($('#bank').textContent);
const level = JSON.parse($('#level').textContent);
let started, timer, total=0, attempts=0, recording;
function ask(){
  recording?.abort();
  clearInterval(timer);
  started=Date.now();
  $('#ask').textContent=bank[$('#question').value];
  $('#answer').value='';
  $('#feedback').textContent='';
  $('#timer').textContent='00:00';
  timer=setInterval(()=>$('#timer').textContent=new Date(Date.now()-started).toISOString().slice(14,19),1000);
}
$('#question').onchange=ask;
ask();
$('#practice').onsubmit=async e=>{
  e.preventDefault();
  recording?.stop();
  const button=e.submitter;
  button.disabled=true;
  try {
    const data=new URLSearchParams({level,category:$('#question').value,answer:$('#answer').value});
    if($('#keep')?.checked)data.set('save','1');
    const r=await fetch('/interview/evaluate',{method:'POST',body:data,headers:{'X-CSRF-Token':csrfToken}});
    if(!r.ok)throw new Error();
    const result=await r.json();
    clearInterval(timer);
    $('#feedback').textContent=result.score+'/100 · '+(result.tips.join(' ')||'All four writing checks met.');
    total+=result.score; attempts++;
    const item=document.createElement('p');
    item.textContent=data.get('category')+' · '+$('#timer').textContent+' · '+$('#feedback').textContent;
    $('#history').prepend(item);
    $('#average').textContent=attempts+' submissions · Mean structure score '+Math.round(total/attempts)+'/100';
  } catch {toast('Enter a nonempty answer and try again.');}
  finally {button.disabled=false;}
};
const Speech=window.SpeechRecognition||window.webkitSpeechRecognition;
if(Speech){
  $('#voice').hidden=false;
  $('#voice').onclick=()=>{
    if(recording){recording.stop();return;}
    if(!confirm('Your browser may send audio to its speech provider. Enable dictation?'))return;
    recording=new Speech();
    recording.onresult=e=>$('#answer').value+=' '+e.results[0][0].transcript;
    recording.onerror=()=>toast('Dictation unavailable. Type your answer instead.');
    recording.onend=()=>{recording=null;$('#voice').textContent='Dictate answer';};
    recording.start();$('#voice').textContent='Stop dictation';
  };
}
