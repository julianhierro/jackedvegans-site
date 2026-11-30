(() => {
  const root = document.querySelector('#content, main, .site-content') || document.body;
  const vis = el => { const r = el.getBoundingClientRect(); const s = getComputedStyle(el); return s.display!=='none' && s.visibility!=='hidden' && (r.width>0||r.height>0); };
  const out = [];
  const walk = el => {
    if (!vis(el)) return;
    const t = el.tagName;
    if (/^(SCRIPT|STYLE|NOSCRIPT|HEADER|FOOTER|NAV)$/.test(t)) return;
    if (el.closest('header,footer,.elementor-location-header,.elementor-location-footer')) return;
    if (/^H[1-6]$/.test(t)) { out.push({k:t, x:el.innerText.trim()}); return; }
    if (t==='IMG') { out.push({k:'img', src: el.currentSrc||el.dataset.src||el.src, alt: el.alt, w: el.naturalWidth}); return; }
    if (t==='A' && (el.className.includes('button') || el.className.includes('btn'))) { out.push({k:'btn', x: el.innerText.trim(), href: el.href}); return; }
    if (t==='FORM') { out.push({k:'form', action: el.action, html: el.outerHTML.slice(0,600)}); return; }
    if (t==='IFRAME') { out.push({k:'iframe', src: el.src}); return; }
    if (/^(P|LI|BLOCKQUOTE)$/.test(t)) { const x = el.innerText.trim(); if (x) out.push({k:t, x, links:[...el.querySelectorAll('a')].map(a=>a.href)}); el.querySelectorAll('img').forEach(i=>out.push({k:'img',src:i.currentSrc||i.src,alt:i.alt})); return; }
    if (el.children.length===0) { const x = el.innerText?.trim(); if (x) out.push({k:'txt', x}); return; }
    [...el.children].forEach(walk);
  };
  walk(root);
  return out;
})()
