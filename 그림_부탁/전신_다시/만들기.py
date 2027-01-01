"""전신 그림을 다시 받을 페이지를 만든다 → 프롬프트.html, 프롬프트.json, 그림/  (python 만들기.py)"""
import base64, html, json
from pathlib import Path
from PIL import Image

HERE = Path(__file__).parent; ROOT = HERE.parent.parent; PIC = HERE / '그림'
ASSETS = ROOT / 'game/frontend/assets'; META = json.loads((ASSETS / 'bust_meta.json').read_text())
GREEN, PINK = (0, 255, 0), (255, 0, 255)
STAND = '똑바로 가만히 서 있고 두 팔은 몸 옆에 자연스럽게 내렸다. 손에는 아무것도 없다.'
# 파일 이름: (이름, 나온 곳, 사람과 옷, 자세, 분홍 배경인가)
P = {
 'rookie': ('맹기우', '목격자', '이십대 중반 남자 신입 형사. 짧은 검은 머리, 정수리에서 한 가닥이 위로 뻗쳐 있다. 남색 정장 재킷, 흰 셔츠, 비뚤게 맨 노란 넥타이, 진한 남색 정장 바지. 가슴 주머니에 작은 수첩과 볼펜. 신발은 안 신고 끝이 젖은 회색 양말만 신었다.',
            '똑바로 서서 자기 검은 구두 한 켤레를 두 팔로 가슴 아래에 안고 있다. 팔꿈치는 몸 밖으로 벌어져서, 몸 너비가 두 번째 그림의 남자가 팔을 내린 너비와 똑같다. 어깨를 움츠리지 않는다. 뒷모습에서는 구두가 안 보인다.'),
 'det': ('형사 (나)', '상장 전야', '삼십대 남자 형사. 헝클어진 짧은 검은 머리. 무릎까지 오는 베이지색 트렌치코트를 앞을 열고 입었다. 흰 셔츠, 짙은 빨간 넥타이, 검은 바지, 짙은 갈색 구두.', STAND),
 'sua': ('백수아', '상장 전야', '27살 여자 회사원. 갈색 단발머리에 앞머리, 은색 머리핀. 크림색 카디건, 흰 셔츠, 파란 줄 사원증, 무릎 위까지 오는 남색 치마, 검은 구두.', STAND),
 'boss': ('강태오', '상장 전야', '사십대 남자 대표. 뒤로 넘긴 검은 머리에 흰머리가 조금 섞였다. 남색 정장 재킷, 검은 목폴라, 옷깃에 작은 금색 배지, 남색 정장 바지, 검은 구두.', STAND),
 'sunja': ('오순자', '상장 전야', '육십대 여자 미화원. 짧은 회색 파마머리. 하늘색 셔츠, 무릎까지 오는 초록색 앞치마, 남색 바지, 검은 신발.', STAND, True),
 'jiho': ('문지호', '상장 전야', '삼십대 남자 개발팀장. 헝클어진 갈색 머리, 동그란 안경, 목에 건 빨간 헤드폰. 회색 후드 집업을 앞을 열고 입었다. 검은 티셔츠, 검은 바지, 짙은 회색 운동화.', STAND),
 'guard': ('마동철', '상장 전야', '오십대 남자 경비원. 짧은 회색 머리. 남색 경비 재킷, 가슴에 금색 배지와 흰 이름표, 하늘색 셔츠, 남색 넥타이, 허리에 검은 무전기, 짙은 남색 바지, 검은 구두.', STAND),
 'owner': ('탁만수', '상장 전야', '오십대 남자 국밥집 사장. 짧은 짙은 회색 머리, 굵은 눈썹. 소매를 걷은 흰 셔츠, 진한 빨간 앞치마, 한쪽 어깨에 흰 수건, 검은 바지, 검은 신발.', STAND),
 'kim': ('김다은', '상장 전야', '이십대 여자 회사원. 어깨까지 오는 곧은 검은 머리에 앞머리. 분홍 카디건, 흰 셔츠, 보라색 줄 사원증, 짙은 회색 바지, 검은 단화.', STAND),
 'yeoreum': ('한여름', '목격자', '이십대 초반 여자 환자. 뒤로 낮게 묶은 검은 머리, 이마에 흰 붕대. 하늘색 세로줄 환자복 윗옷과 바지, 그 위에 앞을 연 긴 회색 카디건, 흰 실내화.', STAND),
 'doyun': ('최도윤', '목격자', '22살 남자 대학생. 헝클어진 검은 머리, 귀걸이. 검은 가죽 재킷을 앞을 열고 입었다. 회색 티셔츠, 검은 바지, 검은 신발.', STAND),
 'sera': ('오세라', '목격자', '23살 여자. 가슴까지 오는 구불거리는 짙은 자주색 머리. 크림색 목폴라 스웨터, 가는 금색 목걸이, 무릎까지 오는 갈색 치마, 검은 구두.', STAND),
 'mansu': ('강만수', '목격자', '61살 남자 빌라 관리인. 회색 털모자, 짧은 흰 수염. 갈색 가죽 점퍼, 짙은 회색 셔츠, 허리에 열쇠 꾸러미, 갈색 바지, 짙은 갈색 신발.', STAND),
 'sodam': ('유소담', '수상한 마을', '25살 여자 여행자. 한쪽으로 땋아 내린 갈색 머리에 해바라기 머리끈. 앞을 연 크림색 패딩, 흰 윗옷, 진한 빨간 목도리, 등에 멘 갈색 배낭, 청바지, 갈색 운동화. 뒷모습에서는 배낭이 보인다.', STAND),
 'hyesuk': ('혜숙', '수상한 마을', '오십대 여자 민박집 주인. 뒤로 낮게 묶은 검은 머리에 흰머리가 조금 있다. 분홍 셔츠, 보라색 누빔 조끼, 짙은 회색 바지, 검은 신발.', STAND),
 'eunchan': ('은찬', '수상한 마을', '이십대 후반 남자 버스 기사. 짧은 검은 머리, 옅은 수염. 털깃이 달린 청재킷을 앞을 열고 입었다. 검은 티셔츠, 짙은 회색 바지, 갈색 신발.', STAND),
 'boksun': ('복순', '수상한 마을', '팔십대 할머니. 은비녀로 쪽 찐 흰머리. 연보라 저고리, 흰 털을 두른 회갈색 배자, 발목까지 오는 회색 치마, 흰 고무신.', STAND),
 'jeongsik': ('정식', '수상한 마을', '오십대 남자. 짧은 짙은 회색 머리. 황록색 긴소매 셔츠, 짙은 회색 바지, 검은 신발.', STAND, True),
 'gapsu': ('갑수', '수상한 마을', '오십대 남자 농부. 초록색 야구 모자, 볕에 탄 얼굴. 청록색 작업 점퍼, 회색 티셔츠, 남색 바지, 갈색 작업화.', STAND, True),
 'suncheol': ('순철', '수상한 마을', '칠십대 할아버지. 베이지색 야구 모자, 흰 눈썹. 올리브빛 갈색 점퍼, 베이지색 셔츠, 갈색 바지, 갈색 신발.', STAND, True),
 'malsuk': ('말숙', '수상한 마을', '칠십대 할머니. 짧은 회색 파마머리. 흰 둥근 깃, 자주색 카디건, 짙은 자주색 바지, 회색 신발.', '똑바로 서서 자기 오른손으로 갈색 나무 지팡이를 짚고 있다. 다른 팔은 몸 옆에 내렸다.'),
 'chunho': ('춘호', '수상한 마을', '칠십대 할아버지. 짧은 흰머리, 동그란 금테 안경. 하늘색 셔츠, 크림색 조끼, 무릎까지 오는 빨간 앞치마, 짙은 회색 바지, 갈색 슬리퍼.', STAND),
 'tak': ('탁 형사', '수상한 마을', '오십대 남자 형사. 남색 야구 모자, 볕에 탄 얼굴, 옅은 수염. 회청색 점퍼, 가슴에 흰 이름표, 하늘색 셔츠, 검은 바지, 검은 장화.', STAND),
 'minsanghyeok': ('민상혁', '목격자, 새 얼굴', '38세 남자 형사. 옆을 바짝 깎은 아주 짧은 머리, 각진 턱, 넓은 어깨. 진한 와인색 목폴라 스웨터, 무릎까지 오는 회색 모직 코트, 검은 바지, 검은 구두.', STAND),
 'parkmallye': ('박말례', '목격자, 새 얼굴', '74세 할머니 환자. 곧은 새하얀 단발머리에 자주색 머리핀, 목에 건 돋보기안경. 연분홍 세로줄 환자복 윗옷과 바지, 진한 보라색 누빔 조끼. 자기 오른쪽 발목에 흰 붕대, 두 발에 회색 슬리퍼.', '똑바로 서 있고 등이 아주 조금 굽었다. 두 팔은 몸 옆에 내렸다. 지팡이는 없고 손에는 아무것도 없다.'),
}
MORE = {'det': '''이 사람은 귀여우면서도 잘생긴 주인공이야. 누구인지는 그대로 알아보여야 해. 눈을 조금 더 크고 또렷하게 뜨고, 눈매는 시원하고 차분하게. 눈썹은 너무 두껍지 않게 살짝 올라가고, 콧대는 곧고, 턱선은 갸름하고 깔끔하게. 다크서클, 눈 밑 그늘, 수염, 입가 주름은 그리지 마.''',
        'boss': '''이 사람은 귀여운 도트 캐릭터 가운데 제일 멋있는 중년 대표야. 차갑고 자신 있는 느낌은 눈썹과 눈매로만 살짝 내고, 무섭거나 늙어 보이지 않게. 눈은 가늘게 뜨지 말고 또렷하게 뜨고, 얼굴에 갈색 그늘을 넣지 마. 앞머리의 흰 가닥은 그대로 둬.'''}      # 유빈: 형사를 더 잘생기게
FACE = {'minsanghyeok', 'parkmallye'}          # 게임에 아직 없는 두 사람. 유빈이 뽑아 온 얼굴의 첫 칸을 초상화로 쓴다


def back(pink): return ('선명한 분홍색(#FF00FF)', '분홍색') if pink else ('선명한 초록색(#00FF00)', '초록색')


def model(i): return {'minsanghyeok': 'guard', 'parkmallye': 'kim'}.get(i, i)      # 새 두 사람만 남의 전신을 본보기로 쓴다


def body(i, look, pose, pink):
    color, name = back(pink); other = ' 두 번째 그림의 사람, 머리 모양, 옷은 옮기지 마.' if model(i) != i else ''
    return f'''작고 귀여운 도트 게임 캐릭터의 전신을 그려 줘. 첫 번째 그림의 초상화는 이 사람이 누구인지 알려 주는 그림이야. 머리 모양, 옷, 색, 안경 같은 특징은 그대로 가져오고, 초상화에 안 보이는 아래쪽은 이어서 그려. 얼굴은 초상화처럼 자세히 그리지 말고 귀엽게 단순하게 바꿔 줘.

두 번째 그림에서는 도트 크기, 몸 비율, 세 사람의 자리만 똑같이 따라 해.{other}

도트 크기가 제일 중요해. 두 번째 그림처럼 도트 하나하나가 크고 네모나게 보여야 해. 한 사람의 키는 도트 88개, 얼굴 너비는 도트 24개쯤이야. 초상화의 촘촘한 도트를 그대로 쓰지 말고, 이 큰 도트로 옮겨 그려. 모든 도트는 크기가 똑같고, 모눈종이처럼 반듯한 칸에 딱 맞아야 해. 도트 하나보다 가는 선, 흐린 색, 번진 색은 쓰지 마.

얼굴은 귀엽고 깔끔하게. 볼은 둥글고 부드럽게, 눈은 초상화보다 크고 동그랗게, 코와 입은 작게. 그래도 누구인지는 바로 알아보여야 해. 눈은 흰자와 검은 눈동자가 나뉘어 보이고, 정면에서는 두 눈의 높이와 크기와 도트 수가 똑같아. 눈동자마다 왼쪽 위 같은 자리에 하얀 빛 점(안광)을 도트 한 개씩 꼭 찍어. 옆모습의 눈동자에도 한 개 찍어. 눈이 가늘어도 빛 점은 보여야 해. 눈썹과 입은 진한 색 한 줄로 분명하게 그려. 안경이 있으면 테가 끊기지 않게 진한 색 한 줄로 이어. 얼굴의 그늘, 광대뼈, 다크서클, 수염 자국, 잔주름, 작은 점은 그리지 마. 나이 든 사람도 주름은 한두 줄이면 충분해.{chr(10) * 2 + MORE[i] if i in MORE else ''}

가로로 긴 3:2 한 장에 같은 사람을 셋 나란히. 왼쪽은 정면, 가운데는 오른쪽을 보는 옆모습, 오른쪽은 뒷모습. 셋 다 머리끝부터 발끝까지 보이고, 키와 발 높이가 같고, 서로 닿지 않아.

사람: {look}
자세: {pose}

배경은 무늬도 그림자도 없는 {color} 한 가지. 사람과 옷에는 {name}을 쓰지 마. 바닥, 글자, 로고는 넣지 마.'''


def ratio_of(i, pink): return f'도트_{model(i)}{"_분홍" if pink else ""}.png'


def pictures():
    PIC.mkdir(exist_ok=True)
    for i, p in P.items():                       # 게임에 든 전신(칸 60×93, 첫 칸이 선 자세)을 정면, 옆, 뒤로 나란히
        sheet = Image.open(ASSETS / f'spr_{model(i)}_fine.png').convert('RGBA'); pink = len(p) > 4
        out = Image.new('RGB', (1248, 832), PINK if pink else GREEN)
        for k in range(3):
            one = sheet.crop((0, k * 93, 60, k * 93 + 93)); one = one.crop(one.getbbox()); one = one.resize((one.width * 8, one.height * 8), Image.NEAREST)
            out.paste(one, ((208 + k * 416 - one.width // 2) // 8 * 8, 768 - one.height), one)      # 세 사람 모두 8칸 모눈에 맞춘다
        out.save(PIC / ratio_of(i, pink))
    for i, p in P.items():
        if i in FACE: im = Image.open(HERE / f'여기에_넣기/이전/{i}_face.png').convert('RGB'); im.crop((24, 24, im.width // 2 - 24, im.height // 2 - 12)).resize((900, 900), Image.LANCZOS).save(PIC / f'얼굴_{i}.png'); continue
        im = Image.open(ASSETS / f'bust_{i}.png').convert('RGBA'); w = META.get(i, [im.width // 4])[0]
        one = im.crop((0, 0, w, im.height)).resize((w * 4, im.height * 4), Image.NEAREST)
        out = Image.new('RGB', (900, 900), PINK if len(p) > 4 else GREEN); out.paste(one, ((900 - one.width) // 2, 900 - one.height), one); out.save(PIC / f'얼굴_{i}.png')


def items():
    out = []
    for i, p in P.items():
        pink = len(p) > 4; ratio = ratio_of(i, pink)
        out.append(dict(id=i, name=p[0], where=p[1], ratio='3:2', images=[f'얼굴_{i}.png', ratio], labels=['초상화', '도트 크기 그림'], first='', prompt=body(i, p[2], p[3], pink)))
    return out


PAGE = '''<!DOCTYPE html><html lang="ko"><meta charset="utf-8"><title>전신 다시 그리기</title><style>
body{margin:0;background:#12162a;color:#e6e9f5;font:16px/1.65 "Apple SD Gothic Neo",sans-serif}main{max-width:1080px;margin:0 auto;padding:44px 24px 100px}
h1{font-size:28px;font-weight:500;margin:0 0 10px}h2{font-size:21px;font-weight:500;margin:0}p{margin:4px 0;color:#aab2d0}nav{margin:22px 0 0;line-height:2.1}nav a{color:#ffd98a;margin-right:16px;text-decoration:none}
section{border-top:1px solid #333b60;padding:28px 0;margin-top:28px;scroll-margin-top:0}.row{display:flex;gap:22px;align-items:flex-start;margin-top:14px}.row img{height:230px;display:block;margin-bottom:10px}
section>button{margin-top:14px}button{font:inherit;color:#12162a;background:#ffd98a;border:0;padding:8px 16px;cursor:pointer}button:hover{background:#ffe7b5}button:focus-visible{outline:2px solid #fff;outline-offset:2px}
pre{white-space:pre-wrap;font:inherit;font-size:15px;color:#c9d0e8;margin:14px 0 0;max-height:150px;overflow:auto;border-left:2px solid #333b60;padding-left:14px}
</style><main><h1>전신 다시 그리기</h1>
<p>한 사람마다 단추를 번호 순서대로 누르고, 누를 때마다 그림 만드는 곳에 붙여 넣는다. 초상화가 첫 번째, 도트 크기 그림이 두 번째다.</p>
<p>받은 그림은 적힌 파일 이름으로 「여기에_넣기」 폴더에 넣는다. 자동으로 돌릴 때는 「프롬프트.json」과 「그림」 폴더를 쓴다.</p>
<nav>%NAV%</nav>%BODY%</main><script>
const say=(b,t)=>{b.dataset.t??=b.textContent;b.textContent=t;clearTimeout(b.k);b.k=setTimeout(()=>b.textContent=b.dataset.t,1400)};
document.addEventListener('click',async(e)=>{const b=e.target.closest('button');if(!b)return;const s=b.closest('section');try{
if(b.dataset.img){const im=s.querySelector(`img[data-n="${b.dataset.img}"]`);const c=document.createElement('canvas');c.width=im.naturalWidth;c.height=im.naturalHeight;c.getContext('2d').drawImage(im,0,0);
await navigator.clipboard.write([new ClipboardItem({'image/png':new Promise(r=>c.toBlob(r,'image/png'))})])}else await navigator.clipboard.writeText(s.querySelector('pre').textContent);say(b,'복사됨')}catch(x){say(b,'복사 안 됨');console.error(x)}});
</script></html>'''


def main():
    pictures(); its = items(); (HERE / '프롬프트.json').write_text(json.dumps([{**x, 'save_as': x['id'] + '.png'} for x in its], ensure_ascii=False, indent=1))
    uri = {n: 'data:image/png;base64,' + base64.b64encode((PIC / n).read_bytes()).decode() for n in {n for x in its for n in x['images']}}
    cards = ''
    for x in its:
        pics = ''.join(f'<div><img data-n="{k}" data-src="{n}" alt="{l}"><button data-img="{k}">{k + 1 + bool(x.get("first"))}. {l} 복사</button></div>' for k, (n, l) in enumerate(zip(x['images'], x['labels'])))
        cards += f'<section id="{x["id"]}"><h2>{x["name"]}</h2><p>{x["where"]} · 비율 {x["ratio"]} · 파일 이름 {x["id"]}.png</p>' + (f'<p>1. {x["first"]}</p>' if x.get('first') else '') + f'<div class="row">{pics}</div><button data-text="1">{len(x["images"]) + 1 + bool(x.get("first"))}. 프롬프트 복사</button><pre>{html.escape(x["prompt"])}</pre></section>'
    page = PAGE.replace('%NAV%', ' '.join(f'<a href="#{x["id"]}">{x["name"]}</a>' for x in its)).replace('%BODY%', cards)
    page = page.replace('<script>', '<script>const PIC=' + json.dumps(uri) + ';document.querySelectorAll("img[data-src]").forEach(i=>i.src=PIC[i.dataset.src]);', 1)
    (HERE / '프롬프트.html').write_text(page); print(len(its), '장', len(page) // 1024, 'KB')


main()
