/* This view uses the active studio course and the existing original-page reader.
   Keep model submission and private draft editing separate from local study. */
'use strict';
function makeStudyPath() {
  const tr = (zh, en) => studyLanguage === 'en' ? en : zh;
  const text = (tag, cls, zh, en) => el(tag, cls, tr(zh, en));
  const id = (node, name) => { node.id = name; return node; };
  const action = (key, zh, en, fn, cls = 'path-action') => id(button(tr(zh, en), cls, fn), key);
  const examples = id(el('dialog', 'path-examples'), 'exampleDialog');
  const heading = id(text('h2', '', '学科示例', 'Explore a subject'), 'exampleTitle');
  examples.setAttribute('aria-labelledby', heading.id);
  const closeExamples = button('', 'icon', () => examples.close(), 'close');
  closeExamples.setAttribute('aria-label', tr('关闭', 'Close'));
  const head = el('div','path-example-title');
  head.append(heading, closeExamples);
  examples.append(head, text('p','path-muted','示例保存在本机，可展开解法并对照原文。','Open a local sample and check the reasoning against the original pages.'));
  for (const [subject, symbol, name, title] of [
    ['physics','F',tr('物理','Physics'),tr('线性弹簧','Linear spring')],
    ['mathematics','Σ',tr('数学','Mathematics'),tr('数学归纳法','Proof by induction')],
    ['literature','¶',tr('文学','Literature'),tr('《窗》的两种解读','Two readings of The Window')],
    ['history','§',tr('历史','History'),tr('主张与史实','Historical evidence')]
  ]) {
    const row = button('', 'path-example', async () => {
      examples.close();
      if (await change('example', {subject})) open();
    });
    row.dataset.example = subject;
    const mark = el('span', 'path-letter', symbol);
    mark.setAttribute('aria-hidden','true');
    const caption = el('span');
    caption.append(el('strong','',name), el('small','',title));
    row.append(mark,caption,icon('right'));
    examples.append(row);
  }
  document.body.append(examples);
  $('examples').onclick = () => examples.showModal();
  $('openStudy').onclick = () => open();
  let host, body, path, solved, outlook, serial = 0;
  let targetYear, strict, checked, edited;
  const active = ticket => host?.isConnected && ticket === serial;

  function reset() {
    serial++;
    if (host) host.remove();
    host = body = path = solved = outlook = null;
    checked = new Set();
    targetYear = new Date().getFullYear() + 1;
    strict = edited = false;
    $('openStudy').removeAttribute('aria-current');
  }
  function controls(locked, enabled) {
    const draft = $('pathDraft');
    if (draft) draft.disabled = pending;
    $('examples').disabled = locked || !enabled;
    $('openStudy').disabled = locked || !enabled || !state?.course_id;
    if(enabled){
      $('openStudy').removeAttribute('title');$('examples').removeAttribute('title');
    } else if (state) {
      $('openStudy').title = $('examples').title = tr('请从新版学习窗口打开。','Reopen in the updated study window.');
    }
  }
  async function close() {
    if (!host) return;
    const was = state;
    reset();
    await refresh(was);
    if (was === state) $('question').focus();
  }
  function source(link) {
    const b = button('', 'path-source', () => {
      host.querySelectorAll('.path-source[aria-pressed=true]').forEach(item => item.setAttribute('aria-pressed','false'));
      b.setAttribute('aria-pressed','true');
      openPage({study:link,trigger:b}, {reveal:true,trigger:b});
    });
    const page = tr('第 '+link.page+' 页','p. '+link.page);
    b.title = link.filename+' · '+page;
    b.setAttribute('aria-pressed','false');
    b.append(icon('doc'), el('span','',link.filename), el('b','',page),icon('arrow'));
    return b;
  }
  function fail(error, again) {
    const line = el('div','path-error');
    line.setAttribute('role','alert');
    line.append(el('p','',error.message),action('pathRetry','重试','Try again',again));
    body.replaceChildren(line);
    if (error.status === 409) report(error);
  }
  async function open() {
    if (!state?.course_id || pending || state.run_id) return;
    nav(false);
    reset();
    clearSource();
    const ticket = serial;
    host = id(el('section','study-path'),'studyPath');
    const back = action('pathClose','返回对话','Back to chat',close,'path-back');
    back.prepend(icon('left'));
    const bar = el('div','path-header');
    bar.append(back,text('span','path-local','本机复习','On-device study'));
    body = el('div','path-body');
    host.append(bar,body);
    $('flow').replaceChildren(host);
    $('conversation').scrollTop = 0;
    $('openStudy').setAttribute('aria-current','page');
    body.append(text('p','path-muted','正在核对原文…','Checking sources…'));
    back.focus({preventScroll:true});
    try {
      const data = await api('study_path');
      if (!active(ticket)) return;
      path = data;
      const tabs = el('div','path-switch');
      tabs.setAttribute('role','group');
      tabs.setAttribute('aria-label',tr('复习方式','Study mode'));
      tabs.append(action('pathMap','知识路径','Study map',()=>show('pathMap')),
        action('pathPractice','练习与解法','Practice',()=>show('pathPractice')),
        action('pathHistory','历年回测','Past papers',()=>show('pathHistory')));
      body.before(el('h1','path-title',path.title),tabs);
      show('pathMap');
    } catch(e) {
      if (active(ticket)) fail(e,open);
    }
  }
  function show(mode) {
    serial++;
    clearSource();
    body.replaceChildren();
    host.querySelectorAll('.path-switch button').forEach(item=>item.setAttribute('aria-pressed',String(item.id===mode)));
    if (mode==='pathPractice') practice();
    else if (mode==='pathHistory') history();
    else map();
  }

  function pageSpecificNotes(items) {
    const shared = items.length && items.every(item => item.limitations?.includes(genericSourceNote));
    if (shared) body.append(el('p','path-muted path-shared-note',ui('课件解析内容尚未经过独立学术核查。')));
    return item => shared ? item.limitations.filter(line => line !== genericSourceNote) : item.limitations;
  }

  function map() {
    const total = path.documents.length + path.remaining_documents;
    const meta = tr(total+' 份资料 · '+path.pages+' 页',total+(total===1?' file':' files')+' · '+path.pages+(path.pages===1?' page':' pages'));
    body.append(el('div','path-meta',meta),text('p','path-muted',
      path.verified?'按步骤读，点文件名对照高亮原文。引文已定位，解法供自查。':'从课件的可读原文开始。本课未附专门编写的解法。',
      path.verified?'Open each source to check the highlighted wording. Worked examples are for self-study.':'Start with the original pages. This course has no matched worked example.'));
    const notes = pageSpecificNotes(path.nodes);
    const tree = el('ol','path-tree');
    const children = new Map();
    for (const node of path.nodes) {
      if (!children.has(node.parent)) children.set(node.parent,[]);
      children.get(node.parent).push(node);
    }
    const add = (list, parent, prefix) => {
      for (const [i,node] of (children.get(parent)||[]).entries()) {
        const row = el('li','path-node'), content = el('div');
        row.dataset.parent = node.parent;
        const number=prefix+(i+1);
        content.append(el('h3','',node.title));
        if (node.link.quote) content.append(el('blockquote','',node.link.quote));
        content.append(source(node.link));
        appendSourceNotes(content,notes(node));
        row.append(el('span','path-n',number),content);
        list.append(row);
        if(children.has(node.id)){
          const branch = el('ol','path-branch');
          branch.setAttribute('aria-label',node.title);
          content.append(branch);
          add(branch,node.id,number+'.');
        }
      }
    };
    add(tree,'','');
    body.append(tree);
    if (path.question) body.append(action('beginExercise','试做一道题','Try a question',()=>{
      show('pathPractice');
      $('pathPractice').focus();
    },'path-primary'));
    if (path.tasks.length) {
      const labels = {
        explain:tr('解释','Explain'),compare:tr('比较','Compare'),calculate:tr('计算','Calculate'),
        derive:tr('推导','Derive'),diagram:tr('作图','Sketch')
      };
      const list = el('details','path-detail');
      list.append(text('summary','','题型线索','Task words'));
      list.append(text('p','path-muted','按试卷和练习中出现这些词的页数统计，一页可能有多类。已检查 '+path.scanned+' 页。',
        'Pages with these words in papers and practice sets. Categories may overlap. Scanned '+path.scanned+' pages.'));
      for (const task of path.tasks) {
        const count = tr(task.pages+' 页',task.pages+' pp.');
        const row = el('div','path-material');
        row.append(el('b','',labels[task.kind]+' · '+count),source(task.link));
        list.append(row);
      }
      if (path.unscanned) list.append(text('p','path-muted','还有 '+path.unscanned+' 页未统计。',path.unscanned+' more pages were not scanned.'));
      body.append(list);
    }
    const all = el('details','path-detail');
    all.append(text('summary','','全部资料 · '+total,'Course files · '+total));
    for (const d of path.documents) {
      const row = el('div','path-material');
      row.append(el('b','',(materialNames[d.kind]||materialNames.unknown)+(d.year?' · '+d.year:'')),source(d.link));
      all.append(row);
    }
    if (path.remaining_documents) all.append(text('p','path-muted','另有 '+path.remaining_documents+' 份未展示。',path.remaining_documents+' more files are not shown.'));
    body.append(all);
  }

  function practice() {
    if (!path.question) {
      body.append(text('p','path-muted','没有足够的可读文本。请先检查原图。','No readable exercise text. Inspect the original page images.'));
      return;
    }
    const question = el('article','path-question');
    question.append(text('small','',path.verified?'自拟练习':'阅读练习',path.verified?'Practice example':'Reading exercise'),
      el('h2','',path.question));
    const buttons = el('div','path-actions');
    const draft = action('pathDraft','追加到草稿','Add to draft',()=>{
      appendStudyQuestion(path.question);
    },'path-plain');
    draft.disabled = pending;
    body.append(question,buttons);
    if (solved) {
      buttons.append(draft);
      return steps();
    }
    const reveal = action('pathReveal',path.verified?'展开解法':'查看自查标准',path.verified?'Show solution':'Show checklist',async()=>{
      reveal.disabled = true;
      const ticket=serial;
      try {
        const result=await api('study_solution',{exercise:path.exercise});
        if (!active(ticket)) return;
        solved=result;
        reveal.remove();steps();
        $('pathScore').focus({preventScroll:true});
      } catch(e) {
        if(active(ticket)) fail(e,()=>show('pathPractice'));
      }
    },'path-primary');
    buttons.append(reveal,draft);
    body.append(text('p','path-muted path-hint','先自己作答。点发送前，草稿只留在当前窗口。','Try the problem first. Your draft stays in this window until you send it.'));
  }

  function steps() {
    body.querySelector('.path-hint')?.remove();
    const sample = solved.origin==='study_example';
    const score=id(el('p','path-score'),'pathScore');
    score.setAttribute('role','status');score.tabIndex=-1;
    const status=()=>score.textContent=tr('本次自查 ','Self-check ')+checked.size+' / '+solved.steps.length;
    status();
    body.append(score,text('p','path-muted',sample?'按自己的作答打勾。下列解法是学习示例，不代表原卷评分标准。':'用下面的标准检查自己的阅读笔记。',
      sample?'Tick what your answer covers. This is a worked example for study. The checks are not official marks.':'Use the checklist to assess your reading notes.'));
    const notes = pageSpecificNotes(solved.steps);
    for (const [i,step] of solved.steps.entries()) {
      const row = el('article','path-step'), label=el('label'), box=el('input');
      box.type='checkbox';
      box.checked=checked.has(i);
      box.onchange=()=>{if(box.checked)checked.add(i);else checked.delete(i);status()};
      label.append(box,el('b','',step.criterion));
      const explanation=el('p');
      rich(explanation,step.text);
      row.append(label,explanation);
      if (step.link.quote) row.append(el('blockquote','',step.link.quote));
      row.append(source(step.link));
      appendSourceNotes(row,notes(step));
      body.append(row);
    }
  }
  function history() {
    const form=el('form','path-years');
    const year = id(el('input'),'pathYear');
    year.type='number';year.min=1900;year.max=2200;year.required=true;year.value=targetYear;
    const label = text('label','','目标考年','Target year');
    label.append(year);
    const lock = id(el('input'),'pathStrict');
    lock.type='checkbox';lock.checked=strict;
    const mode=el('label','path-mode');
    mode.append(lock,tr('仅用当时可得资料','Require known availability'));
    const submit=id(text('button','path-plain','重新计算','Recalculate'),'pathCompute');
    submit.type='submit';
    form.append(label,mode,submit);
    const results=el('section','path-results');
    const changed=()=>{
      serial++;
      targetYear=year.value;strict=lock.checked;edited=true;outlook=null;
      clearSource();
      results.replaceChildren(text('p','path-muted','条件已改变，请重新计算。','Settings changed. Recalculate to apply.'));
      submit.disabled=false;
    };
    year.oninput=lock.onchange=changed;
    async function calculate() {
      const ticket=++serial;
      strict=lock.checked;targetYear=year.valueAsNumber;edited=false;
      clearSource();submit.disabled=true;
      results.replaceChildren(text('p','path-muted','正在逐年回测…','Checking earlier years…'));
      try {
        const result=await api('study_outlook',{target_year:targetYear, history_mode:strict?'strict':'paper_year'});
        if (!active(ticket)) return;
        outlook=result;
        drawReport(results);
      } catch(e) {
        if(active(ticket)) {
          results.replaceChildren(el('p','path-error',e.message));
          if(e.status===409)report(e);
        }
      } finally {
        if(active(ticket))submit.disabled=false;
      }
    }
    form.onsubmit=e=>{e.preventDefault();calculate()};
    body.append(form,results);
    if(edited)changed();
    else if(outlook)drawReport(results);
    else calculate();
  }
  function paperLinks(refs) {
    const bar=el('div','path-papers');
    for(const ref of refs) {
      const b=source(ref);
      const label=[ref.year,ref.question_number?'Q'+ref.question_number:null,tr('第 '+ref.page+' 页','p. '+ref.page)].filter(Boolean).join(' · ');
      b.dataset.year=ref.year;
      b.setAttribute('aria-label',label+' · '+ref.filename);
      b.title=ref.filename+'\n'+label;
      b.replaceChildren(icon('doc'),el('span','',label));
      bar.append(b);
    }
    return bar;
  }
  function paperRanking(items,method,name,archive=false) {
    const group=el('section','path-ranking');
    group.dataset[archive?'training':'method']=method;
    group.append(el('h3','',name));
    for(const [i,item] of items.entries()) {
      const row=el('article','path-topic');
      const header=el('h4','',(i+1)+'. '+item.topic);
      row.append(header);
      if(!archive)row.append(el('p','path-muted',tr(item.year_count+' 个考年，'+item.question_count+' 道母题',
        item.year_count+(item.year_count===1?' year':' years')+' · '+item.question_count+(item.question_count===1?' parent question':' parent questions'))));
      row.append(paperLinks(item.sources));group.append(row);
    }
    return group;
  }
  function drawReport(section) {
    const {ranking,training_years:years,summary,folds,coverage,history_mode:mode}=outlook;
    const strictMode=mode==='strict';
    const info=text('p','path-muted',strictMode?
      '只用每个考年前已确认可用的材料。缺少日期时不纳入。':
      '按试卷年份回看，只统计早于目标考年的题目。资料在当年是否可用未经确认。结果用于安排复习，不能保证命中。',
      strictMode?'Only material known to be available before each exam year counts. Undated availability is excluded.':
      'This reconstruction uses earlier paper years. Availability at the time is unconfirmed. These are study priorities, not probabilities.');
    section.replaceChildren(info);
    if(!years.length||outlook.status!=='ranked') {
      section.append(text('p','path-unavailable',strictMode?'证据不足，无法按当时可用日期推荐。':'有明确考年和考点的证据不足，暂不推荐。可用知识路径和练习复习。',
        strictMode?'Too little dated evidence for a recommendation.':'No reliable set of dated, labelled questions. Use the study map and practice instead.'));
      if(!folds.length)return;
    }
    section.append(el('h2','',tr('复习重点','Study priorities')),
      el('p','path-muted',tr('考年 ','Years ')+years.join(' · ')+tr('。可定位考点的母题 ',' · Labelled parent questions ')+coverage.tagged_questions+' / '+coverage.parent_questions));
    if(years.length<3) section.append(text('p','path-caution','样本不足三年，排序容易随一份试卷改变。','Fewer than three years. A single paper could change this order.'));
    const policies=[['frequency',tr('历年频次','Frequency')],['recent',tr('近期加权','Recent years')]];
    if (ranking.frequency.length||ranking.recent.length) {
      section.append(text('p','path-muted','点考年和题号查看原卷。每个考点最多列出三个考年，每年一例。',
        'Open a year and question to read the paper. Each topic shows one example per year for up to three years.'));
      const ranks=el('div','path-rankings');
      for(const [key,name] of policies)ranks.append(paperRanking(ranking[key],key,name));
      section.append(ranks);
    }
    section.append(text('h2','','逐年留出检验','Year-by-year checks'));
    section.append(el('p','path-muted',tr('每次仅用更早的试卷选出至多 3 个考点。按标签匹配，可计分年份 ',
      'At most three topics per year using earlier papers. Exact label matches. Scored years ')+summary.scored+' / '+summary.attempted));
    if(summary.scored){
      const grid=el('div','path-metrics');
      for(const [key,name] of policies) {
        const row=el('div'),m=summary[key];
        row.append(el('h3','',name));
        for(const [title,val] of [
          [tr('命中 / 推荐','Hits / proposed'),m.hits+' / '+m.returned],
          [tr('命中 / 实际考点','Hits / observed'),m.hits+' / '+m.observed],
          [tr('漏掉 / 未考','Missed / absent'),m.missed+' / '+m.absent],
          [tr('各年覆盖率','Yearly recall'),m.recall_range.map(p=>Math.round(p*100)+'%').join('–')]]){
          const line=el('p');line.append(el('span','',title),el('b','',val));row.append(line);
        }
        grid.append(row);
      }
      section.append(grid);
    }else section.append(text('p','path-caution','没有可完整比较的年份，不计算命中率。','No complete comparison year. Hit rates are unavailable.'));
    section.append(text('p','path-muted','近期加权的权重每 3 年减半。覆盖率区间是已检验年份中的最低值和最高值。','Weights halve every three years. The range is the minimum and maximum observed yearly recall.'));
    if(outlook.earlier_folds_omitted) section.append(text('p','path-muted','仅展示最近 10 个可用年份。','Only the latest ten available years are shown.'));
    const labels={
      compared:tr('已计分','Scored'),partial_target:tr('当年资料不全','Partial evidence'),
      no_forecast:tr('未预测','No forecast'),no_target:tr('缺少原卷','No paper')
    };
    for(const f of [...folds].reverse()) {
      const row=el('details','path-detail path-fold');
      row.append(el('summary','',f.year+' · '+labels[f.status]));
      row.append(el('p','path-muted',tr('此前考年 ','Earlier years ')+(f.training_years.join(', ')||'—')));
      row.dataset.year=f.year;
      if(policies.some(([method])=>f[method].ranking.length)){
        row.append(text('h3','path-subhead','只看此前的试卷','Predictions from earlier papers'));
        const earlier=el('div','path-rankings');
        for(const [key,name] of policies) {
          const info=f[key];
          const group=paperRanking(info.ranking,key,name,true);
          for(const [words,list] of [[tr('命中','Hits'),info.hits],[tr('漏掉','Missed'),info.missed],[tr('未考','Absent'),info.absent],[tr('无法核对','Unresolved'),info.unresolved]]) {
            if(list.length)group.append(el('p','',words+' · '+list.join(' / ')));
          }
          earlier.append(group);
        }
        row.append(earlier);
      }
      const actual=el('section','path-observed');
      actual.dataset.observed='';
      actual.append(text('h3','path-subhead',f.year+' 年原卷中的考点','Topics in the '+f.year+' paper'));
      for(const [label,link] of Object.entries(f.by_label)) {
        const line=el('div','path-material');
        line.append(el('b','',label),paperLinks([link]));actual.append(line);
      }
      if(!f.observed.length) actual.append(text('p','path-muted','没有可核对的考点标签。','No verified topic labels.'));
      if(f.target_examples.length) {
        const originals=paperLinks(f.target_examples);
        originals.dataset.sitting='';
        actual.append(text('p','path-muted','当年原题示例','Sample question from that year'),originals);
      }
      row.append(actual);
      section.append(row);
    }
  }
  return {open, reset, controls, examples:() => examples.showModal()};
}
