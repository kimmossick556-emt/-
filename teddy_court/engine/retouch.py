"""retouch.py - small flaws are painted out of finished photographs: made darker or softer, covered with cloth from right beside them, or specks and discs of light taken off a plain; nothing is invented. Every spot is applied once; the list is written into the folder of the shot.
   python retouch.py [SHOT ...]
   python retouch.py try SHOT OUT.jpg [POSE,POSE ...]   only shows the places before and after"""
import os,sys,json,shutil,numpy as np,cv2,brush
from shoot import OUT,find,tone,stow,unstow,save
#   shot: [(first pose, last pose, x0, y0, x1, y1 in pixels of 1080x1920, factor for the light or 'cloth', 'specks', 'dots', 'glint', 'glow', 'horn', softness of the edge (dots: how much brighter than the cloth; glow: radius and light; horn: where the cloth is taken from))]
SPOTS=dict(
    stop=[(11,20,379,785,429,941,.03,3.),(0,5,790,837,800,847,'glow',(4.5,16.))],      # inside the wig of the faceless judge: an ear and a hair-slide caught the light; the lens of the torch, seen from the side, is as bright as a moment later
    dino=[(16,16,238,1144,258,1167,'cloth',1.5),(15,43,15,1030,330,1230,'dots',.20),(15,43,15,1030,330,1230,'dots',.12)],      # glints of the lamp on hairs of the tower far behind him
    case=[(40,40,722,1560,776,1636,'horn',(-46,-4)),(42,46,514,630,540,664,'cloth',2.)],      # a claw came through the sleeping bag; a tooth behind the cheek looked like a crumb
    stitch=[(27,32,880,0,1040,240,'glint',5.)],      # the glint in his eye, far out of focus, was broken into specks by the fur
)
_B=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'beads.json')))      # where the bear's glass eyes are
HEM={13:(284,781),14:(264,777),15:(244,768),16:(233,762),17:(233,756),18:(232,756),22:(229,756),23:(233,757)}      # plate: the lowest point of the lining of the coat
def hem(i): X,Y=HEM[i]; return ((X-6,Y+2),(X-6,Y-40),(300,652),(338,652),(338,800),(326,864),(318,893),(300,1000),(196,1000),(196,Y+12)),12,790,(X,Y-30),31
def corner(i):
    """plate: the dark place between the leg of the table and her skirt"""
    low=(985,1000),(1100,1010),(1100,1168)
    if 7<=i<=12: return (*(((846,702),(872,700),(918,723),(970,753)) if i==7 else ((846,690),(870,688),(906,704),(951,727),(975,742))),*low,(896,1168),(896,1086),(903,1062),(893,1000),(881,920),(867,830),(851,740))
    if 14<=i<=17: return (*(((915,960),(1085,960)) if i<16 else ((920,960),(985,700),(1003,684),(1046,722),(1046,800),(1085,830)) if i==16 else ((920,920),(1085,920))),*low[1:],(905,1168),(910,1095),(905,1000))
    return ((886,815),(980,815),*low,(905,1168),(910,1095),(903,1000))
THORN={11:((250,1000),(256,984),(275,984),(306,1086),(307,1094),(292,1086),(275,1069),(256,1043)),12:((258,990),(264,976),(283,976),(312,1083),(314,1092),(299,1083),(283,1069),(266,1046)),21:((254,990),(259,978),(273,978),(302,1079),(304,1088),(289,1079),(273,1063),(261,1044))}      # andme: a lock of hair that came through her cheek
THORN|={i:THORN[12] for i in range(13,21)}
BOTH=[(0,99,'eye',lambda i:('R',i)),(0,99,'eye',lambda i:('L',i))]
TIP={5:(617,381),6:(612,382),7:(594,387),8:(560,394),9:(511,399),10:(457,405)}      # leave: the upper corner of the strap at her fist
def tip(i,*P): x,y=TIP[i]; return tuple((x+a,y+b) for a,b in P)
STEM={7:(1024,1052,884,889,-3),8:(902,930,887,889,-1),9:(785,814,889,889,1),10:(705,733,887,888,0),11:(660,687,885,890,-3),12:(639,666,884,893,-5),13:(636,663,884,893,-5),14:(625,652,884,893,-6),15:(613,640,884,894,-6),16:(604,632,884,894,-6)}      # leave: the handle of the toothbrush at the zip (left, right, height of the zip left and right, how much the zip falls)
KNOB={1:((130,1152,184,1226),((134,1156),(176,1156),(175,1164),(169,1180),(161,1197),(155,1212),(155,1222),(134,1222))),66:((134,1186,208,1270),((138,1190),(200,1190),(201,1198),(193,1212),(183,1231),(173,1249),(165,1264),(138,1265))),67:((130,1152,182,1226),((134,1156),(173,1156),(172,1166),(166,1181),(159,1197),(154,1212),(153,1222),(134,1222)))}      # foot: a knob on the sleeve of the father
ARM=((146,1196,234,1286),((148,1198),(214,1198),(222,1207),(211,1220),(194,1243),(179,1263),(167,1285),(148,1285)))
SPOT={0:(264,773),1:(344,1088),63:(377,1211),64:(376,1209),69:(291,909)}      # foot: a dark spot between his jaw and the shirt
PULL={7:(921,930),8:(803,940),9:(687,945),10:(605,942),11:(555,935),12:(532,931),13:(526,930),14:(516,929),15:(502,930),16:(497,930)}      # leave: a dark dot under the pull of the zip
STRAP={0:(0,0),8:(0,-12),9:(1,-20),10:(1,-11),12:(1,-7),15:(0,-9),16:(0,-8)}      # object: where the end of the satchel's strap lies
def strap(i): dx,dy=STRAP[max(k for k in STRAP if k<=i)]; return ((648+dx,1128+dy,740,1206+dy),0,-51,2.,9,.6,'blue',1.,.03)
CURTAIN=(((0,964),(18,960),(34,959),(45,963),(54,970),(66,984)),((232,986),(241,978),(254,962),(273,951),(289,947),(302,948),(312,953)),((331,914),(345,924),(357,937),(364,944),(373,947),(386,949),(407,950)))
EAR=((188,813),(193,810),(200,812),(204,823),(204,834),(198,840),(191,836),(189,826))
def sew(P,dx,dy,s=1.6,far=.35,least=.004):
    """what `heal` needs to close an outline with cloth or skin from (dx,dy) further"""
    X,Y=zip(*P); return (min(X),min(Y),max(X),max(Y)),dx,dy,s,12,far,None,0.,least,P
def ears_apart(d):
    """ears, pose 20: outline of the left (1) or right (-1) long ear and how far it lies further in, from top to bottom"""
    Y=860,940,1000,1060,1120,1180,1240,1300,1360,1420,1480,1540,1600,1660,1720,1780,1840,1920; A,B=((126,114,101,89,72,52,56,58,55,46,39,35,30,17,8,14,30,45),(293,299,323,327,330,332,332,331,328,326,322,313,302,290,281,266,212,150)) if d>0 else ((788,781,763,757,754,752,750,754,754,755,758,768,782,792,800,818,870,930),(953,965,980,995,1004,1008,1013,1022,1034,1038,1039,1041,1046,1055,1061,1053,1046,1036)); o,i=(26,10) if d>0 else (10,26)
    return tuple((a-o,y) for y,a in zip(Y,A))+tuple((b+i,y) for y,b in reversed(tuple(zip(Y,B)))),tuple((y,d*v) for y,v in ((860,0),(900,2),(1000,6),(1100,9),(1200,12),(1300,15),(1400,18),(1500,22),(1600,30),(1700,40),(1800,48),(1919,66)))
SEAT={18:(1676,1691,466,464,634),19:(1686,1702,466,458,636),20:(1695,1713,467,450,642),21:(1702,1721,467,445,652),22:(1708,1730,467,438,662),23:(1712,1740,466,430,672),24:(1714,1742,466,428,672),25:(1716,1744,466,428,672),26:(1717,1745,466,428,672),30:(1718,1747,466,428,672),36:(1720,1749,466,428,672),40:(1722,1752,466,428,672)}      # climb: where light was seen under him (from row to row, then the columns at the left leg above and below and the right end)
HAND=((640,692),(700,690),(728,678),(770,668),(842,710),(850,745),(828,780),(800,812),(690,830),(640,810))      # silence, pose 31
PEG=((390,560),(406,547),(431,580),(435,598),(414,598),(401,600),(401,573))
def red(a,b,c,d): return (((a,b),(c,b),(c,d),(a,d)),1.8,5,5.)
#   shot: [(first pose, last pose, brush of brush.py, what it needs - or a function of the pose that gives it)]
MORE=dict(
    tower=[(0,0,'strands',(375,675,53.5)),(0,0,'strands',(715.5,675,53.5)),(1,1,'strands',(385.5,776,54)),(1,1,'strands',(728,776,54)),      # hairs that grew through the glass of his eyes
        (5,27,'torch',((640,60,800,420),661,360,1.07)),(28,28,'torch',((640,60,800,420),667,300,1.1)),(29,29,'torch',((640,60,800,420),689,135,1.17)),      # the lens of the torch shone beside its own beam
        (14,14,'night',((482,490,600,690),.05)),(15,27,'night',((440,490,600,690),.05)),(28,28,'night',((430,430,610,650),.05)),(29,29,'night',((430,350,600,580),.05)),(30,30,'night',((410,130,600,365),.05))],      # nobody can be seen under the wig yet
    stitch=[(0,32,'glass',lambda i:('R',i)),(0,32,'glass',lambda i:('L',i))],
    photo=[(0,0,'cover',((205,112,335,142),12,34,3.)),(0,0,'cover',((664,188,682,208),-26,4,2.)),(0,0,'cover',((822,208,840,228),28,8,2.)),(0,0,'spark',(479,783,2.2,3.5,(1,1,1))),(0,0,'spark',(636,805,2.2,3.5,(1,1,1)))],
    nose=[(11,22,'fleck',lambda i:((int(_B['nose'][str(i)]['R']['x'])-20,int(_B['nose'][str(i)]['R']['y'])-46,int(_B['nose'][str(i)]['R']['x'])+44,int(_B['nose'][str(i)]['R']['y'])+8),.12,7)),(11,22,'fleck',((360,735,420,780),.12,5)),(4,9,'fleck',((450,770,475,795),.12,5)),
        (0,22,'spark',lambda i:(_B['nose'][str(i)]['R']['x']+5.,_B['nose'][str(i)]['R']['y']+.8,2.2,2.6,(1.,.95,.88)))],
    order=[(0,3,'dim',((184,662,206,690),0.,1.5)),(0,10,'press',((676,1736,706,1766),9,1.25,3.))],
    dino=[(0,13,'heal',((966,944,1020,1024),-62,0)),(0,13,'heal',((978,628,1014,702),-46,0)),(0,13,'heal',((92,364,138,442),58,0)),(14,14,'heal',((1006,726,1064,818),-66,0))],      # the corner of a sheet pierced the cloth above it
    gap=[(0,40,'grey',((536,1290,602,1366),)),(34,40,'patch',(((556,1055),(560,1057),(564,1061),(565,1066),(562,1070),(557,1069)),-9,2,.8))],      # in the picture of the crime only the sock has a colour
    ears=[(16,16,'heal',sew(((334,733),(346,733),(353,768),(361,806),(352,812),(318,812),(317,745)),14,76,1.3,.5)),(16,16,'heal',sew(((744,722),(752,722),(772,735),(772,800),(738,801),(729,800),(737,760)),-12,76,1.3,.5)),
        (20,20,'slide',ears_apart(1)),(20,20,'slide',ears_apart(-1))],      # the corners of her eyelids came through the long ears; both ears slipped off his knees within one picture: half way first
    words=[(0,29,'raster',()),(30,65,'patch',(((556,1055),(560,1057),(564,1061),(565,1066),(562,1070),(557,1069)),-9,2,.8)),(30,65,'grey',((536,1290,602,1366),)),(30,65,'crescent',(580,1160,11,4,0,.30)),(0,29,'hole',((530,930,700,1050),))],      # hole: a red splinter of the lip stood in the open mouth
    press=[(0,10,'dim',((300,1252,366,1312),.10,7.)),(11,18,'dim',((308,1220,362,1268),.10,7.)),(11,18,'fleck',((300,1240,400,1300),.05,5)),(19,31,'heal',((388,1376,440,1420),4,46,2.,9,2.5,'dark',.030,.05)),(19,31,'heal',((634,1376,690,1424),4,46,2.,9,2.5,'dark',.012,.03)),(19,31,'heal',((495,1408,578,1448),0,44,2.,9,3.,'dark',.007,.012))],
    whom=[(0,15,'brown',((560,0,1200,1920),.33)),(38,52,'disc',((384,696,430,700),((262,525,384,632,24,78),(698,525,812,632,-24,78)))),(33,33,'heal',((221,1306,281,1395),64,0)),(34,34,'heal',((211,1528,271,1618),64,0)),(35,37,'heal',((201,1638,267,1752),68,0))],
    stop=[(0,20,'heal',((80,1640,140,1748),66,0))],
    tang=[(0,99,'melt',((150,560,1000,1300),)),(0,32,'stain',((205,860,330,1010),30,4)),(0,31,'loan',((-40,1722,236,1980),33,7.)),(21,21,'fleck',((846,1018,866,1040),.08,5)),(24,24,'fleck',((895,970,914,988),.08,5)),(31,32,'fleck',((211,790,232,808),.08,5))],
    any=[(15,29,'loan',((392,1478,456,1576),14,2.)),(15,29,'loan',((394,1576,442,1666),14,2.)),(16,29,'shade',((210,1684,284,1730),.10)),(16,29,'shade',((202,1672,292,1738),.22)),(16,29,'lively',((690,780,880,890),))],      # the strap of the satchel inside the sleeve was cut to pieces by a fold
    open=[(24,26,'calm',(((545,290),(760,290),(1030,520),(1030,800),(900,800),(648,540),(545,410)),.05,.12)),(27,59,'calm',(((545,290),(680,290),(1030,610),(1030,800),(900,800),(648,540),(545,410)),.05,.12))],      # the torch lit the roof beside her four times as bright as her face
    free=[(10,24,'lively',((420,640,880,1010),)),(24,62,'eye',lambda i:('R',i)),(24,62,'eye',lambda i:('L',i)),      # no light in her eyes while she tells him
        (57,57,'crumbs',red(438,1336,472,1386)),(58,58,'crumbs',red(428,1336,462,1364)),(59,59,'crumbs',red(442,1318,478,1362)),(60,60,'crumbs',red(456,1308,508,1358)),(60,60,'crumbs',red(541,1180,573,1222)),(60,60,'heal',((464,1199,502,1241),-44,-2,2.2,7,.8,None,0.,.002,((466,1203),(490,1201),(502,1222),(500,1240),(480,1242),(465,1236)))),(61,61,'crumbs',red(573,1181,615,1216)),(61,61,'crumbs',red(517,1322,535,1338)),(61,61,'crumbs',red(543,1325,563,1345)),(62,62,'crumbs',red(518,1272,612,1366))],      # ends of the fringe came through the cuff of the sleeve
    object=[(0,29,'heal',strap),(0,26,'rim',(CURTAIN,(1.30,.98,.64),15.,2.))],      # the strap of the satchel ended on the scarf like a tongue; light from nowhere on the curtain
    free2=[(0,21,'spike',(EAR,16,5,1.4))],      # a lock of hair without a head on his ear
    both=[(11,11,'heal',((926,902,964,945),34,4))],      # his elbow came through the ear for one picture
    morning=[(0,40,'crown',lambda i:(f'{OUT}/crown/morning_{i}.npz',)),      # the roof of the tent cut her head to a point
        (41,67,'patch',(((956,466),(1000,466),(988,480),(953,480)),13,-13,1.2)),(41,67,'patch',(((948,479),(988,479),(977,494),(944,494)),-13,13,1.2)),(41,67,'patch',(((998,465),(1024,465),(1024,494),(976,494),(986,480)),14,26,1.4)),      # a cloud of felt stood off the satchel
        (110,112,'heal',((432,1092,480,1144),0,30,1.2,9,.9,'dark',.17,.02)),(110,112,'heal',((500,1112,592,1142),0,28,1.2,9,.9,'dark',.32,.02))],      # his hair stood through the sock where the hammer squeezes it
    climb=[*((22,45,'weave',(p,1.05,6.,.06,.9,9.)) for p in (((300,1130),(400,1130),(425,1290),(432,1335),(400,1345),(350,1350),(310,1335)),((650,1140),(765,1130),(775,1330),(735,1350),(690,1330),(640,1330)))),(22,45,'weave',(((400,1010),(600,1010),(690,1080),(660,1200),(640,1330),(700,1420),(560,1500),(500,1480),(420,1350),(400,1180)),1.4,6.,.35,.30,12.)),(18,21,'weave',(((390,1290),(620,1290),(760,1270),(760,1420),(560,1500),(400,1500)),1.3,6.,.25,.40,10.)),*((0,12,'weave',(p,1.05,4.5,.38,.8,12.)) for p in (((232,1650),(400,1650),(400,1868),(232,1868)),((690,1650),(850,1650),(850,1868),(700,1868)))),*((n,n,'weave',(p,1.05,4.5,k,.8,12.)) for n,k in ((13,.52),(14,.66),(15,.82)) for p in (((232,1650),(400,1650),(400,1868),(232,1868)),((690,1650),(850,1650),(850,1868),(700,1868)))),      # rings like fingerprints on his arms and legs
        (18,45,'dusk',lambda i:(lambda y,z,p,q,r:(((p,y-7),(r-17,y-7),(r,z+5),(q,z+5)),.05,2.5))(*SEAT[max(k for k in SEAT if k<=i)])),      # light under him, as if he floated
        (22,22,'patch',(((728,1454),(752,1454),(750,1470),(738,1486),(730,1486)),1,28,1.2)),(22,22,'patch',(((726,1428),(754,1428),(756,1456),(728,1456)),2,55,1.2)),(22,22,'patch',(((727,1402),(742,1405),(753,1420),(755,1430),(725,1430)),3,82,1.2))],      # his hip came through the ear
    cloth=[(24,24,'patch',(((558,1322),(572,1300),(586,1300),(602,1308),(614,1324),(620,1350),(616,1376),(606,1396),(594,1404),(586,1396),(578,1372),(568,1350),(560,1338)),10,-64,4.)),(46,56,'loan',((524,1548,722,1800),45,2.)),(46,56,'loan',((722,1622,880,1800),45,2.)),(44,56,'heal',((-5,1378,101,1406),0,25,2.,7,.9,None,0.,.002,((-5,1385),(12,1380),(32,1388),(50,1380),(66,1386),(84,1378),(97,1384),(100,1403),(80,1398),(60,1405),(40,1397),(20,1403),(-5,1401)))),],      # his thumb came through the ear; grain on the crate; a jagged line across his arm
    silence=[(49,99,'lashes',(((311,577),(316,569),(334,567.5),(358,567.5),(379,570.5),(390,575),(399,581),(394,590),(386,599),(375,612),(360,623),(347,623),(333,615),(324,607),(317,595)),(),((346.6,582.,4.6),))),(49,99,'lashes',(((631,613),(637,608.5),(660,607.5),(681,611.5),(694,621),(704,630),(709,641),(706,651),(694,658),(673,662),(660,659),(650,650),(641,642),(633,631)),((659.8,607.4,4.5),),((661.2,624.2,4.4),))),      # hairs hung in front of the bear's half-closed eyes
        *((i,i,'knob',c) for i,c in {10:(385,653),11:(332,690),13:(384,687),15:(333,688),16:(331,689),17:(332,688),19:(403,684),21:(333,689),22:(331,690),23:(331,689),24:(332,689)}.items()),      # the button on the arm of the dinosaur came through the back of her hand
        *((i,i,'graft',(HAND,31,*c,{14:(((690,760),(735,755),(782,800),(765,840),(700,845)),),20:(((690,770),(735,765),(785,810),(765,850),(690,850)),)}.get(i,()))) for i,c in {10:(-24,33,-8),11:(-36,30,-4),12:(-21,21,0),13:(-3,33,4),14:(-42,-3,0),15:(-21,18,2),16:(-24,15,0),17:(-24,15,0),18:(-24,15,0),19:(11,36,4),20:(-45,-9,4),21:(-21,15,0),22:(-24,15,0),23:(-24,15,0),24:(-9,21,0)}.items()),      # and so did the whole paw: her empty hand of a later picture lies over it
        (2,4,'gloom',(((370,130),(455,130),(455,200),(370,200)),.07,4.,1.32,.30)),(6,6,'gloom',(((395,150),(430,150),(430,190),(395,190)),.07,4.,1.32,.30)),(9,37,'gloom',(((270,-10),(420,-10),(420,170),(270,170)),.07,4.,1.32,.30)),      # a white line in the black: the edge of her collar
        (0,0,'crumbs',(((924,1102),(948,1102),(948,1120),(940,1144),(924,1144)),1.3,3,3.)),(2,2,'heal',((450,312,512,350),0,32,2.,9,.9,'blue',1.6,.002)),      # a red thread and a blue splinter
        (29,29,'crumbs',(((828,586),(905,590),(925,690),(905,712),(860,705),(828,690)),1.6,7,8.)),(30,30,'crumbs',(((828,566),(905,566),(910,640),(940,720),(925,735),(885,720),(868,700),(850,690),(828,660)),1.6,7,8.)),(31,31,'crumbs',(((765,555),(795,555),(800,600),(850,600),(884,660),(874,702),(840,694),(835,650),(790,640),(752,625),(752,600)),1.6,7,8.)),(32,32,'crumbs',(((715,570),(765,570),(832,595),(832,632),(775,640),(776,660),(764,671),(748,671),(736,663),(712,640),(712,600)),1.6,7,8.)),(32,32,'patch',(((734,660),(752,664),(770,668),(773,682),(752,688),(735,676)),-26,-3,1.8)),(32,32,'patch',(((757,663),(777,663),(777,680),(760,677)),18,-11,1.4)),      # the fringe of the scarf came through her sleeve
        (31,31,'patch',(((389,701),(404,701),(412,711),(411,723),(398,726),(390,716)),18,14,1.2)),(31,31,'patch',(((379,658),(396,658),(403,671),(402,689),(390,694),(380,690)),20,31,1.2)),(31,31,'dusk',(((379,658),(396,658),(403,671),(402,689),(390,694),(380,690)),.36,2.)),      # two of her fingers came through his chest
        (38,48,'darn',(455,1243,26,31)),(0,37,'dust',((0,0,1080,1920),))],      # the button on the arm of the dinosaur came through the back of her hand
    enter=[(2,2,'heal',sew(((408,930),(425,912),(445,905),(470,905),(489,905),(488,940),(486,980),(485,1012),(478,1022),(462,1026),(448,1010),(430,985),(412,965)),6,-150,far=.17)),(3,3,'heal',sew(((405,960),(420,940),(440,933),(465,933),(482,935),(481,980),(480,1020),(478,1044),(470,1058),(450,1058),(436,1035),(415,1010),(405,985)),5,-170,far=.17)),(4,4,'heal',sew(((400,955),(415,938),(435,931),(455,931),(474,935),(473,980),(471,1020),(469,1048),(462,1060),(444,1062),(430,1035),(410,1010),(400,985)),5,-170,far=.17)),      # his forearm came through the middle of the blanket
        (0,1,'heal',sew(PEG,-36,0,far=.15)),(2,3,'patch',(((392,558),(403,551),(419,567),(410,581)),17,44,1.)),(4,4,'patch',(((397,564),(409,556),(417,567),(406,577)),12,30,1.)),      # and so did the clothes-peg in his hair
        (10,17,'night',((512,1062,657,1120),.3,5.,.013,.028)),      # one looked into the empty leg of the trousers
        (46,64,'heal',sew(((446,1352),(458,1345),(476,1348),(496,1356),(490,1378),(482,1398),(476,1404),(456,1402),(446,1390)),-30,-40,2.5,.16)),(46,64,'patch',(((594,1378),(604,1384),(615,1398),(612,1410),(598,1424),(590,1420)),22,-6,1.4)),(46,64,'spark',(704.5,637.,1.5,2.2)),      # a brown spot and a jagged hem beside his wrist; the light in her eye
        (41,41,'unlit',((330,980,720,1236),)),(42,64,'unlit',((350,1150,580,1404),)),(42,64,'unlit',((575,1310,720,1398),))],      # the torch on the floor drew a white rectangle on his shirt, beside his hand
    proof=[(0,25,'heal',sew(((850,1506),(864,1510),(886,1540),(888,1562),(872,1562),(862,1540)),-34,0,2.,.4)),(0,25,'heal',sew(((866,1552),(890,1552),(892,1586),(862,1586)),26,12,2.,.4)),(0,25,'heal',sew(((836,1590),(852,1574),(872,1574),(872,1592),(846,1606),(836,1604)),-8,-36,2.,.4)),(0,25,'patch',(((812,1603),(833,1607),(833,1622),(816,1620)),26,8,1.6)),(0,0,'heal',sew(((744,962),(768,960),(770,978),(744,980)),10,12,1.2,.9))],      # a strip of the cuff in the skin of her wrist; a speck in the scarf
    mother=[(23,46,'heal',sew(((138,700),(149,700),(149,713),(138,713)),10,14,1.2,.6)),(19,19,'heal',sew(((114,703),(127,703),(127,717),(114,717)),8,14,1.2,.6)),(20,22,'heal',sew(((138,700),(149,700),(149,714),(136,714)),10,14,1.2,.6)),(46,46,'heal',sew(((119,703),(131,703),(131,717),(119,717)),8,14,1.2,.6)),(0,53,'heal',((550,1426,570,1532),16,3,1.2,5,.9,'dark',.12,.01))],      # the edge of her sleeve stood open like a bar code
    turn=[(0,13,'heal',((352,701,385,721),2,17,1.,6,.7,None,0.,.004,((356,705),(366,704),(379,711),(380,718),(366,717),(356,712)))),(14,14,'heal',((350,701,385,721),2,17,1.,6,.7,None,0.,.004,((353,705),(366,704),(380,711),(382,718),(366,718),(353,714)))),      # something pale looked out through a fold of the scarf
        (49,60,'patch',(((562,1230),(569,1236),(574,1254),(583,1269),(594,1278),(603,1283),(602,1292),(562,1294)),-56,0,3.)),(49,60,'dusk',(((566,1226),(572,1236),(578,1254),(586,1267),(599,1277),(612,1282),(606,1291),(594,1288),(580,1281),(570,1266),(564,1246)),.55,5.)),      # her neck met the shoulder in a square corner
        (78,91,'press',((50,1700,240,1860),7,1.15,8.,0.))],      # specks of cold light in the dark corner
    leave=[(5,9,'damp',lambda i:(({7:64,8:74,9:92}.get(i,12),470,150,690),.022,.012)),      # her lit nightshirt flashed through the fringe of the scarf
        (5,10,'patch',lambda i:(tip(i,(-18,50),(-19,20),(-6,-4),(4,-5),(13,8),(9,22),(3,36),(-4,51)),-27,-1,1.3)),(5,10,'dusk',lambda i:(tip(i,(13,8),(9,22),(3,36),(-4,51),(4,58),(14,42),(20,27),(24,16)),.5,2.6)),      # the strap ended on her fist; now it comes out from under it
        (7,16,'patch',lambda i:((lambda a,b,l,r,d:(((a-1,l),(b,r),(b,923),(a-1,923)),-31,d,1.))(*STEM[i]))),(7,16,'heal',lambda i:((lambda x,y:((x-9,y-9,x+9,y+9),20,1,1.2,4))(*PULL[i]))),      # the toothbrush came through the front of the bag
        (17,39,'patch',(((140,728),(158,728),(156,800),(152,882),(140,882)),-20,0,1.2)),      # the curtain, seen through a gap as thin as a needle between two dark legs
        (42,58,'heal',((250,1216,324,1267),0,-46,1.,5,.45,None,0.,.004,((254,1223),(262,1229),(292,1217),(302,1221),(313,1226),(319,1232),(322,1246),(318,1257),(300,1262),(264,1264),(254,1257)))),(42,58,'heal',((257,1236,302,1247),-42,0,1.,4,.45,None,0.,.004)),(42,58,'dusk',(((252,1258),(300,1257),(319,1251),(322,1257),(302,1264),(264,1266),(252,1262)),.22,1.6))],      # her heel stood out through the leg of the trousers
    foot=[*((a,b,'heal',lambda i:((lambda b,p:(b,-60,0,1.3,6,.35,None,0.,.004,p))(*KNOB.get(i,ARM)))) for a,b in ((1,39),(48,67))),*((a,b,'mote',lambda i:((lambda x,y:((x-14,y-18,x+12,y+18),.24,-18,0,3))(*SPOT.get(i,(379,1212))))) for a,b in ((0,39),(48,64),(69,69))),
        (40,47,'patch',(((936,1266),(995,1266),(995,1345),(989,1360),(956,1363),(947,1342),(938,1290)),56,0,1.6)),(40,47,'patch',(((931,1201),(946,1207),(970,1217),(988,1229),(995,1246),(996,1284),(940,1284),(933,1250)),50,78,1.2)),(40,47,'dusk',(((936,1210),(948,1214),(970,1225),(988,1237),(996,1252),(990,1262),(960,1250),(938,1240)),.30,5.))],      # the strap of her bag ended below her fist like a cut ribbon
    order2=[(0,25,'dye',(((807,861),(846,864),(837,890),(817,937),(800,966),(772,1000),(737,1000),(761,965),(782,929),(798,893)),(.22,.62,.80))),      # in the light of the lamp the strap was as pale as mint; it is blue in every other picture
        (0,25,'patch',(((783,720),(796,718),(804,750),(812,775),(820,800),(826,832),(798,832),(794,800),(790,775),(788,752),(785,738)),36,0,1.)),(0,25,'patch',(((777,832),(800,824),(815,820),(835,821),(849,831),(855,848),(853,867),(830,866),(810,864),(790,861),(771,858),(771,848)),46,-62,1.2)),      # the strap of her bag stood like a hoop above the shoulder
        (0,25,'heal',((704,1084,758,1148),40,28,1.2,7,.6,None,0.,.004,((709,1089),(722,1093),(735,1101),(748,1109),(753,1120),(753,1143),(735,1138),(717,1134),(710,1112)))),(0,25,'patch',(((716,1150),(735,1159),(754,1169),(755,1187),(740,1197),(720,1197),(716,1175)),-38,0,2.)),      # and its lower end came through the sleeve
        (36,36,'heal',((144,446,160,462),0,17,1.2,4)),(37,43,'heal',((133,441,149,457),0,17,1.2,4)),      # a black dot on his ear
        (26,43,'dusk',(((448,1283),(466,1292),(481,1346),(497,1350),(510,1366),(508,1390),(486,1418),(462,1436),(444,1444)),.46,2.2)),(26,34,'dusk',(((258,268),(280,262),(288,276),(286,290),(262,290)),.55,3.)),(35,35,'dusk',(((264,266),(286,250),(302,254),(322,249),(324,262),(306,280),(272,282)),.34,2.5))],      # the tail of his shirt shone behind his arm; the skin of his crown between the hairs
    andme=[(11,21,'spike',lambda i:(THORN[i],30,4)),(0,99,'melt',((150,560,1000,1300),)),(0,99,'wane',((888,1690,1046,1850),(918,1742),(1012,1794),.10,'skin')),(0,99,'wane',((0,1640,110,1800),None,None,.42,'pale'))],      # the edge of the cold light on her face was hard as the edge of a mask; her bare forearm ended like a stump in the wide sleeve; the cuff at the border shone
    bag=[*((a,b,'pupil',((796.9,708.7,23.,24.6),15,(796.9,708.7,23.,24.6))) for a,b in ((8,12),(18,20))),(21,21,'pupil',((789.5,714.2,25.8,27.6),15,(796.9,708.7,23.,24.6))),(12,14,'pupil',((541.,708.,25.5,26.5),15,(541.,708.,25.5,26.5))),(34,36,'spike',(((858,592),(868,580),(884,577),(902,577),(916,582),(927,592),(928,602),(914,614),(894,619),(872,615),(860,604)),0,36,3.)),(0,36,'fade',(1640,1800))],      # the shine of the plastic on the pupils; a blot in the white of the eye; the feet hung in the black without a floor
    plate=[(13,25,'lend',lambda i:hem(i)),(0,99,'gloom',lambda i:(corner(i),)),(0,0,'patch',(((752,1245),(762,1245),(762,1255),(752,1255)),14,0)),(15,15,'gloom',(((990,704),(1000,706),(1022,722),(1022,775),(990,775)),)),(4,4,'heal',((560,1231,588,1252),32,-1)),(0,4,'patch',(((524,1217),(576,1215),(576,1222),(524,1224)),58,-3)),(0,4,'patch',(((524,1223),(576,1221),(576,1235),(524,1236)),0,15,1.8)),(0,7,'patch',(((750,1217),(800,1222),(800,1229),(750,1224)),48,5)),(0,7,'patch',(((750,1223),(800,1228),(800,1240),(750,1236)),0,15,1.8)),(8,11,'patch',(((740,1216),(812,1224),(812,1231),(740,1223)),70,8)),(8,11,'patch',(((742,1223),(808,1229),(800,1240),(748,1236)),0,17,3.)),*((a,b,'dim',((925,958,1010,1024),.04,3.)) for a,b in ((0,6),(14,16))),(5,5,'crumbs',(((256,600),(334,600),(334,716),(277,716),(269,690),(264,665),(259,640)),))],      # her heels went through the rim of the plate; fur came through the lining; the hem of the coat hung in front of the bear like a stick; bits of her clothes shone in the dark behind the leg of the table
    bear=BOTH,      # hairs in front of the glass eyes
    lawyer=[*BOTH,(4,18,'spark',(689,626,2.0,3.2,(1.,.95,.88))),(4,18,'spark',(593,628,1.6,1.5,(1.,.95,.88))),(19,19,'heal',((926,713,950,740),34,0)),(20,23,'heal',((926,724,950,740),34,0))],      # under half-closed lids the eyes were dead; a hair of his cheek floated in the air
    me=[*BOTH,*((a,b,'loan',((-60,1590,118,1960),20,9.)) for a,b in ((0,2),(8,16),(22,25))),(26,31,'loan',((-60,1622,1140,1980),20,9.))],      # the weave of the quilt changed from one picture to the next
    case=[(33,34,'claw',((652,1562,700,1632),35)),(16,16,'claw',((740,1566,782,1626),)),(0,3,'heal',((726,970,812,1064),64,0,3.,9,.9,'blue',1.8,.012))],
)
_M={}
def glass(x,e,i):
    """one eye of the bear in the close-up; the outline is the mean of the neighbouring pictures (the light changes at pose 16)"""
    B=_B['stitch']; K=json.load(open(f'{OUT}/lo/stitch.json'))['keys']; old=f'{OUT}/hi_old/before_retouch/stitch'
    def P(j):
        if (j,e) not in _M: f=f'{old}/{K[j]}.exr'; _M[j,e]=brush.dark(unstow(f if os.path.exists(f) else f'{OUT}/hi/stitch/{K[j]}.exr').astype(np.float32),B[str(j)][e])
        return _M[j,e]
    J=range(max(0,i-2),min(15,i+2)+1) if i<16 else range(15,22); return brush.glass(x,B[str(i)][e],brush.mean([P(j) for j in J if P(j) is not None]),2*i+(e=='L'))
EYES=dict(bear=[((0,5),6.),((6,7,14),0.),((15,16,17,18,19,20,27,28,29,30),6.)],lawyer=[((0,3),6.),((4,5,6),0.),((19,20,21),6.)],me=[((0,1,2,3),6.),(tuple(range(4,32)),6.)],free=[((24,),None),((25,26,27),None),(tuple(range(28,37)),None),((37,),None),((38,),None),(tuple(range(39,59)),None),((59,),None),((60,61,62),None)])      # poses with the same look of the eyes; how bright the lamp is mirrored in them (0: the lid is in its way; None: only the hairs go, the light stays as photographed)
def eye(x,n,e,i):
    """one eye of the bear farther away: the glass without the hairs that grew through it, the lamp mirrored in it as one calm point"""
    B=_B[n]; K=json.load(open(f'{OUT}/lo/{n}.json'))['keys']; old=f'{OUT}/hi_old/before_retouch/{n}'; J,light=next(g for g in EYES[n] if i in g[0]); a=J.index(i)
    def P(j):
        if (n,j,e) not in _M: f=f'{old}/{K[j]}.exr'; _M[n,j,e]=brush.dark(unstow(f if os.path.exists(f) else f'{OUT}/hi/{n}/{K[j]}.exr').astype(np.float32),B[str(j)][e],.030 if light is not None else .055)
        return _M[n,j,e]
    M=[P(j) for j in J[max(0,a-2):a+3]]; M=[m for m in M if m is not None]; b=dict(B[str(i)][e])
    if not M: return x
    if light is None: return brush.bare(x,b,brush.mean(M),2*i+(e=='L'))
    M,c=brush.mean(M); d=[(b['spot'][0]-b['x'])*.88,(b['spot'][1]-b['y'])*.88]; b['spot']=[b['x']+d[0],b['y']+d[1]]      # always at the same place of the glass
    if light: g=np.linspace(-brush.L,brush.L,brush.N); u,v=np.meshgrid(g,g); M=np.maximum(M,np.clip((.34-np.hypot(u-d[0]/b['r'],v-d[1]/b['r']))/.08+.5,0,1)).astype(np.float32)
    return brush.glass(x,b,(M,c),2*i+(e=='L'),light=light,size=.115,deep=0.)
def other(n,i): K=json.load(open(f'{OUT}/lo/{n}.json'))['keys']; return unstow(f'{OUT}/hi/{n}/{K[i]}.exr').astype(np.float32)
def more(x,b,a,n=''): return glass(x,*a) if b=='glass' else eye(x,n,*a) if b=='eye' else getattr(brush,b)(x,a[0],other(n,int(a[1])),*a[2:]) if b in ('claw','loan','lend','pupil','graft') and len(a)>1 else getattr(brush,b)(x,*a)
def lists(v): return [lists(q) for q in v] if isinstance(v,(tuple,list)) else (float(v) if isinstance(v,np.floating) else v)
def cloth(x,x0,y0,x1,y1,far=70):
    """the piece of the same size nearby whose surroundings resemble those of the spot most"""
    r=8; l=np.log1p(30*x); a=l[y0-r:y1+r,x0-r:x1+r]; ring=np.ones(a.shape[:2],bool); ring[r:-r,r:-r]=False; best=None
    for dy in range(-far,far+1):
        for dx in range(-24,25,2):
            if abs(dy)<y1-y0+2 and abs(dx)<x1-x0+2: continue
            b=l[y0+dy-r:y1+dy+r,x0+dx-r:x1+dx+r]
            if b.shape!=a.shape: continue
            c=float(np.abs(a-b)[ring].mean())+2e-4*(abs(dx)+abs(dy))
            if best is None or c<best[0]: best=(c,dx,dy)
    return best
def dots(x,x0,y0,x1,y1,least=.20,most=330):
    """small discs of light (glints far out of focus) on a plain cloth: each takes on the colour of the cloth around it and the grain of the cloth right beside it. Anything larger than a disc, or standing against green wool, is left alone"""
    r=44; X0,Y0,X1,Y1=max(0,x0-r),max(0,y0-r),min(x.shape[1],x1+r),min(x.shape[0],y1+r); a=np.log(x[Y0:Y1,X0:X1]+1e-4).astype(np.float32); G=lambda v,q:cv2.GaussianBlur(v,(0,0),q)
    def med(v): lo,hi=float(v.min()),float(v.max())+1e-6; return lo+G(cv2.medianBlur(((v-lo)/(hi-lo)*255).astype(np.uint8),41).astype(np.float32),3)/255*(hi-lo)
    s=np.stack([G(a[...,c],1.6) for c in range(3)],-1); b=np.stack([med(s[...,c]) for c in range(3)],-1); d=(s-b).mean(2); n,L,S,_=cv2.connectedComponentsWithStats((d>least).astype(np.uint8)); m=np.zeros(d.shape,np.uint8); k=0
    for i in range(1,n):
        X,Y,w,h,A=S[i]; cx,cy=X0+X+w/2,Y0+Y+h/2
        if not(x0<=cx<=x1 and y0<=cy<=y1) or A>most or A<8 or max(w,h)>34: continue
        q=(L==i).astype(np.uint8); ring=(cv2.dilate(q,np.ones((13,13),np.uint8))>0)&(L==0); c=np.exp(a[ring].mean(0))
        if ring.sum()<20 or c[1]>1.12*c[2] or d[ring].std()>.5: continue
        m|=q; k+=1
    if not k: return x,0
    M=cv2.dilate(m,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(7,7))); f=np.zeros_like(a); w=np.zeros(d.shape,np.float32)      # grain: from the nearest free place
    for dx,dy in sorted(((i,j) for i in range(-40,41,4) for j in range(-28,29,4) if abs(i)+abs(j)>10),key=lambda v:v[0]**2+v[1]**2):
        o=(np.roll(M,(dy,dx),(0,1))==0)&(w==0)&(np.abs(np.roll(d,(dy,dx),(0,1)))<.18); f[o]=np.roll(a-s,(dy,dx),(0,1))[o]; w[o]=1
        if w[M>0].all(): break
    e=G(M.astype(np.float32),1.2)[...,None]; x=x.copy(); x[Y0:Y1,X0:X1]=np.exp(a*(1-e)+(b+f)*e)-1e-4; return x,k
def paint(name,show=False):
    f=next(p for p in (f'{OUT}/{q}/{name}.json' for q in ('lo','quick')) if os.path.exists(p)); K=json.load(open(f))['keys']; d=f'{OUT}/hi/{name}'; log=d+'/retouched.json'; done=json.load(open(log)) if os.path.exists(log) else []; g=find(name).grade; todo={}
    for a,b,*spot in SPOTS.get(name,[]):
        for q in dict.fromkeys(K[a:b+1]):
            if [q,spot] not in done: todo.setdefault(q,[]).append(spot)
    for a,b,*spot in MORE.get(name,[]):
        for i in range(a,min(b,len(K)-1)+1):
            s=lists([spot[0],spot[1](K.index(K[i],a)) if callable(spot[1]) else spot[1]])
            if [K[i],s] not in done and s not in todo.get(K[i],[]): todo.setdefault(K[i],[]).append(s)
    if show: return K,g,d,todo
    if todo and not all(os.path.exists(f'{OUT}/hi_old/before_retouch/{name}/{q}.exr') for q in todo): keep=f'{OUT}/hi_old/before_retouch/{name}'; os.makedirs(keep,exist_ok=True); [shutil.copy2(f'{d}/{q}.{k}',keep) for q in todo for k in ('exr','jpg') if not os.path.exists(f'{keep}/{q}.{k}')]
    for q,L in todo.items():
        x=unstow(f'{d}/{q}.exr')
        for spot in L:
            if len(spot)==2: x=more(x,*spot,name).astype(np.float32); done.append([q,spot]); continue
            x0,y0,x1,y1,k,e=spot; m=np.zeros(x.shape[:2],np.float32); m[y0:y1,x0:x1]=1; m=cv2.GaussianBlur(m,(0,0),e if type(e) is float else 1.)[...,None]
            if k=='cloth': c,dx,dy=cloth(x,x0,y0,x1,y1); x=x*(1-m)+np.roll(x,(-dy,-dx),(0,1))*m; print(f'   {q}: covered with cloth from {dx},{dy} (unlikeness {c:.3f})')
            elif k=='dots': x,c=dots(x,x0,y0,x1,y1,e); print(f'   {q}: {c} small discs of light covered')
            elif k=='glint': z=cv2.GaussianBlur(x,(0,0),e); w=((x.min(-1)>.10)&(m[...,0]>.5)).astype(np.uint8); w=cv2.morphologyEx(w,cv2.MORPH_CLOSE,np.ones((15,15),np.uint8)); w=cv2.GaussianBlur(cv2.dilate(w,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(int(4*e)|1,)*2)).astype(np.float32),(0,0),e*.6)[...,None]; x=x*(1-w)+z*w
            elif k=='glow': r,v=e; yy,xx=np.mgrid[0:x.shape[0],0:x.shape[1]]; x=x+(v*np.exp(-((xx-(x0+x1)/2)**2+(yy-(y0+y1)/2)**2)/(2*r*r)))[...,None].astype(np.float32)*np.array([1,.93,.84],np.float32)
            elif k=='horn': w=((x[...,0]>1.12*x[...,2])&(x[...,0]>1.02*x[...,1])&(x.mean(-1)>.03)&(m[...,0]>.5)).astype(np.uint8); w=cv2.GaussianBlur(cv2.dilate(w,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(11,11))).astype(np.float32),(0,0),1.5)[...,None]; dx,dy=e; x=x*(1-w)+np.roll(x,(-dy,-dx),(0,1))*w
            elif k=='specks': z=cv2.morphologyEx(cv2.copyMakeBorder(x,20,20,20,20,cv2.BORDER_REFLECT),cv2.MORPH_OPEN,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(19,19)))[20:-20,20:-20]; x=x*(1-m)+np.minimum(x,cv2.GaussianBlur(z,(0,0),4.)*1.35+1e-4)*m
            else: x=x*(1+(k-1)*m)
            done.append([q,spot])
        stow(f'{d}/{q}.exr',x); save(f'{d}/{q}.jpg',tone(x.astype(np.float32),g),97)
    json.dump(done,open(log,'w')); print(name,len(todo),'pictures retouched')
def attempt(name,out,poses=None):
    """the places of the new brushes before and after, nothing is written into the photographs"""
    K,g,d,todo=paint(name,True); rows=[]
    for q,L in todo.items():
        i=K.index(q)
        if poses and i not in poses: continue
        x=y=unstow(f'{d}/{q}.exr').astype(np.float32); L=[s for s in L if len(s)==2]
        for s in L: y=more(y,*s,name).astype(np.float32)
        a,b=tone(x,g),tone(y,g); D=np.abs(a.astype(int)-b.astype(int)).max(-1).astype(np.float32); D=cv2.dilate((D>6).astype(np.uint8),np.ones((61,61),np.uint8)); n,_,S,_=cv2.connectedComponentsWithStats(D)
        for X,Y,w,h,A in S[1:]:
            w,h=int(w),int(h); f=min(3.,460/w,460/h); c=[cv2.resize(v[Y:Y+h,X:X+w],None,fx=f,fy=f,interpolation=cv2.INTER_AREA if f<1 else cv2.INTER_CUBIC) for v in (a,b)]; c=np.hstack([c[0],np.full((c[0].shape[0],3,3),(0,255,255),np.uint8),c[1]]); cv2.putText(c,f'{name} {i} ({X},{Y})',(5,18),0,.5,(0,255,255),1,cv2.LINE_AA); rows.append(c)
    R=[]; r=[]; w=0
    for c in rows:
        if w+c.shape[1]>1950 and r: R.append(r); r=[]; w=0
        r.append(c); w+=c.shape[1]+8
    if r: R.append(r)
    if not R: return print(name,'nothing to show')
    R=[np.hstack([cv2.copyMakeBorder(c,0,max(v.shape[0] for v in r)-c.shape[0]+8,0,8,cv2.BORDER_CONSTANT,value=(90,90,90)) for c in r]) for r in R]; W=max(r.shape[1] for r in R); cv2.imwrite(out,np.vstack([cv2.copyMakeBorder(r,0,0,0,W-r.shape[1],cv2.BORDER_CONSTANT,value=(90,90,90)) for r in R]),[1,93]); print(name,len(rows),'places shown')
if __name__=='__main__':
    if sys.argv[1:2]==['try']: attempt(sys.argv[2],sys.argv[3],[int(v) for v in sys.argv[4].split(',')] if len(sys.argv)>4 else None)
    else: [paint(n) for n in (sys.argv[1:] or dict.fromkeys([*SPOTS,*MORE]))]
