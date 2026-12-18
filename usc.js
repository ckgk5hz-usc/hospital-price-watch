(function(){
  // A small note on hover or keyboard focus for links that leave this site for a USC website (usc.edu).
  var USC = /^https?:\/\/([a-z0-9-]+\.)*usc\.edu(\/|$)/i;
  var tip = document.createElement('div');
  tip.id = 'usc-tip'; tip.className = 'usc-tip'; tip.setAttribute('role', 'tooltip');
  tip.textContent = 'Opens a USC website';
  document.body.appendChild(tip);
  function link(e){ var a = e.target.closest && e.target.closest('a[href]'); return a && USC.test(a.href) ? a : null; }
  function show(a){
    tip.classList.add('on');
    var r = a.getBoundingClientRect(), w = tip.offsetWidth, h = tip.offsetHeight;
    var x = Math.max(8, Math.min(r.left, window.innerWidth - w - 8));
    var y = r.bottom + 6 + h > window.innerHeight ? r.top - h - 6 : r.bottom + 6;
    tip.style.left = x + 'px'; tip.style.top = y + 'px';
    a.setAttribute('aria-describedby', 'usc-tip');
  }
  function hide(){ tip.classList.remove('on'); }
  document.addEventListener('mouseover', function(e){ var a = link(e); if (a) show(a); });
  document.addEventListener('mouseout', function(e){ if (link(e)) hide(); });
  document.addEventListener('focusin', function(e){ var a = link(e); if (a) show(a); else hide(); });
  document.addEventListener('focusout', hide);
  window.addEventListener('scroll', hide, {passive: true});
})();
