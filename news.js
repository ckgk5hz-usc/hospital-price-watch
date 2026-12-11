(function(){
  var root = document.documentElement; root.classList.add('js');
  var tabs = [].slice.call(document.querySelectorAll('.tab')), panels = [].slice.call(document.querySelectorAll('.panel'));
  function showTab(id){
    if (!panels.some(function(p){ return p.id===id; })) id = 'news';
    panels.forEach(function(p){ p.hidden = p.id!==id; });
    tabs.forEach(function(t){ t.setAttribute('aria-selected', t.dataset.tab===id); });
  }
  function fromHash(){ if (panels.length) showTab((location.hash||'#news').slice(1)); }
  window.addEventListener('hashchange', fromHash); fromHash();
  tabs.forEach(function(t){ t.addEventListener('click', function(e){ e.preventDefault(); history.replaceState(null,'','#'+t.dataset.tab); showTab(t.dataset.tab); }); });

  // every .feed (the news Coverage tab; the research page has its own script): scope, state, theme, sub-topic, type, outlet.
  // The one marked data-url keeps its filters in the address. Newsroom layout: stories under day headings, 40 at a time.
  [].forEach.call(document.querySelectorAll('.feed'), function(F){
    var useUrl = F.hasAttribute('data-url'), p = new URLSearchParams(useUrl ? location.search : '');
    var scope = 'all', stateSel = F.querySelector('.f-state'), pick = F.querySelector('.state-pick'), kindSel = F.querySelector('.f-kind');
    var subSel = F.querySelector('.f-sub'), subPick = F.querySelector('.f-subpick'), ntBtns = [].slice.call(F.querySelectorAll('.news-themes .nt')), theme = p.get('theme') || '';
    var rows = [].slice.call(F.querySelectorAll('.f-list > li, .stories > li')), segs = [].slice.call(F.querySelectorAll('.seg .opt'));
    var days = [].slice.call(F.querySelectorAll('.day')), more = F.querySelector('.nr-more'), shownEl = F.querySelector('.nr-shown');
    var wk = [].slice.call(F.querySelectorAll('.wk')), ol = [].slice.call(F.querySelectorAll('.ol')), outlet = p.get('outlet') || '', limit = 40;
    var has = function(list, v, sep){ return (sep + list + sep).indexOf(sep + v + sep) > -1; };
    if (['all','national','california','state'].indexOf(p.get('scope'))>-1) scope = p.get('scope');
    if (p.get('type')) kindSel.value = p.get('type');
    if (p.get('state')) stateSel.value = p.get('state');
    if (p.get('sub')) subSel.value = theme + '/' + p.get('sub');
    function apply(keepLimit){
      if (!keepLimit) limit = 40;
      var shown = 0, match = 0, st = stateSel.value, sb = subSel.value;
      [].forEach.call(subSel.options, function(o){ if (o.dataset.parent) o.hidden = o.dataset.parent !== theme; });
      if (sb && sb.split('/')[0] !== theme) { subSel.value = ''; sb = ''; }
      subPick.hidden = !theme || theme === 'policy';
      ntBtns.concat(wk).forEach(function(b){ var on = b.dataset.nt === theme; b.classList.toggle('on', on); b.setAttribute('aria-pressed', on); });
      ol.forEach(function(b){ var on = b.dataset.outlet === outlet; b.classList.toggle('on', on); b.setAttribute('aria-pressed', on); });
      var want = sb || theme;
      rows.forEach(function(r){
        var ok = (!want || has(r.dataset.themes, want, ' ')) && (scope==='all' || has(r.dataset.scope, scope, ' ')) &&
                 (scope!=='state' || !st || has(r.dataset.state, st, '|')) && (!kindSel.value || has(r.dataset.kind, kindSel.value, ' ')) &&
                 (!outlet || !r.dataset.outlets || has(r.dataset.outlets, outlet, '|'));
        if (ok) match++;
        var vis = ok && (!days.length || match <= limit);
        r.hidden = !vis; if (vis) shown++;
      });
      days.forEach(function(d){ d.hidden = !d.querySelector('.stories > li:not([hidden])'); });
      if (more) { more.hidden = match <= limit; more.textContent = 'Show more stories (' + (match - shown) + ' more)'; }
      if (shownEl) shownEl.textContent = match ? (shown < match ? 'Showing the newest ' + shown + ' of ' + match + ' stories' : match + (match === 1 ? ' story' : ' stories')) : '';
      pick.hidden = scope!=='state';
      segs.forEach(function(b){ b.setAttribute('aria-pressed', b.dataset.scope===scope); });
      F.querySelector('.f-empty').hidden = match>0;
      if (!useUrl) return;
      var q = new URLSearchParams(); if (scope!=='all') q.set('scope',scope); if (kindSel.value) q.set('type',kindSel.value); if (scope==='state' && st) q.set('state',st); if (theme) q.set('theme',theme); if (sb) q.set('sub', sb.split('/')[1]); if (outlet) q.set('outlet', outlet);
      history.replaceState(null,'',location.pathname+(q.toString()?'?'+q:'')+location.hash);
    }
    segs.forEach(function(b){ b.addEventListener('click', function(){ scope = b.dataset.scope; apply(); }); });
    stateSel.addEventListener('change', function(){ apply(); }); kindSel.addEventListener('change', function(){ apply(); }); subSel.addEventListener('change', function(){ apply(); });
    ntBtns.concat(wk).forEach(function(b){ b.addEventListener('click', function(){ theme = (b.classList.contains('wk') && theme === b.dataset.nt) ? '' : b.dataset.nt; subSel.value = ''; apply(); }); });
    ol.forEach(function(b){ b.addEventListener('click', function(){ outlet = b.dataset.outlet; apply(); }); });
    if (more) more.addEventListener('click', function(){ limit += 40; apply(true); });
    apply();
  });

  // Premium watch: California / other states / national
  (function(){
    var rowsP = [].slice.call(document.querySelectorAll('#prem-list > li')); if (!rowsP.length) return;
    var sc = 'california', sel = document.getElementById('pstate-select'), pk = sel.parentNode, btns = [].slice.call(document.querySelectorAll('[data-pscope]'));
    function ap(){
      var n = 0, st = sel.value;
      rowsP.forEach(function(r){ var ok = r.dataset.scope===sc && (sc!=='state' || !st || r.dataset.state===st); r.hidden = !ok; if (ok) n++; });
      pk.hidden = sc!=='state'; btns.forEach(function(b){ b.setAttribute('aria-pressed', b.dataset.pscope===sc); });
      document.getElementById('prem-empty').hidden = n>0;
    }
    btns.forEach(function(b){ b.addEventListener('click', function(){ sc = b.dataset.pscope; ap(); }); });
    sel.addEventListener('change', ap); ap();
  })();
})();
