# 전 · 후를 나란히 붙인 그림. 문서에 넣을 것
from PIL import Image, ImageDraw, ImageFont
S='/private/tmp/claude-501/s/604077061137/scratchpad/ux/'; O='/Users/yubin/whiteout/사건/UIUX_화면/'
f=ImageFont.truetype('/System/Library/Fonts/AppleSDGothicNeo.ttc',22)
def pair(n,a,b,labels=('고치기 전','고친 뒤')):
    ims=[Image.open(S+x).convert('RGB').resize((800,450),Image.LANCZOS) for x in (a,b)]
    c=Image.new('RGB',(1610,486),'#0d1220'); d=ImageDraw.Draw(c)
    for i,(im,t) in enumerate(zip(ims,labels)): c.paste(im,(i*810,36)); d.text((i*810+2,4),t,font=f,fill='#98a1b8')
    c.save(O+n+'.jpg',quality=86)
B='before/1280_'; A='after/1280_'
for n,x in (('01_첫화면','01home'),('02_사건고르기','12cases'),('03_말걸기','06office_near'),('04_대화','07dialog'),('05_떠올리기','04recall'),('06_기억수첩','05wbook'),('07_노트북','09laptop_doc')): pair(n,B+x+'.png',A+x+'.png')
pair('08_나란히와_메모','n2/1280_b5_two.png','n2/1280_b7_word.png',('증거와 증언 나란히 보기','실에 적은 메모'))
pair('09_AI_끊김과_기억','ai/ipo_down.png','n2/1280_w9_reel.png',('AI가 끊겼을 때: 친 말이 그대로 남는다','기억을 찾은 뒤: 여덟 칸 가운데 하나가 채워진다'))
