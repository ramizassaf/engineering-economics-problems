/* New numbers for examples and problems on the website.
   Every .ee-item block carries data-id; its template comes from assets/bank/chNN.json,
   the same bank that produced the printed book. Needs ee-engine.js, marked and KaTeX. */
(function () {
  const here = document.currentScript.src.replace(/[^/]*$/, '');
  const banks = {};
  const LETTERS = ['أ', 'ب', 'ج', 'د', 'هـ'];

  function loadBank(ch) {
    if (!banks[ch]) {
      banks[ch] = fetch(here + 'bank/' + ch + '.json')
        .then((r) => (r.ok ? r.json() : []))
        .then((list) => Object.fromEntries(list.map((it) => [it.id, it])))
        .catch(() => ({}));
    }
    return banks[ch];
  }

  // Markdown with display math: math goes through KaTeX as MathML, the rest through marked.
  function md(text) {
    const math = [];
    const src = text.replace(/\$\$([\s\S]+?)\$\$/g, (m, tex) => {
      math.push('<div class="ee-math">' + katex.renderToString(tex.trim(), { displayMode: true, output: 'mathml', throwOnError: false }) + '</div>');
      return '\n\n@@MATH' + (math.length - 1) + '@@\n\n';
    });
    let html = marked.parse(src, { gfm: true });
    html = html.replace(/<p>@@MATH(\d+)@@<\/p>/g, (m, k) => math[Number(k)]);
    return html;
  }

  function statement(it, env) {
    let s = EE.render(it.text.trim(), env);
    if (it.kind === 'mcq') s += '\n\n' + it.options.map((o, k) => LETTERS[k] + ') ' + EE.render(o, env)).join('\\\n');
    return s;
  }

  // English text for the English button: the same template, so the same numbers.
  function statementEn(it, env) {
    if (!it.text_en) return '';
    let s = EE.render(it.text_en.trim(), env);
    if (it.kind === 'mcq') s += '\n\n' + it.options_en.map((o, k) => 'ABCDE'[k] + ') ' + EE.render(o, env)).join('\\\n');
    return s;
  }

  function enBlock(head, body) {
    return body ? '<div class="ee-en" lang="en" dir="ltr">' + md(head + body) + '</div>' : '';
  }

  function solution(it, env) {
    const s = EE.render(it.solution.trim(), env);
    const sep = /^(```|\$\$|\||- )/.test(s) ? '\n\n' : ' ';
    return it.kind === 'mcq' ? 'الجواب (' + LETTERS[it.correct] + ').' + sep + s : s;
  }

  function figure(it, env) {
    if (!it.diagram) return '';
    return '<div class="ee-fig">' + EE.diagramSvg(it.diagram, env) + '</div>';
  }

  // A follow-up problem ("for the previous problem ...") does not repeat its
  // numbers, so it must use the numbers of the problem it follows. The items of
  // one chain are drawn together: each takes the inputs already drawn for the
  // items before it, and every box in the chain shows the new numbers.
  const shows = {};   // id -> function(env or null) that redraws that box

  function chainOf(bank, id) {
    let root = id;
    while (bank[root] && bank[root].follows && bank[bank[root].follows]) root = bank[root].follows;
    const out = [root];
    for (let k = 0; k < out.length; k++) {
      Object.values(bank).forEach((x) => { if (x.follows === out[k]) out.push(x.id); });
    }
    return out.map((x) => bank[x]);
  }

  function drawChain(chain) {
    const acc = {};
    const envs = {};
    for (const m of chain) {
      const vals = EE.draw(m, Math.random);
      for (const k of Object.keys(m.vars || {})) if (k in acc) vals[k] = acc[k];
      const env = EE.compute(m, vals);
      if (!Object.values(env).every((v) => typeof v !== 'number' || Number.isFinite(v))) throw new Error('bad');
      for (const k of Object.keys(m.vars || {}).concat(Object.keys(m.random || {}))) acc[k] = env[k];
      envs[m.id] = env;
    }
    return envs;
  }

  // it is the bank entry when the item has random numbers, otherwise null.
  function build(box, it, bank) {
    const original = box.innerHTML;
    const kind = box.dataset.kind;
    const label = box.dataset.label;
    const bar = document.createElement('div');
    bar.className = 'ee-bar';
    const body = document.createElement('div');
    body.className = 'ee-body';
    body.innerHTML = original;
    box.innerHTML = '';
    box.append(bar, body);

    if (body.querySelector('.ee-en')) {
      const bEn = button('English', 'ee-en-btn');
      bEn.setAttribute('aria-pressed', 'false');
      bEn.title = 'Show the question in English';
      bEn.addEventListener('click', () => {
        const on = box.classList.toggle('ee-show-en');
        bEn.setAttribute('aria-pressed', String(on));
      });
      bar.append(bEn);
    }
    if (!it) return;
    const bNew = button('أرقام جديدة', 'ee-new');
    const bOrig = button('الأرقام الأصلية', 'ee-orig');
    bOrig.hidden = true;
    bar.prepend(bNew, bOrig);

    function show(env) {
      if (!env) {
        body.innerHTML = original;
        body.classList.remove('ee-random');
        bOrig.hidden = true;
        return;
      }
      let html;
      if (kind === 'example') {
        const title = it.title ? ': ' + EE.render(it.title.trim(), env) : '';
        const titleEn = it.title_en ? ': ' + EE.render(it.title_en.trim(), env) : '';
        html = md('**مثال ' + label + title + '**\n\n' + statement(it, env)) + figure(it, env) +
               enBlock('**Example ' + label + titleEn + '**\n\n', statementEn(it, env)) +
               '<details class="ee-sol"><summary>إظهار الحل</summary>' + md(solution(it, env)) + '</details>';
      } else {
        html = md('<span class="ee-pnum">' + label + '</span> ' + statement(it, env)) + figure(it, env) +
               enBlock('**' + label + '** ', statementEn(it, env)) +
               '<details class="ee-sol"><summary>إظهار الحل</summary>' + md(solution(it, env)) + '</details>';
      }
      body.innerHTML = html;
      fixMinus(body);
      body.classList.add('ee-random');
      bOrig.hidden = false;
    }
    shows[it.id] = show;

    bNew.addEventListener('click', () => {
      // A draw with no valid answer (a rate with no root, a value that is not
      // finite) is thrown away and drawn again. After 20 failures, nothing changes.
      const chain = chainOf(bank, it.id);
      let envs = null;
      for (let tries = 0; tries < 20 && !envs; tries++) {
        try { envs = drawChain(chain); } catch (err) { /* draw again */ }
      }
      if (!envs) return;
      chain.forEach((m) => { if (shows[m.id]) shows[m.id](envs[m.id]); });
    });
    bOrig.addEventListener('click', () => {
      chainOf(bank, it.id).forEach((m) => { if (shows[m.id]) shows[m.id](null); });
    });
  }

  // In right-to-left text a leading minus sign shows on the wrong side of its
  // number. A left-to-right mark before the sign keeps it in place.
  // The static pages get the same fix from tex/minus-ltr.lua.
  function fixMinus(root) {
    const walk = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    const nodes = [];
    for (let n = walk.nextNode(); n; n = walk.nextNode()) {
      if (/-\d/.test(n.data) && !n.parentElement.closest('math, pre, code, .ee-math, svg')) nodes.push(n);
    }
    nodes.forEach((n) => {
      n.data = n.data.replace(/(^|[^\w\u200E])-(?=\d)/g, '$1\u200E-');
    });
  }

  function button(text, cls) {
    const b = document.createElement('button');
    b.type = 'button';
    b.className = 'ee-btn ' + cls;
    b.textContent = text;
    return b;
  }

  document.addEventListener('ee-ready', () => {
    document.querySelectorAll('.ee-item[data-id]').forEach(async (box) => {
      const ch = 'ch' + box.dataset.id.slice(1, 3);
      const bank = await loadBank(ch);
      const it = bank[box.dataset.id] || null;
      if (it || box.querySelector('.ee-en')) build(box, it, bank);
    });
  });
})();
