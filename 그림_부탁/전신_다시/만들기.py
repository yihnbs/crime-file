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
 'det': ('형사 (나)', '상장 전야', '삼십대 남자 형사. 헝클어진 짧은 검은 머리, 옅은 수염. 무릎까지 오는 베이지색 트렌치코트를 앞을 열고 입었다. 흰 셔츠, 짙은 빨간 넥타이, 검은 바지, 짙은 갈색 구두.', STAND),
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
OWN = {'det', 'sua', 'boss', 'sunja', 'jiho', 'guard', 'owner', 'kim'}          # 상장 전야. 자기 전신이 비율 본보기다
WOMEN = {'yeoreum', 'sera', 'sodam', 'hyesuk', 'boksun', 'malsuk', 'parkmallye'}   # 나머지 여자는 김다은, 남자는 마동철이 본보기
FACE = {
 'minsanghyeok': '38세 한국 남자, 강력팀 형사. 옆과 뒤를 바짝 깎은 아주 짧은 스포츠머리이고 관자놀이에 흰머리가 조금 섞였다. 각진 턱, 넓은 어깨, 굵은 일자 눈썹, 쌍꺼풀 없는 가는 눈. 한쪽 눈썹 끝에 오래된 작은 흉터가 있다. 수염과 안경은 없다. 진한 와인색 목폴라 스웨터 위에 회색 모직 코트를 입었다. 넥타이와 트렌치코트는 없다. 피곤하지만 차분하고 쉽게 안 속는 얼굴.\n\n표정:\n왼쪽 위: 보통. 입을 다물고 앞을 담담하게 본다.\n오른쪽 위: 의심. 눈을 가늘게 뜨고 옆을 본다. 한쪽 눈썹이 조금 올라갔다.\n왼쪽 아래: 난처함. 눈썹이 처지고 눈을 내리깔았다. 이마에 땀이 한 방울 있다.\n오른쪽 아래: 엄함. 눈썹을 세게 모으고 앞을 똑바로 노려본다.',
 'parkmallye': '74세 한국 할머니, 병원에 입원한 환자. 귀 밑까지 오는 곧은 새하얀 단발머리를 한쪽만 자주색 머리핀으로 넘겼다. 파마머리나 쪽 찐 머리가 아니다. 얼굴이 갸름하고 볕에 그을렸고, 눈가에 웃음 주름이 깊다. 목에 줄 달린 돋보기안경을 걸고 있고 얼굴에는 안 썼다. 연분홍 세로줄 환자복 위에 진한 보라색 누빔 조끼를 입었다. 앞치마는 없다. 정 많고 할 말은 하는 얼굴.\n\n표정:\n왼쪽 위: 보통. 입을 다물고 푸근하게 본다.\n오른쪽 위: 불안함. 눈은 옆을 보고 입을 꾹 다물었다.\n왼쪽 아래: 슬픔. 눈썹이 처지고 눈가가 촉촉하다.\n오른쪽 아래: 놀람. 눈을 크게 뜨고 입을 조금 벌렸다.',
}


def back(pink): return ('선명한 분홍색(#FF00FF)', '분홍색') if pink else ('선명한 초록색(#00FF00)', '초록색')


def model(i): return i if i in OWN else 'kim' if i in WOMEN else 'guard'


def body(i, look, pose, pink):
    color, name = back(pink)
    keep = '두 번째 그림은 이 사람의 지금 전신이야. 몸 비율, 옷, 배치를 그대로 지켜 줘.' if i in OWN else '두 번째 그림의 사람, 머리 모양, 옷은 옮기지 마.'
    return f'''첫 번째 그림은 이 사람의 얼굴이고, 두 번째 그림은 몸 비율과 배치의 본보기야. 얼굴, 머리 모양, 옷 색은 첫 번째 그림 그대로, 비율과 배치는 두 번째 그림 그대로 그려 줘. {keep}

한국 추리게임에 쓸 도트 인물 전신 그림. 가로로 긴 3:2 한 장에 같은 사람의 전신을 셋 나란히 그린다. 왼쪽은 정면, 가운데는 오른쪽을 보는 옆모습, 오른쪽은 뒷모습.

비율: 2.5등신. 정수리에서 턱까지가 전체 키의 40%, 턱에서 발끝까지가 60%다. 머리를 이보다 크게 그리지 않는다. 어깨 너비, 팔 길이, 다리 길이는 두 번째 그림과 같다. 셋 다 머리끝부터 발끝까지 다 보이고, 키와 발 높이가 똑같고, 서로 닿지 않는다.

사람: 첫 번째 그림과 같은 얼굴의 한국 사람. {look} 표정은 첫 번째 그림과 같다.

자세: {pose}

그림체: 첫 번째 그림처럼 촘촘한 도트, 같은 외곽선과 칠하는 방식. 두 번째 그림의 큰 도트는 따라 하지 않는다. 눈, 코, 입, 안경이 또렷하고 흐린 곳이 없다.

배경은 무늬도 그림자도 없는 {color}. 사람과 옷, 물건에는 {name}을 쓰지 않는다. 바닥, 글자, 숫자, 로고는 넣지 않는다.'''


def face(look):
    return f'''올린 그림에서 도트 크기, 외곽선 굵기, 칠하는 방식, 네 칸 배치, 몸 크기와 자세만 똑같이 따라 하고, 사람은 아래 글대로 새로 그려 줘. 올린 그림의 사람과 옷은 옮기지 마.

한국 추리게임에 쓸 도트 인물 그림. 정사각형 한 장을 위아래 두 칸, 좌우 두 칸으로 똑같이 나눠 같은 사람의 가슴 위 정면 모습을 네 개 그린다.

사람: {look}

네 칸의 몸 위치, 크기, 옷, 머리 모양은 완전히 똑같고 표정만 다르다. 손은 안 보인다. 배경은 무늬도 그림자도 없는 선명한 초록색(#00FF00). 사람과 옷에는 초록색을 쓰지 않는다. 칸을 나누는 선, 글자, 숫자, 로고는 넣지 않는다.'''


def ratio_of(i, pink): return f'비율_{model(i)}{"_분홍" if pink else ""}.png'


def pictures():
    PIC.mkdir(exist_ok=True)
    for i, p in P.items():                       # 게임에 든 전신(칸 60×93, 첫 칸이 선 자세)을 정면, 옆, 뒤로 나란히
        sheet = Image.open(ASSETS / f'spr_{model(i)}_fine.png').convert('RGBA'); pink = len(p) > 4
        out = Image.new('RGB', (1248, 832), PINK if pink else GREEN)
        for k in range(3):
            one = sheet.crop((0, k * 93, 60, k * 93 + 93)); one = one.crop(one.getbbox()); one = one.resize((one.width * 8, one.height * 8), Image.NEAREST)
            out.paste(one, (208 + k * 416 - one.width // 2, 768 - one.height), one)
        out.save(PIC / ratio_of(i, pink))
    Image.open(ROOT / '그림_부탁/목격자_새얼굴/예시/1_얼굴_네칸_배치.png').convert('RGB').save(PIC / '얼굴_배치.png')
    for i, p in P.items():
        if i in FACE: continue
        im = Image.open(ASSETS / f'bust_{i}.png').convert('RGBA'); w = META.get(i, [im.width // 4])[0]
        one = im.crop((0, 0, w, im.height)).resize((w * 4, im.height * 4), Image.NEAREST)
        out = Image.new('RGB', (900, 900), PINK if len(p) > 4 else GREEN); out.paste(one, ((900 - one.width) // 2, 900 - one.height), one); out.save(PIC / f'얼굴_{i}.png')


def items():
    out = []
    for i, p in P.items():
        pink = len(p) > 4; ratio = ratio_of(i, pink)
        if i in FACE: out.append(dict(id=i + '_face', name=p[0] + ' 얼굴', where=p[1], ratio='1:1', images=['얼굴_배치.png'], labels=['배치 그림'], prompt=face(FACE[i])))
        out.append(dict(id=i, name=p[0] + (' 전신' if i in FACE else ''), where=p[1], ratio='3:2', images=[ratio] if i in FACE else [f'얼굴_{i}.png', ratio], labels=['비율 그림'] if i in FACE else ['얼굴 그림', '비율 그림'],
                        first='먼저 방금 만든 얼굴 그림을 첫 번째로 올린다' if i in FACE else '', prompt=body(i, p[2], p[3], pink)))
    return out


PAGE = '''<!DOCTYPE html><html lang="ko"><meta charset="utf-8"><title>전신 다시 그리기</title><style>
body{margin:0;background:#12162a;color:#e6e9f5;font:16px/1.65 "Apple SD Gothic Neo",sans-serif}main{max-width:1080px;margin:0 auto;padding:44px 24px 100px}
h1{font-size:28px;font-weight:500;margin:0 0 10px}h2{font-size:21px;font-weight:500;margin:0}p{margin:4px 0;color:#aab2d0}nav{margin:22px 0 0;line-height:2.1}nav a{color:#ffd98a;margin-right:16px;text-decoration:none}
section{border-top:1px solid #333b60;padding:28px 0;margin-top:28px;scroll-margin-top:0}.row{display:flex;gap:22px;align-items:flex-start;margin-top:14px}.row img{height:230px;display:block;margin-bottom:10px}
section>button{margin-top:14px}button{font:inherit;color:#12162a;background:#ffd98a;border:0;padding:8px 16px;cursor:pointer}button:hover{background:#ffe7b5}button:focus-visible{outline:2px solid #fff;outline-offset:2px}
pre{white-space:pre-wrap;font:inherit;font-size:15px;color:#c9d0e8;margin:14px 0 0;max-height:150px;overflow:auto;border-left:2px solid #333b60;padding-left:14px}
</style><main><h1>전신 다시 그리기</h1>
<p>한 사람마다 단추를 번호 순서대로 누르고, 누를 때마다 그림 만드는 곳에 붙여 넣는다. 얼굴 그림이 첫 번째, 비율 그림이 두 번째다.</p>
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
