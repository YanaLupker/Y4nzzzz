"""Generate a real contribution calendar and a decorative pixel-message animation."""
import argparse
import datetime as dt
import json
import os
import random
import urllib.request
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / 'assets'
PAPER = (250, 246, 241)
INK = (92, 64, 51)
SAGE = (139, 157, 119)
LINEN = (233, 224, 212)
SHADES = (.0, .22, .42, .65, .90)
MESSAGES = ['HI!', 'STAY CURIOUS', ':)']
# Five-row pixel lettering, centered vertically in the seven-row calendar.
FONT = {
'H': ['101','101','111','101','101'], 'I': ['111','010','010','010','111'],
'!': ['1','1','1','0','1'], 'S': ['111','100','111','001','111'],
'T': ['111','010','010','010','010'], 'A': ['010','101','111','101','101'],
'Y': ['101','101','010','010','010'], 'C': ['111','100','100','100','111'],
'U': ['101','101','101','101','111'], 'R': ['110','101','110','101','101'],
'O': ['111','101','101','101','111'], ' ': ['00']*5,
':': ['0','1','0','1','0'], ')': ['10','01','01','01','10'],
}
QUERY = '''query($login: String!) { user(login: $login) { contributionsCollection { contributionCalendar { weeks { contributionDays { date contributionCount contributionLevel } } } } } }'''
LEVELS = {'NONE':0,'FIRST_QUARTILE':1,'SECOND_QUARTILE':2,'THIRD_QUARTILE':3,'FOURTH_QUARTILE':4}

def fetch():
    token = os.environ.get('GH_TOKEN')
    login = os.environ.get('GITHUB_PROFILE_USERNAME')
    if not token or not login:
        raise SystemExit('Set GH_TOKEN and GITHUB_PROFILE_USERNAME or use --demo.')
    req = urllib.request.Request('https://api.github.com/graphql',
        data=json.dumps({'query':QUERY,'variables':{'login':login}}).encode(),
        headers={'Authorization':f'Bearer {token}','Content-Type':'application/json','User-Agent':'editorial-profile'})
    with urllib.request.urlopen(req, timeout=30) as response:
        data=json.load(response)
    if data.get('errors'):
        raise RuntimeError(data['errors'])
    return data['data']['user']['contributionsCollection']['contributionCalendar']['weeks']

def demo():
    rng=random.Random(18)
    start=dt.date(2025,11,30)
    return [{'contributionDays':[{'date':str(start+dt.timedelta(days=w*7+d)), 'contributionLevel':rng.choices(list(LEVELS),[80,9,6,3,2])[0]} for d in range(7)]} for w in range(53)]

def mask(word, width):
    rows=['0'.join(FONT[c][r] for c in word) for r in range(5)]
    if len(rows[0])>width: raise ValueError(f'Message too wide: {word}')
    offset=(width-len(rows[0]))//2
    return {(offset+x,y+1) for y,row in enumerate(rows) for x,v in enumerate(row) if v=='1'}

def generate(weeks, is_demo=False):
    width=len(weeks)
    if not width: raise ValueError('Empty calendar')
    rng=random.Random(42)
    base={}; months={}
    for x,week in enumerate(weeks):
        for day in week['contributionDays']:
            date=dt.date.fromisoformat(day['date']); y=(date.weekday()+1)%7
            base[x,y]=SHADES[LEVELS[day['contributionLevel']]]
            if date.day<=7 and date.month not in months: months[date.month]=x
    cells=[(x,y) for x in range(width) for y in range(7)]
    def message(word):
        active=mask(word,width)
        return {p:rng.uniform(.62,.98) if p in active else rng.choices([.0,.07,.15,.25],[55,28,14,3])[0] for p in cells}
    def render(values, label):
        im=Image.new('RGB',(width*16+48,184),PAPER); d=ImageDraw.Draw(im)
        d.text((24,12),label,fill=(92,64,51))
        for month,x in months.items():
            d.text((24+x*16,31),dt.date(2000,month,1).strftime('%b'),fill=(92,64,51))
        for (x,y),a in values.items():
            pigment = INK if (x*17+y*13)%5 == 0 else SAGE
            color=tuple(round(p+(i-p)*a) for p,i in zip(LINEN,pigment))
            d.rectangle((24+x*16,49+y*16,36+x*16,61+y*16),fill=color)
        d.line((24,166,im.width-24,166),fill=LINEN,width=1)
        return im
    actual_label='DEMO / EXAMPLE DATA' if is_demo else 'CONTRIBUTION CALENDAR'
    ASSETS.mkdir(exist_ok=True)
    render(base,actual_label).save(ASSETS/'contributions-static.png')
    frames=[]; durations=[]
    def add(values, duration, label='HIDDEN MESSAGE / ARTISTIC ANIMATION'):
        frames.append(render(values,label)); durations.append(duration)
    def transition(a,b):
        for k in range(1,13):
            t=k/12; t=t*t*(3-2*t)
            add({p:a.get(p,0)*(1-t)+b.get(p,0)*t for p in a.keys()|b.keys()},100)
    add(base,7000,actual_label)
    prev=base
    for word in MESSAGES:
        target=message(word); transition(prev,target); add(target,2200)
        # A soft pulse, not a high-contrast flash. Each cell retains its own shade.
        active=mask(word,width)
        for factor in [.95,.88,.82,.88,.95,1]:
            add({p:v*factor if p in active else v for p,v in target.items()},120)
        prev=target
    transition(prev,base); add(base,1600,actual_label)
    frames[0].save(ASSETS/'contributions.gif',save_all=True,append_images=frames[1:],duration=durations,loop=0,disposal=2,optimize=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('--demo',action='store_true'); args=parser.parse_args()
    generate(demo() if args.demo else fetch(),args.demo)
