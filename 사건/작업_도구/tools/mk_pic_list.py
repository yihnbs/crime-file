# 크라임씬 개편에 필요한 그림 목록을 HTML 한 장으로 만든다. 참고 그림은 파일 안에 넣어서 더블클릭만으로 열린다.
import base64, io, html, sys
from PIL import Image
R = '/Users/yubin/whiteout/'
OUT = sys.argv[1]
def thumb(p, w=300):
    im = Image.open(R + p).convert('RGB'); im.thumbnail((w, w)); b = io.BytesIO(); im.save(b, 'JPEG', quality=78)
    return 'data:image/jpeg;base64,' + base64.b64encode(b.getvalue()).decode()
LEAD = "올린 예시 배경 그림에서 도트 크기, 색 느낌, 명암 넣는 방식만 똑같이 따라 하고, 장면은 아래 글대로 새로 그려 줘. 예시에 있는 건물이나 사람은 그대로 옮기지 마.\n\n"
LEAD_OBJ = "올린 예시 그림에서 도트 크기, 외곽선 굵기, 색 느낌만 똑같이 따라 하고, 물건은 아래 글대로 새로 그려 줘. 예시에 있는 장면이나 사람은 옮기지 마.\n\n"
SC = " 가로로 긴 화면(16:9)을 꽉 채운 게임 장면 한 장. 굵고 어두운 외곽선, 차분한 색, 명암 두세 단계의 선명한 픽셀 아트. 사람은 한 명도 없다. 글자와 말풍선은 없다. 맨 오른쪽 아래 구석은 비워 둔다."
OB = " 정사각형 한 장 한가운데에 물건 하나만 크게 그린다. 굵고 어두운 외곽선, 차분한 색, 명암 두세 단계의 선명한 픽셀 아트. 배경은 무늬 없는 선명한 초록색(#00FF00) 한 가지로 꽉 채운다. 물건에는 초록색을 쓰지 않는다. 글자, 바닥 그림자, 손은 없다. 맨 오른쪽 아래 구석은 비워 둔다."
NIGHT, WARD, VIL = 'design/art_v2/scenes/예시/예시_밤.png', 'design/art_v2/scenes/예시/예시_병실.png', 'design/art_v2/scenes/예시/예시_마을.png'
# (사건, 묶음, 파일, 제목, 쓰는 곳, 크기, 꼭 필요함?, 참고 그림들, 프롬프트)
P = [
 ('기억을 잃은 목격자', '인물', 'bust_rookie.png', '신입 형사 맹기우 얼굴 (표정 넷)', '밤 대결의 힌트 단추와 대사창. 지금은 다른 인물의 색만 바꾼 임시 얼굴이 들어 있다.', '가로로 네 칸 · 초록 배경으로 받아서 내가 투명하게 딴다', True,
  [('game/frontend/assets/bust_mansu.png', '얼굴 크기, 네 칸 배치, 그림체를 맞춘다')],
  '올린 얼굴 그림에서 도트 크기, 외곽선 굵기, 네 칸 배치만 똑같이 따라 하고, 사람은 아래 글대로 새로 그려 줘. 예시의 사람은 옮기지 마.\n\n한국 추리게임에 쓸 도트 인물 그림. 같은 사람의 가슴 위 정면 모습 네 개를 가로로 나란히 그린다. 이십대 중반의 신입 형사. 잘 안 빗은 짧은 갈색 머리 한 가닥이 뻗쳐 있고, 조금 큰 남색 점퍼 안에 단추를 끝까지 채운 흰 셔츠를 입었다. 목에 빈 이름표 줄을 걸었다. 눈이 동그랗고 순해 보인다. 왼쪽부터 보통 표정, 옆을 힐끔 보는 표정, 걱정하는 표정, 깜짝 놀란 표정. 네 칸의 크기, 옷, 머리는 똑같다. 배경은 무늬 없는 선명한 초록색(#00FF00). 옷과 몸에 초록색을 쓰지 않는다. 글자는 없다.'),
 ('기억을 잃은 목격자', '장면', 'duel_ward.png', '밤 병실 (대결 배경)', '밤 대결 내내 깔리는 배경. 지금은 내가 찍은 임시 그림이 들어 있다.', '1920×1080 · 배경까지 꽉 채움(투명 아님)', True,
  [(NIGHT, '그림체 예시'), ('design/art_v2/scenes/예시/예시_병실.png', '같은 장소. 모양과 색을 맞춘다')],
  LEAD + '한국 추리게임에 쓸 도트 그림. 비 오는 밤의 1인 병실을 환자 침대에 앉은 눈높이에서 정면으로 본 장면. 전체가 어두운 남색이고 가운데 벽만 은은하게 밝다. 왼쪽에 빗물이 흐르는 창문, 창틀 틈에 작게 접은 종이가 끼워져 있다. 오른쪽에 한 뼘 열린 문, 틈으로 복도의 노란 불빛이 들어온다. 가운데 조금 왼쪽 탁자에 흰 비닐봉지가 있고 갈색 보온병 뚜껑이 보인다. 화면 한가운데와 아래쪽 3분의 1은 인물과 대사창이 덮으니 비워 둔다.' + SC),
 ('기억을 잃은 목격자', '맵', 'map_mem_roof.png', '기억 속 옥상', '기억 속에서 걸어 다니는 맵. 어두운 부분은 게임이 덮는다.', '1920×1080 · 배경까지 꽉 채움(투명 아님)', False,
  [(NIGHT, '그림체 예시'), ('design/art_v2/scenes/w_roof.png', '같은 장소. 모양과 색을 맞춘다')],
  LEAD + '한국 추리게임에 쓸 도트 맵. 비 오는 밤 5층 빌라 옥상을 위에서 비스듬히 내려다본 한 장. 왼쪽 위에 열린 옥상 문, 가운데에 넓은 빈 바닥, 오른쪽 끝에 낮은 시멘트 턱과 쇠 난간. 빨랫줄과 물탱크가 가장자리에 있다. 걸어 다닐 바닥은 넓게 비운다. 난간은 멀쩡하다.' + SC),
 ('기억을 잃은 목격자', '맵', 'map_mem_room.png', '기억 속 다인이 방', '기억 속에서 걸어 다니는 맵.', '1920×1080 · 배경까지 꽉 채움(투명 아님)', False,
  [(NIGHT, '그림체 예시'), ('design/art_v2/scenes/w_phone.png', '같은 장소. 모양과 색을 맞춘다')],
  LEAD + '한국 추리게임에 쓸 도트 맵. 대학생이 사는 작은 방을 위에서 비스듬히 내려다본 한 장. 따뜻한 저녁 불빛. 침대, 책상과 의자, 옷걸이, 벽의 달력, 낮은 탁자 위의 작은 케이크 상자. 달력의 글자는 읽을 수 없는 점으로만 그린다. 가운데 바닥은 걸어 다니게 비운다.' + SC),
 ('기억을 잃은 목격자', '맵', 'map_said_office.png', '증언 속 지하 관리실', '도윤의 말로 들어가는 맵.', '1920×1080 · 배경까지 꽉 채움(투명 아님)', False,
  [(NIGHT, '그림체 예시'), ('design/art_v2/scenes/w_phone.png', '같은 장소. 모양과 색을 맞춘다')],
  LEAD + '한국 추리게임에 쓸 도트 맵. 밤, 낡은 빌라 지하의 좁은 관리실을 위에서 비스듬히 내려다본 한 장. 형광등이 누렇다. 아래쪽에 문, 문에서 마주 보이는 철제 책상과 빈 회전의자, 책상 위에 화면이 켜진 휴대폰, 벽의 열쇠판, 구석의 빨간 전기난로, 바닥에 닫힌 공구통. 가운데 바닥은 걸어 다니게 비운다.' + SC),
 ('기억을 잃은 목격자', '물건', 'w_toolbox.png', '공구통의 나사 네 개', '5장. 단서 「공구통 사진」. 없으면 도트로 찍은 작은 그림이 나온다.', '1024×1024 · 초록 배경으로 받아서 내가 투명하게 딴다', False,
  [('design/art_v2/scenes/w_button.png', '같은 사건의 작은 물건 그림. 이 크기감과 선 굵기로')],
  LEAD_OBJ + '한국 추리게임에 쓸 도트 그림. 뚜껑을 연 낡은 빨간 쇠 공구통을 위에서 비스듬히 본 모습. 맨 위 칸에 반짝이는 새 나사가 정확히 네 개 놓여 있다. 아래 칸에는 녹슨 드라이버와 펜치가 있다.' + OB),
 ('기억을 잃은 목격자', '장면', 'w_rail_photo.png', '도윤이 찍은 난간 사진', '4장 끝. 도윤이 "신고보다 먼저 찍은 사진"을 내놓을 때 화면 가득 보여 준다. 단서 「난간 사진 두 장」에도 쓴다.', '1920×1080 · 배경까지 꽉 채움(투명 아님)', True,
  [(NIGHT, '그림체 예시'), ('design/art_v2/scenes/w_roof.png', '같은 옥상. 난간 모양과 색을 맞춘다')],
  LEAD + "한국 추리게임에 쓸 도트 그림. 비 오는 밤, 5층 빌라 옥상의 쇠 난간을 휴대폰 플래시를 켜고 가까이에서 찍은 사진. 어두운 남색과 청록색 바탕에 플래시가 닿은 가운데만 희게 밝다. 난간 기둥이 시멘트 턱에 고정되는 네모난 쇠 받침이 화면 가운데에 크게 보인다. 받침에는 나사 구멍이 네 개 있는데 두 개에는 녹슨 나사가 박혀 있고 두 개는 까맣게 비어 있다. 난간은 바깥쪽으로 조금 휘어 있다. 쇠에 빗방울이 맺혀 있고 바닥에 물이 고였다. 멀리 가로등 불빛이 노랗게 번진다." + SC),
 ('기억을 잃은 목격자', '장면', 'w_office_phone.png', '아무도 없는 관리실', '5장. 도윤이 "관리실엔 아무도 없었어. 전화기만 켜져 있었어" 하고 털어놓을 때 한 번 나온다.', '1920×1080 · 배경까지 꽉 채움(투명 아님)', True,
  [(NIGHT, '그림체 예시'), ('design/art_v2/scenes/w_phone.png', '같은 사건의 실내 장면. 어두운 곳에 불빛 하나만 밝은 느낌')],
  LEAD + "한국 추리게임에 쓸 도트 그림. 밤, 낡은 빌라 지하의 좁은 관리실을 문밖 계단에 앉은 눈높이에서 들여다본 장면. 앞쪽은 어두운 계단과 열린 문틀이고, 문 안쪽만 형광등으로 누렇게 밝다. 방 안에는 낡은 철제 책상과 빈 회전의자가 있다. 의자는 책상에서 반쯤 돌아가 있다. 책상 위에는 화면이 밝게 켜진 휴대폰 하나가 놓여 있고, 그 옆에 식은 차가 든 컵과 보온병이 있다. 벽에는 열쇠가 여러 개 걸린 나무판과 달력이 있고 구석에 작은 전기난로가 빨갛게 켜져 있다. 방은 정돈되어 있고 아무도 없다." + SC),
 ('기억을 잃은 목격자', '장면', 'w_laptop_night.png', '혼자 켜진 노트북', '2장. 단서 「밤 11시 20분에 켜진 노트북」을 볼 때. 없으면 글로만 나온다.', '1920×1080 · 배경까지 꽉 채움(투명 아님)', False,
  [(NIGHT, '그림체 예시'), ('design/art_v2/scenes/w_phone.png', '같은 사건의 방 장면. 어두운 방에 화면 불빛 하나만 밝은 느낌')],
  LEAD + "한국 추리게임에 쓸 도트 그림. 밤, 불 꺼진 원룸의 작은 책상. 책상 위 노트북 한 대만 켜져 있어서 화면의 푸른 빛이 책상과 벽을 비춘다. 노트북 화면은 하얗게 비어 있다. 책상에는 머그컵, 머리끈, 대학 교재 몇 권이 있고 의자는 뒤로 밀려나 있다. 창밖으로 빨간 불빛과 파란 불빛이 번져서 커튼에 비친다. 벽에는 둘이 찍은 사진을 붙였던 자국만 있고 사진은 안 보인다." + SC),
 ('기억을 잃은 목격자', '물건', 'w_ring.png', '옥상에서 나온 커플링', '1장. 단서 「배수구의 반지」 그림. 없으면 글로만 나온다.', '1024×1024 · 초록 배경으로 받아서 내가 투명하게 딴다', False,
  [('design/art_v2/scenes/w_button.png', '같은 사건의 작은 물건 그림. 이 크기감과 선 굵기로')],
  LEAD_OBJ + "한국 추리게임에 쓸 도트 그림. 얇은 은반지 하나. 장식 없는 민무늬이고 살짝 긁혔다. 빗물이 한두 방울 맺혀 있다. 비스듬히 누워 있어서 안쪽 면이 조금 보이지만 새긴 글자는 읽을 수 없다." + OB),
 ('기억을 잃은 목격자', '물건', 'w_key_copy.png', '복사한 옥상 열쇠', '2장. 단서 「서랍 속 열쇠」 그림. 없으면 글로만 나온다.', '1024×1024 · 초록 배경으로 받아서 내가 투명하게 딴다', False,
  [('design/art_v2/scenes/w_button.png', '같은 사건의 작은 물건 그림. 이 크기감과 선 굵기로')],
  LEAD_OBJ + "한국 추리게임에 쓸 도트 그림. 새로 깎아서 반짝이는 황동 열쇠 하나. 머리 구멍에 흰 종이 꼬리표가 노란 고무줄로 묶여 있다. 꼬리표는 비어 있다." + OB),
 ('상장 전야', '장면', 'i_cafe_photo.png', '다은이 올린 카페 사진', '1일차 오후. 단서 「밤 9시 30분 카페 사진」. 처음엔 넷이 같이 있던 사진으로 보이고, 나중에 다시 들여다보게 되는 그림이다.', '1920×1080 · 배경까지 꽉 채움(투명 아님)', True,
  [('game/frontend/assets/gukbap_bg.png', '같은 사건의 가게 그림. 도트 크기와 색을 맞춘다'), ('design/art_v2/interro/kim.png', '사진을 올린 김다은. 손과 소매 색만 맞춘다')],
  "올린 가게 그림에서 도트 크기, 색 느낌, 명암 넣는 방식만 똑같이 따라 하고, 장면은 아래 글대로 새로 그려 줘. 인물 그림은 소매 색만 참고하고 얼굴은 그리지 마.\n\n한국 추리게임에 쓸 도트 그림. 밤, 회사 앞 작은 카페의 나무 테이블을 위에서 비스듬히 내려다보고 휴대폰으로 찍은 사진. 테이블 위에 아이스 아메리카노 네 잔이 있다. 세 잔은 반쯤 마셨고 빨대가 꽂혀 있다. 나머지 한 잔은 가득 찬 그대로이고 컵 겉에 물방울이 흘러 받침에 고였다. 테이블 가장자리로 세 사람의 손만 들어와 있다. 한 손은 브이를 하고, 한 손은 컵을 쥐고, 한 손은 사원증 줄을 만지작거린다. 가득 찬 컵 앞의 의자는 비어 있고 조금 빠져 있다. 창밖은 어둡고 가로등이 번진다. 따뜻한 노란 조명. 얼굴은 한 명도 나오지 않는다. 가로로 긴 화면(16:9)을 꽉 채운 게임 장면 한 장. 굵고 어두운 외곽선, 차분한 색, 명암 두세 단계의 선명한 픽셀 아트. 글자와 말풍선은 없다. 맨 오른쪽 아래 구석은 비워 둔다."),
 ('상장 전야', '물건', 'i_cardigan.png', '순자의 카디건', '1일차 오전. 단서 「얼굴을 덮은 카디건」 그림. 없으면 글로만 나온다.', '1024×1024 · 초록 배경으로 받아서 내가 투명하게 딴다', False,
  [('design/art_v2/interro/sunja.png', '오순자. 옷 색과 그림체를 맞춘다')],
  "올린 인물 그림에서 그림체와 옷 색만 참고하고, 사람은 그리지 마. 아래 물건만 그려 줘.\n\n한국 추리게임에 쓸 도트 그림. 반듯하게 개어 놓은 낡은 회색 털실 카디건 한 벌. 소매 끝에 보풀이 일었고 단추 하나는 색이 다른 것으로 바꿔 달았다. 주머니가 살짝 불룩하다." + OB),
 ('상장 전야', '물건', 'i_docs312.png', '결재 서류 312건', '1일차 오전. 단서 「결재 서류 312건」 그림. 없으면 글로만 나온다.', '1024×1024 · 초록 배경으로 받아서 내가 투명하게 딴다', False,
  [('game/frontend/assets/office_bg.png', '재무이사실. 책상 색과 그림체를 맞춘다')],
  "올린 사무실 그림에서 도트 크기와 색 느낌만 참고하고, 방은 그리지 마. 아래 물건만 그려 줘.\n\n한국 추리게임에 쓸 도트 그림. 두껍게 쌓인 결재 서류 한 뭉치. 검은 집게로 물려 있고 맨 위 장이 살짝 들려 있다. 종이마다 오른쪽 위 같은 자리에 똑같은 빨간 도장이 찍혀 있어서 옆에서 보면 빨간 점이 줄지어 보인다. 종이의 글씨는 읽을 수 없는 가는 줄로만 그린다." + OB),
 ('수상한 마을', '물건', 'v_flyer.png', '수배 전단', '둘째 날 밤. 탁 형사가 내미는 전단. 얼굴 칸은 비워 두고 게임에서 사진을 얹는다. (마을은 아직 게임에 안 넣으니 급하지 않다.)', '1024×1024 · 초록 배경으로 받아서 내가 투명하게 딴다', False,
  [(VIL, '그림체 예시')],
  LEAD_OBJ + "한국 추리게임에 쓸 도트 그림. 누렇게 바랜 종이 전단 한 장. 접었던 자국이 십자로 나 있고 네 귀퉁이에 테이프를 뗀 자국이 있다. 위쪽 가운데에 증명사진이 들어갈 네모 칸이 있는데 칸 안은 밝은 회색으로 비어 있다. 그 아래로 굵은 줄과 가는 줄이 몇 줄 있지만 글씨는 읽을 수 없게 뭉갠 줄로만 그린다. 맨 아래에 전화번호가 들어갈 긴 칸이 하나 있다." + OB),
 ('수상한 마을', '물건', 'v_bowls.png', '무늬가 다른 국그릇', '둘째 날 저녁. 단서 「내 그릇만 다르다」. (마을은 아직 게임에 안 넣으니 급하지 않다.)', '1024×1024 · 초록 배경으로 받아서 내가 투명하게 딴다', False,
  [('사건/수상한_마을/추가_그림/v_table.png', '같은 마을의 밥상. 그릇 모양과 색을 맞춘다')],
  LEAD_OBJ + "한국 추리게임에 쓸 도트 그림. 위에서 비스듬히 본 국그릇 두 개가 나란히 있다. 왼쪽 그릇은 무늬 없는 흰 사기그릇이다. 오른쪽 그릇은 테두리에 파란 꽃무늬가 둘러 있고 가장자리 한 군데가 아주 조금 이가 빠졌다. 두 그릇 모두 맑은 된장국이 담겨 김이 오른다. 숟가락은 없다." + OB),
 ('수상한 마을', '물건', 'v_pills.png', '할머니 약봉지', '둘째 날 밤. 단서 「안 먹은 약」. (마을은 아직 게임에 안 넣으니 급하지 않다.)', '1024×1024 · 초록 배경으로 받아서 내가 투명하게 딴다', False,
  [(VIL, '그림체 예시')],
  LEAD_OBJ + "한국 추리게임에 쓸 도트 그림. 흰 종이 약봉지 한 장과, 그 옆에 한 포씩 뜯어 쓰는 반투명 약포장이 길게 이어진 띠. 약포장마다 흰 알약이 두 알씩 들어 있고 하나도 뜯지 않았다. 약포장 띠는 흙이 조금 묻어 있다. 약봉지의 글씨는 읽을 수 없는 줄로만 그린다." + OB),
 ('수상한 마을', '물건', 'v_latch.png', '창고 문의 빗장', '셋째 날. 단서 「회관에서 뗀 빗장」. (마을은 아직 게임에 안 넣으니 급하지 않다.)', '1024×1024 · 초록 배경으로 받아서 내가 투명하게 딴다', False,
  [('사건/수상한_마을/추가_그림/v_door.png', '같은 마을의 문. 나무 색과 그림체를 맞춘다')],
  LEAD_OBJ + "한국 추리게임에 쓸 도트 그림. 굵고 긴 나무 빗장 하나. 오래 써서 손 닿는 가운데가 반질반질하고, 양 끝에 쇠 걸쇠에 걸렸던 홈이 깊게 패어 있다. 한쪽 끝에는 못을 뺀 구멍이 두 개 있다." + OB),
]
esc = html.escape
cases, groups = ['기억을 잃은 목격자', '상장 전야', '수상한 마을'], ['맵', '인물', '물건', '장면']
body = ''
for c in cases:
    items = [p for p in P if p[0] == c]
    body += f'<h2>{c} <small>{len(items)}장 · 꼭 필요함 {sum(p[6] for p in items)}장</small></h2>'
    # 꼭 필요한 그림이 든 묶음을 먼저 보여 준다
    for g in sorted(groups, key=lambda g: not any(p[1] == g and p[6] for p in items)):
        gi = sorted([p for p in items if p[1] == g], key=lambda p: not p[6])
        if not gi:
            continue
        body += f'<h2 class="who">{g} <small>{len(gi)}장</small></h2>'
        for (_, _, f, t, use, size, must, refs, pr) in gi:
            rf = ''.join(f'<figure><img src="{thumb(p)}" alt=""><figcaption><b>{esc(p)}</b><br>{esc(n)}</figcaption></figure>' for p, n in refs)
            body += f'''<section class="card" data-f="{f}"><h3><label><input type="checkbox" data-f="{f}"> {esc(t)}</label> <span class="{'must' if must else 'nice'}">{'꼭 필요함' if must else '있으면 좋음'}</span></h3>
<div class="row"><div class="ref"><b>같이 올릴 참고 그림</b>{rf}</div><div class="p"><p>파일 이름 <b>{f}</b></p><p>쓰는 장면: {esc(use)}</p><p>크기: <b>{esc(size)}</b></p><pre>{esc(pr)}</pre><button>프롬프트 복사</button></div></div></section>'''
    none = [g for g in groups if not any(p[0] == c and p[1] == g for p in P)]
    body += f'<p class="none">{", ".join(none)}: 새로 그릴 것 없음. 지금 있는 그림으로 된다.</p>'
CSS = '''<style>
body{background:#0c0e1a;color:#e3e2ea;font:16px/1.65 "Apple SD Gothic Neo",sans-serif;max-width:1040px;margin:0 auto;padding:40px 24px 120px}h1{font-size:30px}h2{margin-top:64px;font-size:24px;color:#ffd9a0}h2.who{margin-top:36px;color:#fff;font-size:20px}small{color:#98a0c4;font-weight:400;font-size:.7em}h3{margin:0 0 12px;font-size:18px}
section{padding:20px 0;border-top:1px solid #262a44}.row{display:flex;gap:24px}.ref{width:230px;flex:none;font-size:14px}.ref img{width:100%;display:block;margin-top:8px}figure{margin:0 0 12px}figcaption{color:#98a0c4;font-size:12px;word-break:break-all}.p{flex:1;min-width:0}.p p{margin:0 0 8px;color:#b9bfdc}pre{white-space:pre-wrap;background:#151932;padding:14px;margin:0;font:14px/1.6 inherit;font-family:inherit;max-height:250px;overflow:auto}
button{margin-top:10px;padding:9px 18px;background:#d8303f;color:#fff;border:0;font:inherit;font-size:15px;cursor:pointer}button.ok{background:#3c7d5f}
.must{color:#ff8b8b;font-size:14px;margin-left:8px}.nice{color:#98a0c4;font-size:14px;margin-left:8px}label{cursor:pointer}input[type=checkbox]{width:20px;height:20px;vertical-align:-3px;margin-right:6px;accent-color:#3c7d5f}
#top{position:sticky;top:0;background:#0c0e1a;padding:12px 0;font-size:20px;color:#ffd9a0;border-bottom:1px solid #262a44;z-index:2}.done{opacity:.45}.none{color:#98a0c4;font-size:14px}
@media(max-width:700px){.row{display:block}.ref{width:auto;margin-bottom:12px}}</style>'''
JS = '''<script>
const KEY='crimeboard-pic-list-v1';let done={};try{done=JSON.parse(localStorage.getItem(KEY)||'{}')}catch(e){}
const boxes=[...document.querySelectorAll('input[type=checkbox]')];
function show(){let n=0;boxes.forEach(b=>{b.checked=!!done[b.dataset.f];if(b.checked)n++;b.closest('section').classList.toggle('done',b.checked)});document.getElementById('top').textContent=boxes.length+'개 중 '+n+'개 완료'}
boxes.forEach(b=>b.onchange=()=>{done[b.dataset.f]=b.checked;try{localStorage.setItem(KEY,JSON.stringify(done))}catch(e){}show()});show();
document.querySelectorAll('button').forEach(b=>b.onclick=async()=>{const p=b.parentElement.querySelector('pre');try{await navigator.clipboard.writeText(p.textContent)}catch{const r=document.createRange();r.selectNodeContents(p);const s=getSelection();s.removeAllRanges();s.addRange(r);document.execCommand('copy');s.removeAllRanges()}b.textContent='복사했다';b.className='ok';setTimeout(()=>{b.textContent='프롬프트 복사';b.className=''},1500)})
</script>'''
must = sum(p[6] for p in P)
open(OUT, 'w').write(f'''<!DOCTYPE html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>크라임씬 개편: 새로 그릴 그림</title>{CSS}
<h1>크라임씬 개편: 새로 그릴 그림 {len(P)}장</h1>
<p>꼭 필요한 그림은 <b>{must}장</b>이고 나머지는 없어도 게임이 돌아간다. 왼쪽 참고 그림을 그림 AI에 같이 올리고 「프롬프트 복사」를 눌러 붙여 넣으면 된다. 다 그리면 <b>적힌 파일 이름 그대로</b> <b>사건/크라임씬_그림</b> 폴더에 넣어 줘. 그림이 오기 전에는 임시 그림이 같은 이름으로 들어가 있어서, 파일만 바꾸면 게임에 바로 나온다. 다 만든 그림은 제목 앞 네모를 눌러 표시해 둔다.</p>
<div id="top"></div>{body}{JS}</html>''')
print(len(P), must, round(len(open(OUT).read()) / 1024), 'KB')
