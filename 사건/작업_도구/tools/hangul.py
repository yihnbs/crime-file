"""JS 에서 주석을 뺀 한글 문자열이 든 줄을 뽑는다"""
import re,sys,glob
def strip(src):
    out=[];i=0;n=len(src);q=None;stack=[]
    while i<n:
        c=src[i]
        if q:
            out.append(c)
            if c=='\\': out.append(src[i+1]); i+=2; continue
            if q=='`' and src.startswith('${',i): out.append('{'); stack.append(['`',0]); q=None; i+=2; continue
            if c==q: q=None
            i+=1; continue
        if src.startswith('//',i) and (i==0 or src[i-1]!='\\'):
            j=src.find('\n',i); j=n if j<0 else j; i=j; continue
        if src.startswith('/*',i):
            j=src.find('*/',i)+2; out.append('\n'*src.count('\n',i,j)); i=j; continue
        if c in '\'"`': q=c
        elif c=='{' and stack: stack[-1][1]+=1
        elif c=='}' and stack:
            if stack[-1][1]==0: stack.pop(); q='`'; out.append(c); i+=1; continue
            stack[-1][1]-=1
        elif c=='/' and re.search(r'[(,=:!&|?;{]\s*$', ''.join(out[-12:])):
            m=re.compile(r'/(?:\\.|\[(?:\\.|[^\]\\\n])*\]|[^/\\\n\[])+/[a-z]*').match(src,i)
            if m: out.append(m.group()); i=m.end(); continue
        out.append(c); i+=1
    return ''.join(out)
if __name__=='__main__':
    tot=0
    for f in sys.argv[1:] or sorted(glob.glob('js/**/*.js',recursive=True)):
        L=[(k+1,l) for k,l in enumerate(strip(open(f).read()).split('\n')) if re.search('[가-힣]',l)]
        if L:
            print('=====',f)
            for k,l in L: print(k, l.strip()); tot+=1
    print(tot)
