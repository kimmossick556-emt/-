"""timeline.py - the whole film on one page: 59.6 seconds, 24 pictures a second. One stroke of the oar = 2 seconds; the blade dips at every even second, and that is where the world is exchanged."""
FPS=24; TOTAL=59.6
# name, start, end, kind (clip = the boat film full screen, room = screening room, canvas = node canvas, end = end card), world on the screen
SHOTS=[('C1',0.,3.,'clip','sea'),('R1',3.,6.,'room','sea'),('N1',6.,8.,'canvas','sea'),('C2',8.,12.,'clip','paddy'),('C3',12.,16.,'clip','pines'),('C4',16.,18.,'clip','ridge'),
       ('R3',18.,20.2,'room','ridge'),('R4',20.2,24.2,'room','ridge'),('R5',24.2,28.,'room','ridge'),('C5',28.,31.,'clip','clouds'),('R7',31.,33.,'room','clouds'),('C6',33.,37.,'clip','far'),('C7',37.,41.,'clip','above'),
       ('R6',41.,48.,'room','clouds'),('C8',48.,52.,'clip','sea'),('C9',52.,56.,'clip','clouds'),('E',56.,59.6,'end',None)]
SWAPS=[8.,12.,16.,28.,48.,52.]      # the key: "tok", a new world runs outward from the dip of the oar
WAVE={8.:.80,12.:1.,16.:.94,28.:1.12,48.:.80,52.:.46}      # how long the new world runs, seconds. Half old, half new, the same boat: that must be seen
# who, start (about; the voice files decide the end), words, note for the voice
LINES=[('client',.55,'좋은데요…','warm, polite, a little too long a pause after it'),
       ('client',3.45,'바다가 좀… 너무 바다 같아서요.','sincerely searching for the word, no irony'),
       ('director',6.10,'네. 배는 그대로 두고, 바다만.','dry, calm, quick; she has heard this before'),
       ('perm',8.95,'초록 좋다. 살짝만 더… 높은 느낌으로 안 될까요?','cheerful, delighted, then a careful small wish'),
       ('elder',12.90,'왜, 그… 공기 좋은 데 있잖아요.','old man, slow, dreamy'),
       ('rider',18.45,'더 올라가도 될 것 같은데요?','young, friendly, voice inside a helmet'),
       ('friend',21.35,'감독님, 배가… 산으로 가는데요.','whisper, worried'),
       ('director',25.10,'…좋은데?','quiet, surprised by herself'),
       ('friend',26.05,'네?','very short'),
       ('director',26.75,'더 가 보자.','quiet, firm, the first smile in the voice'),
       ('client',43.10,'근데… 처음 게 나은 것 같기도 하고요.','careful, hates to say it'),
       ('director',47.25,'네.','flat'),
       ('client',49.55,'…아, 산이 낫네요.','small, honest'),
       ('director',51.30,'네.','flat, half a breath faster'),
       ('voice',52.6,'배가 산으로 가도, 정상입니다.','narrator: dry and warm, a smile only at the end; the word for summit is also the word for all right'),
       ('voice',56.65,'뉴테이크.','narrator: simple, sure')]
# names of the functions: they stand still while the picture behind them changes, that is the demonstration. start, end, name, what it does
CAPTIONS=[(6.12,7.95,'노드 캔버스',None),(8.9,12.25,'Newtake Switch','움직임과 구도는 그대로, 바꿀 것만 새로'),(33.,39.4,'World Camera','이미지 한 장을 여러 앵글로'),(52.92,56.,'노드 캔버스 + Newtake Switch',None)]
REMARKS=('너무 바다 같아서요','살짝만 더… 높은 느낌으로','공기 좋은 데 있잖아요','더 올라가도 될 것 같은데요?')      # on the last canvas: what was said about each world, the steps up the mountain
PROOF=(54.30,56.,'움직임도 구도도 그대로니까요.')      # under the last sentence, while the same boat rows in five worlds
def shot(t):
    for s in SHOTS:
        if s[1]<=t<s[2]-1e-9: return s
    return SHOTS[-1]
def frames(name):
    """film frame numbers of a shot"""
    s=next(x for x in SHOTS if x[0]==name); return range(round(s[1]*FPS),round(s[2]*FPS))
