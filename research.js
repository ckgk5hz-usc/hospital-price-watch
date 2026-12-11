// research.html: the shelf's search, type, publisher, theme and sort controls (24 cards at a time, state kept in the address),
// and the Cite buttons on every card (copy a plain citation).
(function(){
  var L = document.getElementById('shelf');
  if (L) {
    var grid = L.querySelector('.lib-grid'), cards = [].slice.call(grid.children), q = L.querySelector('.lib-q input');
    var pub = L.querySelector('.lib-pub'), th = L.querySelector('.lib-th'), sort = L.querySelector('.lib-sort');
    var tabs = [].slice.call(L.querySelectorAll('.tt')), more = L.querySelector('.lib-more'), count = L.querySelector('.lib-count');
    var P = new URLSearchParams(location.search), type = P.get('type') || '', limit = 24, timer;
    if (P.get('q')) q.value = P.get('q'); if (P.get('pub')) pub.value = P.get('pub'); if (P.get('theme')) th.value = P.get('theme'); if (P.get('sort')) sort.value = P.get('sort');
    function apply(keep){
      if (!keep) limit = 24;
      var words = q.value.toLowerCase().split(/\s+/).filter(Boolean), m = 0, s = 0;
      var order = cards.slice().sort(sort.value === 'pub'
        ? function(a, b){ return a.dataset.pub.localeCompare(b.dataset.pub) || (a.dataset.date < b.dataset.date ? 1 : -1); }
        : function(a, b){ return a.dataset.date < b.dataset.date ? 1 : a.dataset.date > b.dataset.date ? -1 : 0; });
      order.forEach(function(c){
        var ok = (!type || c.dataset.type === type) && (!pub.value || c.dataset.pub === pub.value) &&
                 (!th.value || (' ' + c.dataset.themes + ' ').indexOf(' ' + th.value + ' ') > -1) && words.every(function(w){ return c.dataset.q.indexOf(w) > -1; });
        if (ok) m++;
        c.hidden = !(ok && m <= limit); if (!c.hidden) s++;
        grid.appendChild(c);
      });
      tabs.forEach(function(t){ var on = t.dataset.type === type; t.classList.toggle('on', on); t.setAttribute('aria-pressed', on); });
      count.textContent = m ? (s < m ? 'Showing ' + s + ' of ' + m : m + (m === 1 ? ' item' : ' items')) : '';
      L.querySelector('.lib-empty').hidden = m > 0;
      more.hidden = m <= limit; more.textContent = 'Show more (' + (m - s) + ' more)';
      var u = new URLSearchParams(); if (q.value) u.set('q', q.value); if (type) u.set('type', type); if (pub.value) u.set('pub', pub.value); if (th.value) u.set('theme', th.value); if (sort.value !== 'new') u.set('sort', sort.value);
      history.replaceState(null, '', location.pathname + (u.toString() ? '?' + u : '') + location.hash);
    }
    tabs.forEach(function(t){ t.addEventListener('click', function(){ type = t.dataset.type; apply(); }); });
    [pub, th, sort].forEach(function(e){ e.addEventListener('change', function(){ apply(); }); });
    q.addEventListener('input', function(){ clearTimeout(timer); timer = setTimeout(apply, 150); });
    more.addEventListener('click', function(){ limit += 24; apply(true); });
    apply();
  }
  var toast = document.querySelector('.toast'), tt;
  function say(t){ if (!toast) return; toast.textContent = t; toast.hidden = false; clearTimeout(tt); tt = setTimeout(function(){ toast.hidden = true; }, 2200); }
  document.addEventListener('click', function(e){
    var b = e.target.closest && e.target.closest('.rc-cite'); if (!b) return;
    var t = b.dataset.cite;
    function done(){ b.textContent = 'Copied'; say('Citation copied'); setTimeout(function(){ b.textContent = 'Cite'; }, 1800); }
    if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(t).then(done, function(){ window.prompt('Copy this citation', t); });
    else window.prompt('Copy this citation', t);
  });
})();
