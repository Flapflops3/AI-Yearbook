;(() => {
  const quiet=()=>document.documentElement.matches('.still,[data-motion=calm],[data-motion=still]') ||
    matchMedia('(prefers-reduced-motion: reduce)').matches;
  for(const sheet of document.querySelectorAll('.fp-sheet')){
    const rows=[...sheet.querySelectorAll('[data-path-project]')];
    const title=sheet.querySelector('.fp-project strong'),period=sheet.querySelector('.fp-project span');
    const figures=[...sheet.querySelectorAll('[data-fp]')];
    let active=rows.find(r=>r.getAttribute('aria-pressed')==='true');
    function select(row){
      if(row===active)return;
      active.tabIndex=-1;
      active.setAttribute('aria-pressed','false');
      row.tabIndex=0;
      row.setAttribute('aria-pressed','true');
      active=row;
      title.textContent=row.querySelector('.fp-label').textContent;
      period.textContent=row.dataset.dates;
      for(const el of figures)el.textContent=row.dataset[el.dataset.fp];
      if(quiet())return;
      [title,period,...figures].forEach((el,i)=>{
        el.getAnimations().forEach(a=>a.cancel());
        el.animate?.([{opacity:.2,transform:'translateY(10px)'},{opacity:1,transform:'none'}],
          {duration:410,delay:i*36,easing:'cubic-bezier(.19,1,.22,1)',fill:'backwards'});
      });
    }
    rows.forEach((row,i)=>{
      row.addEventListener('click',()=>select(row));
      row.addEventListener('keydown',e=>{
        if(e.altKey||e.ctrlKey||e.metaKey)return;
        const to={ArrowUp:i-1,ArrowDown:i+1,Home:0,End:rows.length-1}[e.key];
        if(to===undefined)return;
        e.preventDefault();
        const next=rows[Math.max(0,Math.min(rows.length-1,to))];
        select(next);next.focus();
      });
    });
    if(!('IntersectionObserver' in window))continue;
    const io=new IntersectionObserver(entries=>{
      for(const entry of entries){
        if(!entry.isIntersecting)continue;
        const row=entry.target;
        io.unobserve(row);
        if(quiet())continue;
        const i=rows.indexOf(row);
        row.querySelector('.fp-track').animate?.([
          {clipPath:'inset(0 100% 0 0)'},{clipPath:'inset(0 0 0 0)'}],
          {duration:780,delay:Math.min(275,i*26),easing:'cubic-bezier(.26,.8,.23,1)',fill:'backwards'});
      }
    },{threshold:.12});
    rows.forEach(row=>io.observe(row));
  }
})();
