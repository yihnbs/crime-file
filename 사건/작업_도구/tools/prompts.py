import html,sys; from PIL import Image
S='/private/tmp/claude-501/s/604077061137/scratchpad/'; D=sys.argv[1]; A=S+'wt/design/art_v2/'
Image.open(A+'interro/det.png').convert('RGB').resize((1024,1024),Image.LANCZOS).save(D+'/예시/얼굴_예시.png')
Image.open(A+'sprites_ai/kim_stand.png').convert('RGB').save(D+'/예시/전신_예시.png')
Image.open(S+'narrow/hall.png').convert('RGB').crop((16,118,1264,612)).save(D+'/예시/장소_예시.png')
Image.open(A+'scenes/w_roof.png').convert('RGB').resize((1280,720),Image.LANCZOS).save(D+'/예시/옥상_예시.png')
END='굵고 어두운 외곽선, 차분한 색, 명암 두세 단계의 선명한 픽셀 아트. {}배경은 무늬 없는 선명한 초록색(#00FF00) 한 가지로 꽉 채운다. 사람의 옷, 머리, 소품에는 초록색을 쓰지 않는다. 글자, 그림자, 칸을 나누는 선은 없다. 맨 오른쪽 아래 구석은 비워 둔다.'
def face(look,ex): return '올린 예시 그림에서 그림체, 칸 배치, 사람 크기, 자르는 위치만 똑같이 따라 하고, 사람은 예시와 전혀 다른 새 인물로 그려 줘.\n\n한국 추리게임에 쓸 도트 그림. '+look+' 정면을 보는 상반신이고 팔은 양옆으로 내려와 그림 아래에서 잘린다. 정사각형 한 장을 가로 2칸, 세로 2칸으로 나눠 같은 사람을 네 번 그린다. 네 칸 모두 크기, 자세, 옷이 똑같고 표정만 다르다. 왼쪽 위: '+ex[0]+' 오른쪽 위: '+ex[1]+' 왼쪽 아래: '+ex[2]+' 오른쪽 아래: '+ex[3]+' 머리 꼭대기가 칸 밖으로 잘리지 않게 한다. '+END.format('실제 사람에 가까운 얼굴 비율. ')
def body(look,h='머리가 큰 2.5등신이고'): return '첫 번째 그림은 그릴 사람이고, 두 번째 그림은 그림체와 칸 배치 예시다. 두 번째 그림의 사람은 따라 그리지 마.\n\n첫 번째 그림과 같은 사람을 게임 맵에 세울 작은 전신 캐릭터로 그려 줘. '+look+' '+h+' 머리 모양과 옷 색은 첫 번째 그림과 똑같다. 가로로 긴 한 장(가로 3, 세로 2 비율)을 왼쪽, 가운데, 오른쪽 세 칸으로 나눠 가만히 서 있는 모습을 한 칸에 하나씩 그린다. 왼쪽 칸은 정면, 가운데 칸은 오른쪽을 보는 옆모습, 오른쪽 칸은 뒷모습. 세 칸 모두 키와 발 높이가 같고 두 팔은 몸 옆에 내린다. '+END.format('')
def place(t): return '올린 예시 그림에서 도트 크기, 색 느낌, 내려다보는 각도, 명암 넣는 방식만 똑같이 따라 하고, 장소는 아래 글대로 새로 그려 줘. 예시에 있는 물건을 그대로 옮기지 마.\n\n한국 추리게임에서 걸어 다닐 맵 그림. '+t+' 뒷벽은 정면으로 보이고 바닥은 조금 위에서 내려다본다. 가구는 벽 쪽에 붙이고 가운데 바닥은 걸어 다닐 수 있게 넓게 비운다. 가로로 긴 화면(16:9)을 꽉 채운 한 장. 굵은 외곽선, 색을 적게 쓴 선명한 픽셀 아트. 사람은 없다. 글자는 없다. 맨 오른쪽 아래 구석은 비워 둔다.'
P=[('nurse','윤지혜','담당 간호사, 31','3층 간호사실','내 멍을 "넘어질 때 다치셨나 봐요" 하고 넘긴 사람. 면회 온 사람을 다 봤다.',
 '31살 한국 여자 간호사. 검은 머리를 뒤로 단정하게 말아 올려 묶었다. 남색 간호사복 위에 흰 카디건을 걸쳤고 주머니에 볼펜 두 개가 꽂혀 있다. 친절하지만 밤샘 근무로 눈 밑이 피곤하다.',['피곤해도 친절하게 웃는 얼굴.','눈을 옆으로 돌리며 곤란해하는 얼굴.','걱정스럽게 바라보는 얼굴.','눈을 크게 뜨고 놀란 얼굴.'],
 '31살 한국 여자 간호사다. 뒤로 말아 올려 묶은 검은 머리, 남색 간호사복 윗도리와 바지, 흰 카디건, 흰 운동화.'),
('kid','이한결','링거 끌고 다니는 꼬마, 8','3층 복도','심심해서 다 구경하고 다닌다. "계단에 형아 울고 있던데."',
 '8살 한국 남자아이, 입원한 환자. 바가지 모양의 짧은 검은 머리에 볼이 통통하다. 노란 별무늬가 있는 하늘색 어린이 환자복을 입었고 한쪽 볼에 네모난 반창고를 붙였다. 호기심이 많고 장난기 있는 얼굴이다.',['눈을 반짝이며 앞을 보는 얼굴.','눈을 옆으로 굴리며 시치미 떼는 얼굴.','입을 내밀고 시무룩한 얼굴.','눈을 크게 뜨고 입을 벌린 놀란 얼굴.'],
 '8살 한국 남자아이, 입원한 환자다. 바가지 모양의 짧은 검은 머리, 볼에 네모난 반창고, 노란 별무늬가 있는 하늘색 어린이 환자복 윗도리와 바지, 흰 슬리퍼. 링거대는 그리지 않는다.'),
('cleaner','남옥희','청소 아주머니, 59','비상계단과 복도','젖은 바닥을 닦는다. 신발 자국 때문에 투덜댄다.',
 '59살 한국 여자, 병원 청소 노동자. 짧은 갈색 파마머리에 분홍색 두건을 둘렀다. 연보라색 작업복 윗도리를 입고 노란 고무장갑을 꼈다. 목소리가 크고 정 많아 보이는 둥근 얼굴이다.',['입꼬리를 올린 넉살 좋은 얼굴.','눈을 옆으로 돌리며 못마땅해하는 얼굴.','안쓰러워하는 얼굴.','눈썹을 치켜세우고 야단치는 얼굴.'],
 '59살 한국 여자, 병원 청소 노동자다. 짧은 갈색 파마머리, 분홍색 두건, 연보라색 작업복 윗도리와 바지, 노란 고무장갑, 흰 고무신발. 대걸레는 그리지 않는다.'),
('clerk','임현우','수납 창구 직원, 29','1층 로비','드나드는 사람을 하루 종일 보는 자리.',
 '29살 한국 남자, 병원 수납 창구 직원. 옆 가르마를 탄 짧은 갈색 머리에 동그란 은테 안경을 썼다. 흰 셔츠에 남색 니트 조끼를 입고 목에 파란 끈의 사원증을 걸었다. 말끔하고 조금 소심해 보인다.',['입을 다물고 사무적으로 웃는 얼굴.','눈을 옆으로 피하며 난처해하는 얼굴.','고개를 조금 숙이고 미안해하는 얼굴.','눈을 크게 뜨고 놀란 얼굴.'],
 '29살 한국 남자, 병원 수납 창구 직원이다. 옆 가르마를 탄 짧은 갈색 머리, 동그란 은테 안경, 흰 셔츠, 남색 니트 조끼, 회색 바지, 검은 구두, 목에 파란 끈의 사원증.'),
('guardian','서민철','밤새 기다린 보호자, 47','휴게실','사건과 상관없는 사람. 아내 수술이 끝나기를 기다린다.',
 '47살 한국 남자, 환자의 보호자. 눌리고 헝클어진 검은 머리에 흰머리가 섞였고 턱수염이 거뭇하게 자랐다. 구겨진 하늘색 와이셔츠 위에 진회색 패딩 조끼를 입었다. 밤새 못 자서 눈이 붉고 어깨가 처졌다.',['멍하고 지친 보통 얼굴.','눈을 옆으로 돌리며 초조해하는 얼굴.','눈물을 참는 얼굴.','고개를 들고 놀란 얼굴.'],
 '47살 한국 남자, 환자의 보호자다. 헝클어진 희끗한 검은 머리, 거뭇한 턱수염, 구겨진 하늘색 와이셔츠, 진회색 패딩 조끼, 검은 바지, 갈색 구두.')]
L=[('lounge','휴게실','오세라, 보호자 서민철','장소_예시','병원 3층 휴게실, 비 오는 흐린 아침. 왼쪽 벽에 불 켜진 자판기 두 대, 가운데 뒷벽에 빗방울이 흐르는 큰 창, 오른쪽 벽에 꺼진 텔레비전과 정수기. 창 아래 청록색 긴 의자가 놓였고 오른쪽 구석에 작은 둥근 탁자와 의자 두 개가 있다. 탁자 위에 식은 종이컵이 있다. 회색빛 청록색에 자판기 불빛만 따뜻하다.'),
('stairs','비상계단','최도윤, 청소 아주머니 남옥희','장소_예시','병원 비상계단의 층계참. 왼쪽은 위층으로 올라가는 계단, 오른쪽은 아래층으로 내려가는 계단이고 가운데는 넓은 층계참이다. 회색 시멘트 벽, 쇠 난간, 뒷벽에 작고 높은 창 하나, 빨간 소화기, 벽에 붙은 비상등. 구석에 대걸레와 노란 물통이 있고 바닥 한쪽이 젖어 있다. 어둡고 울리는 느낌이다. 비상등의 옅은 불빛만 계단에 떨어진다.'),
('lobby1','병원 1층 로비','강만수, 수납 직원 임현우','장소_예시','병원 1층 로비, 비 오는 흐린 아침. 뒷벽 왼쪽에 유리창이 달린 긴 수납 창구, 가운데에 엘리베이터 문 두 짝, 오른쪽에 비 오는 바깥이 보이는 유리 자동문. 앞쪽에 청록색 대기 의자가 두 줄 있고 자동문 옆에 젖은 우산이 꽂힌 우산꽂이와 물기를 닦는 매트가 있다. 큰 화분 하나. 넓고 조금 썰렁하다.'),
('roof','그날 밤 옥상 (기억 속)','아무도 없음','옥상_예시','비 오는 밤, 5층 빌라 옥상. 왼쪽에 열린 철문이 있는 작은 옥탑, 뒤쪽에 노란 물탱크, 오른쪽 끝에 낮고 낡은 쇠 난간. 난간 한 칸이 바깥으로 휘어 있다. 바닥에 빗물이 고여 멀리 있는 가로등 불빛이 비친다. 빨랫줄과 빈 화분 몇 개. 어두운 남색과 청록색이고 가로등 불빛만 노랗다. 올린 예시와 같은 옥상을 더 넓게, 걸어 다닐 수 있는 맵으로 그린다.')]
e=html.escape; o=[]; n=0
def card(title,size,save,refs,text):
    global n; n+=1
    r=''.join(f'<figure><img src="예시/{x}.png"><figcaption>예시/{x}.png</figcaption></figure>' if not x.startswith('*') else f'<p class="up">+ 위에서 뽑은 <b>{x[1:]}</b></p>' for x in refs)
    return f'<section><h3>{n}. {title}</h3><div class="row"><div class="ref"><b>같이 올릴 그림</b>{r}</div><div class="p"><p>크기 <b>{size}</b> · 저장 이름 <b>{save}</b></p><pre>{e(text)}</pre><button>프롬프트 복사</button></div></div></section>'
o.append('<h2>사람 5명 (10장)</h2>')
for k,nm,role,at,why,look,ex,st in P:
    o.append(f'<h2 class="who">{nm} <small>{role} · {at}</small></h2><p>{e(why)}</p>')
    o.append(card(f'{nm} 얼굴','2048×2048 (1024×1024도 됨)',f'{k}.png',['얼굴_예시'],face(look,ex)))
    o.append(card(f'{nm} 전신','1248×832',f'{k}_stand.png',[f'*{k}.png (첫 번째로 올리기)','전신_예시'],body(st,'머리가 큰 2등신이고 어른보다 작은 아이 몸이다.' if k=='kid' else '머리가 큰 2.5등신이고')))
o.append('<h2>장소 4곳 (4장)</h2><p>이 그림을 보고 내가 걸어 다닐 수 있는 3D 도트 맵으로 다시 짓는다. 가구 자리가 조금 달라도 괜찮다. 긴 복도는 지금 복도를 이어서 만들 거라 그림이 필요 없다.</p>')
for k,nm,who,ref,t in L: o.append(card(f'{nm} <small>있는 사람: {who}</small>','1920×1080',f'{k}.png',[ref],place(t) if k!='roof' else place(t).replace('도트 크기, 색 느낌, 내려다보는 각도, 명암 넣는 방식만 똑같이 따라 하고, 장소는 아래 글대로 새로 그려 줘. 예시에 있는 물건을 그대로 옮기지 마.','색 느낌, 물탱크와 난간의 생김새, 비 오는 분위기를 똑같이 따라 하고, 보는 각도와 배치는 아래 글대로 새로 그려 줘.')))
page='''<!DOCTYPE html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>목격자: 추가할 그림</title><style>
body{background:#0c0e1a;color:#e3e2ea;font:16px/1.65 "Apple SD Gothic Neo",sans-serif;max-width:1040px;margin:0 auto;padding:40px 24px 120px}h1{font-size:30px}h2{margin-top:64px;font-size:24px;color:#ffd9a0}h2.who{margin-top:52px;color:#fff}small{color:#98a0c4;font-weight:400;font-size:.7em}h3{margin:0 0 12px;font-size:18px}
section{padding:20px 0;border-top:1px solid #262a44}.row{display:flex;gap:24px}.ref{width:230px;flex:none;font-size:14px}.ref img{width:100%;display:block;margin-top:8px}figure{margin:0 0 8px}figcaption{color:#98a0c4;font-size:12px}.up{color:#ffd9a0;margin:8px 0}.p{flex:1;min-width:0}.p p{margin:0 0 8px;color:#b9bfdc}pre{white-space:pre-wrap;background:#151932;padding:14px;margin:0;font:14px/1.6 inherit;font-family:inherit;max-height:250px;overflow:auto}
button{margin-top:10px;padding:9px 18px;background:#d8303f;color:#fff;border:0;font:inherit;font-size:15px;cursor:pointer}button.ok{background:#3c7d5f}@media(max-width:700px){.row{display:block}.ref{width:auto;margin-bottom:12px}}</style>
<h1>기억을 잃은 목격자: 추가할 그림 14장</h1><p>왼쪽 예시 그림을 그림 AI에 같이 올리고, 「프롬프트 복사」를 눌러 붙여 넣으면 된다. 사람은 <b>얼굴을 먼저</b> 뽑고, 그 얼굴을 올려서 전신을 뽑는다. 다 뽑으면 저장 이름대로 바꿔서 <b>추가_그림</b> 폴더에 넣어 주면 된다.</p>'''+''.join(o)+'''<script>document.querySelectorAll('button').forEach(b=>b.onclick=async()=>{const p=b.previousElementSibling;try{await navigator.clipboard.writeText(p.textContent)}catch{const r=document.createRange();r.selectNodeContents(p);const s=getSelection();s.removeAllRanges();s.addRange(r);document.execCommand('copy')}b.textContent='복사했다';b.className='ok';setTimeout(()=>{b.textContent='프롬프트 복사';b.className=''},1500)})</script></html>'''
open(D+'/프롬프트.html','w').write(page); print(n)
