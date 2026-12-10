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

  // every .feed (news on news.html, research on research.html): scope, state, theme, sub-topic, type. The one marked data-url keeps its filters in the address.
  [].forEach.call(document.querySelectorAll('.feed'), function(F){
    var useUrl = F.hasAttribute('data-url'), p = new URLSearchParams(useUrl ? location.search : '');
    var scope = 'all', stateSel = F.querySelector('.f-state'), pick = F.querySelector('.state-pick'), kindSel = F.querySelector('.f-kind');
    var subSel = F.querySelector('.f-sub'), subPick = F.querySelector('.f-subpick'), ntBtns = [].slice.call(F.querySelectorAll('.news-themes .nt')), theme = p.get('theme') || '';
    var rows = [].slice.call(F.querySelectorAll('.f-list > li')), segs = [].slice.call(F.querySelectorAll('.seg .opt'));
    if (['all','national','california','state'].indexOf(p.get('scope'))>-1) scope = p.get('scope');
    if (p.get('type')) kindSel.value = p.get('type');
    if (p.get('state')) stateSel.value = p.get('state');
    if (p.get('sub')) subSel.value = theme + '/' + p.get('sub');
    function apply(){
      var shown = 0, st = stateSel.value, sb = subSel.value;
      [].forEach.call(subSel.options, function(o){ if (o.dataset.parent) o.hidden = o.dataset.parent !== theme; });
      if (sb && sb.split('/')[0] !== theme) { subSel.value = ''; sb = ''; }
      subPick.hidden = !theme || theme === 'policy';
      ntBtns.forEach(function(b){ var on = b.dataset.nt === theme; b.classList.toggle('on', on); b.setAttribute('aria-pressed', on); });
      var want = sb || theme;
      rows.forEach(function(r){
        var okT = !want || (' '+r.dataset.themes+' ').indexOf(' '+want+' ')>-1;
        var ok = (scope==='all' || r.dataset.scope===scope) && (scope!=='state' || !st || r.dataset.state===st) && okT && (!kindSel.value || r.dataset.kind===kindSel.value);
        r.hidden = !ok; if (ok) shown++;
      });
      pick.hidden = scope!=='state';
      segs.forEach(function(b){ b.setAttribute('aria-pressed', b.dataset.scope===scope); });
      F.querySelector('.f-empty').hidden = shown>0;
      if (!useUrl) return;
      var q = new URLSearchParams(); if (scope!=='all') q.set('scope',scope); if (kindSel.value) q.set('type',kindSel.value); if (scope==='state' && st) q.set('state',st); if (theme) q.set('theme',theme); if (sb) q.set('sub', sb.split('/')[1]);
      history.replaceState(null,'',location.pathname+(q.toString()?'?'+q:'')+location.hash);
    }
    segs.forEach(function(b){ b.addEventListener('click', function(){ scope = b.dataset.scope; apply(); }); });
    stateSel.addEventListener('change', apply); kindSel.addEventListener('change', apply); subSel.addEventListener('change', apply);
    ntBtns.forEach(function(b){ b.addEventListener('click', function(){ theme = b.dataset.nt; subSel.value = ''; apply(); }); });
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
