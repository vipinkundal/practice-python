const $ = (s, root=document) => root.querySelector(s);
const $$ = (s, root=document) => [...root.querySelectorAll(s)];
const state = {catalog:null, session:null, index:0, score:0, answered:false, libraryId:null};
let searchRequest = 0;
let guideRequest = 0;

async function api(path, options={}) {
  const response = await fetch(path, {headers:{'Content-Type':'application/json'}, ...options});
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || 'Request failed');
  return data;
}
function toast(message){const el=$('#toast');el.textContent=message;el.classList.add('show');setTimeout(()=>el.classList.remove('show'),2200)}
function showView(id) {
  $$('.view').forEach(view => view.classList.toggle('active', view.id === id));
  $$('.nav').forEach(button => {
    const active = button.dataset.view === id;
    button.classList.toggle('active', active);
    if (active) button.setAttribute('aria-current', 'page');
    else button.removeAttribute('aria-current');
  });
  if (id === 'progress') loadStats();
  scrollTo(0, 0);
}

async function init(){
  state.catalog=await api('/api/catalog');
  $('#total-questions').textContent=state.catalog.total.toLocaleString();
  $('#total-libraries').textContent=state.catalog.libraries.length;
  $('#header-questions').textContent = state.catalog.total.toLocaleString();
  $('#header-guides').textContent = state.catalog.libraries.length;
  $('#index-total').textContent = state.catalog.libraries.length;
  state.libraryId = state.catalog.libraries.find(library => library.name === 'PyArrow')?.id
    ?? state.catalog.libraries[0]?.id;
  const category=$('#category-select'), library=$('#library-select');
  state.catalog.categories.forEach(c=>{category.add(new Option(c.name,c.name));});
  state.catalog.libraries.forEach(l=>{library.add(new Option(l.name,l.id));});
  $('#category-grid').innerHTML = state.catalog.categories.map(category => `
    <button class="category-card" data-category="${escapeHtml(category.name)}">
      <span class="category-label"><b>${escapeHtml(category.name)}</b><span aria-hidden="true">↗</span></span>
      <span class="category-description">${escapeHtml(category.explanation)}</span>
      <small>${category.question_count} questions</small>
    </button>`).join('');
  $('#category-grid').onclick=e=>{const card=e.target.closest('.category-card');if(card){$('#category-select').value=card.dataset.category;filterLibrarySelect();showView('practice')}};
  await Promise.all([searchLibraries(''), openLibrary(state.libraryId), loadStats()]);
}
function filterLibrarySelect(){const cat=$('#category-select').value;$$('#library-select option').forEach((o,i)=>{if(i)o.hidden=!!cat&&state.catalog.libraries.find(l=>String(l.id)===o.value)?.category!==cat});$('#library-select').value=''}
function escapeHtml(value){const d=document.createElement('div');d.textContent=String(value);return d.innerHTML}

async function startSession(){
  const body={category:$('#category-select').value,library_id:$('#library-select').value,difficulty:$('#difficulty-select').value,kind:$('#kind-select').value,count:$('#count-input').value};
  const data=await api('/api/session',{method:'POST',body:JSON.stringify(body)});
  if(!data.questions.length){toast('No questions match those filters');return}
  state.session=data;state.index=0;state.score=0;state.skipped=0;
  $('#setup-panel').classList.add('hidden');$('#result-panel').classList.add('hidden');$('#quiz-panel').classList.remove('hidden');renderQuestion();
}
function renderQuestion() {
  const question = state.session.questions[state.index];
  state.answered = false;
  state.answerPending = false;
  $('#quiz-count').textContent = `Question ${state.index + 1} of ${state.session.questions.length}`;
  $('#quiz-progress').style.width = `${100 * state.index / state.session.questions.length}%`;
  $('#q-library').textContent = question.library;
  $('#q-difficulty').textContent = question.difficulty;
  $('#q-prompt').textContent = question.prompt;
  $('#example-scenario').textContent = question.scenario;
  $('#example-data').textContent = question.sample_input;
  $('#hint-text').textContent = question.hint;
  $('#question-hint').open = false;
  $('#answer-box').classList.add('hidden');
  $('#answer-box').replaceChildren();
  $('#next-btn').classList.add('hidden');
  [$('#check-btn'), $('#show-solution-btn')].forEach(button => {
    button.classList.remove('hidden');
    button.disabled = false;
  });
  if (question.kind === 'multiple_choice') {
    $('#q-input').innerHTML = `<div class="options">${question.options.map((option, index) =>
      `<button class="option" data-index="${index}" aria-pressed="false">${escapeHtml(option)}</button>`
    ).join('')}</div>`;
    $$('.option').forEach(button => {
      button.onclick = () => $$('.option').forEach(option => {
        option.classList.toggle('selected', option === button);
        option.setAttribute('aria-pressed', String(option === button));
      });
    });
  } else {
    $('#q-input').innerHTML = '<label class="written-label">Your answer<textarea id="written-answer" rows="4" placeholder="Use the sample case to explain your thinking…"></textarea></label>';
  }
  $('#q-prompt').focus({preventScroll: true});
}

async function submitQuestion({showSolution = false, selfReport = null} = {}) {
  if (state.answered || state.answerPending) return;
  const session = state.session;
  const index = state.index;
  const question = session.questions[index];
  const selected = $('.option.selected');
  const written = $('#written-answer');
  const answer = written ? written.value.trim() : question.options[selected?.dataset.index] || '';
  if (!showSolution && selfReport === null && !answer) {
    toast(written ? 'Write an answer or open the worked solution.' : 'Choose an answer or open the worked solution.');
    return;
  }

  const revealOnly = showSolution || (written && selfReport === null);
  const buttons = [$('#check-btn'), $('#show-solution-btn'), ...$$('.self-buttons button')];
  state.answerPending = true;
  buttons.forEach(button => button.disabled = true);
  try {
    const result = await api('/api/answer', {method: 'POST', body: JSON.stringify({
      question_id: question.id, session_key: session.session_key, answer,
      self_report: selfReport, reveal_only: Boolean(revealOnly),
    })});
    if (state.session !== session || state.index !== index) return;
    [$('#check-btn'), $('#show-solution-btn')].forEach(button => button.classList.add('hidden'));
    if (written && revealOnly) {
      written.readOnly = true;
      showWorkedAnswer(result);
      const actions = document.createElement('div');
      actions.className = 'self-buttons';
      actions.innerHTML = '<button class="secondary">Needs review</button>';
      actions.firstElementChild.onclick = () => submitQuestion({selfReport: false});
      if (answer) {
        const understood = document.createElement('button');
        understood.className = 'primary';
        understood.textContent = 'I got it';
        understood.onclick = () => submitQuestion({selfReport: true});
        actions.append(understood);
      }
      $('#answer-box').append(actions);
      return;
    }
    if (!written) {
      $$('.option').forEach(button => {
        const option = question.options[button.dataset.index];
        if (option === result.answer) button.classList.add('correct');
        else if (!revealOnly && option === answer) button.classList.add('wrong');
        button.disabled = true;
      });
    }
    if (result.correct) state.score++;
    if (revealOnly) state.skipped++;
    state.answered = true;
    let status = '';
    if (revealOnly) status = 'Solution viewed';
    else if (written) status = result.correct ? 'Marked understood' : 'Marked for review';
    else status = result.correct ? 'Correct' : 'Not quite';
    showWorkedAnswer(result, status);
    $('#next-btn').classList.remove('hidden');
  } catch (error) {
    toast(error.message);
  } finally {
    if (state.session === session && state.index === index) {
      state.answerPending = false;
      buttons.forEach(button => button.disabled = false);
    }
  }
}

function showWorkedAnswer(result, status) {
  const box = $('#answer-box');
  box.classList.remove('hidden');
  box.innerHTML = `
    <h3 tabindex="-1">Worked solution</h3>
    ${status ? `<p class="answer-status">${escapeHtml(status)}</p>` : ''}
    <p>${escapeHtml(result.answer)}</p>
    <h3>Why this answer fits</h3>
    <p>${escapeHtml(result.explanation)}</p>
    <h3>Sample output</h3>
    <pre tabindex="0">${escapeHtml(result.sample_output)}</pre>`;
  box.querySelector('h3').focus();
}
function nextQuestion(){if(state.index+1<state.session.questions.length){state.index++;renderQuestion()}else showResults()}
function showResults(){
  $('#quiz-panel').classList.add('hidden');const panel=$('#result-panel');panel.classList.remove('hidden');const total=state.session.questions.length,pct=Math.round(100*state.score/total);
  panel.innerHTML=`<span class="eyebrow">SESSION COMPLETE</span><h2>Session results</h2><strong>${pct}%</strong><p>${state.score} of ${total} questions correct.</p>${state.skipped ? `<p>Solutions viewed without answering: ${state.skipped}</p>` : ''}<button class="primary" id="again-btn">Practice again →</button>`;$('#again-btn').onclick=exitSession;loadStats();
}
function exitSession(){state.session=null;$('#quiz-panel').classList.add('hidden');$('#result-panel').classList.add('hidden');$('#setup-panel').classList.remove('hidden')}

function markCurrentLibrary() {
  $$('.library-item').forEach(button => {
    if (Number(button.dataset.id) === state.libraryId) button.setAttribute('aria-current', 'true');
    else button.removeAttribute('aria-current');
  });
}

async function searchLibraries(term) {
  const request = ++searchRequest;
  const items = await api(`/api/search?q=${encodeURIComponent(term)}`);
  if (request !== searchRequest) return;
  const groups = new Map();
  for (const library of items.sort((left, right) => left.name.localeCompare(right.name, 'en'))) {
    const letter = library.name[0].toUpperCase();
    if (!groups.has(letter)) groups.set(letter, []);
    groups.get(letter).push(library);
  }
  $('#library-list').innerHTML = [...groups].map(([letter, libraries]) => `
    <section class="index-group">
      <h3>${escapeHtml(letter)}</h3>
      ${libraries.map(library => `
        <button class="library-item" data-id="${library.id}">${escapeHtml(library.name)}</button>
      `).join('')}
    </section>
  `).join('') || '<p class="empty-state">No matching libraries.</p>';
  markCurrentLibrary();
  $$('.library-item').forEach(button => {
    button.onclick = () => openLibrary(Number(button.dataset.id)).catch(error => toast(error.message));
  });
  if (!term && !$('#learn-search').value) {
    const list = $('#library-list');
    const item = list.querySelector('[aria-current="true"]');
    if (item) {
      const anchor = list.clientHeight < 200 ? item : item.closest('.index-group');
      list.scrollTop += anchor.getBoundingClientRect().top - list.getBoundingClientRect().top;
    }
  }
}

const pyarrowExample = [
  'import pyarrow as pa',
  '',
  'table = pa.table({',
  '    "name": ["Ada", "Linus", "Grace"],',
  '    "score": [95, 87, 92],',
  '})',
];

function highlightExample(line) {
  return escapeHtml(line).replace(/("[^"]*"|\b(?:import|as)\b|\b\d+\b)/g, token => {
    const style = token[0] === '"' ? 'string' : /^\d/.test(token) ? 'number' : 'keyword';
    return `<span class="code-${style}">${token}</span>`;
  });
}

function renderPyArrowExample() {
  return `<section class="guide-section quick-example">
    <h2>Quick Example</h2>
    <p>Create a table with PyArrow.</p>
    <pre><code>${pyarrowExample.map((line, index) =>
      `<span class="code-line"><span class="line-number" aria-hidden="true">${index + 1}</span>${highlightExample(line)}</span>`
    ).join('\n')}</code></pre>
  </section>`;
}

async function openLibrary(id) {
  const detail = $('#library-detail');
  if (!id) {
    detail.innerHTML = '<p class="empty-state">No library guides available.</p>';
    detail.setAttribute('aria-busy', 'false');
    return;
  }
  const request = ++guideRequest;
  detail.setAttribute('aria-busy', 'true');
  try {
    const library = await api(`/api/library?id=${id}`);
    if (request !== guideRequest) return;
    state.libraryId = id;
    markCurrentLibrary();
    const catalogEntry = state.catalog.libraries.find(entry => entry.id === id);
    const isPyArrow = library.name === 'PyArrow';
    const summary = isPyArrow
      ? 'PyArrow is the Python interface to Apache Arrow, a columnar memory format for efficient data analysis. Use it to exchange tables between tools and read or write formats such as Parquet and Arrow IPC.'
      : library.summary;
    const topics = isPyArrow ? ['Apache Arrow', 'Parquet', 'Columnar Data', 'Data I/O', 'Pandas Integration'] : library.alternatives;
    const apis = library.apis.map(([name, description]) => `
      <div class="api-row"><code>${escapeHtml(name)}</code><span>${escapeHtml(description)}</span></div>
    `).join('');
    detail.innerHTML = `
      <div class="guide-intro${isPyArrow ? ' has-art' : ''}">
        <div>
          <p class="eyebrow">Library Guide / ${escapeHtml(library.name[0].toUpperCase())}</p>
          <h1>${escapeHtml(library.name)}</h1>
          <p class="summary">${escapeHtml(summary)}</p>
        </div>
        ${isPyArrow ? '<img class="guide-art" src="/pyarrow-cyanotype.jpg" width="380" height="296" alt="Cyanotype illustration of three stacked data sheets">' : ''}
      </div>
      ${isPyArrow ? renderPyArrowExample() : ''}
      <section class="guide-section practice-strip" aria-label="Library practice">
        <button class="primary guide-practice" id="practice-library">Practice ${escapeHtml(library.name)} <span aria-hidden="true">→</span></button>
        <div><strong>${catalogEntry.question_count} Questions</strong><p>Practice concepts, APIs, and common use cases.</p></div>
      </section>
      <section class="guide-section related-topics">
        <h2>${isPyArrow ? 'Related topics' : 'Alternatives'}</h2>
        <ul>${topics.map(topic => `<li>${escapeHtml(topic)}</li>`).join('')}</ul>
      </section>
      <section class="guide-section guide-grid" aria-label="Library reference">
        <div>
          <h2>Common uses</h2><ul>${library.uses.map(use => `<li>${escapeHtml(use)}</li>`).join('')}</ul>
          <h2>Watch out for</h2><ul>${library.pitfalls.map(pitfall => `<li>${escapeHtml(pitfall)}</li>`).join('')}</ul>
          <p><b>Package</b> <code>${escapeHtml(library.package)}</code><br><b>Import</b> <code>${escapeHtml(library.import_name)}</code></p>
        </div>
        <div><h2>Important APIs</h2><div class="api-list">${apis}</div></div>
      </section>`;
    $('#practice-library').onclick = () => {
      exitSession();
      $('#category-select').value = library.category;
      filterLibrarySelect();
      $('#library-select').value = id;
      showView('practice');
      $('#begin-btn').focus();
    };
  } finally {
    if (request === guideRequest) detail.setAttribute('aria-busy', 'false');
  }
}

async function loadStats(){const s=await api('/api/stats');$('#home-accuracy').textContent=`${s.overall.accuracy}%`;$('#progress-metrics').innerHTML=`<article><span>Attempts</span><strong>${s.overall.attempts}</strong><small>answers saved</small></article><article><span>Unique questions</span><strong>${s.overall.unique_questions}</strong><small>of ${state.catalog?.total||'—'}</small></article><article><span>Accuracy</span><strong>${s.overall.accuracy}%</strong><small>${s.overall.correct} correct</small></article>`;$('#library-stats').innerHTML=s.by_library.length?s.by_library.map(x=>{const p=Math.round(100*x.correct/x.attempts);return `<div class="stat-row"><div><b>${escapeHtml(x.library)}</b><span>${p}% · ${x.attempts}</span></div><div class="bar"><i style="width:${p}%"></i></div></div>`}).join(''):'<p class="empty-state">Complete a session to see results.</p>';$('#recent-list').innerHTML=s.recent.length?s.recent.map(x=>`<div class="recent"><i>${x.correct?'✓':'○'}</i><div><b>${escapeHtml(x.prompt)}</b><small>${escapeHtml(x.library)} · ${x.attempted_at}</small></div></div>`).join(''):'<p class="empty-state">No answers yet.</p>'}

$$('.nav').forEach(b=>b.onclick=()=>showView(b.dataset.view));$$('[data-go]').forEach(b=>b.onclick=()=>showView(b.dataset.go));
$('#category-select').onchange=filterLibrarySelect;$('#count-input').oninput=e=>$('#count-output').textContent=e.target.value;$('#begin-btn').onclick=()=>startSession().catch(error=>toast(error.message));$('#check-btn').onclick=()=>submitQuestion();$('#show-solution-btn').onclick=()=>submitQuestion({showSolution:true});$('#next-btn').onclick=nextQuestion;$('#exit-btn').onclick=exitSession;
let searchTimer;
$('#learn-search').oninput = event => {
  clearTimeout(searchTimer);
  searchRequest++;
  const term = event.target.value;
  searchTimer = setTimeout(() => searchLibraries(term).catch(error => toast(error.message)), 180);
};
function applyTheme(dark) {
  document.body.classList.toggle('dark', dark);
  $('#theme-btn').setAttribute('aria-pressed', String(dark));
}

applyTheme(localStorage.getItem('theme') === 'dark');
$('#theme-btn').onclick = () => {
  const dark = !document.body.classList.contains('dark');
  applyTheme(dark);
  localStorage.setItem('theme', dark ? 'dark' : 'light');
};
$('#export-btn').onclick=async()=>{const data=await api('/api/export');const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}));a.download='practice-progress.json';a.click();URL.revokeObjectURL(a.href)};
$('#reset-btn').onclick=async()=>{if(confirm('Delete all locally saved practice progress?')){await api('/api/reset',{method:'POST',body:'{}'});loadStats();toast('Progress reset')}};
init().catch(e=>toast(e.message));
