'use strict';
let downloadRefreshing=false, lastDownloadStates=new Map();
async function refreshTranscriptionModels(){
  const box=$('transcription-models'); if(!box||!state.user||state.user.role!=='admin')return;
  const result=await api('/transcription/models'); box.replaceChildren();
  result.models.forEach(model=>{
    const row=node('div',undefined,'row'); row.append(node('span',model.label+' ('+model.name+') · '+model.size));
    const download=button(model.installed?'Installed':'Download',async()=>{
      download.disabled=true; download.textContent='Downloading…';
      const progress=document.createElement('progress');progress.className='model-download-progress';progress.max=1;
      const status=node('small','Downloading model files… keep this page open.','model-download-status');
      row.append(progress,status);
      try {
        await api('/transcription/models/'+encodeURIComponent(model.name)+'/download',{method:'POST'});
        progress.remove();status.textContent='Installed and ready for offline transcription.';
        notify(model.label+' transcription model installed.'); await refreshTranscriptionModels();
      } catch(error) {
        progress.remove();status.textContent='Download failed: '+error.message;status.classList.add('error-text');
        download.disabled=false;download.textContent='Retry';throw error;
      }
    }); download.disabled=model.installed; row.append(download);
    if(model.installed){
      const select=button(result.selected===model.name?'Selected':'Use model',async()=>{
        select.disabled=true;
        try {
          await api('/transcription/models/'+encodeURIComponent(model.name)+'/select',{method:'POST'});
          notify(model.label+' is now the active voice transcription model.');
          await refreshTranscriptionModels();
        } finally { select.disabled=false; }
      });
      select.disabled=result.selected===model.name; row.append(select);
    }
    box.append(row);
  });
}
on('download-source','change',()=>{
  const hf=$('download-source').value==='huggingface';
  $('download-hf-fields').hidden=!hf;$('download-url-label').hidden=hf;$('download-url').required=!hf;
  $('download-repo').required=hf;
});
on('auto-download-model','click',async()=>{
  const button=$('auto-download-model');button.disabled=true;button.textContent='Searching compatible models…';
  try{const result=await api('/models/auto-download',{method:'POST'});notify('Selected '+result.filename+'. Download started.');await refreshDownloads();}
  finally{button.disabled=false;button.textContent='Find best model for this computer';}
});
on('model-download-form','submit',async e=>{
  e.preventDefault();let url=$('download-url').value.trim();
  if($('download-source').value==='huggingface'){
    const value=$('download-repo').value.trim();let parsed;
    try{parsed=new URL(value);}catch{throw new Error('Enter a valid Hugging Face repository link.');}
    if(parsed.protocol!=='https:'||!['huggingface.co','www.huggingface.co'].includes(parsed.hostname.toLowerCase()))throw new Error('Enter a valid Hugging Face repository link.');
    const parts=parsed.pathname.split('/').filter(Boolean);
    if(parts.length!==2)throw new Error('Enter a repository link such as https://huggingface.co/owner/model.');
    let listing, capacity;
    try{const response=await fetch('https://huggingface.co/api/models/'+parts.map(encodeURIComponent).join('/'));if(!response.ok)throw new Error();listing=await response.json();}catch{throw new Error('Could not read that public Hugging Face repository.');}
    try{capacity=await api('/models/resources?context=2048');}catch{throw new Error('Could not check this system\'s capacity before choosing a model.');}
    const files=(listing.siblings||[]).filter(item=>item&&typeof item.rfilename==='string'&&item.rfilename.toLowerCase().endsWith('.gguf'));
    if(!files.length)throw new Error('That repository does not contain a GGUF file.');
    const budget=Number(capacity.budget_bytes)||0;
    const score=item=>{const name=item.rfilename.toLowerCase(),size=Number(item.size)||0,fit=size>0&&size*1.35<=budget;return [fit?0:1,size||Number.MAX_SAFE_INTEGER,name.includes('q4_k_m')?0:name.includes('q4_k_s')?1:name.includes('q4_0')?2:3,name];};
    files.sort((a,b)=>{const aa=score(a),bb=score(b);for(let i=0;i<aa.length-1;i++)if(aa[i]!==bb[i])return aa[i]-bb[i];return aa[3].localeCompare(bb[3]);});
    const chosen=files[0],chosenSize=Number(chosen.size)||0;
    if(chosenSize&&budget&&chosenSize*1.35>budget)throw new Error('No GGUF in that repository fits this system\'s available memory. Choose a smaller repository or free memory first.');
    url='https://huggingface.co/'+parts.map(encodeURIComponent).join('/')+'/resolve/main/'+chosen.rfilename.split('/').map(encodeURIComponent).join('/');
  }
  $('download-start').disabled=true;
  try{await api('/models/downloads',{method:'POST',body:{url,filename:$('download-filename').value.trim(),sha256:$('download-sha').value.trim()}});notify('Model download started on the server.');await refreshDownloads();}
  finally{$('download-start').disabled=false;}
});
async function refreshDownloads(){
  if(downloadRefreshing||!state.user||state.user.role!=='admin')return;
  downloadRefreshing=true;
  try{
    const jobs=await api('/models/downloads');$('download-jobs').replaceChildren();let completed=false;
    for(const job of jobs){
      const card=node('div',undefined,'card');card.append(node('h3',job.filename),node('p',job.host+' · '+job.status));
      if(['downloading','validating','cancelling'].includes(job.status)){
        const progress=node('progress');progress.max=100;if(job.total)progress.value=Math.min(100,job.received/job.total*100);
        card.append(progress,node('p',(job.received/1048576).toFixed(1)+' MiB'+(job.total?' of '+(job.total/1048576).toFixed(1)+' MiB':'')));
        const cancel=button(job.status==='cancelling'?'Cancelling…':'Cancel download',async()=>{await api('/models/downloads/'+job.id+'/cancel',{method:'POST'});await refreshDownloads();});cancel.disabled=job.status==='cancelling';card.append(cancel);
      }
      if(job.error)card.append(node('p',job.error));
      if(job.status==='complete'){
        card.append(node('p','SHA-256: '+job.sha256+(job.checksum_verified?' · matches expected checksum':' · no expected checksum supplied'),'message-text'));
        card.append(button('Select in model form',async()=>{await refreshModels();$('model-file').value=job.filename;await refreshModelResources();$('model-form').scrollIntoView?.({behavior:'smooth'});notify('Model selected. Review the memory check and settings, then click Load model.');}));
        if(lastDownloadStates.get(job.id)!=='complete')completed=true;
      }
      lastDownloadStates.set(job.id,job.status);$('download-jobs').append(card);
    }
    if(completed)await refreshModels();
  }finally{downloadRefreshing=false;}
}
document.querySelector('[data-view="models"]').addEventListener('click',()=>Promise.all([refreshDownloads(),refreshTranscriptionModels()]).catch(e=>notify(e.message)));
on('refresh-models','click',()=>Promise.all([refreshDownloads(),refreshTranscriptionModels()]));
setInterval(()=>{if(state.user && !$('view-models').hidden)refreshDownloads().catch(()=>{});},2000);
