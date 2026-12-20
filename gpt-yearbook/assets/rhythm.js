;(() => {
  document.querySelectorAll('.rh-sheet').forEach(sheet => {
    const grid = sheet.querySelector('.rh-grid');
    const buttons = [...grid.querySelectorAll('[data-rh]')].sort((a,b) => a.dataset.rh - b.dataset.rh);
    let current = grid.querySelector('[aria-pressed=true]');
    const select = button => {
      if (!button || button === current || !button.hasAttribute('data-rh')) return;
      current.tabIndex = -1;
      current.setAttribute('aria-pressed','false');
      current = button;
      button.tabIndex = 0;
      button.setAttribute('aria-pressed','true');
      sheet.querySelector('.rh-detail b').textContent = button.dataset.at;
      sheet.querySelector('.rh-detail span').textContent = button.dataset.detail;
    };
    grid.addEventListener('click', e => select(e.target));
    grid.addEventListener('focusin', e => select(e.target));
    grid.addEventListener('pointermove', e => {
      const el = document.elementFromPoint(e.clientX, e.clientY);
      if (el && grid.contains(el)) select(el);
    });
    grid.addEventListener('keydown', e => {
      const i = Number(e.target.dataset.rh);
      const step = {ArrowUp:-24,ArrowDown:24,ArrowLeft:-1,ArrowRight:1,Home:-(i%24),End:23-i%24}[e.key];
      if (step === undefined || e.altKey || e.metaKey || e.ctrlKey) return;
      e.preventDefault();
      buttons[i+step]?.focus();
    });
    if (!('IntersectionObserver' in window)) return;
    const io = new IntersectionObserver(entries => {
      if (!entries.some(entry => entry.isIntersecting)) return;
      io.disconnect();
      if (document.documentElement.matches('.still,[data-motion=still],[data-motion=calm]') ||
          matchMedia('(prefers-reduced-motion: reduce)').matches) return;
      for (const b of buttons) {
        b.animate?.([{opacity:.12,transform:'scale(.6)'},{opacity:1,transform:'scale(1)'}],
          {duration:380,delay:parseFloat(b.style.getPropertyValue('--rh-delay')),fill:'backwards',
           easing:'cubic-bezier(.19,1,.22,1)'});
      }
    }, {threshold:.12});
    io.observe(grid);
  });
})();
