"""Episodes 1-3. Keep notebook panels separate so split-screen cuts retain their artwork."""
from functools import lru_cache

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import gfx


@lru_cache(None)
def face(size):
    return ImageFont.truetype(gfx.font.TTF, size)


def write(im, x, y, w, text, size=26, angle=6, color="18181a", blur=0):
    font = face(size)
    l, t, r, b = font.getbbox(text)
    mask = Image.new("L", (r-l, b-t))
    pen = ImageDraw.Draw(mask)
    if size <= 11:
        pen.fontmode = "1"
    pen.text((-l, -t), text, font=font, fill=255)
    if mask.width > w:
        mask = mask.resize((w, mask.height), Image.Resampling.LANCZOS)
    if angle:
        mask = mask.rotate(angle, Image.Resampling.BICUBIC, expand=True)
    if blur:
        mask = mask.filter(ImageFilter.GaussianBlur(blur))
    im.paste("#"+color, (x-mask.width//2, y-mask.height//2), mask)


def clear(im, x, y, r, b, color=None):
    if color:
        im.paste("#"+color, (x, y, r, b))
    else:
        mask = np.zeros((im.height, im.width), np.uint8)
        mask[y:b, x:r] = 255
        rgb = cv2.inpaint(np.asarray(im.convert("RGB")), mask, 3, cv2.INPAINT_TELEA)
        im.paste(Image.fromarray(rgb).crop((x,y,r,b)), (x,y))


def panel(im, x, y, w, h, angle, paper, ink, size, text):
    layer = Image.new("RGBA", (w,h), "#"+paper)
    lines = text.split("|")
    for i,line in enumerate(lines):
        if line:
            write(layer,w//2,round(h*(i+.5)/len(lines)),w-3,line,size,0,ink)
    layer = layer.rotate(angle,Image.Resampling.BICUBIC,expand=True)
    im.alpha_composite(layer,(x-layer.width//2,y-layer.height//2))


def render():
    images = {}

    def get(stem):
        key = "bg/"+stem
        if key not in images:
            images[key] = Image.open(gfx.ORIG/(key+".png")).convert("RGBA")
        return images[key]

    def note(names, box, text, angle=6, size=26):
        # Lift the near-black ink while leaving the light gray rulings in place.
        x,y,r,b = box
        lines = text.split("|")
        for name in names.split():
            im = get(prefix+name)
            region = im.crop(box)
            mask = region.convert("L").point(lambda v: 255 if v<215 else 0).filter(ImageFilter.MaxFilter(3))
            region.paste("white", (0,0,r-x,b-y), mask)
            for i, line in enumerate(lines):
                margin = min((b-y)*.33, abs(angle)*min(face(size).getlength(line),r-x)/115+size*.5)
                cy = round((b-y)*(i+.5)/len(lines))
                write(region, (r-x)//2, round(max(margin,min(b-y-margin,cy))), r-x-8, line, size, angle)
            im.paste(region,(x,y))

    prefix = "1_"
    note("A03_002D A03_002E", (100,0,455,170), "No.|I'm not hiding it!", 7)
    note("A03_002E", (160,174,580,333), "So you're dating her?|Ooh, look at you!")
    for box in [(100,0,220,170),(420,0,455,170),(160,174,220,333),(420,174,580,333)]:
        get("1_A03_002F").paste(get("1_A03_002E").crop(box),box)
    note("A03B_001B", (250,114,525,178), "What day is it?")
    note("A03B_002C", (215,13,357,78), "Of what?", 15)
    note("A04_001B", (160,0,438,157), "Of what?|So what if it is?", 14,24)
    note("A04_001C", (242,0,608,169), "It's that charm, right?|Sorry I ruined it...")
    note("A04_001D", (195,0,478,157), "So what if it is?|It's fine.", 14,24)
    note("A05_001", (65,69,308,260), "Of what?|No, it's not.", 15)
    note("A05_002", (306,33,613,286), "What day is it?|It's that charm, right?|Then why?")
    note("A06_001A", (213,174,580,344), "It's that charm, right?|It takes three weeks!|What day were you on?",6,22)
    note("A06_001B", (149,174,452,343), "Of what?|Day one...",15)
    note("A06_001D", (225,174,591,344), "What day were you on?|Sorry!|I won't spoil it next time.",6,22)
    note("B00_003C", (225,0,550,174), "You haven't told|anyone, have you?",15)
    note("B00_006B", (205,103,380,151), "It's a secwet!",6,22)

    prefix = "2_01_"
    note("G02_005", (194,124,403,218), "Ko...",-5,47)
    prefix = "2_01_R"
    top = (145,0,640,176)
    left = (35,0,466,179)
    note("_005C",top,"I don't think that was right.")
    note("00_001c 03_001",left,"What do you mean?|The kiss?",7)
    note("01_001d",(146,172,578,311),"Figure it out yourself!|Yeah! That was wrong!")
    note("02_003b 02_003c",top,"Figure it out yourself!|Don't ignore me, idiot!",6,30)
    note("02_003d 02_003e.0",top,"Don't ignore me, idiot!|Makoto, you barely said a word|to Katsura-san. She looked so lonely.",6,23)
    note("03_002b 03_002c",top,"Figure it out yourself!|Did you tell Katsura-san?")
    note("03_002c",(95,176,453,337),"The kiss?|How could I tell her?",7)
    msg = "I don't think that was right.|Figure it out yourself!|Did you tell Katsura-san?|You'd better not tell her!"
    note("03_003a",(265,0,640,290),msg,6,24)
    note("03_003b",(320,0,640,290),msg,6,23)
    note("03_003b",(21,0,266,315),"What do you mean?|The kiss?|How could I?|I know that.",-14,24)
    clear(get("2_01_R03_003b"),267,13,295,38,"ffffff")
    note("04_001b 04_001c 04_001d",top,"Figure it out yourself!|You kissed Katsura-san yesterday?!")
    note("04_001d 4_001e",(68,176,459,348),"The kiss?|Of course not, idiot!|I meant you and me, Sekai.",7,23)
    note("4_001e",top,"You kissed Katsura-san?!|I told you to forget about that!")
    note("05_001",left,"Katsura?|Our date yesterday?",7)
    note("05_001",(146,179,578,311),"Figure it out yourself!|Yeah! That was wrong!")
    note("07_001b 07_001c",top,"No, I mean at lunch!")
    note("07_001d 07_001e",top,"No, I mean at lunch!|Makoto... You didn't even talk|to Katsura-san! That's not right!",6,23)
    note("08_001b",left,"I'll talk to her next time.",7)
    note("09_001a 09_001b",top,"That's not right!|Katsura-san's shy. You have|to take the lead, Makoto!!",6,24)
    note("09_002b 09_002c",left,"It's fine.",7)
    note("09_002c",(150,179,610,344),"It ISN'T!!",6,69)
    note("09_004b",left,"I can't help it. Talking to you|is more fun, Sekai.",7)
    note("09_004D 09_004E",(12,0,465,172),"Talking to you is more fun, Sekai.|P.S. I'll apologize to Katsura later.|Happy now?",7,22)

    prefix = "2_01k_K"
    note("00_001B 00after_K02_001",(247,55,601,160),"Another fight?",6,31)
    note("01_001B 01after_K02_001",(247,55,620,160),"Did you fight with Katsura-san?")
    high = (168,0,626,174)
    low = (14,174,466,348)
    note("02_004B 02_004C 02_004D 02_004E",high,"You pushed her down and tried to|get frisky. Now she hates you!")
    note("02_004E 02_004F",low,"Can I ask you something?",-14,30)
    note("02_004F 02_004G",high,"What?",6,46)
    note("02_004G 02_004H",low,"What counts as getting frisky?|I mean, what would bother her?",-10,25)
    note("02_004H 02_004I",high,"So you DID!",6,40)
    note("02_004I 02_004J",low,"What would bother her?|I just held her hand!",-10,31)
    note("02_004J 02_004L_B",high,"So you DID!|You held her hand?",6,31)
    note("02_004L_B 02_004M_B",low,"The first time, nothing happened.|I tried again and she slapped me.",-9,25)
    note("02_004M_B 02_005A_1",high,"Slapped you?!",6,53)
    note("02_005A_1",(131,174,382,335),"She slapped me.|Yeah.",-13,31)
    note("02_005N",(210,11,614,149),"Have some faith!",6,45)
    note("02_005N",(206,161,399,256),"Katsura-san",6,31)
    note("02_005N",(399,161,592,237),"really",6,31)
    note("02_005N",(399,271,466,307),"likes",6,22)
    note("02_005N",(498,257,567,300),"you",6,29)
    note("2_002B 2_002C",(227,47,485,168),"No, I didn't!",-14,31)
    note("2_002C",(186,177,554,336),"Yes, you did!",6,37)
    note("2_002D",(103,46,454,245),"No, I didn't!|I said I didn't!!",-13,32)
    prefix = "2_01s_C_"
    top = (140,0,640,174)
    bottom = (8,174,442,348)
    note("002F",(25,0,420,174),"You'd better not!",-14,38)
    note("004A0",top,"Don't try to force a kiss.|Just watch the movie together.")
    note("004A2 004B0",top,"Just watch the movie together|and have a normal date.|How about that?")
    note("004C0",bottom,"I don't know what's normal!|That's why I'm asking.",-10)
    note("004D0",top,"That's not something I can teach you.")
    note("004E0 004E2 004E4",bottom,"That's why I'm asking.|Help me out here.",-10)
    note("004E2",top,"Look, Makoto!|Just do something you enjoy|when you're with Katsura-san!")
    note("004E4 004F.0",top,"Just do something you enjoy|when you're with Katsura-san!|That's all there is to it.")
    note("005A2",(143,0,640,222),"And if Katsura-san has fun, too,|then the date's a huge success!!|That's it for my advice!",6,28)
    note("005B0",top,"And if Katsura-san has fun, too,|then the date's a huge success!!|That's it for my advice!")
    note("005C0",bottom,"What would make|Kotonoha happy?",-13,31)
    prefix = "2_01s_K00_"
    note("003C0",(10,0,450,174),"Where were you at lunch?",-14,30)
    note("003D 003E",(10,0,450,174),"Kiyoura and the others|were in the classroom.",-11)
    note("003D",(159,174,630,348),"I ate with Setsuna and the others.")
    note("003E 003F",(159,174,630,348),"I ate with Setsuna and the others.|I was in the classroom, too.")
    note("003F",(10,0,450,174),"In the classroom.|No, you weren't.",-12,30)
    note("005C",top,"I ran to the school store|before you got back, Makoto.")
    note("006C",top,"I told you, I went for a walk, too!")
    note("006D",top,"It's true!",6,49)
    note("006D",bottom,"I went for a walk.|Liar.",-11,31)

    prefix = "3_02s_J"
    note("02_002c",left,"Why are you mad?",7,31)
    note("02_002d 02_002e",(17,0,489,179),"I couldn't say it earlier.|I'll tell her next time.|So don't be mad.",7,24)
    note("02_002e",(173,195,533,322),"Yeah, right!",6,36)
    note("04_001a 04_001b",left,"I like you, Sekai.",7,32)
    note("04_001d",top,"Me too.",6,31)
    note("05_001a 05_001b",left,"Because I like you more, Sekai.",7,29)
    note("05_001c",top,"I like you too, Makoto.",6,31)
    note("07_001",left,"Maybe I'm still|on the fence.",7,29)
    note("08_001a 08_001b",left,"Maybe it's Kotonoha|I really like.",7,29)
    prefix = "3_02s_U_"
    upper = (182,0,603,170)
    lower = (40,170,419,348)
    note("002B 002C",upper,"You have a little sister, Makoto?")
    note("002C 002D",(42,170,322,307),"Itaru. Same kanji as Dad's|name. How's anyone supposed|to read that?",-6,18)
    for name in ["002C","002D"]:
        im = get(prefix+name)
        # The last line runs beneath the sketch of Itaru.
        mask = Image.new("L", im.size)
        ImageDraw.Draw(mask).polygon([(275,290),(414,309),(411,347),(275,315)],255)
        dark = np.asarray(im.convert("L"))<215
        im.paste("white",(0,0,*im.size),Image.fromarray(np.where(dark,np.asarray(mask),0).astype("uint8")).filter(ImageFilter.MaxFilter(3)))
        write(im,210,320,268,"She's tiny and cute, though!",18,-6)
    note("002D 002E",upper,"Lucky you! I'm an only child.|I'd love a little sister!")
    note("002E",lower,"She came over two weeks ago.|This week my parents are both|away on business.",-7,22)
    note("004B 004C",upper,"You lied?")
    note("004C 004D",lower,"I didn't know how|to turn her down.",-14,24)
    note("004D 004E",upper,"If you run into Katsura-san|this weekend, she'll find out.")
    note("004E 004F",lower,"I'll be good and stay home.",-14,24)
    note("004F 004G",upper,"Can I come over?")
    note("004H",upper,"If you're stuck at home because|of me, I'll keep you company.")
    note("006",(37,40,382,233),"My parents are out today.|Come on over.",-14,25)

    # Flip phones. Leave time, sender icons and navigation arrows alone.
    im = get("1_D_011B.0")
    for x,y,label in [(190,109,"Kotonoha Katsura"),(196,140,"Kotonoha Katsura"),(201,170,"School")]:
        panel(im,x,y,138,24,9,"fff8e9","e38e4a",15,label)
    panel(im,113,151,20,20,9,"f6cb8f","ffffff",8,"Read")
    panel(im,302,99,73,19,-81,"fff4dc","ed9041",16,"Basic")
    panel(im,323,228,100,20,-81,"f48424","ffffff",16,"Details")
    panel(im,326,327,45,16,9,"ef7413","ffffff",14,"New")
    for suffix,reply in [("01_002A","I'd like to hold you again."),("03_003A","Don't worry about it.")]:
        im = get("3_02k_H"+suffix)
        panel(im,273,127,189,39,4,"ffffff","565656",29,"Makoto Itou")
        panel(im,300,171,235,40,4,"ffffff","565656",28,"Re: I'm sorry.")
        panel(im,317,222,398,48,4,"ffffff","565656",30,reply)
    im = get("3_02k_H_003")
    panel(im,243,67,239,36,4,"ffffff","5d5d5d",26,"Kotonoha Katsura")
    panel(im,217,110,180,36,4,"ffffff","5d5d5d",26,"I'm sorry.")
    panel(im,270,152,340,36,4,"ffffff","5d5d5d",26,"I'm sorry about earlier.")
    im = get("3_02k_I01_002")
    panel(im,277,87,184,37,4,"ffffff","a36d4d",29,"Makoto Itou")
    panel(im,258,132,146,37,4,"ffffff","a36d4d",28,"Listen")
    panel(im,320,219,399,125,4,"ffffff","a36d4d",26,"If we keep this up, we'll only|hurt each other. Let's stop|seeing each other for a while.")
    clear(im,132,296,168,329)
    write(im,190,310,112,"Makoto",26,4,"98634e")
    im = get("3_02s_C08_005A")
    for x,y,w,h,label in [(94,61,20,17,"Read"),(69,105,154,22,"Kotonoha Katsura"),
                          (69,130,160,21,"I'll be late!"),(49,156,234,119,"Sorry! The committee|called a last-minute lunch|meeting, so I'll be about|20 minutes late.")]:
        panel(im,x+w//2,y+h//2,w,h,0,"ffffff","525157",9 if label=="Read" else 16,label)
    for x,y,w,label in [(80,340,49,"Options"),(167,319,56,"Reply"),(252,340,31,"New")]:
        clear(im,x-w//2,y-6,x+w//2,y+7)
        write(im,x,y,w,label,12,0,"ffffff")
    im = get("2_01s_H_003B")
    for x,y,w,h,label in [(244,102,17,14,"Read"),(281,126,107,16,"Kotonoha Katsura"),
                          (302,141,148,18,"Thank you."),(316,192,164,81,"That was a good movie.|How did it feel to hold hands?|Good night.|Kotonoha")]:
        panel(im,x,y,w,h,18,"ffffff","36516b",8 if label=="Read" else 12,label)
    ImageDraw.Draw(im).polygon([(225,172),(291,152),(292,158),(227,178)],fill="white")
    ImageDraw.Draw(im).line((224,172,388,123),fill="#8498ad")
    for suffix in ["","1","2"]:
        im = get("2_01s_P_001C"+suffix)
        ImageDraw.Draw(im).polygon([(440,204),(480,189),(486,211),(472,215)],fill="#eeeef1")
        write(im,465,201,34,"Hall",13,14,"716972")
        if suffix:
            layer = Image.new("RGBA",(235,81),"#f8f8f8")
            write(layer,117,19,220,"Delete photo?",28,0,"000000")
            for i,label in enumerate(["Yes","No"]):
                active = i == int(suffix)%2
                panel(layer,65+i*105,58,76,31,0,"2424dc" if active else "f8f8f8",
                      "ffffff" if active else "000000",25,label)
            write(layer,117,58,16,"/",24,0,"000000")
            layer = layer.rotate(14,Image.Resampling.BICUBIC,expand=True)
            im.alpha_composite(layer,(342-layer.width//2,222-layer.height//2))
    im = get("3_02k_L_001")
    panel(im,230,102,34,8,12,"fff5f8","dc4881",7,"Makoto Itou")
    im = get("3_02k_E06_002A")
    for box,x,y,text,color in [((80,0,333,81),234,52,"Input Method","ffffff"),
                                ((102,277,307,342),172,296,"Emoji","114e92")]:
        region = im.crop(box)
        pixels = np.asarray(region).copy()
        yy,xx = np.indices(pixels.shape[:2])
        dx,dy = xx+box[0],yy+box[1]
        intercept = dy+dx*.325
        if box[1]==0:
            pixels[(intercept>109)&(intercept<149)] = [10,72,130,255]
        else:
            pixels[(dx>130)&(intercept<378)] = [151,206,237,255]
        region = Image.fromarray(pixels)
        write(region,x-box[0],y-box[1],182,text,24,18,color)
        im.paste(region,box)

    # Chalkboards. The other teacher diagrams are squiggles, not glyphs.
    im = get("1_A02_001B")
    clear(im,277,57,365,97)
    write(im,322,76,202,"New Seating Chart",23,2,"dcdee0",.65)
    im = get("2_01_B01_005")
    clear(im,240,127,420,220)
    for x,y,label in [(295,140,"Yesterday's class monitors,"),(331,168,"please resubmit your log."),(387,201,"Tanaka")]:
        write(im,x,y,210,label,16,6,"e5eeed",.4)
    im = get("3_02s_K02_001")
    clear(im,479,82,536,237)
    write(im,518,157,163,"School Festival",20,-90,"e3d9de",.45)
    write(im,489,161,146,"Class Exhibit",18,-90,"e3d9de",.45)
    for stem in ["3_02s_U_001","3_02s_U02_001"]:
        im = get(stem)
        mask = np.zeros((348,640),np.uint8)
        roi = np.asarray(im)[70:244,140:540]
        mask[70:244,140:540] = ((roi[:,:,0]>160)|(roi[:,:,2]>174))*255
        mask = cv2.dilate(mask,np.ones((4,4),np.uint8))
        im.paste(Image.fromarray(cv2.inpaint(np.asarray(im.convert("RGB")),mask,3,cv2.INPAINT_NS)),(0,0))
        write(im,333,87,345,"School Festival Booth",24,1,"dae2e8",.6)
        for x,lines in [(215,["Uniforms","Waitress outfits","Cute colors","Bring your own shoes"]),
                        (412,["Menu","Taco rice","Okonomiyaki","Rice balls","Piyo Tako","Hiyo Tori"])]:
            for i,label in enumerate(lines):
                write(im,x,116+i*24,171,label,17,-1,"d8dfe4",.55)
                if x==412 and i:
                    write(im,310,116+i*24,19,"×" if i in [3,5] else "○",18,0,"df9ea8",.6)
    # Music Room directional plates.
    for names,x,y,ink in [
        ("1_G_004 1_G_006",503,21,"292732"),
        ("2_01_C05_001",503,22,"292732"),
        ("2_01s_N_002B.0",499,17,"626779"),
        ("2_01_J04_001A 2_01_J04_001D 2_01_J04_001I.0 2_01_J_008G 2_01_J_008I 2_01_J_008K.0 2_01_J_011A 2_01_J_014A 2_01_J_014G 2_01k_L_001 2_01k_L_005 2_01k_L_014 2_01k_L_023 2_01k_L_029 2_01k_L_038A 2_01k_L_038C",497,21,"643923")]:
        for name in names.split():
            im = get(name)
            clear(im,x,y+2,x+32,y+11)
            write(im,x+16,y+6,32,"Music Room",9,0,ink)
    for name in "1_I_004 1_I_007 1_I_012 1_I_015 1_I_017A 2_01_M06_015 2_01_M06_019A 2_01_M07_008C.0".split():
        panel(get(name),622,69,19,11,0,"655635","17191c",9,"Exit")
    for name in "1_L_005 1_L_007 1_L_010 1_L_013 1_L_018 2_01_M05_006 2_01k_O_001 2_01k_O_005 2_01k_O_012B 2_01k_O_017".split():
        im = get(name)
        x,y = (60,222) if "01k" in name else (49,138)
        clear(im,x-25,y-31,x+25,y+32,"fff1cf")
        write(im,x,y,57,"OUT",27,-90,"ac5a2e",2)
    panel(get("2_01_M05_006"),132,48,68,14,0,"fffbf2","d6a571",10,"Harasaka")
    for suffix in "00_003 00_004.0 01_005a 01_005b.0 01_005d 01_005e.0 01_005k 02_003 02_007a.0 03_002a 03_002c.0 03_006a 03_006b.0 04_003 _003 03_005.0 _006.0".split():
        im = get("2_01_M"+suffix)
        for x,w,label in [(111,43,"Harasaka"),(167,67,"Gakuenmae"),(224,43,"Sutaku|Center")]:
            panel(im,x,67,w,26,0,"fffdf7","c08863",13 if x==167 else 10,label)
        if suffix not in ["03_005.0","_006.0"]:
            clear(im,18,140,60,201,"fff6db")
            write(im,39,170,56,"OUT",27,-90,"814021",1.8)
    im = get("2_01_M07_001")
    for x,y,w,h,label,size,ink in [(211,114,127,23,"Haramasu Station",15,"ffffff"),
                                 (211,140,128,15,"North Exit",13,"ffffff"),
                                 (395,106,103,40,"Wangan|New Line",17,"27252a"),
                                 (364,152,65,32,"Taxi",16,"27252a"),
                                 (463,153,59,30,"Restrooms",13,"27252a")]:
        clear(im,x-w//2,y-h//2,x+(w+1)//2,y+h//2+1)
        lines = label.split("|")
        for i,line in enumerate(lines):
            write(im,x,y+(2*i+1-len(lines))*9,w,line,size,0,ink)
    im = get("1_L_006_PAN")
    for y,xs in [(21,[143,378]),(59,[143,378]),(98,[378]),(136,[378]),(173,[378]),(211,[378]),(249,[378])]:
        for x in xs:
            clear(im,x-6,y-6,x+6,y+7)
            write(im,x,y-2,25,"Rapid",9,-90,"70533e")
    for i,label in enumerate(["Ane","Imouto","Kami-Haramasu","Haramasu","Shimo-Haramasu","Ninpu Park","Taikyo"]):
        y = 38+i*50.5
        t,b = round(y-18),min(348,round(y+19))
        clear(im,642,t,755,b)
        write(im,699,(t+b)//2,108,label,16,0,"ab905e")
    im = get("3_02k_R_001")
    panel(im,185,39,20,26,-90,"e4a04e","855238",12,"Exit")
    for name in ["2_01k_H_002","2_01k_H_006","2_01k_F_014","3_02s_Q01_002"]:
        x,y = {"2_01k_F_014":(373,20),"3_02s_Q01_002":(369,17)}.get(name,(384,16))
        im = get(name)
        clear(im,x-36,y-6,x+37,y+6)
        write(im,x,y,72,"Play all year!",11,0,"eb8c57")
    for name in ["2_01k_N_001A","2_01k_N_010","2_01k_N_016","3_02k_P_002"]:
        im = get(name)
        y = 28 if "3_02" in name else 18
        clear(im,205,0,509,y)
        write(im,358,y-15,285,"PURE BURGER",39,0,"fff1da")
    im = get("3_02k_P_001")
    for x,ink,paper,label in [(191,"96aba7","213349","School"),(203,"9a9984","35423a","Sailor")]:
        panel(im,x,176,70,11,-90,paper,ink,10,label)
    panel(im,193,269,105,26,-90,"694926","1a1826",17,"3-hour service")
    panel(im,220,44,66,10,-90,"eec5a2","ce3f4a",10,"Dry Cleaning")
    im = get("2_01_Q00_005")
    panel(im,510,35,132,16,0,"e5dfb5","ad7747",12,"Customer Appreciation")
    panel(im,507,54,194,21,0,"393557","d8c551",15,"Win a pair of beer mugs!")
    panel(im,521,88,58,22,0,"9d301e","ded647",10,"Buy 24 for|double odds!")
    for name in "2_01k_E00_001C.0 2_01k_E00_001D.0 2_01k_E00_001F.0 2_01k_E00_001G.0 2_01k_E_001 2_01k_E_004 2_01s_D_001 2_01s_D_004 3_02k_C_001".split():
        im = get(name)
        panel(im,227,92,43,17,-90,"fffdfb","c48388" if name[0]=="2" else "bc461e",12,"Caution")
        if "E00" not in name or "001F" in name:
            panel(im,40,53,63,15,0,"ffffff","828ea4" if name[0]=="2" else "78462c",10,"Except bicycles")
            panel(im,176,113,43,12,0,"4d628c","d7dcea",9,"Fighting Nemo")
        if "E00" not in name or "001C" in name:
            panel(im,608,108,28,17,16,"4c628d","ebf0f8",9,"Fighting")
            panel(im,608,122,26,10,16,"4c628d","ebf0f8",9,"Nemo")

    # Cinema vouchers, rotated to follow the paper and the original checker bands.
    im = get("2_01k_A_005.0")
    panel(im,535,179,317,43,-117,"f3f5ff","ff8caf",30,"Special Discount Coupon")
    panel(im,403,153,428,100,-117,"f3f5ff","4c5575",16,
          "Show at the box office.|Save ¥200 per adult or student.|Valid for up to five people.|No other discounts apply.")
    im = get("2_01k_B_003A.0")
    panel(im,367,205,187,27,-64,"f3f5ff","ff657e",16,"Special Discount Coupon")
    panel(im,299,237,249,59,-64,"f3f5ff","4d4950",12,
          "Show at the box office to save|¥200 per adult or student.|Valid for up to five people.|No other discounts apply.")
    for name,angle,x,y in [("3_02k_B_005",39,356,182),("3_02s_A00_003",25,319,220)]:
        im = get(name)
        panel(im,x,y,99,43,angle,"fff6f7","826c74",9,"Present at the theater|box office.|Keep your ticket stub.")
        x,y = (383,212) if angle==39 else (339,260)
        panel(im,x,y,113,15,angle,"8e9fb3","ffffff",10,"General admission")
        x,y = (395,226) if angle==39 else (348,276)
        panel(im,x,y,99,15,angle,"ffffff","889ed3",9,"Valid through September 14")
        x,y = (387,272) if angle==39 else (331,319)
        panel(im,x,y,29,17,angle,"ffffff","869dda",10,"Adult")
    im = get("3_02s_A01_002")
    panel(im,311,144,50,21,27,"fff6f7","846f7b",8,"Keep your|ticket stub")
    panel(im,324,159,55,8,27,"8e9fb3","ffffff",7,"Admission")
    panel(im,330,167,46,8,27,"ffffff","8095c7",7,"September 14")
    panel(im,321,182,13,9,27,"ffffff","839dd5",7,"Adult")
    panel(im,302,184,12,9,19,"ffffff","839dd5",7,"Adult")
    im = get("2_01k_C02_002")
    panel(im,404,8,302,17,0,"003359","ffffff",16,"Coming Soon to Theaters!")
    panel(im,110,94,104,16,0,"7e0021","ffffff",14,"Now Playing")
    for y,label in [(145,"The Adventures of Silmaril"),(204,"Triangle Love"),(262,"Fighting Nemo")]:
        clear(im,55,y-10,323,y+12)
        cx = 133 if y==262 else 167
        write(im,cx,y,222,label,17,0,"141cff")
        width = min(222,round(face(17).getlength(label)))
        ImageDraw.Draw(im).line((cx-width//2,y+10,cx+width//2,y+10),fill="#141cff")
        for x,button in [(397,"Theaters"),(478,"Reviews")]:
            panel(im,x,y,56,15,0,"00325f","ffffff",12,button)
    write(im,279,263,136,"(Dubbed / Subtitled)",13,0,"ff1612")
    im = get("2_01k_C_007")
    clear(im,38,4,324,51)
    write(im,183,28,285,"GAZILLA vs MAYO",35,0,"e53e5e",.5)
    panel(im,178,61,201,13,0,"dbe9f1","526474",12,"A Miraculous Rescue Mission!")
    for y,label in [(5,"This Month's Lineup"),(55,"Monthly Rankings"),(112,"Movie Deals")]:
        clear(im,370,max(0,y-14),510,y+13)
        write(im,440,y,139,label,14,0,"ffffff",.4)
    for y,label in [(207,"September 10     Our new movie guide is here!"),
                    (220,"The Adventures of Silmaril, Triangle Love,"),
                    (233,"Fighting Nemo and five more new releases!"),
                    (256,"Take our survey for a chance to win!"),
                    (269,"We'll pick 50 winners to get two movie tickets"),
                    (282,"good at theaters nationwide."),
                    (307,"September 9     MAYO the MOVIE star to visit Japan!")]:
        panel(im,188,y,362,13,0,"ce4978","ffe8ef",12,label)
    panel(im,309,330,82,17,0,"ce4978","ffe8ef",11,"Past News")
    panel(im,477,217,158,30,0,"d888a4","ffffff",23,"Newsletter")
    panel(im,474,249,155,28,0,"d888a4","ffffff",12,"Movie and DVD news|straight to your inbox!")

    for name, im in images.items():
        target = gfx.GFX / "out/early" / (name+".png")
        target.parent.mkdir(parents=True, exist_ok=True)
        im.save(target)
    print("early", len(images), "textures")
    return images


if __name__ == "__main__":
    render()
