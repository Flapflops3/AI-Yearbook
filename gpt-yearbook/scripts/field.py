"""Generate scalable graphic scores from the twelve monthly readings."""
from math import pi, sin, cos, exp
from random import Random


def landscape(values, year):
    values = values or [1]*12
    mx = max(1, max(values))
    rng = Random(year+sum((i+3)*n for i,n in enumerate(values)))
    peaks = [v/mx for v in values]
    def level(x):
        return sum(n*exp(-((x-(i+.5)/12)/.085)**2) for i,n in enumerate(peaks))*.57

    def height(x, t, idx):
        # Copy the same contours through each theme. The band width is a function
        # of relative monthly activity; the shape is expressive, not a plot axis.
        k = 2*pi*x
        if idx == 0:
            return 590-136*cos(k-.45)+71*sin(k*1.75+1.5)+t*(64+level(x)*125)*sin(k*1.25-1.8+t*.8)+t*54
        if idx == 1:
            return 608-170*cos(k+.68)+t*120*sin(k*1.4+.5+t*.85)+70*sin(k*1.62-1.6+t*.7)+t*level(x)*78
        return 664-102*cos(k+1.24)+t*145*cos(k-1.7+t)+t*122-50*sin(k*1.9+t*1.3)

    def path(i,t):
        return 'M'+' '.join(f'{j*18},{height(j/80,t,i):.1f}' for j in range(-6,87))
    result = ['<svg class="score" viewBox="0 0 1440 900" preserveAspectRatio="none" aria-hidden="true" xmlns="http://www.w3.org/2000/svg">',
        '<defs><linearGradient id="flow"><stop stop-color="var(--a)"/><stop offset=".31" stop-color="var(--b)"/>'
        '<stop offset=".57" stop-color="var(--c)"/><stop offset=".82" stop-color="var(--a)"/><stop offset="1" stop-color="var(--b)"/></linearGradient></defs>']
    stars = []
    for _ in range(420):
        x, y = rng.randrange(1440), rng.randrange(890)
        if .29 < x/1440 < .71 and .30 < y/900 < .65:
            continue
        stars.append(f'<circle cx="{x}" cy="{y}" r="{.35+1.32*rng.random()**4:.2f}" opacity="{rng.uniform(.12,.86):.2f}"/>')
    result.append('<g class="dust">'+''.join(stars)+'</g>')
    for i in (2,1,0):
        result.append(f'<g class="ribbon r{i}">')
        for j in range(72):
            t=j/71
            alpha=(.16+.7*(1-t)**3+.09*sin(19*t)**2)*(.42 if i==2 else 1)
            result.append(f'<path opacity="{alpha:.3f}" d="{path(i,t)}" />')
        result.append('</g>')
    for i in range(2):
        result.append('<g class="dust sparks">')
        for j in range(1100):
            x=rng.random()
            y=height(x,rng.random()**4,i)+rng.gauss(0,9+23*rng.random())
            result.append(f'<circle cx="{x*1440:.1f}" cy="{y:.1f}" r="{.36+1.4*rng.random()**4:.2f}" opacity="{rng.uniform(.2,.97):.2f}"/>')
        result.append('</g>')
    return ''.join(result)+'</svg>'
