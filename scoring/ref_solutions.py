import math, re
def wilson_ci(k, n, z=1.96):
    if k < 0 or n < 0 or k > n: raise ValueError
    if n == 0: return (0.0, 1.0)
    p = k/n; d = 1+z*z/n; c = (p+z*z/(2*n))/d; h = z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return (max(0.0, c-h), min(1.0, c+h))
def parse_duration(s):
    m = re.fullmatch(r"(?:(\d+)h)?(?:(\d+)m)?(?:(\d+)s)?", s.strip().lower())
    if not s.strip() or not m or not any(m.groups()): raise ValueError
    h, mi, se = (int(x) if x else 0 for x in m.groups()); return h*3600+mi*60+se
def merge_intervals(iv):
    out = []
    for a, b in sorted(iv):
        if out and a <= out[-1][1]: out[-1][1] = max(out[-1][1], b)
        else: out.append([a, b])
    return out
def rankdata(xs):
    o = sorted(range(len(xs)), key=lambda i: xs[i]); r = [0.0]*len(xs); i = 0
    while i < len(o):
        j = i
        while j+1 < len(o) and xs[o[j+1]] == xs[o[i]]: j += 1
        for k in range(i, j+1): r[o[k]] = (i+j)/2+1
        i = j+1
    return r
def find_leaks(text):
    pat = re.compile(r"(?<![\w-])(\d{3}[a-z])(?![\w-])|\b(experiment \d{2,4})\b|((?:/home/|/workspace/|/tmp/|~/)[^\s`)]+)")
    out = []
    for m in pat.finditer(text):
        t = m.group(1) or m.group(2) or m.group(3).rstrip(".,;:")
        if t not in out: out.append(t)
    return out
