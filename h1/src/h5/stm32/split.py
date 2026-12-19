import re,json,sys,collections
def key(n): return [int(x) for x in n.split('.')]
def plausible(prev,num):
    a,b=key(prev),key(num)
    if b<=a: return False
    # allowed successors: child .1, next sibling, or increment of an ancestor
    if b[0]==a[0]: return len(b)<=len(a)+1 and b[:len(a)]!=a[:len(b)] or b[:len(a)]==a and b[-1]==1 or (b>a and len(b)<=len(a)+1)
    if b[0]==a[0]+1: return len(b)<=2
    return False

lines=open('/tmp/rm/rm.txt').read().split('\f')
# drop TOC: start from page where "1 Documentation conventions" heading appears without dots
pages=lines
start=next(i for i,p in enumerate(pages) if re.search(r'^\s*1\s+Documentation conventions\s*$',p,re.M) and '. . .' not in p)
head=re.compile(r'^\s{0,4}(\d{1,2}(?:\.\d{1,2}){0,3})\s{1,16}([A-Z][^\n]{2,120}?)\s*$')
secs=[];cur=None
for pi in range(start,len(pages)):
    for ln in pages[pi].split('\n'):
        s=ln.rstrip()
        if re.match(r'^\s*RM0090\s+Rev',s) or re.match(r'^\s*\d+/1749\s',s) or re.search(r'RM0090 Rev \d+',s): continue
        m=head.match(s)
        if m and not re.search(r'\.\s\.\s\.',s) and len(s.split())<20 and not re.match(r'.*\s{3,}\S',m.group(2)):
            num=m.group(1)
            if (cur is None and num=='1') or (cur is not None and plausible(cur['nr'],num)):
                cur={'nr':num,'titel':m.group(2).strip(),'seite':pi+1,'text':[]};secs.append(cur);continue
        if cur: cur['text'].append(s.strip())

out=[{'nr':s['nr'],'titel':s['titel'],'seite':s['seite'],'text':re.sub(r'\n{2,}','\n','\n'.join(s['text'])).strip()} for s in secs]
json.dump(out,open('/tmp/h5s/abschnitte.json','w'),ensure_ascii=False)
print(len(out)); import collections
c=collections.Counter(s['nr'].split('.')[0] for s in out); print(sorted(c.items(),key=lambda x:int(x[0])))
for s in out:
  if s['nr'] in ('3.5.1','7.3.1','7.3.2','7.3.3','7.3.10','7.3.13','8.4.1','8.4.9','30.3.2','30.3.4','30.6.4'): print(s['nr'],s['titel'],s['seite'],len(s['text']))
