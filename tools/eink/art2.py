import math
def canvas(w,h): return [['.']*w for _ in range(h)]
def s(c): return "\n".join("".join(r) for r in c)
def put(c,x,y):
    if 0<=y<len(c) and 0<=x<len(c[0]): c[y][x]='#'
def clear(c,x,y):
    if 0<=y<len(c) and 0<=x<len(c[0]): c[y][x]='.'
def rect(c,x,y,w,h,ink=True):
    for yy in range(y,y+h):
        for xx in range(x,x+w): (put if ink else clear)(c,xx,yy)
def frame(c,x,y,w,h,t):
    rect(c,x,y,w,h); rect(c,x+t,y+t,w-2*t,h-2*t,False)
def disc(c,cx,cy,r,ink=True):
    for y in range(len(c)):
        for x in range(len(c[0])):
            if (x+.5-cx)**2+(y+.5-cy)**2<=r*r: (put if ink else clear)(c,x,y)

def messages():
    c=canvas(32,32)
    frame(c,9,4,22,17,3)
    rect(c,0,9,26,22,False)
    frame(c,1,11,23,17,3)
    for i in range(8):
        rect(c,4+i,14+i,3,1); rect(c,18-i,14+i,3,1)
    return s(c)

def tools():
    c=canvas(32,32)
    for cy,kx in ((6,10),(16,21),(26,13)):
        rect(c,1,cy-1,30,3)
        rect(c,kx-5,cy-5,11,11,False)
        for y in range(9):
            for x in range(9):
                dx,dy=abs(x-4),abs(y-4)
                if dx+dy<=6: put(c,kx-4+x,cy-4+y)
    return s(c)

SPEAKER = """
................
.......#........
......##....##..
.....###.....##.
....####.##...##
########..##..##
########...##.##
########...##.##
########...##.##
########...##.##
########..##..##
....####.##...##
.....###.....##.
......##....##..
.......#........
................
"""

MOON = """
................
......####......
....####........
...###..........
..###...........
..###...........
.###............
.###............
.###............
.####...........
..####.......#..
..#####....###..
...##########...
....########....
......####......
................
"""
def moon(): return MOON.strip()

MAIL="""
#############
#############
###.......###
##.##...##.##
##..##.##..##
##...###...##
##.........##
#############
#############
"""
SIGNAL="""
.........##
.........##
......##.##
......##.##
...##.##.##
...##.##.##
##.##.##.##
##.##.##.##
##.##.##.##
"""
BATTERY="""
#################..
#################..
##.............####
##.##.##.##....####
##.##.##.##....####
##.##.##.##....####
##.............####
#################..
#################..
"""
if __name__=="__main__":
    for f in (messages,tools,moon): print(f()); print()
