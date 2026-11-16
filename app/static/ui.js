const $ = id => document.getElementById(id);
const text = $('text'), generate = $('generate'), status = $('status'), player = $('player');
let ready = false, busy = false, serverBusy = false, checkingHealth = false, processingSince = null, current = null, options = null;
const history = [];
const isClone = voice => options?.voices[voice]?.engine === 'Chatterbox';
let progressPercent = 0, progressStage = 'Starting';
let inputTokens = 0, audioChunks = 0, tokenKind = 'text';
function update() {
  const custom = isClone($('voice').value);
  const limit = custom ? 700 : 1000;
  $('count').textContent = `${text.value.length} / ${limit}`;
  $('clone-controls').hidden = !custom;
  $('cfg-value').textContent = Number($('cfg').value).toFixed(2);
  $('temperature-value').textContent = Number($('temperature').value).toFixed(2);
  $('expression-value').textContent = Number($('expression').value).toFixed(2);
  const processing = busy || serverBusy;
  if (processing && processingSince === null) processingSince = Date.now();
  if (!processing) processingSince = null;
  const reason = processing ? 'Audio process ho raha hai. Complete hone par Generate unlock hoga.'
    : !ready ? 'Local service se connection ka wait hai. Neeche service status dekho.'
    : !options ? 'Voice options load ho rahe hain…'
    : !text.value.trim() ? 'Pehle text box mein bolne wala text likho, ya Try an example dabao.'
    : text.value.length > limit ? `${custom ? 'Custom voice' : 'Is voice'} ke liye limit ${limit} characters hai. Abhi ${text.value.length} hain—${text.value.length-limit} characters kam karo${custom ? ', ya longer text ke liye Inaya select karo' : ''}.`
    : custom && !$('reference').value ? 'Reference recording select karo. List khaali ho toh Refresh recordings folder dabao.' : '';
  generate.disabled = Boolean(reason);
  generate.title = reason;
  $('generate-help').textContent = reason;
  $('generate-help').hidden = !reason;
  $('count').style.color = text.value.length > limit ? '#a0362e' : '';
  text.setAttribute('aria-invalid', String(text.value.length > limit));
  generate.textContent = processing ? 'Processing…' : 'Generate voice ↗';
  generate.setAttribute('aria-busy', String(processing));
  $('processing').hidden = !processing;
  $('processing-title').textContent = `${busy ? 'Processing your audio' : 'Processing another audio request'}… ${progressPercent}%`;
  $('processing-bar').value = progressPercent;
  $('processing-tokens').textContent = `Input ${tokenKind} tokens: ${inputTokens} · Audio chunks produced: ${audioChunks}`;
  $('processing-stage').textContent = `${progressStage} · Estimated progress by stage`;
  $('processing-detail').textContent = busy
    ? 'Please wait. Kokoro and custom reference voices take longer. Custom voice progress is estimated by stage, not live generated-token percentage.'
    : 'The local service is busy, possibly in another tab. Your request has not been queued. Generate will unlock automatically when it is ready.';
  $('processing-time').textContent = processing ? `${Math.floor((Date.now() - processingSince) / 1000)}s elapsed${busy ? '' : ' since detected'}` : '';
  for (const id of ['voice','tone','speed','pitch','pause','format','reset','example','text','reference','reference-start','expression','refresh-references','delivery','cfg','temperature','seed','new-variation','room']) $(id).disabled = processing;
  $('reference').disabled = processing || Boolean(options?.voices[$('voice').value]?.reference_id);
  $('reconnect').disabled = busy;
  if (ready) $('connection').textContent = processing ? '◌ Processing audio' : '● Local voice ready';
  $('speed-value').textContent = `${Number($('speed').value).toFixed(2)}×`;
  $('pitch-value').textContent = `${Number($('pitch').value).toFixed(1)} semitones`;
}
function preset() {
  if (!options) return;
  const tone = options.tones[$('tone').value];
  $('speed').value = tone.speed;
  $('pitch').value = tone.pitch;
  $('tone-note').textContent = tone.note;
  update();
}
text.addEventListener('input', update);
$('speed').oninput = $('pitch').oninput = update;
$('tone').onchange = preset;
$('voice').onchange = () => { if (options) { const voice=options.voices[$('voice').value]; $('voice-note').textContent=voice.note; $('reference').value=voice.reference_id || 'recommended-01'; $('reference').onchange(); } update(); };
$('expression').oninput = $('cfg').oninput = $('temperature').oninput = update;
$('delivery').onchange = () => {
  const settings = options?.deliveries[$('delivery').value]; if (!settings) return;
  $('tone').value=settings.tone; preset();
  for (const [id,key] of [['speed','speed'],['pitch','pitch'],['expression','expression'],['cfg','cfg_weight'],['temperature','temperature'],['pause','pause'],['room','room']]) $(id).value=settings[key];
  $('delivery-note').textContent=settings.note; update();
};
$('new-variation').onclick = () => { const values=new Uint32Array(1); crypto.getRandomValues(values); $('seed').value=values[0] % 2147483648; update(); };
$('reference').onchange = () => { $('reference-player').src = `/tts/references/${encodeURIComponent($('reference').value)}/audio`; $('reference-start').value = '0'; update(); };
async function loadReferences() {
  try {
    const r = await fetch('/tts/references', {signal:AbortSignal.timeout(10000)});
    if (!r.ok) throw Error('Could not load recordings');
    const data = await r.json(); if (options) options.references = Object.fromEntries(data.references.map(ref=>[ref.id,ref.label])); const previous = $('reference').value;
    $('reference').replaceChildren();
    for (const ref of data.references) { const option = document.createElement('option'); option.value=ref.id; option.textContent=ref.label; $('reference').append(option); }
    if (data.references.some(ref=>ref.id===previous)) $('reference').value=previous;
    $('reference').onchange();
  } catch { status.textContent='Could not load recordings. Click Refresh recordings folder to retry.'; status.className='status error'; }
}
$('refresh-references').onclick = loadReferences;
$('reset').onclick = () => { $('tone').value = 'natural'; $('pause').value = '0'; $('room').value='dry'; $('expression').value='.4'; $('cfg').value='.5'; $('temperature').value='.8'; $('seed').value='42'; $('delivery').value='original'; $('delivery-note').textContent=options?.deliveries.original.note || ''; preset(); };
$('example').onclick = () => {
  text.value = options?.voices[$('voice').value]?.language.startsWith('en') ? 'Hello, I am here to help. Take your time and tell me what you need.' : 'नमस्ते जी, आपका मैसेज मिल गया है। मैं आपकी मदद के लिए यहाँ हूँ। आराम से बताइए, आपको किस चीज़ में मदद चाहिए?';
  update(); text.focus();
};
async function health() {
  if (checkingHealth) return;
  checkingHealth = true;
  try {
    const r = await fetch('/health', { signal: AbortSignal.timeout(5000) });
    if (!r.ok) throw Error();
    const state = await r.json();
    const wasServerBusy = serverBusy;
    serverBusy = Boolean(state.busy);
    if (serverBusy && state.progress) { progressPercent = state.progress.percent; progressStage = state.progress.stage; inputTokens = state.progress.input_tokens || 0; audioChunks = state.progress.audio_chunks || 0; tokenKind = state.progress.token_kind || 'text'; }
    if (wasServerBusy && !serverBusy && !busy && !status.textContent.startsWith('100%')) {
      status.textContent = 'The service is ready. You can generate your next take.'; status.className = 'status';
    }
    if (!options) {
      const o = await fetch('/tts/options');
      if (!o.ok) throw Error();
      options = await o.json();
      $('delivery').replaceChildren();
      for (const [id,setting] of Object.entries(options.deliveries || {})) { const item=document.createElement('option'); item.value=id; item.textContent=setting.label; $('delivery').append(item); }
      $('voice').replaceChildren();
      for (const [language, label] of [['hi', 'Hindi / Hinglish'], ['en', 'English']]) {
        const group = document.createElement('optgroup'); group.label = label;
        for (const [id, voice] of Object.entries(options.voices)) {
          if (!voice.language.startsWith(language)) continue;
          const item = document.createElement('option'); item.value = id;
          item.textContent = `${voice.label} · ${voice.engine}${id === 'priyamvada' ? ' · Noncommercial only' : ''}`;
          group.append(item);
        }
        $('voice').append(group);
      }
      $('voice').value = 'inaya';
      await loadReferences();
      $('voice-count').textContent = `${Object.keys(options.voices).length} female voices · Hindi & English`;
    }
    ready = true; $('connection').textContent = '● Local voice ready';
    if (!busy && !serverBusy && !current && !pendingTake && !status.classList.contains('error')) { status.textContent = 'Choose a voice, paste your text, and generate a take.'; status.className = 'status'; }
  } catch {
    ready = false; serverBusy = false; $('connection').textContent = '○ Service offline';
    if (!busy && !pendingTake) { status.textContent = 'Double-click “Start Indus Voice.command” in your project folder, then refresh this page.'; status.className = 'status error'; }
  } finally { checkingHealth = false; }
  update();
}
function archive(take) {
  const article = document.createElement('article'); article.className = 'take';
  const p = document.createElement('p'); p.textContent = take.description;
  const audio = document.createElement('audio'); audio.controls = true; audio.src = take.url; audio.preload = 'metadata';
  const a = document.createElement('a'); a.href = take.url; a.download = take.filename; a.textContent = 'Download this take ↓';
  article.append(p, audio, a); $('takes').prepend(article); $('history').hidden = false;
  history.push({article, url: take.url});
  if (history.length > 5) { const old = history.shift(); old.article.remove(); URL.revokeObjectURL(old.url); }
}
const pendingKey = 'indus-active-take';
let pendingTake = null;
function remember(value) {
  pendingTake = value;
  try { if (value) sessionStorage.setItem(pendingKey, JSON.stringify(value)); else sessionStorage.removeItem(pendingKey); } catch {}
  $('reconnect').hidden = !value;
}
function apiError(code) {
  const messages = {404:'The service restarted or no longer tracks this take. Please generate a new take.',409:'This take could not be retrieved. Please generate a new take.',422:'Check text and settings: Custom voices allow 700 characters; other voices allow 1,000. Choose a valid reference and start time.',503:'The voice worker is unavailable. Restart using “Start Indus Voice.command”.'};
  const error = Error(messages[code] || 'Audio generation failed. Try Inaya or a shorter passage.');
  error.terminal = true;
  return error;
}
async function fetchReliable(url, init = {}) {
  for (let attempt = 0; attempt < 4; attempt++) {
    try { return await fetch(url, {...init, signal: AbortSignal.timeout(15000)}); }
    catch (error) {
      status.className = 'status';
      status.textContent = 'Connection interrupted. Reconnecting to the same take…';
      if (attempt === 3) {
        const failure = Error('Cannot reach the local service. Keep its Terminal window open, then click “Reconnect to my take”. Your text is still here.');
        failure.recoverable = true;
        throw failure;
      }
      await new Promise(resolve => setTimeout(resolve, 1500));
    }
  }
}
async function runTake(request, id, resume = false) {
  progressPercent = 0; progressStage = resume ? 'Reconnecting' : 'Starting'; inputTokens = 0; audioChunks = 0; tokenKind = (request.voice === 'inaya' || isClone(request.voice)) ? 'text' : 'phoneme';
  busy = true; processingSince = Date.now(); update();
  remember({request, id}); $('reconnect').hidden = true;
  status.className = 'status';
  status.textContent = resume ? 'Reconnecting to your existing take…' : 'Generating audio locally. You can safely reconnect if the connection drops.';
  try {
    if (!resume) {
      const accepted = await fetchReliable(`/tts/jobs/${id}`, {method:'PUT', headers:{'Content-Type':'application/json'}, body:JSON.stringify(request)});
      if (accepted.status === 429) {
        serverBusy = true; remember(null);
        status.textContent = 'Another take is processing. Generate will unlock when it finishes.';
        return;
      }
      if (!accepted.ok) throw apiError(accepted.status);
    }
    let job;
    for (;;) {
      const response = await fetchReliable(`/tts/jobs/${id}`);
      if (!response.ok) throw apiError(response.status);
      job = await response.json();
      if (job.progress) {
        progressPercent = job.progress.percent; progressStage = job.progress.stage;
        inputTokens = job.progress.input_tokens || 0; audioChunks = job.progress.audio_chunks || 0; tokenKind = job.progress.token_kind || tokenKind;
        update();
      }
      if (job.status === 'completed') break;
      if (job.status === 'failed') { const error=Error(job.error); error.terminal=true; throw error; }
      await new Promise(resolve => setTimeout(resolve, 1000));
    }
    const r = await fetchReliable(job.audio_url);
    if (!r.ok) throw apiError(r.status);
    let blob;
    try { blob = await r.blob(); }
    catch { const error=Error('Audio is ready, but the download connection dropped. Click “Reconnect to my take” to retrieve it without regenerating.'); error.recoverable=true; throw error; }
    if (current) archive(current);
    const duration = Number(r.headers.get('X-Audio-Duration'));
    current = {url: URL.createObjectURL(blob), filename:job.filename || `indus-${request.voice}-${request.tone}-${Date.now()}.${request.format}`,
      description:`${options?.voices[request.voice]?.label || request.voice} · ${options?.tones[request.tone]?.label || request.tone} · ${request.speed.toFixed(2)}× · pitch ${request.pitch.toFixed(1)} · ${request.pause_mode === 'adaptive' ? 'varied gaps' : request.pause_ms + ' ms extra pause'} · ${request.room || 'dry'} · ${duration.toFixed(1)} s · ${request.format.toUpperCase()}`};
    player.src = current.url; $('download').href = current.url; $('download').download = current.filename;
    if (isClone(request.voice)) current.description += ` · reference ${options?.references?.[request.reference_id] || 'Saved recording'} · start ${request.reference_start}s · expression ${request.expression} · guidance ${request.cfg_weight} · variation ${request.temperature} · seed ${request.seed}`;
    current.description += ` · ${r.headers.get('X-Input-Tokens')} input ${r.headers.get('X-Token-Kind')} tokens · ${r.headers.get('X-Audio-Chunks')} audio chunks`;
    $('meta').textContent = current.description; $('result').hidden = false;
    progressPercent = 100; progressStage = 'Audio ready'; remember(null);
    status.textContent = '100% — Your audio is ready. Listen, download, or compare another take.';
  } catch (e) {
    status.className = 'status error';
    status.textContent = e.message;
    if (e.terminal) remember(null);
    else $('reconnect').hidden = false;
  } finally { busy = false; update(); void health(); }
}
$('form').onsubmit = event => {
  event.preventDefault(); if (!ready || busy || serverBusy || !text.value.trim() || !options) return;
  if (pendingTake) { void runTake(pendingTake.request, pendingTake.id, true); return; }
  const request = {text:text.value.trim(),format:$('format').value,voice:$('voice').value,tone:$('tone').value,
    speed:Number($('speed').value),pitch:Number($('pitch').value),pause_ms:$('pause').value === 'adaptive' ? 0 : Number($('pause').value),pause_mode:$('pause').value === 'adaptive' ? 'adaptive' : 'fixed',room:$('room').value,seed:Number($('seed').value)};
  if (options.voices[request.voice].language.startsWith('en') && /[\u0900-\u097f]/.test(request.text)) {
    status.className = 'status error'; status.textContent = 'This voice supports English. Choose a Hindi voice for Hindi text.'; return;
  }
  if (isClone(request.voice)) {
    if (request.text.length > 700 || !$('reference').value) { status.textContent='Choose a reference and use at most 700 characters.'; status.className='status error'; return; }
    request.reference_id=$('reference').value; request.reference_start=Number($('reference-start').value); request.expression=Number($('expression').value); request.cfg_weight=Number($('cfg').value); request.temperature=Number($('temperature').value);
  }
  void runTake(request, crypto.randomUUID());
};
$('reconnect').onclick = () => { if (pendingTake && !busy) void runTake(pendingTake.request, pendingTake.id, true); };
async function boot() {
  await health();
  try {
    const saved = JSON.parse(sessionStorage.getItem(pendingKey) || 'null');
    if (saved?.id && saved?.request) {
      text.value = saved.request.text;
      void runTake(saved.request, saved.id, true);
    }
  } catch {}
}
boot(); setInterval(health,2000); setInterval(() => { if (busy || serverBusy) update(); },1000);
