"""대결 대본 한 벌(한국어·영어)에서 게임이 읽는 파일 셋을 만든다: 구조(content/witness/duel_mansu.json) + 글(lang/ko, lang/en)."""
import json, sys
from pathlib import Path
OUT = Path(sys.argv[1])                        # .../game/backend/content
class T:                                       # 글 한 토막
    def __init__(s, ko, en): s.ko, s.en = ko, en
def L(who, face, ko, en): return {"who": who, "face": face, "text": T(ko, en)}
def m(face, ko, en): return L("mansu", face, ko, en)
def me(ko, en): return L("me", 0, ko, en)
def d(ko, en, face=0): return L("det", face, ko, en)
def r(ko, en, face=0): return L("rookie", face, ko, en)
def n(ko, en): return L("", 0, ko, en)
DOTS = lambda f: {"who": "mansu", "face": f, "text": "……."}

D = {
 "npc": "mansu", "max": 5, "ease": 2,
 "people": {"wife": T("강 씨 아내", "Mr. Kang's wife"), "rookie": T("맹기우", "Maeng Giwoo")},
 # 수첩에 들어 있는 것. clues 는 사건의 단서 파일에서, items 는 아직 그 파일에 없는 새 단서
 "clues": ["BRUISE", "FOOT", "CLOTHES", "GATE", "RESTORE", "RAIL"],
 "items": {
  "CALL": {"name": T("강 씨 통화 기록", "Mr. Kang's call record"), "text": T("11월 20일 22:20~23:04. 병원에 있는 아내에게 건 전화. 44분 동안 한 번도 끊기지 않았다.", "November 20, 22:20 to 23:04. A call to his wife in the hospital. 44 minutes, never cut off once.")},
  "WHERE": {"name": T("도윤의 위치 기록", "Doyun's location log"), "text": T("위치 공유 앱에 남은 최도윤 자신의 위치.\n21:25~22:59 지하 1층\n23:00 5층", "Choi Doyun's own position, left in the location sharing app.\n21:25 to 22:59, basement level 1\n23:00, floor 5")},
  "LOAN": {"name": T("대출 회사 녹취", "Loan company recording"), "text": T("22:54~22:59 세라가 자기 방에서 한 통화. 22:58에 창밖에서 난 소리가 작게 섞여 있다. \"놔! 너까지…\"", "22:54 to 22:59, a call Sera made from her room. At 22:58 there is a faint voice from outside the window. \"Let go! You'll...\"")},
  "BAG": {"name": T("철물점 비닐봉지", "Hardware store bag"), "text": T("강 씨가 죽 보온병을 담아 온 봉지. 바닥에 젖었다 마른 영수증이 붙어 있었다. 11월 20일 18:40, 나사 여섯 개.", "The bag Mr. Kang carries his porridge flask in. A receipt had dried onto the bottom. November 20, 18:40, six screws.")},
  "TOOLBOX": {"name": T("공구통 사진", "Photo of the toolbox"), "text": T("경찰이 지하 관리실에서 찍었다. 공구통 맨 위 칸에 새 나사 네 개가 놓여 있다.", "Taken by the police in the caretaker's room in the basement. Four new screws lie in the top tray.")},
 },
 "told": [
  {"id": "T_ROOM", "npc": "doyun", "text": T("10시 45분쯤 관리실에 갔는데 아무도 없었어. 전화기만 스피커로 켜져서 '여보?' 하고 있더라.", "I went to the caretaker's room around 10:45 and nobody was there. Just the phone, on speaker, going 'Honey?'")},
  {"id": "T_BREATH", "npc": "doyun", "text": T("쿵 소리 듣고 바로 5층까지 뛰었는데, 아저씨가 벌써 옥상 문 앞에 서 있었어. 숨도 안 차더라.", "I heard the thud and ran straight up to floor 5, and Mr. Kang was already standing at the roof door. He wasn't even out of breath.")},
  {"id": "T_BEG", "npc": "sera", "text": T("10시 45분쯤 옥상에 올라가다가 들었어. 남자가 '한 번만, 한 번만' 하고 빌더라. 무서워서 내려왔어.", "Around 10:45 I was going up to the roof and I heard it. A man begging, 'Just this once, just this once.' I got scared and came back down.")},
  {"id": "T_PHONE", "npc": "sera", "text": T("구급차 왔을 때 아저씨가 네 휴대폰을 들여다보고 있었어.", "When the ambulance came, Mr. Kang was looking at your phone.")},
  {"id": "T_NWA", "npc": "sunja", "text": T("'놔! 너까지' 하는 소리가 바로 내 방 창밖에서 났어. 4층인데.", "'Let go! You'll' ... it came from right outside my window. And I'm on floor 4.")},
  {"id": "T_FOUR", "npc": "sunja", "text": T("강 씨가 네 번째 관리인이야. 앞에 셋은 사고가 날 때마다 그날로 쫓겨났어.", "Mr. Kang's the fourth caretaker. The three before him were thrown out the same day, every time there was an accident.")},
  {"id": "T_WIFE", "npc": "wife", "text": T("잠깐만 있어 보라길래 기다렸지. 대답이 없어서 조는 줄 알았어. 나도 약 먹고 졸았고.", "He told me to hang on a second, so I waited. No answer, so I thought he'd dozed off. I took my pills and dozed off too.")},
 ],
 "intro": [
  n("밤 아홉 시. 면회 시간이 끝났다.", "9 at night. Visiting hours are over."),
  m(0, "늦어서 미안해, 학생. 오늘 건 아직 뜨거워.", "Sorry I'm late, miss. It's still hot tonight."),
  me("아저씨. 앉아 보세요. 그날 밤 얘기 좀 해요.", "Mr. Kang. Please sit down. I want to talk about that night."),
  m(1, "…그래. 뭐 생각난 거라도 있어?", "...Sure. Did something come back to you?"),
  n("문이 한 뼘 열려 있다. 그 너머에 민상혁 형사가 서 있다.", "The door is open a hand's width. Detective Min Sanghyuk stands on the other side."),
  r("한여름 씨, 저도 문밖에 있어요. 막히면 저 부르세요.", "Ms. Han, I'm out here too. If you get stuck, call me."),
 ],
 "full": [
  m(0, "학생, 머리 아프겠다. 오늘은 그만하자.", "You'll give yourself a headache, miss. Let's stop for tonight."),
  n("강만수가 보온병을 챙겨 일어섰다. 민상혁이 문 앞을 막아섰다.", "Kang Mansu picks up the flask and stands. Min Sanghyuk steps into the doorway."),
  d("잠깐 쉬었다가 처음부터 다시 묻죠. 들은 말은 제가 다 적어 뒀습니다.", "We'll take a short break and ask again from the start. I've written down everything he said."),
 ],
 "again": [m(0, "…또 그 얘기야? 그래. 물어봐.", "...That again? All right. Ask.")],
 "twice": [m(0, "그건 아까도 봤잖아.", "You showed me that already.")],
 # 어느 판에서 내밀어도 같은 대답이 나오는 것 (줄을 안 가린다). 판마다 적은 것이 먼저다
 "always": [
  {"with": ["M8"], "kind": "near", "lines": [m(0, "꿈을 꿨나 보네. 머리를 다쳤으니까.", "You must have had a dream. You did hurt your head."), m(1, "…얼굴도 봤어?", "...Did you see the face, too?")]},
  {"with": ["M7"], "kind": "near", "lines": [m(1, "…그래. 꼭 잡고 있더라고.", "...Yes. You were holding on tight."), m(3, "아니, 그랬을 것 같다고.", "No, I mean, I expect you were.")]},
  {"with": ["BRUISE"], "kind": "near", "lines": [m(2, "…많이 아파?", "...Does it hurt much?"), m(1, "약 발라야겠네. 내가 사 올게. 내가.", "You'll want some ointment on that. I'll go and buy it. I will.")]},
  {"with": ["FOOT"], "kind": "near", "lines": [m(1, "비가 와서 그래. 다들 신발이 젖었지. …내가 닦을게.", "It's on account of the rain. Everybody's shoes are wet. ...I'll wipe it up.")]},
  {"with": ["T_PHONE"], "kind": "near", "lines": [m(1, "바닥에 있길래 주웠지. 구급차 기다리면서. 글씨가 작아서 하나도 못 읽었어.", "It was on the ground, so I picked it up. While we waited for the ambulance. The letters were too small to read.")]},
  {"with": ["T_FOUR"], "kind": "near", "lines": [m(2, "…그 할머니는 별걸 다 기억하네.", "...That old lady remembers every little thing."), m(1, "나까지 쫓겨나면 갈 데가 없긴 하지.", "If they throw me out too, I've nowhere to go, that's true.")]},
  {"with": ["GATE"], "kind": "wrong", "lines": [m(0, "나는 그 건물에서 먹고 자. 현관에 찍힐 일이 없지.", "I eat and sleep in that building. I've no reason to show up on the front door.")]},
 ],
 "wrong": [
  [m(0, "그게 무슨 상관이야.", "What's that got to do with it?")],
  [m(1, "학생, 나 피곤해. 엉뚱한 소리 하지 마.", "I'm tired, miss. Don't talk nonsense.")],
  [m(0, "…그걸 왜 나한테 물어.", "...Why ask me that?")],
  [m(1, "형사님이 시켰어? 그런 걸 물으라고.", "Did the detective put you up to this? Asking that sort of thing.")],
 ],
 "rounds": [
  {"id": "where", "title": T("그 시간에 어디 있었나", "Where he was that night"),
   "lack": T("그날 밤 관리실에 가 본 사람이 있을 것이다. 아직 그 얘기를 못 들었다.", "Someone must have gone by the caretaker's room that night. I haven't heard that story yet."),
   "lines": [
    {"id": "room", "face": 0, "text": T("그날 밤엔 관리실에 있었지. 집사람이랑 통화하느라.", "I was in the caretaker's room that night. On the phone with my wife."),
     "press": [me("한 번도 안 나가셨어요?", "You never went out, not once?"), m(1, "거기가 내 방인데 어딜 가. …창문 저거, 덜컹거리네. 내가 봐 줄까?", "It's my room, where would I go? ...That window's rattling. Want me to take a look?")]},
    {"id": "record", "face": 0, "text": T("10시 20분부터 11시 4분까지. 형사님이 통화 기록도 떼 봤어.", "From 10:20 to 11:04. The detective even pulled the call record."),
     "press": [me("44분이나요? 무슨 얘기를 그렇게 오래 하셨어요?", "44 minutes? What did you talk about for so long?"), m(1, "늘 하는 얘기지. 밥 먹었냐, 약 먹었냐. …나는 전화기를 귀에서 뗀 적이 없어.", "The usual. Did you eat, did you take your pills. ...That phone never left my ear.")], "opens": "ear"},
    {"id": "ear", "face": 1, "after": "ear", "text": T("통화하는 동안 전화기를 귀에서 뗀 적이 없어. 끝까지 얘기했어.", "The phone never left my ear the whole call. We talked right to the end."),
     "press": [me("마지막엔 무슨 얘기 하셨는데요?", "What did you talk about at the end?"), m(1, "…잘 자라고 했지. 뭐 다른 말을 했겠어.", "...I told her good night. What else would I say?")]},
    {"id": "last", "face": 0, "text": T("쿵 소리가 나길래 그제야 올라갔지. 다리가 이래서 내가 제일 나중이야.", "I heard a thud and only then did I go up. With these legs, I was the last one."),
     "press": [me("도윤이보다도 늦게요?", "Even later than Doyun?"), m(1, "젊은 애가 빠르지. 나는 난간 붙잡고… 아니, 계단 손잡이. 손잡이 붙잡고 올라갔어.", "A young man's quicker. I held the railing and... no, the banister. I held the banister on the way up.")]},
    {"id": "fell", "face": 2, "text": T("가 보니 학생은 쓰러져 있었어. …나는 그것밖에 몰라.", "When I got there you were lying on the ground, miss. ...That's all I know."),
     "press": [me("제가 어떻게 쓰러져 있었어요?", "How was I lying?"), m(2, "…엎드려서. 비를 다 맞고. 그 얘긴 그만하자.", "...Face down. Soaked through. Let's not talk about that.")]},
   ],
   "answers": [
    {"with": ["T_ROOM"], "on": ["room", "record", "ear", "last"], "kind": "break", "lines": [me("10시 45분에 도윤이가 관리실에 갔어요. 아무도 없고, 전화기만 '여보?' 하고 있었대요.", "Doyun went to your room at 10:45. Nobody there. Just the phone going 'Honey?'")]},
    {"with": ["T_WIFE"], "on": ["room", "record", "ear"], "kind": "break", "lines": [me("아주머니가 그러셨어요. 잠깐만 있어 보라더니 대답이 없었다고. 전화는 켜 두고 어디 가셨어요?", "Your wife told us. You said to hang on a second, and then no answer. You left the phone on. Where did you go?")]},
    {"with": ["T_BREATH"], "on": ["room", "ear", "last"], "kind": "break", "lines": [me("도윤이는 지하에서 바로 뛰었어요. 그런데 아저씨가 먼저 와 있었고, 숨도 안 찼대요. 지하에서 올라온 사람이 아니잖아요.", "Doyun ran straight up from the basement. But you were already there, and not even out of breath. You didn't come up from the basement.")]},
    {"with": ["T_BEG"], "kind": "near", "lines": [m(1, "남자가 어디 나 하나야? 도윤이도 있잖아. 나는 관리실에 있었고.", "Am I the only man there is? There's Doyun too. I was in my room.")]},
    {"with": ["WHERE"], "kind": "near", "lines": [m(0, "도윤이도 지하에 있었다고? 그럼 걔한테 물어봐. 내가 어디 있었나.", "Doyun was in the basement too? Then ask him. Ask him where I was.")]},
    {"with": ["CALL"], "kind": "wrong", "lines": [m(0, "그래, 그거. 거기 다 적혀 있잖아.", "Yes, that. It's all written down there.")]},
    {"with": ["BAG"], "kind": "near", "lines": [m(0, "아, 그 봉지. 집에 굴러다니길래 보온병 담아 왔지.", "Oh, that bag. It was lying around at home, so I put the flask in it.")]},
    {"with": ["RESTORE", "RAIL", "TOOLBOX"], "kind": "wrong", "lines": [m(1, "난간 얘기가 왜 나와. 나 관리실에 있었다니까.", "Why bring up the railing? I told you, I was in my room.")]},
   ],
   "broken": [DOTS(3), m(1, "잠깐 나갔다 온 거야. 잠깐.", "I just stepped out. Just for a bit."), me("어디를요?", "Where to?"), m(2, "…옥상.", "...The roof.")],
   "tracks": [
    {"id": "room", "on": ["room", "record", "ear"], "needs": ["T_ROOM"], "hints": [
      T("'관리실에 있었다'는 말이요. 거기가 자꾸 걸려요.", "'I was in the caretaker's room.' That's the part that keeps bothering me."),
      T("그 시간에 그 방 문을 열어 본 사람이 있었잖아요. 물건 말고, 들은 말 쪽이요.", "Someone opened that door that night. Not a thing, look in what people told you."),
      T("도윤 씨 말이요. 관리실에 아무도 없었다던 거. 그걸 '관리실에 있었다'에 내밀어 보세요.", "What Doyun said, that nobody was in there. Show that when he says he was in his room.")]},
    {"id": "call", "on": ["record", "ear"], "needs": ["T_WIFE"], "hints": [
      T("44분 통화요. 저는 엄마랑도 그렇게는 못 해요. 거길 캐물어 보세요.", "A 44 minute call. I can't even manage that with my mom. Press him there."),
      T("통화는 둘이 하는 거잖아요. 전화를 받은 쪽은 뭐라고 했더라.", "It takes two to make a call. What did the other end say?"),
      T("아주머니는 대답이 없었다고 하셨어요. 통화하고 있었다는 말에 그걸 내밀어 보세요.", "His wife said there was no answer. Show that when he says he was on the phone.")]},
    {"id": "last", "on": ["last"], "needs": ["T_BREATH"], "hints": [
      T("순서요, 순서. '제일 나중'이라는 말이요.", "The order. Where he says he was 'the last one.'"),
      T("먼저 뛰어 올라간 사람이 거기서 누굴 봤는지 들으셨죠.", "You heard who the one who ran up found standing there."),
      T("도윤 씨가 갔을 때 아저씨가 벌써 와 있었어요. 숨도 안 찼고요. 그걸 '제일 나중'에 내밀어 보세요.", "When Doyun got there Mr. Kang was already there, not out of breath. Show that against 'the last one.'")]},
   ]},
  {"id": "roof", "title": T("옥상에는 왜 갔나", "Why he went to the roof"),
   "lack": T("난간에 무슨 일이 있었는지 보여 줄 것이 아직 없다.", "I have nothing yet that shows what happened to the railing."),
   "lines": [
    {"id": "round", "face": 0, "text": T("밤마다 한 바퀴 돌아. 옥상 문이 열려 있길래 들여다본 거지.", "I do my rounds every night. The roof door was open, so I looked in."),
     "press": [me("아주머니랑 통화하시다가요?", "In the middle of a call with your wife?"), m(1, "…금방 올 줄 알았지.", "...I thought I'd be right back.")]},
    {"id": "told", "face": 0, "text": T("학생들이 있길래 비 오니까 내려가라고 했어. 그 말만 하고 내려왔지.", "You girls were there, so I told you to come down out of the rain. That's all I said, and I left."),
     "press": [me("정말 그 말만 하셨어요?", "That's really all you said?"), m(1, "그럼. 내가 학생들한테 무슨 할 말이 있어.", "Of course. What would I have to say to you girls?")]},
    {"id": "fine", "face": 0, "text": T("난간? 난간은 멀쩡했어. 고쳐 달란 사람도 없었고.", "The railing? The railing was fine. Nobody asked me to fix it, either."),
     "press": [me("난간 얘기는 제가 안 했는데요.", "I didn't say anything about the railing."), m(3, "…형사님이 자꾸 물으니까. 그래서 그래.", "...The detective keeps asking. That's why.")]},
    {"id": "touch", "face": 0, "text": T("사고 난 뒤로는 난간에 손도 안 댔어. 경찰이 만지지 말라잖아.", "I haven't laid a hand on the railing since the accident. The police said not to touch it."),
     "press": [me("고치려고 하신 적도 없고요?", "And you never meant to fix it?"), m(1, "나사야 사 뒀지. 사 두기만 했어. 여섯 개 그대로 있어.", "I bought screws, sure. I only bought them. All six are still there.")], "opens": "screws"},
    {"id": "screws", "face": 1, "after": "screws", "text": T("나사는 사 두기만 했어. 하나도 안 썼어. 여섯 개 그대로 있어.", "I only bought the screws. I didn't use a single one. All six are still there."),
     "press": [me("난간이 멀쩡한데 나사는 왜 사셨어요?", "If the railing was fine, why buy screws?"), m(1, "…사 두면 다 쓸 데가 있어. 관리인이 그런 거야.", "...There's always a use for them. That's a caretaker for you.")]},
   ],
   "answers": [
    {"with": ["T_BEG"], "on": ["round", "told"], "kind": "break", "lines": [me("세라가 들었어요. 10시 45분에 옥상에서 남자가 '한 번만' 하고 빌고 있었대요. 도윤이는 그때 지하에 있었고요.", "Sera heard it. At 10:45 a man on the roof was begging, 'Just this once.' And Doyun was in the basement then.")]},
    {"with": ["RESTORE"], "on": ["fine"], "kind": "break", "lines": [me("다인이가 네 번이나 보냈어요. 마지막은 그날 18시 2분. '내일 구청에 신고할게요.'", "Dain sent four texts. The last one was that day, at 18:02. 'I'm reporting it to the district office tomorrow.'")]},
    {"with": ["RAIL"], "on": ["fine", "touch", "screws"], "kind": "break", "lines": [me("그날 밤 사진엔 나사 구멍 두 개가 비어 있어요. 아침 사진엔 새 나사가 박혀 있고요. 밤사이에 누가 박았어요?", "In the photo from that night, two screw holes are empty. In the morning photo there are new screws in them. Who put them in overnight?")]},
    {"with": ["TOOLBOX"], "on": ["touch", "screws"], "kind": "break", "lines": [me("여섯 개를 사셨는데 공구통에는 네 개 있대요. 두 개는 어디 갔어요?", "You bought six, but there are four in your toolbox. Where did the other two go?")]},
    {"with": ["BAG"], "on": ["fine", "touch"], "kind": "break", "lines": [me("이 봉지 바닥에 영수증이 있었어요. 그날 18시 40분, 나사 여섯 개. 멀쩡한 난간에 나사는 왜요?", "There was a receipt in the bottom of this bag. That day, 18:40, six screws. Why buy screws for a railing that's fine?")]},
    {"with": ["BAG"], "on": ["screws"], "kind": "near", "lines": [m(0, "그래, 여섯 개. 사 두기만 했다니까. 세어 보든가.", "That's right, six. I only bought them, I told you. Count them if you like.")]},
    {"with": ["TOOLBOX"], "on": ["fine"], "kind": "near", "lines": [m(1, "관리인 공구통에 나사 있는 게 뭐가 이상해.", "What's strange about screws in a caretaker's toolbox?")]},
    {"with": ["RESTORE"], "kind": "near", "lines": [m(1, "…문자는 문자고. 난 문이 열려 있어서 올라간 거야.", "...The texts are the texts. I went up because the door was open.")]},
    {"with": ["T_BEG"], "kind": "near", "lines": [m(1, "세라가… 그걸 들었대?", "Sera... heard that, did she?"), m(0, "그게 난간이랑 무슨 상관이야.", "What's that got to do with the railing?")]},
    {"with": ["T_NWA", "LOAN"], "kind": "near", "lines": [m(2, "…그건 내가 내려온 다음이지.", "...That was after I came down.")]},
    {"with": ["T_ROOM", "T_WIFE", "T_BREATH", "WHERE"], "kind": "near", "lines": [m(1, "그래서 옥상 갔다고 했잖아. 그건 이제 됐잖아.", "I already said I went to the roof. We're done with that.")]},
   ],
   "broken": [DOTS(3), m(2, "…고치려고 했어. 비가 와서, 내일 박으려고.", "...I was going to fix it. It was raining, so I meant to do it tomorrow."), m(2, "하루만 있었으면 됐어. 그래서 하루만 봐 달라고 빌었어. 그게 다야.", "One more day was all I needed. So I begged her for one day. That's all it was."), me("다인이는 뭐라고 했어요?", "What did Dain say?"), m(2, "다 말하겠대. …내가 한 발 다가가니까 뒤로 물러섰어. 난간이 그렇게 갈 줄은 몰랐지.", "She said she'd tell everyone. ...I took a step, and she stepped back. I didn't know the railing would go like that."), n("보온병 뚜껑이 강만수의 손에서 미끄러져 바닥을 굴렀다.", "The lid of the flask slips from Kang Mansu's hand and rolls across the floor.")],
   "tracks": [
    {"id": "beg", "on": ["round", "told"], "needs": ["T_BEG"], "hints": [
      T("'그 말만 했다'는 거요. 정말 그 말만 했을까요?", "'That's all I said.' Was that really all?"),
      T("계단에서 그 소리를 들은 사람이 있었잖아요.", "Someone on the stairs heard it."),
      T("세라 씨가 들은 '한 번만'이요. 내려가라는 사람이 빌지는 않잖아요. '그 말만 했다'에 내밀어 보세요.", "The 'just this once' Sera heard. You don't beg when you tell someone to come down. Show it against 'that's all I said.'")]},
    {"id": "text", "on": ["fine"], "needs": ["RESTORE"], "hints": [
      T("난간 얘기요. 묻지도 않았는데 먼저 꺼내셨어요.", "The railing. He brought it up before you even asked."),
      T("고쳐 달라는 사람이 정말 없었는지는 다인 씨 휴대폰이 알아요.", "Whether nobody asked him to fix it, Dain's phone knows."),
      T("난간 문자 네 통이요. '고쳐 달란 사람도 없었다'에 그 기록을 내밀어 보세요.", "The four texts about the railing. Show that record against 'nobody asked me.'")]},
    {"id": "screw", "on": ["touch", "screws"], "needs": ["RAIL", "TOOLBOX"], "hints": [
      T("'손도 안 댔다'는 말이요. 한 번 더 캐물어 보세요.", "'I haven't laid a hand on it.' Press him on that once more."),
      T("밤에 찍은 거랑 아침에 찍은 거, 두 장을 나란히 보세요.", "One taken at night, one in the morning. Look at the two side by side."),
      T("밤엔 비어 있던 구멍에 아침엔 새 나사가 있었어요. '손도 안 댔다'에 난간 사진을 내밀어 보세요.", "The holes were empty at night and had new screws by morning. Show the railing photos against 'I haven't laid a hand on it.'")]},
   ]},
  {"id": "door", "title": T("난간이 꺾인 다음", "After the railing gave way"),
   "lack": T("그 사람이 내 옆까지 왔다는 걸 보여 줄 것이 아직 없다.", "I have nothing yet that shows he came right up to me."),
   "lines": [
    {"id": "push", "face": 2, "text": T("내가 민 게 아니야. 난간이 저절로 넘어갔어. 그건 진짜야.", "I didn't push her. The railing went over by itself. That's the truth."),
     "press": [me("그건 믿어요. 그다음을 말해 주세요.", "I believe that. Tell me what came next."), m(2, "…그다음은. 겁이 났지. 겁이 나서.", "...Next. I was scared. I was just scared.")]},
    {"id": "door", "face": 2, "text": T("무서워서 도망쳤어. 옥상 문까지 갔어. 거기서 다리가 풀렸어.", "I was scared and I ran. I got as far as the roof door. Then my legs gave out."),
     "press": [me("문까지 갔다가, 그다음에는요?", "You got to the door. And then?"), m(1, "그다음은… 문 앞에 서 있었지. 한 발짝도 안 움직였어. 학생 옆엔 간 적이 없어.", "Then... I stood at the door. I didn't move a step. I never went near you, miss.")], "opens": "never"},
    {"id": "never", "face": 1, "after": "never", "text": T("문 앞에서 한 발짝도 안 움직였어. 학생 옆엔 간 적이 없어.", "I didn't move a step from that door. I never went near you, miss."),
     "press": [me("한 발짝도요?", "Not one step?"), m(1, "…한 발짝도. 왜 자꾸 물어. 뭐 생각난 거 있어?", "...Not one. Why do you keep asking? Did something come back to you?")]},
    {"id": "dark", "face": 1, "gone": "saw", "text": T("학생이 그 애를 붙잡고 있는 줄은 몰랐어. 어두워서 아무것도 안 보였어.", "I didn't know you were holding on to her. It was dark, I couldn't see a thing."),
     "press": [me("아무 소리도 못 들으셨어요?", "You didn't hear anything either?"), m(1, "비가 그렇게 왔는데. 아무 소리도 안 났어.", "With that much rain? There wasn't a sound.")]},
    {"id": "saw", "face": 2, "after": "saw", "text": T("그래, 붙잡고 있는 거 봤어. 그래도 무서워서 못 갔어. 문 앞에 서 있기만 했어.", "All right, I saw you holding on. But I was too scared to go. I only stood at the door."),
     "press": [me("왜 말 안 하셨어요?", "Why didn't you say so?"), m(2, "…보고도 안 갔다는 말을 어떻게 해.", "...How do you tell someone you saw and didn't go?")]},
    {"id": "end", "face": 2, "text": T("그러고 서 있는데 도윤이가 올라왔어. 그게 다야.", "I was standing there like that when Doyun came up. That's all."),
     "press": [me("도윤이가 올 때까지 계속 서 계셨다고요.", "You just stood there until Doyun came."), m(1, "그래. 서 있었어. 계속.", "Yes. I stood there. The whole time.")]},
   ],
   "answers": [
    {"with": ["BRUISE"], "on": ["never", "dark", "saw", "end"], "kind": "why", "lines": [m(1, "멍? 그건 넘어질 때 찧은 거라며. 그게 나랑 무슨 상관이야.", "The bruise? They said you got it when you fell. What's that got to do with me?")]},
    {"with": ["FOOT"], "on": ["never", "dark", "saw", "end"], "kind": "why", "lines": [m(1, "발자국? 비 오는 날 신발 안 젖는 사람이 어딨어. 그게 나랑 무슨 상관이야.", "Footprints? Whose shoes don't get wet on a rainy day? What's that got to do with me?")]},
    {"with": ["BRUISE", "FOOT"], "on": ["door"], "kind": "near", "lines": [m(1, "문까지 갔다니까. …그다음은 안 물어봤잖아.", "I got to the door, I told you. ...You didn't ask what came next.")]},
    {"with": ["M7"], "on": ["dark"], "kind": "turn", "opens": "saw", "lines": [m(1, "…그래. 꼭 잡고 있더라고.", "...Yes. You were holding on tight."), me("안 보였다면서요.", "You said you couldn't see."), DOTS(3)]},
    {"with": ["T_NWA", "LOAN"], "on": ["dark"], "kind": "turn", "opens": "saw", "lines": [me("'놔! 너까지' 하는 소리는 창문 안쪽에서도 들렸어요. 아저씨는 옥상 문 앞에 있었잖아요.", "'Let go! You'll' ... people heard that from inside their windows. You were right at the roof door."), DOTS(3)]},
    {"with": ["M7"], "kind": "near", "lines": [m(2, "…꼭 잡고 있더라. 그래. 그랬어.", "...You were holding on tight. Yes. You were.")]},
    {"with": ["T_NWA", "LOAN"], "kind": "near", "lines": [m(2, "…그 소리는 지금도 들려.", "...I can still hear that.")]},
    {"with": ["CLOTHES"], "kind": "near", "lines": [m(2, "그래, 학생은 엎드려 있었지. 그건 나도 알아.", "Yes, you were face down. I know that much.")]},
    {"with": ["RAIL", "RESTORE", "BAG", "TOOLBOX"], "kind": "near", "lines": [m(2, "난간은 내 잘못이야. 그건 다 말했잖아. 더 할 말 없어.", "The railing's my fault. I've told you all that. I've nothing more to say.")]},
    {"with": ["T_BREATH"], "kind": "near", "lines": [m(1, "그래. 문 앞에 서 있었다고 했잖아. 도윤이도 그렇게 봤고.", "Yes. I said I was standing at the door. Doyun saw it too.")]},
    {"with": ["T_BEG"], "kind": "near", "lines": [m(2, "빌었어. 그래, 빌었다고 했잖아.", "I begged. Yes, I told you I begged.")]},
   ],
   "tracks": [
    {"id": "step", "on": ["door", "never", "saw", "end"], "needs": ["BRUISE", "FOOT"], "hints": [
      T("도망쳤다는 데까지는 맞는 것 같아요. 그다음을 안 말했어요. 거길 캐물어 보세요.", "I believe him up to where he ran. He skipped what came next. Press him there."),
      T("기억 말고요. 한여름 씨 몸에 남은 게 있잖아요.", "Not a memory. Something was left on you."),
      T("손등의 멍이요. '학생 옆엔 간 적이 없다'는 말에 그걸 내밀어 보세요.", "The bruise on your hand. Show it when he says he never went near you.")]},
    {"id": "voice", "on": ["dark"], "until": "saw", "needs": ["T_NWA", "LOAN", "M7"], "hints": [
      T("'몰랐다'는 말이요. 정말 몰랐을까요?", "'I didn't know.' Did he really not know?"),
      T("그 소리를 들은 사람이 한둘이 아니에요.", "More than one person heard that voice."),
      T("할머니가 들은 '놔! 너까지'요. 그걸 '몰랐어'에 내밀어 보세요.", "The 'Let go! You'll' the old lady heard. Show it against 'I didn't know.'")]},
   ],
   "why": {
    "ask": [d("한여름 씨. 그 말이 왜 거짓말인지, 직접 말씀해 보세요.", "Ms. Han. Tell him in your own words why that is a lie.")],
    "truth": T("한여름의 손등 멍에 찍힌 줄 세 개는 강만수의 신발 바닥 무늬다. 병원 복도에서 강만수의 보온병 의자 앞에 끝난 발자국과 같은 무늬다. 그러니 강만수는 문 앞에 서 있기만 한 게 아니라, 한여름의 옆까지 와서 손을 밟았다.", "The three bars in the bruise on Han Yeoreum's hand are the pattern of Kang Mansu's shoe sole. It is the same pattern as the footprints in the hospital corridor that end at the chair with Kang Mansu's flask. So Kang Mansu did not just stand at the door. He came right up to Han Yeoreum and stepped on her hand."),
    "parts": [T("손등의 멍(줄 세 개, 자국)은 신발(발자국, 발, 신발 바닥, 밑창)에 눌리거나 밟혀서 생긴 자국이다", "The bruise on the hand (three bars, the mark) was made by a shoe (a footprint, a foot, a sole) pressing or stepping on it"), T("그 신발이나 발은 강만수의 것이다", "That shoe or foot is Kang Mansu's")],
    "near": [m(2, "…그래서. 그게 뭐.", "...So. What of it."), d("조금만 더요. 무엇이 남긴 자국인지, 그게 누구 것인지. 둘 다 말씀하셔야 합니다.", "A little more. What left that mark, and whose it is. You have to say both.")],
    "wrong": [m(0, "무슨 소리야, 그게. 학생, 아직 다 안 나았네.", "What are you talking about? You're not well yet, miss.")],
    "cards": [
     {"id": "rail", "text": T("멍의 줄 세 개가 난간 살하고 같으니까요. 아저씨가 저를 난간에 밀었어요.", "Because the three bars in the bruise match the railing. You pushed me into it.")},
     {"id": "sole", "ok": True, "text": T("멍의 줄 세 개가 아저씨 신발 바닥하고 같으니까요. 그 발이 제 손 위에 있었어요.", "Because the three bars in the bruise match the soles of your shoes. That foot was on my hand.")},
     {"id": "days", "text": T("멍이 아직도 안 빠졌으니까요. 그날 밤에 생긴 게 맞잖아요.", "Because the bruise still hasn't faded. So it has to be from that night.")},
     {"id": "food", "text": T("아저씨가 날마다 죽을 들고 오니까요. 미안한 게 있는 거잖아요.", "Because you bring me porridge every day. You must feel sorry about something.")}],
    "hints": [
      T("멍 모양을 다시 보세요. 줄이 세 개죠. 같은 줄을 다른 데서도 보셨어요.", "Look at the shape of the bruise again. There are three bars. You've seen the same bars somewhere else."),
      T("복도 발자국이요. 줄 세 개짜리가 어느 의자 앞에서 끝났더라.", "The footprints in the corridor. Which chair did the ones with three bars end at?"),
      T("그 멍은 아저씨 신발 자국이에요. 그 발이 한여름 씨 손 위에 있었다는 거잖아요. 그대로 말하면 돼요.", "That bruise is the print of Mr. Kang's shoe. That foot was on your hand. Just say it like that.")]},
  },
 ],
 "finale": [
  DOTS(3),
  d("강만수 씨. 신발 바닥 좀 보여 주시겠습니까.", "Mr. Kang. Would you show me the soles of your shoes?"),
  m(1, "…이거는, 작업화가 다 똑같지.", "...These, well, work boots are all the same."),
  n("민상혁이 신발 바닥을 종이에 대고 눌렀다. 굵은 줄 세 개. 내 손등에 대자 꼭 맞았다.", "Min Sanghyuk presses the sole onto a sheet of paper. Three thick bars. Held against the back of my hand, they fit exactly."),
  m(2, "…지금은 기억 안 나도, 그날 학생도 다 봤잖아. 내가 비는 거.", "...You may not remember it now, but you saw it all that night, miss. Me begging."),
  m(2, "도망가려고 했어. 문까지 갔어. 그런데 학생이 불렀잖아. 도와 달라고.", "I was going to run. I got to the door. But you called me. You asked me to help."),
  m(2, "잡아 주려고 돌아선 거야. 정말이야.", "I turned back to grab hold of you. I swear."),
  m(2, "그런데 둘 다 올라오면, 내가 거기서 빌고 있었다고 말할 거 아니야.", "But if you both got back up, you'd tell them I'd been there begging."),
  n("아무도 말하지 않았다.", "Nobody speaks."),
  me("날마다 죽 들고 오신 건요?", "And the porridge, every day?"),
  m(1, "기억이 안 난다길래. …매일 물어봤지. 뭐 좀 생각나는 거 있냐고.", "They said you couldn't remember. ...So I asked you every day. Whether anything had come back."),
  me("다인이도 집에 가야 했어요.", "Dain had to get home too."),
  n("보온병에서 아직 김이 올라왔다.", "Steam is still rising from the flask."),
 ],
}

ko, en = {}, {}
def walk(o, path):
    if isinstance(o, T): ko[path], en[path] = o.ko, o.en; return "@"
    if isinstance(o, dict): return {k: walk(v, f"{path}.{k}" if path else k) for k, v in o.items()}
    if isinstance(o, list):
        ids = [v["id"] for v in o if isinstance(v, dict) and "id" in v]; named = ids and len(set(ids)) == len(o)
        return [walk(v, ".".join(filter(None, (path, v["id"] if named else str(i))))) for i, v in enumerate(o)]
    return o
bones = walk(D, "")
def dump(p, o, **kw): p.write_text(json.dumps(o, ensure_ascii=False, **kw) + "\n", encoding="utf-8")
dump(OUT / "witness/duel_mansu.json", bones, indent=1)
dump(OUT / "lang/ko/witness/duel_mansu.json", ko, indent=1); dump(OUT / "lang/en/witness/duel_mansu.json", en, indent=1)
print(len(ko), "글")
