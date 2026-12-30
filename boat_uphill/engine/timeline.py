"""timeline.py - the whole film on one page: 59.6 seconds, 24 pictures a second. One stroke of the oar = 2 seconds; the blade dips at every even second, and that is where the world is exchanged."""
FPS=24; TOTAL=59.6
# name, start, end, kind (clip = the boat film full screen, room = screening room, canvas = node canvas, end = end card), world on the screen
SHOTS=[('C1',0.,3.,'clip','sea'),('R1',3.,6.,'room','sea'),('N1',6.,8.,'canvas','sea'),('C2',8.,12.,'clip','paddy'),('C3',12.,16.,'clip','pines'),('C4',16.,18.,'clip','ridge'),
       ('R3',18.,20.2,'room','ridge'),('R4',20.2,24.2,'room','ridge'),('R5',24.2,28.,'room','ridge'),('C5',28.,33.,'clip','clouds'),('C6',33.,37.,'clip','far'),('C7',37.,41.,'clip','above'),
       ('R6',41.,48.,'room','clouds'),('C8',48.,52.,'clip','sea'),('C9',52.,55.6,'clip','clouds'),('E',55.6,59.6,'end',None)]
SWAPS=[8.,12.,16.,28.,48.,52.]      # the key: "tok", a new world runs outward from the dip of the oar
# who, start (about; the voice files decide the end), words, note for the voice
LINES=[('client',1.15,'좋은데요…','warm, polite, a little too long a pause after it'),
       ('client',3.45,'바다가 좀… 너무 바다 같아서요.','sincerely searching for the word, no irony'),
       ('director',6.10,'네. 배는 그대로 두고, 바다만.','dry, calm, quick; she has heard this before'),
       ('perm',8.95,'초록 좋다. 살짝만 더… 높은 느낌으로 안 될까요?','cheerful, delighted, then a careful small wish'),
       ('elder',12.90,'왜, 그… 공기 좋은 데 있잖아요.','old man, slow, dreamy'),
       ('rider',18.45,'더 올라가도 될 것 같은데요?','young, friendly, voice inside a helmet'),
       ('friend',21.35,'감독님. 배가… 산으로 가는데요.','whisper, worried'),
       ('director',25.10,'…좋은데?','quiet, surprised by herself'),
       ('friend',26.05,'네?','very short'),
       ('director',26.75,'더 가 보자.','quiet, firm, the first smile in the voice'),
       ('client',43.10,'근데… 처음 게 나은 것 같기도 하고요.','careful, hates to say it'),
       ('director',47.25,'네.','flat'),
       ('client',49.55,'…아, 산이 낫네요.','small, honest'),
       ('director',51.30,'네.','flat, half a breath faster'),
       ('voice',53.0,'배가, 산으로 가도 됩니다.','narrator: dry and warm, a smile only at the end'),
       ('voice',56.55,'뉴테이크.','narrator: simple, sure')]
CAPTIONS=[('C2',8.9,11.7,'Newtake Switch','배경만 교체'),('C7',37.5,40.8,'World Camera','한 장면을 다른 각도로'),('C9',53.2,55.6,None,'움직임과 구도는 그대로, 바꾸고 싶은 것만.')]
def shot(t):
    for s in SHOTS:
        if s[1]<=t<s[2]-1e-9: return s
    return SHOTS[-1]
def frames(name):
    """film frame numbers of a shot"""
    s=next(x for x in SHOTS if x[0]==name); return range(round(s[1]*FPS),round(s[2]*FPS))
