"""Episode 4. Draw at the plane of the original signs, including cropped animation layers."""
from functools import lru_cache

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from gfx import GFX, ORIG, font


@lru_cache(None)
def face(size):
    return ImageFont.truetype(font.TTF, size)


class Stills:
    def __init__(self):
        self.images = {}
        self.rects = {}

    def frame(self, name):
        self.key = 'bg/4_03' + name
        self.im = self.images.setdefault(self.key, Image.open(ORIG / (self.key + '.png')).convert('RGBA'))
        self.original = self.im.copy()
        self.keep = None

    def protect(self, *points):
        self.keep = Image.new('L', self.im.size)
        ImageDraw.Draw(self.keep).polygon(points, 255)

    def commit(self, img, x, y):
        r = max(0, x), max(0, y), min(x+img.width, self.im.width), min(y+img.height, self.im.height)
        if r[2] <= r[0] or r[3] <= r[1]:
            return
        self.rects.setdefault(self.key, []).append((r[0], r[1], r[2]-r[0], r[3]-r[1]))
        self.im.alpha_composite(img, (x, y))
        if self.keep:
            self.im.paste(self.original, mask=self.keep)

    def put(self, x, y, w, h, text='', color='ffffff', paper=None, *, left=False,
            size=None, vertical=False, bold=False, blur=0, slope=0, lean=0, edge=None):
        """A baseline with slope, and optional perspective shear down the left edge."""
        height, width = (w, h) if vertical else (h, w)
        img = Image.new('RGBA', (width, height), '#'+paper if paper else None)
        if text:
            f = face(size or max(8, int(height*1.08)))
            stroke = max(1, height//20) if bold or edge else 0
            box = f.getbbox(text, stroke_width=stroke)
            glyph = Image.new('RGBA', (box[2]-box[0], box[3]-box[1]))
            pen = ImageDraw.Draw(glyph)
            if f.size <= 11:
                pen.fontmode = '1'
            pen.text((-box[0], -box[1]), text, fill='#'+color, font=f, stroke_width=stroke,
                     stroke_fill='#'+(edge or color))
            glyph = glyph.resize((min(width, glyph.width), min(height, glyph.height)), Image.Resampling.LANCZOS)
            img.alpha_composite(glyph, (0 if left else (width-glyph.width)//2, (height-glyph.height)//2))
        if vertical:
            img = img.transpose(Image.Transpose.ROTATE_270)
        if slope or lean:
            dx, dy = round(h*lean), round(w*slope)
            ox, oy = min(dx, 0), min(dy, 0)
            img = img.transform((w+abs(dx), h+abs(dy)), Image.Transform.AFFINE,
                                (1, -lean, ox-lean*oy, -slope, 1, oy-slope*ox), Image.Resampling.BICUBIC)
            x += ox
            y += oy
        if blur:
            img = img.convert('RGBa').filter(ImageFilter.GaussianBlur(blur)).convert('RGBA')
        self.commit(img, x, y)

    def clean(self, x, y, w, h):
        mask = np.zeros((self.im.height, self.im.width), np.uint8)
        mask[y:y+h, x:x+w] = 255
        rgb = cv2.inpaint(np.asarray(self.im.convert('RGB')), mask, 3, cv2.INPAINT_NS)
        self.commit(Image.fromarray(rgb[y:y+h, x:x+w]).convert('RGBA'), x, y)


def phones(s):
    p = s.put
    s.frame('ka1_F_010C')
    for x,y,w,h,t in [(144,0,220,27,'Makoto Itou'), (143,31,220,27,"I'm sorry!")]:
        p(x,y,w,h,t,'444959','ffffff',left=True,size=21)
    p(93,63,282,175,paper='ffffff')
    for i, line in enumerate(("I'm so sorry about today!", "I really, really am. Can we",
                              "talk tomorrow? If you can", "forgive me, could we go to",
                              "the festival together?", "I'll wait for your reply.")):
        p(99,65+28*i,272,26,line,'464959',size=20,left=True)
    s.clean(98,292,47,23)
    s.clean(328,292,44,23)
    p(97,292,79,23,'Options',size=17)
    p(297,292,72,23,'Send',size=17)
    s.frame('ka_G01_004B')
    s.clean(203,39,131,20)
    p(204,39,190,20,'New message',size=18,left=True)
    p(226,66,200,17,'Kotonoha Katsura <kotonoha@sakakino.ne.mayo>','434348','ffffff',size=10,left=True)
    p(226,90,200,15,"Can't make it",'434348','ffffff',size=13,left=True)
    p(226,136,200,16,"We're in a class meeting.",'434348','ffffff',size=13,left=True)
    s.clean(203,162,148,34)
    for i,t in enumerate(("We're in a class meeting.", "I don't think I can make it", "to lunch. Sorry.")):
        p(205,163+i*17,211,17,t,'18356c',size=15,left=True)
    for x,y,w,t in [(222,311,34,'Options'),(300,290,42,'Select'),(387,311,33,'Send')]:
        s.clean(x,y,w,14)
        p(x-1,y,w+2,14,t,size=12)
    s.frame('sb_A02_003B')
    for y,t in [(20,'From: Setsuna'),(43,'Title: Now'),(88,'The committee meeting just ended.')]:
        p(183,y,273,24,t,'576e8a','ffffff',size=18,left=True)
    for x,w,t in [(181,50,'Options'),(405,50,'Reply')]:
        p(x,331,w,17,t,'ffffff','ff8406',size=14)
    s.frame('sb_M_001')
    p(193,92,292,45,paper='ffffff')
    p(242,2,52,23,paper='ffffff')
    for x,y,t in [(199,1,'From: Setsuna'),(192,70,"I sent Itou your way, so don't"),
                  (190,97,'come back!  Setsuna')]:
        p(x,y,291,28,t,'082c5a','ffffff',size=19,left=True,slope=.067,lean=-.07)
    p(173,333,54,18,'Options','ffffff','f76b00',size=14,slope=.067)
    s.frame('sb_G04_013')
    s.clean(119,58,213,39)
    p(125,57,394,41,'[New Message]','0b1016',size=32,left=True)
    for i,t in enumerate(("I sent Itou your way,", "so don't come back!")):
        p(122,108+53*i,403,52,t,'0c0a0c','ffffff',size=35,left=True)
    s.frame('kb_I07_021')
    # Remove the dark lettering before applying the shear to the speed dial rows.
    for i in range(3):
        p(296+i*13,98+i*72,176,34,paper='fed8e3',slope=-.17,lean=.18)
    p(274,39,190,30,'Speed Dial','ffffff','e50054',size=26,slope=-.17,lean=.18,bold=True)
    for i, item in enumerate(('Home','Sekai Saionji','Makoto Itou','')):
        p(121+i*13,101+i*72,88,31,'Speed Dial 0'+str(i+1),'6a142e','fac3d5',size=18,slope=-.17,lean=.18)
        if item:
            p(297+i*13,92+i*72,175,35,item,'730f29','fed8e3',size=26,slope=-.17,lean=.18)


def boards(s):
    p = s.put
    s.frame('kas_D_009')
    s.clean(277,59,89,40)
    p(210,60,238,42,'New Seats','ffe9d2',size=32,blur=.6)
    s.frame('kas_C_003')
    for x,y,w,h in [(88,79,74,160),(189,77,69,172),(263,77,72,155),(393,80,185,146)]:
        s.clean(x,y,w,h)
    cream='f5d09b'
    p(110,76,415,29,'Class Rep Election Results',cream,blur=.6,size=25)
    for x,title,names in [(104,'Girls',[('Kiyoura',17,0),('Takeuchi',15,1),('Okubo',12,2)]),
                          (338,'Boys',[('Tanaka',38,0),('Sawanaga',2,2)])]:
        p(x,107,100,22,title,cream,size=20,blur=.6)
        for i,(n,votes,row) in enumerate(names):
            y=131+row*23
            p(x-1,y,100,22,n,cream,left=True,size=19,blur=.6)
            if not i:
                p(x-29,y,23,22,'◎','ee8239',blur=.6)
            rows=[votes] if votes<=20 else [20,votes-20]
            for r_idx,cnt in enumerate(rows):
                img=Image.new('RGBA',(108,22))
                d=ImageDraw.Draw(img)
                for j in range(cnt):
                    k=j%5
                    a=j//5*23+2
                    if k==4:
                        d.line((a-2,16,a+15,4),'#f5d09b',2)
                    else:
                        d.line((a+k*4,3,a+k*4,17),'#f5d09b',2)
                img=img.convert('RGBa').filter(ImageFilter.GaussianBlur(.45)).convert('RGBA')
                s.commit(img,x+102,y+r_idx*23+1)
    p(96,208,170,24,'Invalid: Mayo-chan (3)',cream,blur=.6,size=18)
    for n,y in [('kb_B00_001',84),('kb_B00_019.0',100)]:
        s.frame(n)
        s.clean(481,y,37,146)
        p(481,y,37,146,'Duties','e5e8ea',vertical=True,size=31,blur=.45)


def travel(s):
    p = s.put
    for n in ['kbk_J_001','kbk_J_004']:
        s.frame(n)
        p(293,5,91,28,'Sakakinocho','8b3014','ffe6c7',slope=.066,size=21)
        p(240,216,10,40,'Taxi','904521','ffecd1',vertical=True)
    for n in ['ka1_B01_005','ka1_B_004']:
        s.frame(n)
        p(613,61,26,13,'Exit','43362a','e0c561',size=11)
        p(225,141,19,11,'Rent','ffffff','c5555e',size=9)
        p(249,141,16,11,'Yaga','ffffff','91aa79',size=9)
        p(285,141,25 if n.endswith('005') else 37,11,'Trade','ffffff','91aa79',size=9)
    s.frame('ka1_B01_010')
    p(588,117,17,12,'Exit','393322','dbc879')
    p(288,178,15,10,'Rent','ffffff','c5555e')
    p(307,178,14,10,'Yaga','ffffff','91aa79')
    p(333,178,18,10,'Trade','ffffff','91aa79')
    s.frame('ka_E_001')
    p(160,16,18,84,'No Smoking','50556b','f0f6ff',vertical=True,size=13)
    p(296,31,21,11,'Haramihama','52444c','fffaff')
    s.frame('ka_E_002')
    p(211,74,109,20,paper='fafafa')
    p(239,75,53,17,'Haramihama','61616a',size=11,blur=.25)
    p(211,78,26,15,'Nishi-Harami','67646b',size=8)
    p(294,78,26,15,'Higashi-Harami','67646b',size=8)
    for n in ['ka1_H_001','ka1_H_004B','ka1_H_004D','ka_N_001','kbk_F_001','kbk_F_010A',
              'kbk_F_010B.0','kbk_F01_003A.0','sb_B_002A','sb_B_002D','sb_B_005B']:
        s.frame(n)
        dusk = n.startswith('sb') or n=='ka_N_001'
        if n.startswith('kbk'):
            x,y,w,a,b,ink,bg=102,45,139,54,124,'29252b','918d91'
        elif n.startswith('sb'):
            x,y,w,a,b,ink,bg=101,35,147,27,108,'c78649','fffcee'
        elif dusk:
            x,y,w,a,b,ink,bg=86,53,157,6,141,'a86a54','fffaf5'
        else:
            x,y,w,a,b,ink,bg=91,52,147,42,135,'45435e','a6a7b6'
        if n not in ('ka1_H_004B','sb_B_005B'):
            p(x,y,w,22,paper=bg)
            p(x+40,y,w-81,22,'Gakuenmae',ink,size=12,blur=.4)
            p(x,y+6,37,13,'Harasaka',ink,size=9)
            p(x+w-39,y,39,11,'Sutaku',ink,size=9)
            p(x+w-39,y+11,39,11,'Center',ink,size=9)
        p(a,b,40,58,'OUT','873f1c' if dusk else '212337','fff7e4' if dusk else 'e2dfed',
          vertical=True,size=22,bold=True,blur=1.4 if dusk else .85)
    for n in ['kbk_F01_003B.0','kbk_F01_003C.0','kbk_F_010C.0']:
        s.frame(n)
        p(214,49,27,18,'Center','48454a','9b9399',size=9)
    s.frame('sb_B_001')
    for x,yy in [(138,[15,53]),(372,[15,53,91,129,167,205,243])]:
        for y in yy:
            s.clean(x,y,12,13)
            p(x,y-1,30,13,'Rapid','805e41',size=10,blur=.4)
    for n,x,y in [('ka_J00_002',498,23),('kb_J_001',499,20),('sb_H05_001',499,20),
                  ('kbk_E01_027',494,13),('kbk_E_001',494,13),('sa_E_001',493,37),('kb_C02_002',498,22)]:
        s.frame(n)
        p(x,y,31,11,'Music Room','201920','70575b' if n=='kb_C02_002' else 'eeeef0',size=9)
    s.frame('sa_F00_008.0')
    p(38,111,47,41,'Art','827889','fffdfd',size=18)
    p(38,134,47,19,'Room','827889','fffdfd',size=16)
    s.frame('sb_L_003')
    p(220,0,260,16,'Cake          200 yen','514333','ad916f',size=18,blur=1.8)
    p(224,42,256,36,'Cake Set     300 yen','514333','ad916f',size=24,blur=1.8)
    p(224,78,254,20,'Choose any slice of cake.','514333','ad916f',size=14,blur=1.8)
    p(224,98,254,20,'Choice of tea or coffee.','514333','ad916f',size=14,blur=1.8)
    for n in ('sb_G03_012.0','sb_G03_014.0'):
        s.frame(n)
        # Clean cropped kanji along far-left menu border, and replace both kitchen wall notes.
        p(0,0,15,260,paper='c9aa7e')
        p(36,0,140,25,paper='f9f9f9')
        p(38,1,134,11,'Add lemon after pouring tea.','444444',size=9,blur=.4)
        p(38,12,134,11,'Serve milk on the side too.','444444',size=9,blur=.4)
        # Inside the pink circle on the lower sticky note: keep the pink ring, replace only the dark text.
        r,g,b=np.asarray(s.im).astype(int)[:,:,:3].transpose(2,0,1)
        pink=(r-b>28)&(r>160)
        s.keep=Image.fromarray(np.where(pink,255,0).astype('uint8'))
        p(46,143,72,39,paper='f2f2f2')
        p(52,148,60,8,'Chocolate cake','3a3a3a',size=8,blur=.3)
        p(50,157,58,8,'with whipped','3a3a3a',size=8,blur=.3)
        p(50,166,46,8,'cream.','3a3a3a',size=8,blur=.3)
        s.keep=None
    s.frame('sb_H08_001')
    s.clean(98,99,39,40)
    p(96,100,42,37,'Floor','867481',size=20)


def festival(s,x,y,w,h,paper='006868',ivory='d5dedf',ink='00383c',top=4,bot=4):
    """The teal poster has a light title flanked by six columns of event names."""
    side=w//3
    s.put(x,y,w,h,paper=paper)
    for j,txt in enumerate(('Plays • Band Concert • Skits','Mister and Miss Contest',
                            'Choir • Tea • Haunted House','Go and Shogi Tournament',
                            'Pet Bottle Rockets • Cooking','Professor Mathers Lecture')):
        a=x+j*side//3 if j<3 else x+w-side+(j-3)*side//3
        s.put(a+1,y+2,side//3-1,h-4,txt,ink,vertical=True)
    s.put(x+side,y+top,w-side*2,h-top-bot,'Sakakino Festival',ivory,vertical=True,size=max(11,h//7))


def lecture(s,x,y,w,h,paper='aaaaad',ink='231f24',blur=.4):
    for j,t in enumerate(('Special Lecture','Professor Mathers')):
        s.put(x+w*j,y,w,h,t,ink,paper,vertical=True,blur=blur)


def play(s,x,y,w,h,paper='65656a',slope=0):
    s.put(x,y,w,h,'Romeo and Juliet','52081e',paper,size=max(8,h-2),slope=slope)


def shogi(s,x,y,w,h):
    def row(left,top,width,height,t,c='201c22',bg='a3a381'):
        s.put(x+round(left*w),y+round(top*h),round(width*w),round(height*h),t,c,bg)
    row(.29,.04,.68,.08,'','730922','c0af17')
    row(.28,.09,.69,.19,'Challengers','730922','c0af17')
    row(.32,.27,.61,.17,'Wanted!','730922','c0af17')
    row(.02,.53,.95,.25,'Go vs Shogi')
    row(.02,.78,.95,.14,'Tournament')
    row(.02,.91,.95,.09,'Go and Shogi Clubs','722a1a')


def fire(s,x,y,w,h):
    s.put(x,y,w,h//8,"Don't miss the dance!",'eee6da','210e15')
    s.put(x,y+h//8,w,h*36//100,'FIRE!','e60075','330819',edge='ffbace')
    s.put(x,y+h*87//100,w,h*12//100,'Festival Committee','190c0a','df810d')


def corridor(s):
    p=s.put
    for n in ('ka1_D_001','ka1_E05_008','kb_I_001','sa_BA_003','sb_H06_007','sb_H06_018',
              'sb_K_002A','sb_K_002B.0','sb_K_002C.0','sa_D00_001A','sa_D00_001B.0','sa_D00_001C.0'):
        s.frame(n)
        if n.startswith('ka1'):
            p(535,97,54,151,paper='006562')
            festival(s,493,101,97,141,'006562','b1bdc1')
            lecture(s,340,102,11,94,'a5a0a2')
            cafes=[(175,115,46),(252,116,48)]
        elif n.startswith('sa_D'):
            if '001C' in n:
                s.protect((426,0),(640,0),(640,347),(426,347))
            p(412,95,39,113,paper='006267')
            festival(s,376,97,74,108,'006267','929ca3')
            lecture(s,260,98,8,70)
            cafes=[(133,107,37),(193,108,36)]
            if '.0' in n:
                p(212,108,18,6,'1-3','902838','e1bb82')
                cafes=[]
        else:
            p(375,94,32,106,paper='006065')
            festival(s,339,96,68,101,'006065','a7b3b7')
            lecture(s,233,97,7,67)
            cafes=[] if '.0' in n else [(116,107,34),(171,107,34)]
        for x,y,w in cafes:
            p(x,y,w,6,'Sakakino 1-3','902838','e1bb82')
    for n in ('ka1_E06_005','ka1_E06_013','kak_A_005','sa_B04_003','sa_B04_006',
              'sa_B04_010','sb_G00_001','sb_G00_006','sb_G04_002','sb_G07_009'):
        s.frame(n)
        festival(s,14,-8,46,118,'005960','a6b3bd')
    for tail in ('004','011_A','011_B.0','011_C.0','017A','017B.0','027C.0','029'):
        s.frame('kak_B_'+tail)
        if tail not in ('011_B.0','017B.0'):
            play(s,17,46,67,15,'838083')
            s.clean(93,94,38,42)
            p(92,93,40,42,'Floor','887681',size=19)
        if tail not in ('011_C.0','027C.0'):
            if tail=='029':
                s.protect((510,154),(535,130),(549,119),(564,120),(585,136),(590,169),
                          (609,184),(612,347),(510,347))
            festival(s,563,50,68,96,'00adad','ffffff','005f68')
            fire(s,545,160,66,97)
    # Split screens cut the same poster at different boundaries.
    for tail in ('00_002','01_001A','01_001B.0','01_001C.0','01_001D','02_001A','02_001B.0',
                 '02_001C','02_001D.0','02_001E','02_001F.0','03_003','04_001A.0','04_001B.0',
                 '04_001C','05_001A','05_001B','05_001D','05_001E.0','05_001E.3','06_001A',
                 '06_001B.0','07_001A.0','07_001B','08_001A.0','08_001B','09_001A.0','09_001B'):
        s.frame('kb_A'+tail)
        limit=640
        if tail=='05_001B':
            s.protect((0,0),(640,0),(640,173),(0,173))
        else:
            if tail in ('01_001C.0','02_001C','02_001D.0','04_001B.0'):
                limit=388
            if tail in ('02_001F.0','05_001E.0','05_001E.3'):
                limit=320
            if tail in ('06_001B.0','07_001A.0','08_001A.0','09_001A.0'):
                limit=360
            s.protect((limit,0),(650,0),(650,347),(limit,347))
        play(s,273,111,61,15,'737076',-.11)
        if limit>362:
            shogi(s,363,65,84,130)
            p(386,74,59,27,'Challengers','67001c','c0af17',slope=-.19,size=17)
            p(390,90,55,11,paper='c0af17')
            p(365,180,81,15,paper='a3a381')
            p(365,183,81,12,'Go and Shogi Clubs','6c221b','a3a381',slope=.05,size=9)
        if limit>574:
            festival(s,575,96,68,121,'006b6e')
    for n in ('kb_A00_001B.0','kb_A00_001B.2','kb_A00_001B.3','kb_A00_001C.0'):
        s.frame(n)
        a=np.asarray(s.im).astype(int)
        s.keep=Image.fromarray(np.where((a[:,:,1]-a[:,:,0]>20)|(a[:,:,0]>190),0,255).astype('uint8'))
        festival(s,19,109,46,144,'009495','ffffff','006164',top=16,bot=20)
    s.frame('kb_A00_001A_PAN')
    p(170,110,55,13,'Sakakino 1-3','a64442','f6d498',slope=.09)
    p(241,118,43,12,'Sakakino 1-3','ae5852','f6d498',slope=.10)
    for n,x,y,w,h,u,v in [('kb_A_001A',509,15,86,121,75,54),('kb_A_001C.0',509,15,86,121,75,54),
                          ('sa_D00_007',510,13,86,122,70,53),('sb1_C_002',512,11,86,121,73,50),
                          ('sb_H_002',516,10,88,124,68,49),('kb_C01_001_PAN',557,-2,93,129,79,39)]:
        s.frame(n)
        festival(s,x,y,w,h,'457f7d' if n in ('sb1_C_002','kb_C01_001_PAN') else '006c68')
        p(u,v,51,10,'Sakakino 1-3','86283a','d3a775',slope=.25)
        shogi(s,u+64,v+19,20,76)
    for n,x,y,w,h,door,ty,px,py in [('kb_C00_001_PAN',569,119,33,84,193,149,640,121),
                                    ('kb_I07_007PAN',589,130,37,91,175,162,668,132),
                                    ('sa_B05B_002',570,115,37,88,167,145,647,117)]:
        s.frame(n)
        festival(s,x,y,w,h,'008e96' if n!='sa_B05B_002' else '50897f')
        p(door,ty,17,9,'Art','867888','fffaff')
        p(door,ty+9,17,9,'Room','867888','fffaff')
        play(s,px,py,63,14,'555456')
        p(x-37,y+13,36,6,'Sakakino 1-3','672029','8e755d')
    for n in ['ka1_I_003','ka1_I_007','kb_C_014A']:
        s.frame(n)
        shift=n=='kb_C_014A'
        s.protect((0,184 if shift else 201),(640,184 if shift else 201),(640,348),(0,348))
        if shift:
            lecture(s,36,132,9,64,'bfd0ca')
            play(s,520,86,28,12,'928d8d',-.25)
            shogi(s,96,96,50,72)
        else:
            lecture(s,3,147,11,70,'b9cace')
            play(s,544,96,30,13,'999495',-.25)
            shogi(s,69,107,57,80)
    for n in ['kb_C_004','kb_C_007','kb_C_020B','kak_A_001','sb_L_002','sa_F_005',
              'ka1_I_001_PAN','sb_H03_007A','sb_H03_007B.0','sb_H03_007C.0']:
        s.frame(n)
        if n=='sa_F_005':
            fire(s,250,80,74,105)
            play(s,334,108,53,11)
        elif n.startswith(('ka1','sb_H')):
            if n.endswith('C.0'):
                s.protect((0,0),(211,0),(211,348),(0,348))
            else:
                s.protect((178,208),(191,162),(195,153),(201,151),(209,154),(214,171),(222,207))
            fire(s,176,125,53,77)
            play(s,236,147,40,8)
        elif n=='sb_L_002':
            s.protect((145,156),(155,144),(166,144),(173,161),(195,170),(197,151),(207,149),
                      (212,157),(214,136),(222,133),(230,135),(233,150),(246,162),(246,211),(140,211))
            fire(s,164,133,49,69)
            play(s,220,152,34,8)
        else:
            if n=='kak_A_001':
                s.protect((138,156),(149,140),(161,141),(167,161),(189,170),(191,151),(201,149),
                          (208,160),(215,147),(224,130),(240,145),(240,211),(133,211))
            fire(s,158,131,49,71)
            play(s,214,151,36,7)


def extras(s):
    p=s.put
    for n in ['kb_A_004A','kb_A_004B.0','kb_A_004C.0','kb_A_004B.2','kb_A_004B.3']:
        s.frame(n)
        if n.endswith(('.2','.3')):
            p(0,43,11,118,'Professor Mathers','312930','efeff1',vertical=True)
        else:
            if n.endswith('.0'):
                s.protect((379,0),(640,0),(640,348),(379,348))
            lecture(s,342,44,19,149,'efeff1',blur=.6)
            if not n.endswith('.0'):
                p(630,74,10,147,'Professor Mathers Lecture','06414a','007972',vertical=True)
    for n in ['kb_A_003.0','kb_A_008B.0']:
        s.frame(n)
        old=n.endswith('8B.0')
        ink='85521f' if old else '2e2930'
        paper='f4e4d4' if old else 'dededf'
        p(31,105,39,240,'Special Lecture',ink,paper,vertical=True,size=32,blur=1.3)
        s.protect((95,113),(128,96),(150,96),(159,108),(160,134),(65,180),(76,142))
        p(76,6,45,112,'Professor',ink,paper,vertical=True,size=31,blur=1.5)
        s.keep=None
        p(613,40,27,305,'Professor Mathers Lecture','6b4321' if old else '044749',
          '99652f' if old else '006866',vertical=True,blur=1.4)
    for n in ['sb_H03_001B.0','sb_H03_006B.0','sb_H03_006C.0']:
        s.frame(n)
        lecture(s,49,81,36,251,'bdcccc','282529',blur=2.2)
    s.frame('sb_H_006.0')
    lecture(s,502,-74,49,316,'ffffff',blur=3.5)
    for n,x,y,w,h in [('kb_C02_001_PAN.0',77,0,12,154),('kb_C02_007.0',105,48,9,114),
                      ('kb_J_002.0',118,-51,13,162),('sa_E01_004.0',47,44,11,152),
                      ('sa_E01_006.0',47,44,11,152),('sa_E07_001.0',47,44,11,152)]:
        s.frame(n)
        if '006' in n:
            s.protect((43,166),(48,119),(61,78),(74,53),(74,137),(61,125),(57,123),(48,161))
        if 'E07' in n:
            s.protect((67,134),(68,91),(76,71),(80,97))
        lecture(s,x,y,w,h,'fffdfb','393037',blur=1.2)
    s.frame('kb_C04_006_PAN.0')
    p(176,187,58,10,'Festival Committee','180e12','c87319')
    s.frame('ka1_I_006.0')
    play(s,604,103,33,12,'686568',-.84)
    s.frame('sa_D_006.0')
    r,g,b=np.asarray(s.im).astype(int)[:,:,:3].transpose(2,0,1)
    s.keep=Image.fromarray(np.where(((g-r>22)|(r>188))&(b>58),0,255).astype('uint8'))
    festival(s,558,77,57,153,'009d9d','e4f2f3','00616c')
    for n,x,y,w in [('ka1_D02_003A',606,116,32),('ka1_D02_003B.0',606,116,32),
                    ('ka1_E05_007_PAN',681,111,36),('ka1_E06_001',220,109,31),
                    ('ka1_E07A_002',600,114,31),('kak_A_003',608,119,32),
                    ('sa_C02_001',599,116,31),('sb_G07_007E',198,110,29),('sb_G07_013',608,119,32)]:
        s.frame(n)
        p(x,y,w,6,'Sakakino 1-3','95442a','d9b378')
    # The keys already have the English alphabet under their kana.
    s.frame('ka_A_007')
    for x,y,w,h in [(396,250,17,11),(422,279,16,10),(462,241,15,11),(449,306,16,10),
                    (491,265,16,11),(521,303,22,21),(493,345,14,11)]:
        key=Image.new('RGBA',(w,h),'#eaebed').rotate(41,expand=True)
        s.commit(key,x-key.width//2,y-key.height//2)
    for n in ['sa_E02_006.0','sa_E06_007.0']:
        s.frame(n)
        p(620,0,20,148,'Mathers Lecture','003838','056364',vertical=True)
        shogi(s,-16,44,35,120)
    for n in ['kb_I02_017B.0','kb_I02_018B.0','kb_I02_018D.0']:
        s.frame(n)
        if '017' in n:
            play(s,501,66,149,37,'555557')
        else:
            play(s,597,84,127,27,'575658')
    s.frame('sa_F00_012B.0')
    s.protect((0,0),(640,0),(640,348),(79,348),(81,318),(60,307),(84,261),
              (84,228),(106,226),(109,233),(162,163),(198,130),(207,62),(164,76),(136,46),(49,73))
    festival(s,56,55,145,285,'169b8a','c1dfc9','007d70')
    for n,x in [('sb_H03_003',195),('sb_H03_008PAN',244)]:
        s.frame(n)
        # Restore the vertical stripes from the unlettered band at the same x.
        for y,h in [(19,20),(268,51)]:
            band=s.original.crop((x+5,245,x+212,246)).resize((207,h))
            if y==19:
                band=s.original.crop((x+5,15,x+212,16)).resize((207,h))
            s.commit(band,x+5,y)
        p(x+6,19,201,20,'Sakakino Festival','0082ae',size=18,edge='ffffff')
        p(x+6,269,201,49,'Fortune Telling','ffffff',size=39,edge='e43566')


def orders(s):
    # The paper stack grows from frame to frame. Origins are the upper left
    # corners before rotation. Preserve the pins and the animated portrait strips.
    orders = {
        'juice': [('Orange juice',1),('Coffee',2),('Lemonade',3)],
        'tea': [('Cake set',2),('Cheesecake',1),('Lemonade',1),('Black tea',2)],
        'cake': [('Cake set',2),('Black tea',''),('Cheesecake',''),('Custard','')],
        'coffee': [('Coffee',1),('Cake set',1),('Milk tea',''),('Cheesecake',''),('Orange juice',1)],
        'sandwich': [('Sandwich',1),('Coffee',1)],
        'pie': [('Cake set',2),('Cola',1),('Cream puff',2),('Apple pie',1)],
        'apple': [('Apple pie',1),('Black tea',2)],
        'lemon': [('Lemonade',1),('Coffee',1)],
        'roll': [('Cinnamon roll',1),('Coffee',2),('Cola',2)]
    }
    for n in ['sa_B04_009','sb_G00_007A','sb_G00_007B','sb_G00_007C.0','sb_G07_007A',
              'sb_G07_007B','sb_G07_007C','ka1_E06_008B','ka1_E06_008C.0']:
        s.frame(n)
        if n.startswith('ka1'):
            slips=[(13,83,0,'lemon'),(174,48,0,'juice'),(405,49,0,'apple'),(320,8,-8,'tea'),
                   (73,-6,3,'juice'),(153,118,-8,'apple'),(511,110,11,'cake'),
                   (413,37,12,'sandwich'),(329,65,13,'roll')]
            pins=[(78,102),(138,11),(247,58),(395,1),(464,64),(553,121),(496,301),(249,165),(379,98),(194,346)]
            if n.endswith('.0'):
                s.protect((323,0),(536,0),(536,348),(323,348))
        elif n.startswith('sb_G07'):
            slips=[(126,48,0,'juice'),(359,49,0,'tea'),(271,8,-8,'tea'),
                   (249,112,0,'coffee'),(464,104,11,'cake'),(362,36,12,'sandwich')]
            pins=[(196,58),(347,0),(416,64),(316,117),(508,122)]
            if not n.endswith('A'):
                slips.extend([(9,75,0,'pie'),(243,91,-12,'coffee'),(479,-18,0,'juice')])
                pins=[(196,58),(347,0),(416,64),(80,86),(345,85),(548,0)]
            if n.endswith('C'):
                slips.extend([(146,123,-7,'tea'),(397,1,11,'cake'),(151,-35,12,'sandwich')])
                pins=[(80,86),(345,85),(548,0),(211,162),(455,35)]
        else:
            slips=[(78,34,0,'juice'),(317,34,0,'tea'),(225,-7,-8,'tea'),
                   (203,98,0,'coffee'),(419,92,11,'cake')]
            pins=[(150,44),(272,105),(374,51),(467,108)]
            if n.startswith('sb') and not n.endswith('A'):
                s.protect((0,107),(640,107),(640,233),(0,233))
                if n.endswith('.0'):
                    ImageDraw.Draw(s.keep).rectangle((337,0,595,347),255)
        for x,y,angle,k in slips:
            card=Stills()
            card.key=k
            card.keep=None
            card.im=Image.new('RGBA',(149,251),'#dedede')
            d=ImageDraw.Draw(card.im)
            d.rectangle((0,0,148,250),outline='#eeeef0')
            d.rectangle((8,30,141,239),outline='#00578b',width=2)
            for i in range(1,14):
                d.line((8,30+i*15,141,30+i*15),fill='#6e9bb1')
            d.line((91,30,91,239),fill='#648699')
            for a,b,w,t in [(76,2,66,'Class 1-3'),(10,16,130,'Sakakino Festival Order'),
                            (12,32,76,'Item'),(94,32,44,'Quantity')]:
                card.put(a,b,w,12,t,'00578b',size=11)
            for i,(item,count) in enumerate(orders[k]):
                card.put(14,47+15*i,74,12,item,'31313e',left=True,size=11)
                card.put(94,47+15*i,42,12,str(count),'31313e',size=11)
            mat=cv2.getRotationMatrix2D((0,0),-angle,1)
            mat[:,2]=(65,40)
            img=cv2.warpAffine(np.asarray(card.im.convert('RGBa')),mat,(280,336))
            s.commit(Image.frombytes('RGBa',(280,336),img.tobytes()).convert('RGBA'),x-65,y-40)
        mask=Image.new('L',s.im.size)
        for x,y in pins:
            ImageDraw.Draw(mask).ellipse((x-15,y-15,x+16,y+16),fill=255)
        s.im.paste(s.original,mask=mask)


def ghost(s,x,y,w,h,crowd=False):
    # Top lettering stays clear of the ghost's face and the flame in the corner.
    p=s.put
    dark='1c1b40'
    p(x+1,y+2,w*3//4,round(h*.24),paper=dark)
    p(x+1,y+1,w*3//4,round(h*.17),'Haunted','ed8c9e',size=max(8,h//7))
    p(x+w//2,y+round(h*.17),w//2-1,round(h*.2),'House','d8829e','282044',size=max(8,h//8))
    if not crowd:
        p(x+w//4,y+round(h*.78),round(w*.35),round(h*.10),'Visit!','be335e','faf2ed')
        p(x+round(w*.62),y+round(h*.84),round(w*.36),round(h*.07),'Sakakino','eee0ed','392550')
        p(x+round(w*.52),y+round(h*.91),round(w*.46),round(h*.08),'Class 1-4','ede9ef','402a56')


def haunted(s):
    p=s.put
    for tail in ['002A','002B.0','002B.2','002B.3']:
        s.frame('kb_A_'+tail)
        ghost(s,26,73,132,185)
        if tail!='002A':
            s.protect((322,0),(640,0),(640,348),(322,348))
        p(256,116,128,15,'Sakakino Festival 1-3','9a4045','d2af83',size=13)
    for tail in ['007A.0','009A.0']:
        s.frame('kb_A_'+tail)
        p(-32,83,80,51,'House','d8829e','292245',blur=1)
        p(-12,243,59,14,'Sakakino','ece5ed','3d2a53',blur=.8)
        p(-36,256,83,21,'Class 1-4','ece5ed','402955',blur=.8)
        p(172,102,42,19,'Sakakino','9a4045','d2af83',blur=1)
    for n in ('kb_I02_001','kb_I02_020B','kb_I02_026','kb_I02_032','kb_I03_012','kb_I03_017A',
              'kb_I03_017B.0','kb_I03_017C.0','kb_I03_017C.2','kb_I03_017C.3','kb_I03_017C.5',
              'kb_I03_017C.6','kb_K04_006','kb_K07_001','kb_L_005_R','sb1_C_001','sa_J05_009',
              'sb_G05_006','sa_B09_002','sa_B05A_002','sa0_B05A_002','sa_B05A_014A','kb_I07_031A',
              'sa_C02_010','kak_EB_006_PAN','sa_F01_001PAN','sa_F05_002PAN','sa_F05_014PAN','sa_J07A_002'):
        s.frame(n)
        dx=0
        if n.startswith('kb_I03_017C.'):
            dx={0:0,2:-94,3:-94,5:-206,6:-206}[int(n[-1])]
        if n.startswith(('kb_I03_017B','kb_I03_017C')):
            s.protect((428+dx,0),(640,0),(640,348),(428+dx,348))
        crowd=n in ('sa_B09_002','sa_F01_001PAN','sa_F05_002PAN','sa_F05_014PAN','sa_J07A_002')
        a,b,c,d,e,f,g,j,k,l=(222+dx,86,315+dx,102,405+dx,83,60,83,179+dx,186)
        if 'B05A' in n or n in ('sa_F05_014PAN','kb_I07_031A'):
            a,b,c,d,e,f,g,j,k,l=(217,81,313,98,407,78,62,87,173,186)
        if n=='sa_C02_010':
            a,b,c,d,e,f,g,j,k,l=(217,76,316,93,411,71,64,90,170,184)
        if n in ('kak_EB_006_PAN','sa_F01_001PAN','sa_F05_002PAN'):
            a,b,c,d,e,f,g,j,k,l=(240,78,342,96,442,75,65,91,192,190)
            if not crowd:
                a,c,k,l=243,344,196,188
        if n=='sa_J07A_002':
            a,b,c,d,e,f,g,j,k,l=(217,78,319,96,418,74,66,90,170,188)
        p(a+1,b+2,14,14,'Haunted','db7594','1a1a39')
        if not crowd:
            ghost(s,c,d,g*2//3-1,j+2)
            p(c+10,d+j+5,13,22,'Entry','df2333','ffffff',vertical=True,size=10)
        else:
            p(c+2,d+1,31,6,'Haunted','da86ab','201736')
        ghost(s,e,f,g,j,crowd)
        if not n.startswith('kb_I03_017C') and n!='sb_G05_006':
            p(k,l,17,9,'Check-in','252229','cdcbca',size=8)
    for n,x,y in [('sa_F04_002.0',432,228),('sa_F05_015.0',431,219),('sa_F05_019.0',431,219),
                  ('sa_F06_002.0',431,219),('sa_F06_002.3',371,219),('sa_J00_001.0',424,218),
                  ('sa_J01_001.0',424,218)]:
        s.frame(n)
        p(x,y,45,32,'Check-in','201d23','e2e1e4',size=19,slope=.06,lean=.31)
        a=x-219
        if n=='sa_F04_002.0':
            a=222
        if n.startswith('sa_J'):
            a=212
        r,g,b=np.asarray(s.im).astype(int)[:,:,:3].transpose(2,0,1)
        s.original=s.im.copy()
        s.keep=Image.fromarray(np.where((r>180)&((b>202)|(r-g>90)),0,255).astype('uint8'))
        p(a,84 if n.startswith('sa_J') else y-139,33,24,'Visit!','df0054','fffaff',size=15)
    for i in [0,2,3,5,6]:
        s.frame('sa_J07B_007A.'+str(i))
        s.protect((120,46),(161,43),(189,57),(216,87),(221,138),(125,135))
        ImageDraw.Draw(s.keep).polygon([(360,119),(379,95),(403,73),(443,45),(460,45),(460,144)],255)
        p(151,-4,255,94,'Haunted','eb7c97','191d54',size=54,blur=1)
        p(222,66,160,44,'House','eb7c97','24205d',size=40,blur=1)
        p(239,333,90,22,'Visit!','df245d','ffffff',blur=1.5)
    for n in ['sa_F01_003.0']+['sa_J07B_003.'+str(i) for i in (0,2,3,5,6,8,9)]:
        s.frame(n)
        s.protect((431,213),(464,213),(453,264),(431,264))
        p(427,229,42,30,'Check-in','1c1a28','e6e6e7',size=19,lean=.3)


def closeups(s):
    # Chip away only at the speech bubble and purple paper. Hair, uniforms and
    # faces pass over the same print at different positions in the close-ups.
    for n,x,y,w,h,a,b in [
        ('kb_I02_021.0',501,6,96,45,590,43),('kb_I04_005B.0',209,43,89,44,0,0),
        ('kb_I07_014.0',209,43,89,44,0,0),('kb_I07_004B.0',-45,0,145,62,83,85),
        ('kb_I07_019.0',49,39,119,54,158,82),('kb_I07_028.0',49,39,119,54,158,82),
        ('kb_K01_002.0',100,47,88,47,182,79),('kb_K03_006.0',146,21,89,41,0,0),
        ('kb_K05_005.0',-29,-15,107,57,0,0),('kb_K06_008PAN.0',39,0,123,55,0,0),
        ('kb_K06_010.0',39,0,123,59,0,0),('sa_F02_001.0',-49,-14,125,55,69,66),
        ('sa_J06_003A.0',-80,146,120,48,24,187),('sa_J06_003B.0',-80,146,120,48,24,187),
        ('sa_J09_007.0',438,9,94,45,528,45),('sb_I02_014B.0',362,25,131,59,471,82),
        ('sa_J03_001.0',0,0,0,0,224,91),('sa_J05_005.0',0,0,0,0,224,91),
        ('kb_I03_018.0',0,0,0,0,282,87),('kb_I04_004.0',0,0,0,0,282,87),
        ('kb_I07_022A.0',0,0,0,0,282,87),('sb_I02_014A.0',0,0,0,0,295,115),
        ('kb_K03_004A.0',0,0,0,0,548,51),('kb_K06_006.0',0,0,0,0,548,51)]:
        s.frame(n)
        r,g,blue=np.asarray(s.im).astype(int)[:,:,:3].transpose(2,0,1)
        if w:
            s.keep=Image.fromarray(np.where((r>175)&((blue>185)|(r-g>62)),0,255).astype('uint8'))
            s.put(x-1,y-3,w+5,h+6,'Visit!','eb1051','ffffff',size=h-4,blur=.65)
            s.original=s.im.copy()
        if a:
            visible=(((blue-r>22)&(blue-g>32))|((blue>164)&(blue>=r-2)&(r>105)))
            limit={'kb_I03_018.0':355,'kb_I04_004.0':357,'kb_I07_022A.0':340,
                   'kb_I07_028.0':205,'kb_I07_019.0':201,'kb_K01_002.0':217,
                   'sa_J06_003A.0':94,'sa_J06_003B.0':65,'sa_F02_001.0':138,
                   'kb_I07_004B.0':172,'sb_I02_014A.0':357}.get(n,640)
            visible[:,limit:]=False
            s.keep=Image.fromarray(np.where(visible,0,255).astype('uint8'))
            scale=1.4 if n=='sb_I02_014B.0' else (.85 if n.startswith(('kb_I02','sa_J09','sb_I02_014A')) else 1)
            w=round(137*scale)
            if 'K03' in n or 'K06' in n:
                s.put(a+42,b,100,25,'Sakakino','fffaff','452274',size=20)
            else:
                s.put(a,b+round(12*scale),w,round(63*scale),'Class 1-4','fffaff','612989',size=32)
                s.put(a+round(39*scale),b,w-round(39*scale),round(27*scale),'Sakakino','fffaff','472274',size=18)


def render():
    s = Stills()
    phones(s)
    boards(s)
    travel(s)
    corridor(s)
    extras(s)
    orders(s)
    haunted(s)
    closeups(s)
    for name,im in s.images.items():
        dest = GFX / 'out/festival' / (name+'.png')
        dest.parent.mkdir(exist_ok=True,parents=True)
        im.save(dest)
    print('festival',len(s.images),'textures')
    return s.images


if __name__ == '__main__':
    render()
