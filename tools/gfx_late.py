"""Episode five, six and shared background lettering. Run with python tools/gfx_late.py."""
from functools import lru_cache

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import gfx


@lru_cache(None)
def face(size):
    return ImageFont.truetype(gfx.font.TTF, size)


class Art:
    def __init__(self, stem):
        self.name = 'bg/' + stem
        self.im = Image.open(gfx.ORIG / (self.name + '.png')).convert('RGBA')
        self.boxes = []

    def paint(self, x, y, w, h, paper='vertical'):
        self.boxes.append((x, y, w, h))
        if paper in ('vertical', 'horizontal'):
            a = np.asarray(self.im)
            if paper == 'vertical':
                lo, hi = a[y-1, x:x+w], a[y+h, x:x+w]
                t = np.arange(1, h+1)[:, None, None] / (h+1)
            else:
                lo, hi = a[y:y+h, x-1:x], a[y:y+h, x+w:x+w+1]
                t = np.arange(1, w+1)[None, :, None] / (w+1)
            self.im.paste(Image.fromarray(np.rint(lo*(1-t) + hi*t).astype('uint8')), (x, y))
        else:
            self.im.paste('#'+paper, (x, y, x+w, y+h))

    def word(self, x, y, width, size, text, ink='000000', angle=0, stroke=0, edge=None, clip=None):
        f = face(size)
        l, t, r, b = f.getbbox(text, stroke_width=stroke)
        tile = Image.new('RGBA', (r-l, b-t))
        pen = ImageDraw.Draw(tile)
        if size <= 11 and not angle:
            pen.fontmode = '1'
        pen.text((-l, -t), text, font=f, fill='#'+ink, stroke_width=stroke,
                 stroke_fill='#'+(edge or ink))
        if tile.width > width:
            tile = tile.resize((width, tile.height), Image.Resampling.LANCZOS)
        if angle:
            tile = tile.rotate(angle, expand=True, resample=Image.Resampling.BICUBIC)
        x, y = round(x-tile.width/2), round(y-tile.height/2)
        top, bottom = clip or (0, self.im.height)
        box = max(0, -x), max(top-y, 0), min(tile.width, self.im.width-x), min(tile.height, bottom-y)
        if box[2] > box[0] and box[3] > box[1]:
            tile = tile.crop(box)
            x, y = x+box[0], y+box[1]
            self.boxes.append((x, y, tile.width, tile.height))
            self.im.alpha_composite(tile, (x, y))

    def label(self, x, y, w, h, text, size, ink='000000', paper='vertical', angle=0):
        self.paint(x, y, w, h, paper)
        self.word(x+w/2, y+h/2, h if abs(angle) == 90 else w, size, text, ink, angle)

    def soften(self, rect, radius):
        x, y, w, h = rect
        box = x, y, x+w, y+h
        self.im.paste(self.im.crop(box).filter(ImageFilter.GaussianBlur(radius)), box)
        self.boxes.append(rect)

    def paper(self, x, y, w, h):
        # Preserve ruling around the handwritten strokes.
        region = self.im.crop((x, y, x+w, y+h))
        a = np.asarray(region.convert('RGB'))
        mask = cv2.dilate((a[:, :, 0] < 205).astype('uint8'), np.ones((3, 3), 'uint8'))
        self.im.paste(Image.fromarray(cv2.inpaint(a, mask, 2, cv2.INPAINT_NS)), (x, y))
        self.boxes.append((x, y, w, h))


def notes(get):
    # Each half of the split screen advances independently.
    upper = {
        'no': [(260, 76, 'No.'), (346, 118, "I'm not mad.")],
        'still': [(342, 94, "I'm not mad.")],
        'bribe': [(350, 93, "You can't bribe me.")],
        'shake': [(394, 60, 'Add a lychee shake to my combo...', 25),
                  (438, 113, "and I'll forgive you.", 27)],
        'ask': [(342, 94, 'Makoto, are you mad?')],
        'mad': [(306, 100, 'Yeah, I am.')],
        'unfair': [(309, 69, "That's not fair..."), (371, 115, "I'm mad.")],
        'yes': [(365, 16, "I'm mad."), (259, 107, 'Yes.')],
        'what': [(330, 164, 'Then what is it?')],
        'tease': [(330, 36, 'Then what is it?'), (296, 133, 'Wait...'),
                  (381, 180, 'Did I push it too far?', 32), (465, 237, 'Are you mad?')],
        'joke': [(464, 33, 'Are you mad?'), (268, 141, 'Listen...'),
                 (380, 177, 'I was just teasing you.', 29), (476, 226, "I'm not mad.", 32)],
        'sure': [(347, 97, "I'm really not mad.")],
        'later': [(390, 85, 'Just thinking about after school.', 26)],
        'plan': [(361, 57, 'I was thinking of asking you', 27),
                 (406, 103, 'to come to Pure Burger', 27), (478, 139, 'with me.', 27)],
        'go': [(316, 95, 'Wanna go?')],
        'deal': [(311, 6, 'Wanna go?'), (379, 101, "It's a date! Hehe...", 33)],
    }
    lower = {
        'mix': [(263, 232, 'You got it wrong.', 35), (317, 285, 'Cheer up.', 36)],
        'mad': [(295, 260, "You're mad, right?")],
        'then': [(289, 260, 'Then...')],
        'buy': [(262, 258, "Then it's my treat.")],
        'burger': [(271, 229, 'So you ARE mad.', 32), (278, 287, 'Pure Burger okay?', 33)],
        'fine': [(268, 233, 'Fine.', 36), (303, 289, "I don't care.", 37)],
        'no': [(305, 260, 'Not really.')],
        'care': [(292, 258, "I said I don't care.")],
        'forgive': [(254, 236, "I'm not mad, but...", 31),
                    (272, 291, 'want me to forgive you?', 29)],
        'go': [(247, 240, "Then let's go to Pure Burger", 28),
               (297, 295, 'after school.', 33)],
        'really': [(310, 260, 'Really?')],
        'sure': [(307, 260, 'You sure?')],
        'later': [(299, 259, 'After school?')],
        'nice': [(299, 259, 'Sounds good.')],
    }
    sequence = {
        'D00_038': (None, 'mix'), 'D00_039': ('no', 'mix'), 'D00_040': ('no', 'mad'),
        'D00_041': ('still', 'mad'), 'D00_042A': ('still', 'then'),
        'D01_001B': (None, 'buy'), 'D01_001C': ('bribe', 'buy'),
        'D01_001D': ('bribe', 'burger'), 'D01_001E': ('shake', 'burger'),
        'D02_002A': (None, 'fine'), 'D02_002C': ('ask', 'fine'),
        'D02_002D': ('ask', 'no'), 'D02_002E': ('mad', 'no'), 'D02_002F': ('mad', 'care'),
        'D02_002G': ('unfair', 'care'), 'D02_002H': ('unfair', 'forgive'),
        'D02_002I': ('yes', 'forgive'), 'D02_002J': ('yes', 'go'),
        'D03_004A': ('what', None), 'D03_004C': ('tease', None), 'D03_004E': ('joke', None),
        'D03_004F': ('joke', 'really'), 'D03_006A': ('sure', None),
        'D03_006B': ('sure', 'sure'), 'D03_006C': ('later', 'sure'), 'D03_006D': ('later', 'later'),
        'D03_006E': ('plan', 'later'), 'D03_006F': ('plan', 'nice'), 'D03_006G': ('go', 'nice'),
        'D03_006H': ('go', 'Yes'), 'D03_006I': ('deal', 'Yes'),
    }
    for key, (top, bot) in sequence.items():
        a = get('5_04se_' + key)
        if top:
            limit = 348 if not bot and top != 'sure' else 176
            a.paper(150, 0, 490, limit)
            for x, y, msg, *size in upper[top]:
                a.word(x, y, min(x-152, 637-x)*2, size[0] if size else 36, msg,
                       angle=6, clip=(0, limit))
        if bot:
            a.paper(59, 176, 403, 32 if bot == 'Yes' else 172)
            for x, y, msg, *size in lower.get(bot, []):
                a.word(x, y, min(x-38, 461-x)*2, size[0] if size else 38, msg,
                       angle=7.5, clip=(176, 348))
    a = get('kouji')
    a.paper(222, 108, 146, 36)
    a.paper(222, 144, 65, 15)
    a.word(300, 124, 204, 19, 'Under construction!', angle=6)


def panel(a, corners, color):
    xs, ys = zip(*corners)
    a.boxes.append((min(xs), min(ys), max(xs)-min(xs)+1, max(ys)-min(ys)+1))
    ImageDraw.Draw(a.im).polygon(corners, fill='#'+color)


def phones(get):
    white = 'ffffff'
    a = get('5_04kb_E01_006')
    a.label(193, 18, 202, 35, 'Makoto Itou', 26, '002856', white)
    a.label(195, 55, 114, 35, 'Sorry!', 26, '002856', white)
    a.paint(121, 115, 401, 202, white)
    for i, line in enumerate(['I said some weird stuff today.',
                             'Sorry! Just forget about it.',
                             'Kotonoha and I are doing',
                             "okay, so don't worry.",
                             'See you tomorrow!']):
        a.word(321, 136+34*i, 389, 26, line, '002856')
    a = get('5_04sg_AC_004B')
    a.label(238, 0, 141, 23, 'Makoto Itou', 20, '171717', white)
    a.paint(188, 59, 283, 202, white)
    for i, line in enumerate(["Kotonoha, I don't think we're",
                              'right for each other. Honestly,',
                              "I like someone else. I'm sorry",
                              "I hid it from you. I'm sorry",
                              'I hurt you.', 'Goodbye.']):
        a.word(329, 74+26*i, 277, 19, line, '171717')
    a.label(192, 289, 75, 23, 'Menu', 19, white, 'horizontal')
    a.label(404, 289, 70, 23, 'Reply', 19, white, 'horizontal')
    a = get('6_05sb_B00_002C')
    a.label(441, 0, 94, 15, 'Makoto Itou', 14, '191919', white)
    a.label(441, 18, 60, 16, 'Sorry', 14, '191919', white)
    a.paint(410, 38, 178, 57, white)
    for i, line in enumerate(['Some classmates caught me.', "I can't make it to lunch", 'today.']):
        a.word(499, 47+17*i, 177, 13, line, '191919')
    a.label(409, 185, 52, 14, 'Menu', 13, white, 'horizontal')
    a.label(545, 185, 45, 14, 'Reply', 13, white, 'horizontal')
    a = get('5_04kb_F01_005B')
    a.label(206, 50, 97, 19, 'Inbox', 18, white, '003562')
    a.label(312, 50, 121, 19, 'Unread 12/200', 16, white, '003562')
    for n, subject in enumerate(['Good morning.', 'About last night', 'Lunch today']):
        y = n*75
        a.label(250, 82+y, 57, 18, 'Unread', 13)
        a.label(230, 103+y, 139, 20, 'Kotonoha Katsura', 16)
        a.label(230, 125+y, 162, 22, subject, 17)
    a = get('5_04kb_F01_008B')
    a.label(229, 182, 197, 17, 'Message failed to send.', 15, 'ef659d')
    a.label(218, 303, 62, 16, 'Options', 14, white, 'horizontal')
    a = get('5_04se_B02_003')
    a.label(147, 37, 111, 41, 'Call time', 23, angle=7)
    a.paint(266, 72, 70, 61)
    a.word(259, 90, 145, 22, '10 seconds', angle=7)
    a.word(286, 124, 95, 22, '10 yen', angle=7)
    a = get('5_04se_D09_001')
    navy = '00335e'
    a.label(230, 56, 99, 17, 'Incoming', 16, navy, '75cdf7')
    a.label(336, 56, 94, 17, 'Outgoing', 16, white, navy)
    for i, name in enumerate(['Otome', 'Taisuke', 'Sekai']):
        a.label(247, 84+60*i, 115, 26, 'October '+('7' if i == 2 else '8'), 19, navy)
        a.label(247, 111+60*i, 110, 28, name, 21, navy)
    a.label(306, 283, 50, 14, 'Call', 13, white, 'horizontal')
    a = get('6_05kb_b01_002c.0')
    a.label(425, 23, 146, 25, 'New message', 18, white)
    a.label(425, 53, 210, 27, "Okay. Leave it to me.", 18, '171216', white)
    a.label(555, 302, 85, 23, '18 bytes', 16, white)
    a.label(451, 333, 35, 15, 'Menu', 12, white, 'e93719')
    a.label(586, 333, 36, 15, 'New', 12, white, 'e93719')
    for name in ['6_05kb_B_004', '6_05SC_B_004']:
        a = get(name)
        for y, line in zip((105, 117, 138, 150, 162), ('From: Kotonoha Katsura', "Title: I'm sorry, but...",
                                                       'We need to talk.', "I'm waiting for you", 'inside the house.')):
            a.label(254, y, 137, 12, line, 11, '153b62', white)
        a.label(252, 257, 31, 13, 'Menu', 10, white, 'f06500')
        a.label(370, 257, 31, 13, 'Reply', 10, white, 'f06500')
    a = get('6_05o_l01_013b.0')
    a.paint(465, 35, 175, 82, white)
    for y, line in zip((0, 16, 35, 51, 67, 83, 99), ('From: Kotonoha Katsura', 'Subject: After school...',
                         "I'd like to see you after", 'school. Can I come over', 'to your place, Makoto-kun?',
                         "I'll be waiting outside", 'your building.')):
        a.label(466, y, 172, 15, line, 12, '161616', white)
    for x, y, w, text in [(464, 162, 46, 'Menu'), (534, 147, 36, 'Reply'), (597, 162, 42, 'Delete')]:
        a.label(x, y, w, 9, text, 9, white, '17acde')
    a = get('5_04sc_A_002')
    panel(a, [(124, 82), (427, 1), (478, 193), (176, 274)], white)
    for i, line in enumerate(['Makoto-kun, are you up?', "It's so cold today. My little",
                              'sister gets cold so easily', "she's already brought out",
                              'the heater. Does the cold', 'bother you, Makoto-kun? I']):
        a.word(281+8*i, 58+30*i, 295, 22, line, '61565b', 15)
    panel(a, [(287, 11), (329, 0), (418, 0), (291, 32)], 'e7156c')
    a.word(347, 6, 115, 16, 'New message', white, 15)
    panel(a, [(455, 327), (514, 311), (520, 334), (462, 347)], 'f25996')
    a.word(489, 330, 54, 19, 'Send', white, 15)
    a = get('6_05sb_B00_004')
    panel(a, [(290, 185), (361, 168), (364, 180), (293, 197)], 'd70854')
    a.word(327, 182, 71, 11, 'New message', white, 13)
    panel(a, [(205, 222), (363, 185), (367, 202), (209, 239)], white)
    a.word(285, 211, 156, 12, 'Okay. See you after school.', '262627', 13)
    a = get('5_04se_C_003A')
    panel(a, [(180, 38), (270, 14), (278, 43), (188, 67)], white)
    a.word(242, 36, 120, 22, 'Makoto Itou', '555555', 15)
    panel(a, [(151, 118), (435, 42), (486, 230), (202, 306)], white)
    for i, line in enumerate(['I know this must come as', "a shock. I've liked her since",
                              'before I even met you,', "Kotonoha. I'm sorry I kept",
                              'it from you. I never meant', 'to hurt you.']):
        a.word(297+8*i, 99+30*i, 290, 21, line, '595959', 15)
    get('5_04se_C_003E').label(202, 106, 236, 111, 'Goodbye', 58, '414141', white, 15)

    a = get('6_05ka2_B_006B')
    a.label(225, 9, 115, 24, 'Setsuna', 19, navy, white)
    for i, line in enumerate(["I sent Itou your way, so", "don't come back!", 'Setsuna']):
        a.label(179, 77+24*i, 277, 24, line, 20, navy, white)
    a.label(179, 314, 54, 23, 'Menu', 17, white, 'f36500')
    a.label(400, 314, 55, 23, 'Reply', 17, white, 'f36500')


def school(get):
    for name in ('5_04se_D_052', '5_04SG_D_052', '6_05kb_B01_001'):
        get(name).label(213, 85, 155, 33, 'Tower of Hanoi', 20, 'f4f5f2', angle=3)
    a = get('6_05sb_D05_009')
    a.label(188, 87, 213, 42, 'Information Literacy', 22, 'dadeda')
    a.label(221, 165, 29, 13, 'Click', 11, 'c3c8c6')
    a = get('6_05sd_E_001')
    # Recover the sunlit patches from the empty classroom cut.
    clean = Image.open(gfx.ORIG / 'bg/6_05sd_c01_001.png')
    for rect in [(148, 90, 360, 47), (203, 137, 202, 28), (220, 166, 178, 50),
                 (300, 84, 84, 6), (229, 85, 44, 5), (404, 85, 29, 5),
                 (472, 164, 89, 66), (388, 214, 53, 29), (128, 170, 47, 63)]:
        x, y, w, h = rect
        a.im.paste(clean.crop((x, y, x+w, y+h)), (x, y))
        a.boxes.append(rect)
    a.word(326, 114, 353, 28, "Saionji-san's Farewell Party", 'e0ccc1', stroke=2, edge='914f4d')
    a.word(247, 150, 88, 17, 'Take care!', 'ffcf76', 4)
    a.word(350, 150, 114, 14, 'Thanks for everything!', 'b66463', -2)
    a.word(309, 175, 165, 12, 'Schedule', 'b29b96', 3)
    a.word(513, 188, 79, 17, 'Do your', 'aa9c99', -22)
    a.word(524, 209, 86, 16, 'homework!', 'aa9c99', -22)
    a.word(415, 227, 68, 10, 'After-party too!', 'c4a37c', 10)
    a.word(152, 198, 56, 12, 'Goodbye!', 'ffdcaa', 70)
    a = get('5_04sa_i08_007_pan.0')
    panel(a, [(225, 282), (311, 252), (322, 281), (237, 313)], 'fffef9')
    a.word(271, 272, 79, 10, 'Juza Unno', '53514e', 20)
    a.word(275, 285, 90, 11, 'The Robot Murder', '53514e', 20)
    for name in ['6_05ka2_C_003A', '6_05ka2_C_003B', '6_05ka2_C_006A', '6_05ka2_C_006B']:
        a = get(name)
        a.label(262, 164, 41, 23, 'No', 16, '4d464b')
        a.label(337, 165, 47, 22, 'Smoking', 12, '4d464b')
        a.label(259, 197, 127, 13, 'Capacity: 6 people', 12, '352d32')
        a.label(259, 210, 127, 13, 'Buzzer sounds if overloaded', 9, '352d32')
    for key in ['D02_002', 'd_001', 'D_005', 'E_002', 'F_002', 'F_010', 'F_016', 'F_029A', 'f_029b.0']:
        a = get('6_05kg_'+key)
        x, y = (-11, -16) if key == 'E_002' else (0, 0)
        a.label(x+504, y+22, 31, 11, 'Music Room', 9, '1c2026', 'ecebed')
        a.label(x+518, y+157, 14, 23, 'Quiet', 10, '3a3d42', 'ffffff', 90)
    for name in ('6_05kb_I00_001', '6_05KG0_I00_001', '6_05o_G_001'):
        a = get(name)
        panel(a, [(33, 9), (80, 17), (80, 28), (33, 21)], 'ffffff')
        a.word(57, 19, 46, 11, 'Cafeteria', '404246', -9)
        a.label(311, 129, 15, 10, 'Tickets', 8, 'ffffff', 'c5b8ac')
    for name, x, y, w in [('6_99o_END_001_PAN', 340, 123, 15), ('5_04sa_G_001_PAN', 330, 72, 18),
                           ('6_05KG0_I_001PAN', 389, 107, 19)]:
        a = get(name)
        a.label(x, y, w, 11, 'Tickets', 9, 'ffffff', 'c8bdb6')
        if name.startswith('6_99'):
            panel(a, [(40, 0), (80, 0), (91, 4), (91, 16), (40, 7)], 'ffffff')
            a.word(66, 6, 48, 11, 'Cafeteria', '404246', -9)
    a = get('5_04sa_G_010')
    for x in [201, 342, 476]:
        a.label(x, 88, 26, 10, 'Tickets', 9, 'ffffff', 'c6bcb2')
    a.label(253, 200, 28, 10, 'Fire', 9, 'ffdbc9', '752612')
    a = get('5_04sc_F_012_PAN')
    a.paint(933, 206, 44, 52)
    a.word(953, 231, 64, 13, 'Fire Hose', 'baafae', 38, 1, '472523')
    for key in ['G_003_PAN', 'G_010A', 'g_010b.0', 'g_010c.0', 'G_010D', 'G02_005_PAN']:
        a = get('6_05o_'+key)
        for x in (186, 373, 551):
            if x == 551 and key == 'g_010c.0':
                continue
            left = 197 if x == 186 and key.startswith('g_010') else x
            right = 205 if x == 186 and key.startswith('G02') else x+34
            a.label(left, 118, right-left, 13, 'Tickets', 10, 'ffffff', 'c8bdb6')
    for name, x, y, w, h in [('6_05o_g_012.0', 252, 70, 60, 27), ('6_05o_g_012.2', 236, 70, 60, 27),
            ('6_05o_g_014.0', 252, 70, 60, 27), ('6_99o_a_a_002_end_001_5.0', 407, 198, 44, 16),
            ('6_05o_g00_003.0', 370, 55, 153, 58)]:
        get(name).label(x, y, w, h, 'Tickets', int(h*.81), 'ffffff', 'd3c8c4')


def stations(get):
    for name, x, y, width, ink in [
            ('5_04ka_E00_001', 100, 69, 154, '6f5e57'),
            ('5_04ka_E01_002B', 99, 76, 146, '796864'),
            ('5_04ka_e01_002c.0', 99, 76, 146, '796864'),
            ('5_04kb_H_001', 99, 75, 146, '71605f'),
            ('5_04kb_H_011', 99, 75, 146, '71605f'),
            ('5_04sb_C00_004', 99, 75, 151, 'a48b7d'),
            ('5_04sb_C06_001', 99, 75, 146, 'a48b7d'),
            ('5_04sb_C07_001', 99, 75, 146, 'd5a27b'),
            ('6_05kb_J01_007', 97, 79, 145, '71605f'),
            ('6_05kb_J_003', 97, 79, 145, '71605f'),
            ('6_05sb_E00_005_PAN', 127, 57, 152, '555863'),
            ('6_05sb_E01_001_PAN', 127, 57, 152, '555863')]:
        a = get(name)
        night = name.startswith('6_05sb')
        a.paint(x, y, width, 24, 'e3e6e8' if night else 'fffcf8')
        a.word(x+18, y+15, 35, 9, 'Harasaka', ink)
        a.word(x+width//2, y+12, 59, 12, 'Gakuenmae', ink)
        a.word(x+width-20, y+8, 40, 9, 'Sutaku', ink)
        a.word(x+width-20, y+18, 40, 8, 'Center', ink)
        # Only the last character survives on the torn Keep Out notice.
        cx, cy = (93, 170) if night else (45, 185)
        if name.startswith('6_05kb'):
            cy += 3
        a.label(cx-20, cy-27, 44, 54, 'OUT', 22, '080707' if night else '8c4735',
                '211f1d' if night else 'fff0d9')
        if not night and not name.startswith('5_04kb'):
            a.soften((cx-24, cy-31, 52, 62), 2 if '04sb' in name else 1)
    for name, x, y in [('5_04sc1_G_001', 26, 107), ('5_04sb_C01_004B', 26, 107),
                       ('5_04sb_C05_001', 41, 194)]:
        a = get(name)
        a.label(x, y, 48, 63, 'OUT', 24, 'b16d48', 'fff3d7')
        a.soften((x-4, y-4, 56, 71), 2 if 'C05' in name else 1)
    get('5_04sb_C01_004B').paint(159, 35, 35, 6, 'fff8f3')
    for name in ('5_04kc_H00_001A', '5_04kc_h00_001b.0', '5_04kc_h00_001c.0',
                 '5_04kc_h00_001d.0', '5_04kc_H00_010', '5_04kc_H00_010A', '5_04kc_H00_010D',
                 '5_04sa_J00_004', '5_04sa_J01_001A', '5_04sa_M00_001', '5_04sa_M01_001',
                 '5_04SA_M01_013B', '5_04sa_M02_001', '5_04sa_M0_001'):
        a = get(name)
        dy = 9 if 'sa_m' in name.lower() else 0
        a.label(294, 12+dy, 80, 31, 'Sakakinocho', 18, '9d461e', 'horizontal', -5)
        x = 242 if dy else (239 if 'J01' in name else (232 if 'J00' in name else 234))
        a.label(x, 229 if dy else 227, 10, 42, 'Taxi Stand', 9, 'a05b39', 'ffefdb', 90)
    get('5_04sa_M05_004').label(399, 78, 25, 12, 'Sakakinocho', 9, '87624b', 'ffebce', -8)
    for name, dy in [('6_05SB_E_001', 0), ('6_05sb_E_007', 4)]:
        a = get(name)
        a.label(263, 188+dy, 118, 19, 'Sakakinocho', 18, 'ffffff')
        a.label(210, 235+dy, 97, 23, 'Haramihama', 15, 'ffffff')
        a.label(338, 235+dy, 89, 23, 'Sagamihara', 15, 'ffffff')
    a = get('5_04kb_N_001')
    a.label(250, 151, 148, 25, 'Sakakinocho', 21, 'ffffff')
    a.label(190, 209, 117, 30, 'Haramihama', 19, 'ffffff')
    a.label(342, 209, 111, 30, 'Sagamihara', 19, 'ffffff')
    for name, x, y, w, h in [('6_05o_N_001_PAN', 266, 84, 136, 25), ('6_05o_N_013', 212, 76, 109, 20),
                             ('6_05sa_B_004', 42, 112, 90, 12)]:
        a = get(name)
        a.paint(x, y, w, h, 'fffefa')
        for frac, label in zip((.14, .5, .86), ('Nishi-Harami', 'Haramihama', 'Higashi-Harami')):
            a.word(x+int(frac*w), y+h//2, int(w*(.39 if frac == .5 else .28)),
                   12 if frac == .5 else 9, label, '94593e' if h>12 else '666666')
    for name in ('5_04kc_H02_001', '5_04kc_H02_006', '6_05ka2_B_006A', '6_05ka2_B_012'):
        get(name).label(283, 89, 86, 9, 'Yokozakashita', 9, '796967', 'fffdf8')
    for name in ('6_05sb_E_003', '6_05sb_E_008'):
        get(name).label(364, 63, 74, 14, 'South Exit', 13, '211827', 'horizontal')
    get('6_05sb_e_005.0').label(312, 60, 47, 24, 'South Exit', 13, '20232b', '545860')
    for name in ('6_05o_K00_004', '6_05o_K_007', '5_04SA_I_017A'):
        a = get(name)
        x = 612 if 'I_017' in name else 602
        a.label(x, 62, 20, 12, 'Exit', 10, '433f2a', 'c3a357')
        if x == 602:
            a.label(5, 65, 33, 12, 'Motohara', 9, '626362', 'eeeeee')
    get('6_05sa_B_004').label(586, 110, 16, 11, 'Exit', 9, '433f2a', 'c3a357')
    a = get('6_05kc_05KC_H_003')
    a.label(226, 130, 72, 13, 'Nishi-Harami', 9, '43445a', 'a5a6b7')
    a.soften((226, 130, 72, 13), .55)
    get('6_05kc_05KC_H_007A').label(190, 98, 74, 18, 'Beach', 14, '6d8392', 'b5c2ba')
    get('6_05kc_B_022').label(274, 135, 86, 10, 'Clearance 2.5 m', 10, '75313a', 'c3c3d1')
    for name in ('5_04KB_L_006_PAN', '5_04sb_C_001', '5_04sb_C05_007', '6_05KB_L_006_PAN'):
        a = get(name)
        wide = a.im.width == 800
        last = name.startswith('6_')
        right = (759 if last else 754) if wide else 603
        for n, station in enumerate(('Ane', 'Imouto', 'Kami-Haramasu', 'Haramasu', 'Shimo-Haramasu',
                                     'Ninpu Park', 'Taikyo')):
            y = 19+50*n
            w = (121 if wide else 98)
            if n == 6:
                y = 321
            ink = ('a98325' if last else 'ae8e59') if n < 5 else ('743d11' if last else '866d4d')
            a.label(right-w, y, w, min(39, 348-y), station, 15 if wide else 13, ink, 'horizontal')
        if not last:
            for y in [20, 58, 96, 134, 172, 210, 248]:
                xs = [137, 371] if y <= 58 else [371]
                for x in xs:
                    a.label(x if wide else int(.8*x), y-6, 17 if wide else 14, 14,
                            'Rapid', 8, '835630')


def transfer(a, src, x, y, right, bottom):
    box = x, y, min(right, a.im.width), bottom
    a.boxes.append((x, y, box[2]-x, bottom-y))
    a.im.paste(src.im.crop(box), (x, y))


def variants(get):
    transfer(get('5_04se_d01_002a.0'), get('5_04se_D01_001E'), 150, 0, 320, 348)
    transfer(get('5_04se_d01_002a.0'), get('5_04se_D01_001E'), 60, 176, 150, 348)
    transfer(get('5_04se_D03_001B'), get('5_04se_D00_042A'), 60, 176, 461, 348)
    a = get('5_04se_D02_003B')
    a.paper(238, 256, 132, 62)
    a.word(297, 287, 126, 40, 'Yeah!', angle=6)
    for key, stop in [('015B', 27), ('015C', 17)]:
        a = get('5_04kc_H00_'+key)
        src = get('5_04kc_H00_001A')
        transfer(a, src, 294, 12, 374, stop)
        if key == '015B':
            transfer(a, src, 234, 227, 244, 269)


def shops(get):
    a = get('6_05kc_05KC_H_008')
    a.label(131, 143, 26, 60, 'Miso', 20, 'ffdc9b', 'horizontal', 90)
    a.soften((130, 142, 28, 62), .75)
    for name in ['5_04kb_C05_030', '5_04kb_C05_037', '5_04sa_L00_001A', '5_04sa_l00_001b.0',
                 '5_04sa_L06_006', '5_04sa_L_002', '5_04sa_N02_005A', '5_04sa_N_002',
                 '5_04sa_N_007A', '5_04sa_n_007b.0', '5_04sa_Q_002', '5_04sa_Q_006A',
                 '5_04sa_q_006b.0', '5_04sa_Q_006D', '5_04kb_C05_034']:
        a = get(name)
        x, y = (6, 94) if name.endswith('034') else (25, 90)
        a.label(x, y, 44, 12, 'Endless Summer', 9, 'ffffff', '347bb2')
    a = get('5_04sa_n02_003.0')
    a.label(82, 201, 95, 28, 'Endless Summer', 16, 'f2f9fe', '347fb2')
    a.label(41, 224, 29, 16, 'Lockers', 10, '60544a', 'afa69c')
    for name, x, y in [('5_04kb_M_001A', 213, 27), ('5_04kb_M_001D', 213, 27),
                       ('5_04kb_M_014A', 213, 27), ('5_04sb_E_033B', 213, 27),
                       ('6_05sb_C_001', 213, 27), ('5_04kb_M_006A_PAN', 232, 19),
                       ('6_05kg_H_001A_PAN', 232, 23), ('6_05sa_E_001A_PAN', 270, 21)]:
        a = get(name)
        green = name.startswith('6_05sa')
        w = 315 if green else (308 if x == 213 else 342)
        a.paint(x, 0, w, y, 'horizontal')
        a.word(x+w//2, y//2-2, w-4, y+1, 'P U R E   B U R G E R', 'ffffff',
               stroke=1, edge='86c7ce' if green else 'c97c51')
        sx, sy = (568, 131) if x == 213 else ((621, 132) if x == 232 else (629, 137))
        a.label(sx, sy, 14, 65, 'For Rent', 11, 'fffdec', 'd96651', 90)
    for key, x0, x1 in [('001b.0', 240, 640), ('001c.0', 240, 400),
                        ('014b.0', 240, 640), ('014c.0', 0, 400), ('014d.0', 240, 400)]:
        a = get('5_04kb_m_'+key)
        src = get('5_04kb_M_001A')
        transfer(a, src, max(213, x0), 0, min(521, x1), 27)
        if x1 == 640:
            transfer(a, src, 568, 131, 582, 196)
    for key in ['006B', '006C', '006D']:
        a = get('5_04kb_M_'+key)
        src = get('5_04kb_M_006A_PAN')
        transfer(a, src, 232, 0, 574, 19)
        transfer(a, src, 621, 132 if key == '006D' else 148, 635, 197)
    transfer(get('6_05kg_h_001b.0'), get('6_05kg_H_001A_PAN'), 232, 0, 420, 23)
    for key in ['E00_001A', 'e00_001b.0', 'e00_001c.0', 'e00_001d.0', 'e00_001e.0',
                'E00_001F', 'E01_001A', 'e01_001b.0', 'e01_001c.0', 'e01_001d.0',
                'E01_001E', 'E_001B', 'E_001C']:
        a = get('6_05sa_'+key)
        src = get('6_05sa_E_001A_PAN')
        cropped = key.endswith(('b.0', 'd.0', 'e.0'))
        transfer(a, src, 270, 0, 420 if cropped else 585, 21)
        if not cropped and key != 'E_001B':
            transfer(a, src, 629, 137, 643, 202)
    a = get('5_04kb_m_010.0')
    a.label(0, 165, 47, 21, 'Pure', 19, 'fffcee')
    a.label(0, 195, 61, 19, 'Burger', 18, 'fffcee')
    a = get('5_04kb_m_009.0')
    before = a.im.copy()
    a.label(254, 165, 47, 21, 'Pure', 19, 'fffcee', '3b372b')
    a.label(243, 195, 77, 19, 'Burger', 18, 'fffcee', '3b372b')
    mask = np.asarray(before)[:, :, :3].astype('int16')
    hair = (mask[:, :, 0]-mask[:, :, 1]>6) & (mask[:, :, 1]-mask[:, :, 2]<11) & (mask[:, :, 0]<86)
    a.im.paste(before, (0, 0), Image.fromarray(hair))

    a = get('5_04sa_m05_002.0')
    a.paint(137, 222, 42, 126, 'horizontal')
    for i, c in enumerate('TAXI'):
        a.word(158, 239+i*30, 35, 32, c, '682108')
    a = get('5_04sa_J00_001')
    a.label(187, 143, 13, 67, 'Uniforms', 11, 'aca797', '18243a', 90)
    a.label(201, 146, 9, 64, 'Suits', 9, 'dad1b2', '375240', 90)
    a.label(185, 215, 22, 101, '3-Hour Service', 15, '191c2b', '755128', 90)
    a.label(216, 12, 10, 63, 'Cleaners', 9, 'cb4334', 'f4dab7', 90)
    a.label(441, 3, 19, 26, 'Meat', 11, 'fcffd9', 'a3e781', 90)
    a.label(387, 60, 30, 19, 'Meat', 12, '804437', 'ffdc47', 22)
    a = get('6_05o_b03_003a.0')
    before = a.im.copy()
    a.label(0, 84, 133, 60, 'Clinic', 43, '534560', '282345', -5)
    panel_mask = np.asarray(before)[:, :, :3].astype(int)
    a.im.paste(before, (0, 0), Image.fromarray((panel_mask[:, :, 2] - panel_mask[:, :, 1] < 16)
                                              & (panel_mask[:, :, 0] < 75)))
    a = get('5_04sa_r_010.0')
    a.label(31, 41, 118, 17, 'Yamamoto Trading', 12, 'fff9e5', '9d9059', 2)
    a.label(0, 42, 24, 19, 'Sale', 10, 'fff9e5', 'e17856')
    a = get('common_055a_b_001a.0')
    before = a.im.copy()
    panel(a, [(281, 157), (564, 157), (564, 195), (281, 195)], '789a7b')
    panel(a, [(281, 157), (422, 157), (281, 195)], '96c0a3')
    a.word(421, 175, 271, 25, 'Yamamoto Trading', 'e0e8e0')
    a.label(320, 203, 120, 9, '1-4-2 Haramihama', 9, '727a82', 'cfcece')
    for key in ['c', 'e']:
        b = get('common_055a_b_001'+key+'.0')
        mask = np.asarray(b.im)[:, :, :3].astype(int)
        same = np.abs(mask-np.asarray(before)[:, :, :3]).max(axis=2) < 36
        for x, y, w, h in a.boxes:
            b.boxes.append((x, y, w, h))
            box = x, y, x+w, y+h
            b.im.paste(a.im.crop(box), box, Image.fromarray(same[y:y+h, x:x+w]))
    for key in ['003_PAN', '010']:
        a = get('5_04sc1_E_'+key)
        panel(a, [(339, 98), (407, 92), (407, 201), (339, 195)], '006263')
        for x, msg in zip((353, 373, 393), ('Sakakino', 'Academy', 'Festival')):
            a.word(x, 147, 90, 17, msg, 'aec3be', 90)
        a.paint(233, 98, 16, 66, 'a2a3a6')
        a.word(237, 140, 45, 8, 'Major', '171620', 90)
        a.word(245, 123, 50, 8, 'Screening', '171620', 90)


def generate():
    art = {}
    def get(name):
        if name not in art:
            art[name] = Art(name)
        return art[name]
    for group in (notes, phones, school, stations, variants, shops):
        group(get)
    return art


def render():
    images = {}
    for a in generate().values():
        path = gfx.GFX / 'out/late' / (a.name+'.png')
        path.parent.mkdir(exist_ok=True, parents=True)
        a.im.save(path)
        images[a.name] = a.im
    print('late', len(images), 'textures')
    return images


if __name__ == '__main__':
    render()
