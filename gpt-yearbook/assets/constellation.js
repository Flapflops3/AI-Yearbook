;(() => {
  const root = document.documentElement, cover = document.querySelector('.cover');
  const year = cover?.querySelector('.year');
  if (!year || !window.ResizeObserver || !window.IntersectionObserver) return;
  const canvas = document.createElement('canvas'), ctx = canvas.getContext('2d');
  if (!ctx) return;
  canvas.setAttribute('aria-hidden', 'true');
  canvas.className = 'constellation';
  canvas.style.cssText = 'position:absolute;inset:0;width:100%;height:100%;z-index:2;pointer-events:none';
  const style = document.createElement('style');
  style.textContent = '@media print{.constellation{display:none!important}}';
  document.head.append(style);
  cover.append(canvas);

  const clamp = x => Math.max(0, Math.min(x, 1));
  const smooth = x => (x = clamp(x), x*x*(3-2*x));
  const print = matchMedia('print'), reduce = matchMedia('(prefers-reduced-motion: reduce)');
  let visible = false, ready = false, dirty = true, frame = 0, wait = 0;
  let birth = 0, prev = 0, W, H, cx, cy, radius, step, grains = [], palette = [];
  let mx = -1e4, my = -1e4, touched = 0, scroll = 0;
  function allowed() {
    return ready && visible && !document.hidden && !print.matches && !reduce.matches &&
      !root.classList.contains('still') && !['calm','still'].includes(root.dataset.motion);
  }

  // Layout coordinates omit any in-progress WAAPI fly-in transforms on the digits.
  function position(node) {
    let x = 0, y = 0;
    for (; node && node !== cover; node = node.offsetParent) {
      x += node.offsetLeft; y += node.offsetTop;
    }
    return [x, y];
  }
  function sample() {
    W = cover.clientWidth; H = cover.clientHeight;
    if (!W || !H) return;
    dirty = false;
    const dpr = Math.min(devicePixelRatio, 1.65, Math.sqrt(3400000 / (W * H)));
    canvas.width = Math.round(W*dpr); canvas.height = Math.round(H*dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    const style = getComputedStyle(cover);
    palette = ['--red','--a','--b','--c','--ink'].map(k => style.getPropertyValue(k).trim() || '#ddd');
    const [ox, oy] = position(year), h = year.offsetHeight, w = year.offsetWidth;
    cx = ox + w/2; cy = oy + h/2; radius = Math.max(46, Math.min(145,h*.48));
    const mask = document.createElement('canvas'), pad = Math.ceil(.24*h);
    mask.width = w + pad*2; mask.height = h + pad*2;
    const m = mask.getContext('2d', {willReadFrequently:true});
    const digits = year.querySelectorAll('span');
    for (const digit of digits.length ? digits : [year]) {
      const s = getComputedStyle(digit), [x,y] = position(digit);
      m.font = [s.fontStyle,s.fontWeight,s.fontSize,s.fontFamily].join(' ');
      const metrics = m.measureText(digit.textContent);
      const baseline = (digit.offsetHeight + metrics.fontBoundingBoxAscent - metrics.fontBoundingBoxDescent)/2;
      m.fillText(digit.textContent, x-ox+pad, y-oy+pad+(baseline || .81*h));
    }
    const stride = mask.width, pixels = m.getImageData(0,0,stride,mask.height).data;
    let seed = 9137;
    const rand = () => (seed = Math.imul(seed,1664525)+1013904223>>>0)/4294967296;
    step = Math.max(1.7, Math.sqrt(w*h / (W < 680 ? 8400 : 13500)));
    grains = [];
    const side = Math.round(step*1.25)*4;
    for (let iy = step*2; iy < mask.height-step*2; iy += step) {
      for (let ix = step*2; ix < stride-step*2; ix += step) {
        const dx = Math.floor(ix + rand()*step*.85), dy = Math.floor(iy + rand()*step*.85);
        const k = (dy*stride+dx)*4+3;
        if (pixels[k]<100) continue;
        const edge = Math.min(pixels[k-side], pixels[k+side], pixels[k-stride*side], pixels[k+stride*side]) < 100;
        if (!edge && rand() > .26) continue;
        const x = ox + dx-pad, y = oy + dy-pad, r = rand();
        grains.push({
          x,y, edge, dx:0,dy:0,vx:0,vy:0, px:x,py:y,
          angle:Math.atan2(y-cy,x-cx) + r*3.7,
          phase:rand()*6.28, distance:(.42+rand()*.58)*Math.max(W,H),
          delay:.19*(x-ox)/w + .27*r, size:.55+rand()*1.1,
          color:palette[Math.floor(rand()*palette.length)], band:rand()
        });
      }
    }
    measureScroll();
  }
  function measureScroll() {
    scroll = clamp(-cover.getBoundingClientRect().top / (H || 1));
  }
  function loop(now) {
    frame = 0;
    if (!allowed()) return;
    if (dirty) sample();
    if (!W || !H || !grains.length) return;
    if (!birth) birth = now;
    const age = (now-birth)/1000, dt = Math.min(2,(now-prev)/16.67);
    prev = now;
    const near = now-touched < 230 && Math.abs(my-cy) < year.offsetHeight/2 + radius;
    const exit = smooth(scroll*1.32), quiet = age>2.05 && !near && now-touched>1100;
    const center = W*(.5 + .36*Math.sin(age*.98-1));
    ctx.clearRect(0,0,W,H);
    for (const p of grains) {
      if (quiet && exit===0 && !p.edge) continue;
      const u = clamp((age-p.delay)/1.15), t = (1-u)**2.6, a = p.angle - t*3.85;
      let x = p.x + t*p.distance*Math.cos(a), y = p.y + t*p.distance*.68*Math.sin(a);
      const swirl = Math.sin(p.phase+age*2.2);
      let alpha = smooth(u*5)*(.58+.25*swirl)*(1-smooth((age-p.delay-1.03)/.44));
      const shimmer = Math.max(0,1-Math.abs(p.x-center)/(W*.145))**2;
      if (p.edge) {
        const drift = (.85+.85*swirl)*(1+shimmer)*smooth(u);
        x += drift*Math.cos(p.phase); y += drift*Math.sin(p.phase);
        alpha += (.09+shimmer*.8) * (swirl*.5+.5)**3 * smooth(u);
      }
      if (exit>0) {
        const f = smooth(exit*1.5-p.band*.46);
        const rx = (p.x-cx)*1.4/W;
        x += f*(W*.5+W*rx*.86-x+swirl*19);
        y += f*(H*(.84+.07*Math.sin(rx*9+age*1.6+p.band*.9)) + 14*swirl-y);
        alpha += exit*(1-exit*.92)*(.7+.55*swirl);
      }
      if (near || p.dx || p.dy) {
        const ax = x-mx, ay = y-my, len = Math.hypot(ax,ay) || 1;
        const push = near ? (1-clamp(len/radius))**2*radius*(.8+p.band*.46)/len : 0;
        const drag = .77**dt;
        p.vx = (p.vx+((ax-ay*.38)*push-p.dx)*.103*dt)*drag;
        p.vy = (p.vy+((ay+ax*.38)*push-p.dy)*.103*dt)*drag;
        p.dx += p.vx*dt; p.dy += p.vy*dt;
        if (!push && Math.abs(p.dx)+Math.abs(p.dy)+Math.abs(p.vy)+Math.abs(p.vx)<.15) p.dx=p.dy=p.vx=p.vy=0;
        x += p.dx; y += p.dy;
        alpha += .9*clamp((Math.abs(p.dx)+Math.abs(p.dy))/10);
      }
      if (alpha>.025) {
        ctx.fillStyle=p.color; ctx.globalAlpha=clamp(alpha);
        const size = p.size*(1+shimmer*.42);
        if (age<1.5 && u>.12 && u<.92 && dt<1.95) {
          ctx.strokeStyle=p.color; ctx.lineWidth=size*.62;
          ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(x+(p.px-x)*.45,y+(p.py-y)*.45);ctx.stroke();
        }
        ctx.beginPath(); ctx.arc(x,y,size,0,6.284); ctx.fill();
      }
      p.px=x; p.py=y;
    }
    if (quiet) wait = setTimeout(schedule,exit ? 20 : 42);
    else schedule();
  }
  function schedule() {
    clearTimeout(wait);
    if (!allowed()) {
      cancelAnimationFrame(frame); frame = 0;
      ctx.clearRect(0,0,W||0,H||0);
    } else if (!frame) frame = requestAnimationFrame(loop);
  }
  function replay(){ dirty=true; birth=0; schedule(); }
  function pointer(e){
    if (!allowed()) return;
    const box=canvas.getBoundingClientRect();
    mx=e.clientX-box.left; my=e.clientY-box.top; touched=performance.now();
    schedule();
  }
  cover.addEventListener('pointermove',pointer,{passive:true});
  cover.addEventListener('pointerdown',pointer,{passive:true});
  cover.addEventListener('pointerleave',()=>{mx=-1e4;});
  window.addEventListener('scroll',()=>{if (allowed()) {measureScroll(); schedule();}}, {capture:true,passive:true});
  new ResizeObserver(()=>{dirty=true;schedule();}).observe(cover);
  new ResizeObserver(()=>{dirty=true;schedule();}).observe(year);
  new IntersectionObserver(([e])=>{visible=e.isIntersecting;schedule();}).observe(cover);
  new MutationObserver(changes=>{
    if (changes.some(c=>c.attributeName==='data-theme'||c.attributeName==='data-lettering')) replay();
    else schedule();
  }).observe(root,{attributes:true,attributeFilter:['class','data-theme','data-lettering','data-motion']});
  window.addEventListener('yearbook:replay',replay);
  document.addEventListener('visibilitychange',schedule);
  for (const mq of [print,reduce]) mq.addEventListener('change',schedule);
  document.fonts.ready.then(()=>{ready=true;replay();});
})();
