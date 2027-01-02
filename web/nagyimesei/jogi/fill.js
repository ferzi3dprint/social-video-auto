/* kitölti a [data-c="mező"] elemeket a CEG adataival; a hiányzókat kiemeli */
(function(){ const C = window.CEG || {};
  document.querySelectorAll('[data-c]').forEach(el => { const v = C[el.dataset.c] ?? '';
    if (!v){ const row = el.closest('[data-opt]'); if (row) { row.hidden = true; const prev = row.previousElementSibling; if (prev && prev.hasAttribute('data-opt')) prev.hidden = true; return; } }
    el.textContent = v; if (/^\[.*\]$/.test(v)) { const m = document.createElement('mark'); m.className = 'miss'; m.textContent = v; el.textContent = ''; el.appendChild(m); } });
  document.querySelectorAll('[data-mail]').forEach(el => { const v = C.email || ''; if (/^\[/.test(v)) return; const a = document.createElement('a'); a.href = 'mailto:' + v; a.textContent = v; el.textContent = ''; el.appendChild(a); });
})();
