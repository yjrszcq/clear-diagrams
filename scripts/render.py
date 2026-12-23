#!/usr/bin/env python3
"""用 Python 3.9+ 从 JSON 计划绘制流程图与时序图。
编辑同名 JSON 后，直接运行本文件即可重绘。SVG 只需标准库。
PNG 需 Node.js + sharp、rsvg-convert 或 CairoSVG 任一种。
单独输出 SVG 请用 --formats svg，指定目录可加 --out-dir 目录名。
"""
import argparse
import json
import math
import re
import sys
import unicodedata as ud
from pathlib import Path
from xml.etree import ElementTree as ET

# fill, outline, title, detail
COLORS = {
    "white": ("#ffffff", "#c7c7c7", "#1a1a1a", "#515151"),
    "gray": ("#efefef", "#969696", "#444444", "#5e5e5e"),
    "purple": ("#eeedfe", "#534ab7", "#3c3489", "#534ab7"),
    "teal": ("#e1f5ee", "#0f6e56", "#085041", "#0f6e56"),
    "coral": ("#faece7", "#993c1d", "#712b13", "#993c1d"),
    "red": ("#fcebeb", "#a32d2d", "#791f1f", "#a32d2d"),
}
INK = "#515151"
WIRE = "#878787"
FONT = 'Inter, "Helvetica Neue", Arial, "PingFang SC", "Microsoft YaHei", "Noto Sans CJK SC", sans-serif'


def check(ok, why):
    if not ok:
        raise ValueError(why)


def string(value):
    check(isinstance(value, str) and value.strip(), f"需要非空文字，收到 {value!r}")
    return value.strip()


def fields(obj, keys):
    check(isinstance(obj, dict), f"需要对象，收到 {obj!r}")
    extra = set(obj) - set(keys.split())
    check(not extra, f"无法识别的字段 {sorted(extra)}，位置 {obj!r}")


def items(value, n=1):
    check(isinstance(value, list) and len(value) >= n, f"数组至少需要 {n} 项")
    return value


def size(s, px=12):
    def em(c):
        if ud.combining(c):
            return 0
        if ud.east_asian_width(c) in ('W', 'F') or ord(c) > 0x2500:
            return 1.04
        if c in ' ilIj.,:;!|()':
            return .37
        if c in 'mwMW@%':
            return .96
        return .76 if c.isupper() or ord(c) > 127 else .62
    return math.ceil(sum(map(em, s)) * px)


def wrap(value, width, px=12):
    result = []
    for paragraph in string(value).splitlines():
        line = ""
        for token in re.findall(r"[A-Za-z0-9_./:+%-]+|.", paragraph.strip()):
            # Preserve words where possible. Only break identifiers wider than one line.
            for part in ([token] if size(token, px) <= width else token):
                if size(line + part, px) > width and line:
                    carry = ""
                    if len(line)>1 and (part[0] in '，。；：！？）】、〉,.!?)' or line[-1] in '（【〈('):
                        if size(line[-1]+part, px) <= width:
                            line, carry = line[:-1], line[-1]
                    result.append(line.rstrip())
                    line = carry
                line = (line + part).lstrip()
        if line:
            result.append(line)
    return result


def short(s, limit):
    check('\n' not in string(s) and size(s) <= limit, f"请缩短连线标签 {s!r}，把细节放进节点")
    return s


def element(parent, tag, **attrs):
    return ET.SubElement(parent, tag, {k.replace('_','-'):str(v) for k,v in attrs.items()})


class BadgeRow:
    """Ordered cross-references on a box. Layout state lives on the plan copy."""
    radius = 10
    pitch = 24

    def __init__(self, values, color):
        self.inset = False
        self.labels = []
        for value in items(values):
            check(type(value) in (str, int) and re.fullmatch(r"[A-Za-z0-9]{1,2}", str(value)),
                  "badges 只接受一到两位数字或英文字母")
            self.labels.append(str(value))
        check(len(set(self.labels)) == len(self.labels), "同一节点的 badges 请勿重复")
        check(isinstance(color, str) and color in COLORS, "未知的 badge_color")
        self.color = color

    def positions(self, right):
        return [right - 18 - i*self.pitch for i in reversed(range(len(self.labels)))]

    def draw(self, c, xs, y):
        fill, stroke, _, ink = COLORS[self.color]
        for x, label in zip(xs, self.labels):
            element(c.layer, "circle", cx=x, cy=y, r=self.radius, fill=fill,
                    stroke=stroke, stroke_width=.5)
            px = 12 if len(label) == 1 else min(10, 16 * 10 // size(label, 10))
            c.text(x, y, label, px, ink)


class BadgeWidthError(ValueError):
    """A candidate layout cannot fit the badges in one row."""


class RetryBadges(Exception):
    """Rerun layout after reserving an inside row for obstructed badges."""


def near_segment(x, y, segment, clearance):
    (a,b),(u,v) = segment
    dx,dy = u-a,v-b
    t = max(0,min(1,((x-a)*dx+(y-b)*dy)/(dx*dx+dy*dy or 1)))
    return math.hypot(x-a-t*dx,y-b-t*dy) < clearance


class Canvas:
    def __init__(self, plan, width):
        self.width = width
        self.svg = ET.Element('svg', xmlns='http://www.w3.org/2000/svg', role='img',
                              attrib={'font-family':FONT, 'aria-label':string(plan['title'])})
        element(self.svg,'title').text = plan['title']
        if 'desc' in plan:
            element(self.svg,'desc').text = string(plan['desc'])
        self.bg = element(self.svg,'rect',width="100%",height="100%",fill="white")
        self.under = element(self.svg,'g')
        self.layer = element(self.svg,'g')
        self.bounds = []
        self.mask_fill='white'
        self.lines=[]
        self.tips=[]
        self.badges=[]
        self.strokes=[]

    def text(self,x,y,s,px=12,color=INK,bold=False,anchor="middle",mask=False):
        w = size(s,px)
        l = x - {'middle':w/2,'start':0,'end':w}[anchor]
        self.bounds.append((l,y-px/2,l+w,y+px/2,s))
        if mask:
            element(self.layer,'rect',x=l-2,y=y-px/2-2,width=w+4,height=px+4,fill=self.mask_fill)
        # Use alphabetic baselines for consistent positioning in SVG-to-PNG tools.
        element(self.layer,'text',x=x,y=round(y+px*.34,2),fill=color,font_size=px,
                font_weight=500 if bold else 400,text_anchor=anchor).text = s

    def available(self,points,arrow=True):
        """Block shared strokes and colliding arrowheads. T-junctions are allowed."""
        if arrow:
            x,y=points[-1]
            if any(math.hypot(x-u,y-v)<13 for u,v in self.tips):
                return False
        for (x,y),(a,b) in zip(points,points[1:]):
            for (u,v),(r,t) in self.lines:
                if x==a and u==r and abs(x-u)<4:
                    if min(max(y,b),max(v,t))>max(min(y,b),min(v,t)): return False
                if y==b and v==t and abs(y-v)<4:
                    if min(max(x,a),max(u,r))>max(min(x,a),min(u,r)): return False
                if x!=a and y!=b and (u-x)*(b-y)==(v-y)*(a-x) and (r-x)*(b-y)==(t-y)*(a-x):
                    if min(max(x,a),max(u,r))>max(min(x,a),min(u,r)): return False
        return True

    def line(self, points, arrow=True, dash=False, thin=False, under=False, color=None):
        points = list(points)
        if not thin:
            check(self.available(points,arrow),
                  f'连线重叠或箭头过近 {points}，请使用共享汇合、调整分栏或换一条路线')
            self.lines.extend(zip(points,points[1:]))
            if arrow: self.tips.append(points[-1])
        x,y = points[-1]
        a,b = points[-2]
        dx,dy = (x>a)-(x<a),(y>b)-(y<b)
        check(dx or dy, "连线长度不能为零")
        if dx and dy:
            length=math.hypot(x-a,y-b)
            dx,dy=(x-a)/length,(y-b)/length
        layer = self.under if under else self.layer
        if arrow:
            check(abs(x-a)+abs(y-b)>=10, '箭头空间不足')
            x,y = x-3*dx,y-3*dy
            points[-1]=(x,y)
        def path(pts, dashed=False):
            self.strokes.extend(zip(pts,pts[1:]))
            d = 'M'+' L'.join(f'{u:g} {v:g}' for u,v in pts)
            p=element(layer,'path',d=d,stroke=color or ("#999999" if thin else WIRE),fill='none',
                      stroke_width=.65 if thin else 1.5,stroke_linejoin="round",stroke_linecap="round")
            if dashed:
                p.set("stroke-dasharray","4 4")
        path(points,dash)
        if arrow:
            path([(x-6*dx+4*dy,y-6*dy-4*dx),(x,y),(x-6*dx-4*dy,y-6*dy+4*dx)])

    def place_badges(self):
        # Routes, arrowheads, lifelines and captions are all known at this point.
        retry = False
        for row, xs, y in self.badges:
            pad = row.radius + 2
            if not row.inset and any(
                any(near_segment(x,y,seg,pad) for seg in self.strokes) or
                any(l < x+pad and r > x-pad and t < y+pad and b > y-pad
                    for l,t,r,b,_ in self.bounds) for x in xs
            ):
                row.inset = True
                retry = True
            else:
                row.draw(self,xs,y)
        if retry:
            raise RetryBadges

    def finish(self,h,plan):
        if 'note' in plan:
            for s in wrap(plan['note'],self.width-64):
                self.text(self.width/2,h+7,s)
                h+=18
            h+=18
        h=footer(self,h,plan)
        self.place_badges()
        # Let standalone viewers fit the whole diagram to their viewport.
        # The viewBox supplies the aspect ratio when embedded in a document.
        self.svg.attrib.update(width="100%", viewBox=f'0 0 {self.width} {h}',
                               preserveAspectRatio="xMidYMid meet")
        for i,(l,t,r,b,s) in enumerate(self.bounds):
            check(l>=0 and r<=self.width and t>=0 and b<=h, f"文字超出画布 {s}")
            for x,y,u,v,q in self.bounds[:i]:
                check(r<=x or u<=l or b<=y or v<=t, f"文字过近 {s!r} 和 {q!r}")
        ET.indent(self.svg)
        out = ET.tostring(self.svg, encoding="utf-8")
        ET.fromstring(out)
        return out+b'\n'


class Box:
    def __init__(self,obj,w,default="white",compact=False):
        self.w=w
        self.color=obj.get('color',default)
        check(self.color in COLORS, f"不支持的颜色 {self.color}")
        self.compact=compact
        self.dashed=obj.get('dashed',False)
        self.title=wrap(obj['title'],w-24,12 if compact else 14)
        self.sub=wrap(obj['detail'],w-24) if 'detail' in obj else []
        self.h=(32 if compact else 44) + (len(self.title)-1)*20
        if self.sub:
            self.h+= (18 if compact else 12) + 18*(len(self.sub)-1)

        self.badges=obj.get('badges')
        self.extra=0
        if self.badges:
            if self.badges.positions(w)[0] < 14:
                raise BadgeWidthError("节点太窄，请减少角标数量或扩大列宽")
            # Keep at least 2 units of air between the circle and the first text line.
            first_top=self.h/2-(len(self.title)-1)*10-len(self.sub)*9-(6 if compact else 7)
            reserve=26 if self.badges.inset else 12
            self.extra=max(0,math.ceil(reserve-first_top))
            self.h+=self.extra

    def draw(self,c,x,cy,h=None,rx=8):
        h=h or self.h
        fill,stroke,title,detail=COLORS[self.color]
        element(c.layer,'rect',x=x-self.w/2,y=cy-h/2,width=self.w,height=h,rx=rx,
                fill=fill,stroke=stroke,stroke_width=.5,stroke_dasharray="4 3" if self.dashed else "none")
        if self.badges:
            xs=self.badges.positions(x+self.w/2)
            c.badges.append((self.badges,xs,cy-h/2+(14 if self.badges.inset else 0)))
        y=cy+self.extra/2-(len(self.title)-1)*10-len(self.sub)*9
        for s in self.title:
            c.text(x,y,s,12 if self.compact else 14,detail if self.compact else title,not self.compact)
            y+=20
        for s in self.sub:
            c.text(x,y-1,s,12,detail)
            y+=18


BOX='title detail color dashed badges'
COMMON='type title desc note footer legend ' 

WIRE_COLORS = {"purple":"#7f77dd", "teal":"#1d9e75", "coral":"#d85a30",
               "red":"#e24b4a", "gray":WIRE, "white":"#c2c2c2"}


def prepare(plan):
    """Resolve module IDs and prepare badge rows without mutating user input."""
    from copy import deepcopy
    p=deepcopy(plan)
    modules=p.pop('modules',{})
    check(isinstance(modules,dict),"modules 应为对象")
    for key,m in modules.items():
        fields(m,'label color dashed')
        string(m['label'])
        check(m['color'] in COLORS,f"未知模块颜色 {key}")
    def resolve(o):
        if isinstance(o,list):
            for v in o: resolve(v)
        elif isinstance(o,dict):
            if 'badges' in o:
                o['badges']=BadgeRow(o['badges'],o.pop('badge_color','purple'))
            if 'module' in o:
                key=o.pop('module')
                check(key in modules,f"未知模块 {key}")
                check('color' not in o,"请用 module 或 color 其一")
                o['color']=modules[key]['color']
                if modules[key].get('dashed'):
                    o.setdefault('dashed',True)
            for v in o.values(): resolve(v)
    resolve(p)
    if modules and 'legend' not in p:
        p['legend']=list(modules.values())
    return p


def wire(style):
    check(style in (None,'solid','dashed') or isinstance(style,dict),'线型用对象或 dashed')
    if not isinstance(style,dict):
        return dict(dash=style=='dashed')
    fields(style,'color dashed arrow')
    key=style.get('color','gray')
    check(key in WIRE_COLORS,f"未知连线颜色 {key}")
    return dict(color=WIRE_COLORS[key],dash=style.get('dashed',False),arrow=style.get('arrow',True))


def frame_rect(c,x,y,w,h,shade=False):
    return element(c.under,'rect',x=x,y=y,width=w,height=h,rx=10,
                   fill='#f5f5f5' if shade else 'none',stroke='none' if shade else '#aaaaaa',
                   stroke_width=.65,stroke_dasharray='4 4')


def caption(c,y,text,bold=False,align='middle'):
    for t in wrap(text,c.width-80,14 if bold else 12):
        c.text(c.width/2 if align=='middle' else 38,y+9,t,14 if bold else 12,
               '#222222' if bold else INK,bold,anchor=align)
        y+=21 if bold else 18
    return y


def divider(c,y,label=None,dashed=False):
    c.line([(34,y),(c.width-34,y)],False,dashed,True,True,color='#999999' if dashed else '#cfcfcf')
    if label:
        c.text(c.width-36,y-10,short(label,155),anchor='end')


def draw_legend(c,y,entries):
    rows=[[]]
    used=0
    for item in items(entries):
        fields(item,'label color dashed line badge')
        if 'badge' in item:
            check(item['badge'] is True and not item.get('line') and not item.get('dashed'),
                  "圆形图例请单独使用 badge: true")
        text=short(item['label'],c.width-116)
        w=size(text)+ (42 if item.get('line') else 22)
        if used+w>c.width-58:
            rows.append([])
            used=0
        rows[-1].append((item,w))
        used+=w+34
    for row in rows:
        x=(c.width-sum(w for _,w in row)-34*(len(row)-1))/2
        for o,w in row:
            key=o['color']
            check(key in COLORS,f"未知图例颜色 {key}")
            if o.get('line'):
                c.line([(x,y+8),(x+32,y+8)],dash=o.get('dashed',False),color=WIRE_COLORS[key])
                dx=42
            else:
                fill,stroke,*_=COLORS[key]
                if o.get('badge'):
                    element(c.layer,'circle',cx=x+7,cy=y+8,r=7,fill=fill,stroke=stroke,stroke_width=.5)
                else:
                    element(c.layer,'rect',x=x,y=y+1,width=14,height=14,rx=3,fill=fill,
                            stroke=stroke,stroke_width=.6,stroke_dasharray='3 2' if o.get('dashed') else 'none')
                dx=22
            c.text(x+dx,y+8,o['label'],anchor='start')
            x+=w+34
        y+=26
    return y+10


class Panel:
    """A self-contained horizontal pipeline, optionally embedded in a vertical flow."""
    def __init__(self,obj,width):
        fields(obj,'panel steps next id')
        self.w=width-72
        self.head=wrap(obj['panel'],self.w-32,14)
        steps=items(obj['steps'])
        self.gap=28
        w=(self.w-32-(len(steps)-1)*self.gap)//len(steps)
        check(w>=90,'横向子流程太长，请拆为多个阶段')
        self.boxes=[]
        for step in steps:
            fields(step,BOX)
            self.boxes.append(Box(step,w))
        self.rh=max(b.h for b in self.boxes)
        self.h=32+20*len(self.head)+self.rh
    def draw(self,c,x,cy,h=None):
        y=cy-self.h/2
        frame_rect(c,x-self.w/2,y,self.w,self.h)
        left=x-self.w/2+16
        for t in self.head:
            c.text(left,y+20,t,14,'#222',True,'start')
            y+=20
        mid=y+15+self.rh/2
        for i,b in enumerate(self.boxes):
            if i:
                c.line([(left-self.gap,mid),(left,mid)])
            b.draw(c,left+b.w/2,mid,self.rh)
            left+=b.w+self.gap


def footer(c,y,p):
    for entry in p.get('footer',[]):
        if isinstance(entry,str):
            y=caption(c,y,entry)+10
        elif 'panel' in entry:
            panel=Panel(entry,c.width)
            panel.draw(c,c.width/2,y+panel.h/2)
            y+=panel.h+18
        elif 'cards' in entry:
            fields(entry,'cards title')
            cards=items(entry['cards'])
            if 'title' in entry:
                y=caption(c,y,entry['title'])+8
            span=(c.width-54)/len(cards)
            check(span>100,"示例太多，请分行")
            boxes=[]
            for obj in cards:
                fields(obj,BOX)
                boxes.append(Box(obj,span-20))
            h=max(b.h for b in boxes)
            for i,b in enumerate(boxes):
                b.draw(c,27+span*(i+.5),y+h/2,h)
            y+=h+20
        else:
            raise ValueError("footer 支持说明文字、cards 或 panel")
    if p.get('legend'):
        y=draw_legend(c,y,p['legend'])
    return y



def column(c,x,y0,y1,label=None,style=None):
    c.line([(x,y0),(x,y1)],**wire(style))
    if label is not None:
        c.text(x+10,(y0+y1)/2,short(label,90),anchor="start")


def spread(c,relation,root,ends,width,split,style=None,clear=None):
    """Independent comparison/inputs only. Fail closed to a single orthogonal rail."""
    check(relation in ('parallel','comparison','inputs'),'relation 可选 parallel、comparison、inputs')
    if relation=='parallel' or len(ends) not in (2,3) or (split and relation=='inputs'):
        return False
    x,y=root
    ordered=sorted(ends)
    if len({v for _,v in ordered})!=1 or len({u for u,_ in ordered})!=len(ordered):
        return False
    dy=abs(y-ordered[0][1])
    if not 28<=dy<=64: return False
    if width<50*len(ends): return False
    step=min(width*.60/(len(ends)-1), 70 if len(ends)==3 else 96)
    paths=[]
    for i,(u,v) in enumerate(ordered):
        a=x+(i-(len(ends)-1)/2)*step
        if abs(a-u)>min(300,9*dy): return False
        path=[(a,y),(u,v)] if split else [(u,v),(a,y)]
        if (clear and not clear(path)) or not c.available(path): return False
        paths.append(path)
    for pts in paths: c.line(pts,under=True,**wire(style))
    return True


def fork(c,branches,y,join,relation,above,below):
    """Split and optionally rejoin independent columns, aligning rows across lanes."""
    n=len(branches)
    cx=c.width/2
    span=c.width-72
    pitch=span/n
    xs=[cx+(i-(n-1)/2)*pitch for i in range(n)]
    lanes=[]
    for branch in branches:
        fields(branch,'when steps')
        boxes=[]
        for node in items(branch['steps']):
            fields(node,BOX)
            boxes.append(Box(node,int(pitch)-32))
        lanes.append(boxes)
    labeled=any('when' in a for a in branches)
    if above and not labeled and spread(c,relation,(cx,y),[(x,y+40) for x in xs],above,True):
        y+=40
    else:
        c.line([(cx,y),(cx,y+18)],False)
        y+=18
        c.line([(xs[0],y),(xs[-1],y)],False)
        start=y+(34 if labeled else 22)
        for x,branch in zip(xs,branches):
            column(c,x,y,start,branch.get('when'))
        y=start
    ends=[None]*n
    for j in range(max(map(len,lanes))):
        h=max(lane[j].h for lane in lanes if j<len(lane))
        for i,(x,lane) in enumerate(zip(xs,lanes)):
            if j>=len(lane):
                continue
            if j:
                column(c,x,ends[i],y)
            lane[j].draw(c,x,y+h/2,h)
            ends[i]=y+h
        y+=h+32
    y-=32
    if join:
        if below and spread(c,relation,(cx,y+42),list(zip(xs,ends)),below,False):
            return y+42
        y+=20
        for x,end in zip(xs,ends):
            c.line([(x,end),(x,y)],False)
        c.line([(xs[0],y),(xs[-1],y)],False)
        column(c,cx,y,y+22)
        y+=22
    return y


class Decision:
    def __init__(self, node):
        check('detail' not in node, '判断只放一个问题，请把解释移到前一步')
        check('badges' not in node, '角标仅用于矩形节点，请移到对应动作框')
        self.title=short_question(node)
        self.dashed=node.get('dashed',False)
        self.w=max(260,2*math.ceil(size(self.title,14)*.74))
        self.h=80
        self.color=node.get("color","white")
        check(self.color in COLORS,f"不支持的颜色 {self.color}")

    def draw(self,c,x,cy,h=None):
        fill,stroke,title,_=COLORS[self.color]
        dx,dy=self.w/2,self.h/2
        element(c.layer,'polygon',points=f'{x},{cy-dy} {x+dx},{cy} {x},{cy+dy} {x-dx},{cy}',
                fill=fill,stroke=stroke,stroke_width=.5,stroke_dasharray="4 3" if self.dashed else "none")
        c.text(x,cy,self.title,14,title,True)


def short_question(node):
    q=string(node['title'])
    check('\n' not in q and size(q,14)<=246, f"请简化判断问题 {q!r}，把背景放在前一步")
    return q


def flow(p):
    if 'rows' in p: return grid(p)
    fields(p,COMMON+'steps')
    steps=items(p['steps'])
    sides=('left','right')
    used=[any(k in s for s in steps) for k in sides]
    # Measure each row first. Reserve a continuous track for each return or bypass.
    gap,sw=50,180
    w=220 if all(used) else (300 if any(used) else 340)
    count=0
    ids={}
    tracks={k:{} for k in sides}
    boxes={}
    loops=[]
    for i,s in enumerate(steps):
        if any(k in s for k in ['boundary','divider','line']):
            check(i+1<len(steps) and 'branches' not in steps[i+1],"请把分隔线或线型设在下接普通节点的步骤上")
        if 'branches' in s:
            fields(s,'branches relation')
            count=max(count,len(items(s['branches'],2)))
            check(i and 'branches' not in steps[i-1], "分栏前需要一个起点节点")
            continue
        if 'panel' in s:
            fields(s,'panel steps next id')
            count=max(count,len(items(s['steps'])))
        else:
            fields(s,BOX+' id next left right loop decision aside boundary divider line')
        if 'id' in s:
            key=string(s['id'])
            check(key not in ids,f"重复节点 {key}")
            ids[key]=i
        if 'next' in s:
            check(i+1<len(steps) and 'branches' not in steps[i+1], "next 只能标记两个主线节点之间的箭头")
            short(s['next'],90)
        if 'aside' in s:
            check('right' not in s,"右侧已有分支，不能再放旁注")
            short(s['aside'],150)
        if 'loop' in s:
            fields(s['loop'],'to when line')
            loops.append(size(short(s['loop']['when'],100)))
        check(type(s.get('decision',False)) is bool,"decision 需要布尔值")
        if s.get('decision'):
            boxes[i]=Decision(s)
            boxes[i].w=max(boxes[i].w,w-40)
            w=max(w,boxes[i].w)
            check(('next' in s and any(k in s for k in ('left','right','loop'))) or
                  (i+1<len(steps) and 'branches' in steps[i+1] and
                   all('when' in b for b in steps[i+1]['branches'])) or
                  (i+1==len(steps) and 'left' in s and 'right' in s),
                  '判断需要标出各个出口的条件')
        for k in sides:
            if k in s:
                fields(s[k],BOX+' when back to return_label line return_line incoming')
                gap=max(gap,size(short(s[k]['when'],100))+22)
    for i,s in enumerate(steps):
        if 'branches' not in s and 'panel' not in s and i not in boxes:
            boxes[i]=Box(s,w)
    # Both endpoints must stay on the same unobstructed rail.
    def reserve(k,i,j):
        for a in range(min(i,j),max(i,j)+1):
            check(a in boxes,"请将跨越分栏的回路单独画成一张图")
            check(a not in tracks[k],f"第 {a+1} 行的 {k} 侧已有连线，请换侧或拆图")
            tracks[k][a]=i
    for i,s in enumerate(steps):
        if 'loop' in s:
            dest=ids.get(s['loop']['to'],i)
            check(dest<i,"loop.to 必须指向前面的主线节点")
            reserve('left',i,dest)
        for k in sides:
            if k not in s:
                continue
            side=s[k]
            check(not ('back' in side and 'to' in side),"侧栏只能有一个去向")
            j=i
            if 'back' in side or 'to' in side:
                j=ids.get(side.get('back',side.get('to')),i)
                check(j<i if 'back' in side else j>i,"back 指向前面的节点，to 指向后面的节点，请检查 id")
                if 'return_label' in side:
                    short(side['return_label'],sw//2-12)
            else:
                check('return_label' not in side,"return_label 需要 back 或 to")
            reserve(k,i,j)

    half=w//2
    rail=half+max(60 if not any(used) else 40,max(loops,default=0)+24)
    left=max(half+(gap+sw if used[0] else 0),rail if loops else 0)
    right=half+(gap+sw if used[1] else 0)
    for i,s in enumerate(steps):
        if 'aside' in s:
            end=half+12+size(s['aside'])
            check(i not in tracks['right'] or end<half+gap+sw/2-4,'请缩短右侧旁注，避免碰到回线')
            right=max(right,end)
    margin=40 if left+right<=600 else 22
    colwidth=200
    if count>=4:
        sizes=[max(size(v['title'],14),size(v.get('detail','')))+56 for s in steps for branch in s.get('branches',[]) for v in branch['steps']]
        colwidth=min(194,max(sizes+[136]))
    width=max(680,72+colwidth*count,left+right+margin*2)
    # Center side branches with the main path. A lone loop keeps its main axis.
    axis = (width + left - right) / 2 if any(used) else width // 2
    cx=min(max(axis,left+margin),width-right-margin)
    if count:
        width=max(width,2*(max(left,right)+22))
        cx=width//2
    c=Canvas(p,width)
    for i,s in enumerate(steps):
        if 'panel' in s: boxes[i]=Panel(s,width)
    y=24
    rows={}
    links=[]
    for i,s in enumerate(steps):
        if 'branches' in s:
            def ordinary(j):
                if j in boxes and type(boxes[j]) is Box and all(j not in tracks[k] for k in sides):
                    return boxes[j].w
                return 0
            y=fork(c,s['branches'],y,i+1<len(steps),s.get('relation','parallel'),ordinary(i-1),ordinary(i+1))
            continue
        if i and 'branches' not in steps[i-1]:
            label=steps[i-1].get('next')
            prev=steps[i-1]
            d=46 if 'boundary' in prev or 'divider' in prev else (24 if len(steps)>8 else 30)
            if d>30:
                divider(c,y+d/2,prev.get('boundary') or prev.get('divider'),'boundary' in prev)
            column(c,cx,y,y+d,label,prev.get('line'))
            y+=d
        main=boxes[i]
        sideboxes={k:Box(s[k],sw) for k in sides if k in s}
        h=max([main.h]+[v.h for v in sideboxes.values()])
        if isinstance(main,Decision):
            main.h=h
        cy=y+h/2
        rows[i]=cy
        main.draw(c,cx,cy,h)
        if 'aside' in s:
            c.text(cx+half+12,cy,s['aside'],anchor='start')
        if 'loop' in s:
            j=ids[s['loop']['to']]
            edge=cx-main.w/2
            x=cx-rail
            c.line([(edge,cy),(x,cy),(x,rows[j]),(cx-boxes[j].w/2,rows[j])],**wire(s['loop'].get('line')))
            c.text((edge+x)/2,cy-11,s['loop']['when'])
        for k,box in sideboxes.items():
            side=s[k]
            sign=1 if k=='right' else -1
            edge=cx+sign*main.w/2
            near=cx+sign*(half+gap)
            x=near+sign*sw/2
            box.draw(c,x,cy)
            pts=[(edge,cy),(near,cy)]
            c.line(pts[::-1] if side.get('incoming') else pts,**wire(side.get('line')))
            c.text((edge+near)/2,cy-11,side['when'])
            if 'back' in side or 'to' in side:
                j=ids[side.get('back',side.get('to'))]
                sy=cy+(-1 if j<i else 1)*box.h/2
                links.append((j,sign,x,sy,side.get("return_label"),side.get("return_line")))
        y+=h
    for j,sign,x,sy,label,style in links:
        ty=rows[j]
        c.line([(x,sy),(x,ty),(cx+sign*boxes[j].w/2,ty)],**wire(style))
        if label:
            c.text(x+9*sign,(sy+ty)/2,label,anchor="start" if sign==1 else "end")
    return c.finish(y+26,p)


def grid(p):
    """Logical rows and lanes. Compute positions, frame bounds, ports and orthogonal routes."""
    fields(p,COMMON+'rows links lanes groups')
    rows=items(p['rows'])
    lanes=p.get('lanes',[])
    cells={}
    places={}
    rowsizes=[]
    occupied=set()
    for i,row in enumerate(rows):
        if isinstance(row,dict):
            fields(row,'cells phase divider boundary')
            row=row['cells']
        col=0
        for obj in items(row):
            if obj is None:
                col+=1
                continue
            fields(obj,BOX+' id span tall center')
            key=string(obj['id'])
            check(key not in cells,f"重复的节点 {key}")
            span=obj.get('span',1)
            tall=obj.get('tall',1)
            check(isinstance(span,int) and isinstance(tall,int) and span>=1 and tall>=1 and
                  tall+i<=len(rows),'span 与 tall 必须为有效的正整数')
            for a in range(i,i+tall):
                for b in range(col,col+span):
                    check((a,b) not in occupied,f'{key} 占用了其他节点的位置，请用 null 留空')
                    occupied.add((a,b))
            cells[key]=obj
            places[key]=(i,i+tall-1,col,col+span-1)
            col+=span
        rowsizes.append(col)
    check(cells,'请填写节点')
    n=max(rowsizes)
    lanespec=[]
    col=0
    for lane in lanes:
        fields(lane,'title span')
        span=lane.get('span',1)
        check(isinstance(span,int) and span>=1,"泳道列数必须为正整数")
        lanespec.append((col,col+span-1,lane['title']))
        col+=span
    check(not lanes or col==n,"泳道 span 总和要与总列数一致")
    breaks={e for _,e,_ in lanespec[:-1]}
    gaps=[76 if j in breaks else 42 for j in range(n-1)]
    margin=38
    if n>=4:
        gaps=[64 if j in breaks else 32 for j in range(n-1)]
    ideal=max([max(size(o['title'],14),size(o.get('detail','')))+26
               for o in cells.values() if o.get('span',1)==1]+[112])
    bw=max(min(158,ideal),(680-sum(gaps)-2*margin)//n)
    left=[margin]
    for gap in gaps: left.append(left[-1]+bw+gap)
    width=max(680,left[-1]+bw+margin)
    c=Canvas(p,width)
    def xbounds(a,b):
        return left[a],left[b]+bw
    starts={}
    groups=[]
    for group in p.get('groups',[]):
        fields(group,'members title')
        members=items(group['members'])
        pos=[places[k] for k in members]
        first=min(v[0] for v in pos)
        last=max(v[1] for v in pos)
        x0,x1=xbounds(min(v[2] for v in pos),max(v[3] for v in pos))
        heading=wrap(group['title'],x1-x0,14) if group.get('title') else []
        starts[first]=max(starts.get(first,0),len(heading)*20+20)
        groups.append((first,last,x0,x1,heading))
    boxes={}
    heights=[40]*len(rows)
    for key,(i,j,a,b) in places.items():
        x0,x1=xbounds(a,b)
        box=boxes[key]=Box(cells[key],x1-x0)
        if i==j: heights[i]=max(heights[i],box.h)
    for key,(i,j,a,b) in places.items():
        heights[j]+=max(0,boxes[key].h-sum(heights[i:j+1]))
    y=24
    for a,b,title in lanespec:
        x0,x1=xbounds(a,b)
        lines=wrap(title,x1-x0,14)
        y=max(y,44+len(lines)*20)
        for m,t in enumerate(lines):
            c.text(x0,42+m*20,t,14,'#222',True,'start')
    tops=[]
    bottoms=[]
    for i,row in enumerate(rows):
        if i: y+=32 if len(rows)>6 else 44
        if isinstance(row,dict):
            if row.get('divider') or row.get('boundary'):
                check(i>0,'分隔线应从第二行开始')
                divider(c,y-16,row.get('boundary'),'boundary' in row)
                y+=5
            if row.get('phase'):
                y=caption(c,y,row['phase'],False,'start')+10
        y+=starts.get(i,0)
        tops.append(y)
        y+=heights[i]
        bottoms.append(y)
        if any(end==i for _,end,*_ in groups):
            y+=14
    for a,b,_ in lanespec:
        x0,x1=xbounds(a,b)
        frame_rect(c,x0-16,20,x1-x0+32,y)
    for first,last,x0,x1,heading in groups:
        start=tops[first]-14-len(heading)*20
        frame_rect(c,x0-12,start,x1-x0+24,bottoms[last]+14-start)
        for m,t in enumerate(heading):
            c.text(x0,start+18+20*m,t,14,'#222',True,'start')
    rects={}
    for key,(i,j,a,b) in places.items():
        x0,x1=xbounds(a,b)
        mid=(tops[i]+bottoms[j])/2
        height=boxes[key].h if cells[key].get('center') else bottoms[j]-tops[i]
        rects[key]=(x0,mid-height/2,x1,mid+height/2)
        boxes[key].draw(c,(x0+x1)/2,mid,height)
    links=[]
    buses=[]
    def bus(link):
        # A shared rail keeps a true fan-in/fan-out distinct from independent inputs.
        fields(link,'from to line relation')
        split=isinstance(link['to'],list)
        keys=items(link['to'] if split else link['from'],2)
        root=link['from'] if split else link['to']
        check(isinstance(root,str) and root in rects and all(k in rects for k in keys),
              "汇合与分发只允许一端为节点列表")
        def edge(k,upper):
            l,t,r,b=rects[k]
            for i,j,x0,x1,title in groups:
                if not title or l<x0 or r>x1:
                    continue
                if upper and t==tops[i] and root!=k and rects[root][3]<t:
                    t-=14+20*len(title)
                if not upper and b==bottoms[j] and rects[root][1]>b:
                    b+=14
            return (l+r)/2,t if upper else b
        x,y0=edge(root,not split)
        pts=[edge(k,split) for k in keys]
        end=(min if split else max)(t for _,t in pts)
        check((end-y0 if split else y0-end)>=24,"共享连线需要从上到下并留有空间")
        style=wire(link.get('line'))
        check(len({a for a,_ in pts})==len(pts),'并列分支必须在不同列')

        relation=link.get('relation','parallel')
        if not groups and not lanes and not any(isinstance(row,dict) for row in rows):
            if spread(c,relation,(x,y0),pts,rects[root][2]-rects[root][0],split,link.get('line'),clear):
                return
        mid=(end+y0)/2
        arrow=style.pop('arrow',True)
        xs=[x]+[v[0] for v in pts]
        check(clear([(min(xs),mid),(max(xs),mid)]) and clear([(x,y0),(x,mid)]) and
              all(clear([(a,b),(a,mid)]) for a,b in pts),'分支横线被其他节点挡住，请选择相邻行')
        c.line([(min(xs),mid),(max(xs),mid)],False,under=True,**style)
        c.line([(x,y0),(x,mid)] if split else [(x,mid),(x,y0)],not split and arrow,under=True,**style)
        for a,b in pts:
            c.line([(a,mid),(a,b)] if split else [(a,b),(a,mid)],split and arrow,under=True,**style)

    for link in p.get('links',[]):
        if isinstance(link,list):
            check(len(link)==2,'连线简写需要两个 id')
            link={'from':link[0],'to':link[1]}
        fields(link,'from to label route line separate relation')
        u,v=link['from'],link['to']
        if isinstance(u,list) or isinstance(v,list):
            buses.append(link)
            continue
        check('relation' not in link,'relation 用在一对多或多对一的列表连线上')
        check(link.get('route')!='diagonal','斜线由 relation 和可用空间统一判定')
        check(u in rects and v in rects and u!=v,f'无效的连线 {u} → {v}')
        links.append(link)
    # Collapse equivalent unlabeled edges across adjacent rows. Independent,
    # labeled or explicitly routed inputs retain their own ports.
    for split in (True,False):
        buckets={}
        for link in links:
            if set(link)-{'from','to'}: continue
            u,v=link['from'],link['to']
            if places[u][1]+1!=places[v][0]: continue
            root=u if split else v
            buckets.setdefault(root,[]).append(link)
        for root,group in buckets.items():
            if len(group)<2: continue
            keys=[o['to' if split else 'from'] for o in group]
            check(len(set(keys))==len(keys),'请去掉重复的连线')
            buses.append({'from':root,'to':keys} if split else {'from':keys,'to':root})
            for o in group: links.remove(o)
    def midpoint(key):
        x,t,r,b=rects[key]
        return (x+r)/2,(t+b)/2
    def clear(points):
        for (x,t),(r,b) in zip(points,points[1:]):
            for l,a,h,z in rects.values():
                if x!=r and t!=b:
                    u,v=sorted(((l-x)/(r-x),(h-x)/(r-x)))
                    q,w=sorted(((a-t)/(b-t),(z-t)/(b-t)))
                    if max(0,u,q)<min(1,v,w): return False
                    continue
                if min(x,r)<h and max(x,r)>l and min(t,b)<z and max(t,b)>a:
                    return False
        return True
    def ports(key,axis,link,src):
        # Offset separate branches only when several links enter the same side.
        x,y=midpoint(key)
        def other(o):
            return midpoint(o['to' if src else 'from'])
        j=1-axis
        coord=(x,y)[j]
        peers=[o for o in links if o['from' if src else 'to']==key
               and (other(o)[j]-coord)*(other(link)[j]-coord)>0]
        if len(peers)<2: return 0
        peers.sort(key=lambda o:other(o)[axis])
        length=rects[key][axis+2]-rects[key][axis]
        return (peers.index(link)-(len(peers)-1)/2)*min(28,(length-20)/len(peers))
    segments=[]
    for spec in buses: bus(spec)
    for link in links:
        u,v=link['from'],link['to']
        x,y0=midpoint(u)
        r,b=midpoint(v)
        l1,t1,r1,b1=rects[u]
        l2,t2,r2,b2=rects[v]
        sx=r1 if r>x else l1
        ex=l2 if r>x else r2
        sy=b1 if b>y0 else t1
        ey=t2 if b>y0 else b2
        sx0=x+ports(u,0,link,True)
        ex0=r+ports(v,0,link,False)
        sy0=y0+ports(u,1,link,True)
        ey0=b+ports(v,1,link,False)
        routes={}
        # A common projection is a valid straight path even when centers differ.
        if min(r1,r2)-max(l1,l2)>=22 and (b1<t2 or b2<t1):
            align=x if r1-l1<=r2-l2 else r
            align=min(min(r1,r2)-10,max(max(l1,l2)+10,align))
            routes['straight']=[(align,sy),(align,ey)]
        if min(b1,b2)-max(t1,t2)>=22 and (r1<l2 or r2<l1):
            align=y0 if b1-t1<=b2-t2 else b
            align=min(min(b1,b2)-10,max(max(t1,t2)+10,align))
            routes['straight']=[(sx,align),(ex,align)]
        if x!=r and b!=y0:
            routes['hv']=[(sx,sy0),(ex0,sy0),(ex0,ey)]
            routes['vh']=[(sx0,sy),(sx0,ey0),(ex,ey0)]
            mx=(sx+ex)/2
            my=(sy+ey)/2
            routes['hvh']=[(sx,sy0),(mx,sy0),(mx,ey0),(ex,ey0)]
            routes['vhv']=[(sx0,sy),(sx0,my),(ex0,my),(ex0,ey)]
        if y0!=b:
            routes['left']=[(l1,y0),(16,y0),(16,b),(l2,b)]
            routes['right']=[(r1,y0),(width-16,y0),(width-16,b),(r2,b)]
        if x!=r:
            routes['top']=[(x,t1),(x,9),(r,9),(r,t2)]
            routes['bottom']=[(x,b1),(x,y+27),(r,y+27),(r,b2)]
        def viable(pts):
            return c.available(pts,wire(link.get('line')).get('arrow',True)) and clear(pts) and all(abs(px-qx)+abs(py-qy)>=11
                                    for (px,py),(qx,qy) in zip(pts,pts[1:]))
        def score(pts):
            cost=0
            for (a0,a1),(d0,d1) in zip(pts,pts[1:]):
                cost+=abs(a0-d0)+abs(a1-d1)+20
                for (e0,e1),(f0,f1) in segments:
                    if a0==d0==e0==f0 and max(min(a1,d1),min(e1,f1))<min(max(a1,d1),max(e1,f1)):
                        cost+=500
                    if a1==d1==e1==f1 and max(min(a0,d0),min(e0,f0))<min(max(a0,d0),max(e0,f0)):
                        cost+=500
            return cost
        options=[pts for k,pts in routes.items() if (k=='straight' or link.get('route',k)==k) and viable(pts)]
        check(options,f'连线 {u} → {v} 被遮挡，请换 route 或调整空列')
        pts=min(options,key=lambda route:(len(route)!=2,score(route)))
        segments.extend(zip(pts,pts[1:]))
        # Draw below nodes and their labels.
        c.line(pts,under=True,**wire(link.get('line')))
        if 'label' in link:
            label=string(link['label'])
            found=False
            for (xa,ya),(xb,yb) in sorted(zip(pts,pts[1:]), key=lambda s:-abs(s[0][0]-s[1][0])):
                tx,ty=(xa+xb)/2,(ya+yb)/2
                choices=[(tx,ty-11),(tx,ty+11)] if ya==yb else [(tx+size(label)/2+7,ty),(tx-size(label)/2-7,ty)]
                for x0,y1 in choices:
                    a0,a1=x0-size(label)/2,x0+size(label)/2
                    obs=list(rects.values())+[v[:4] for v in c.bounds]
                    if a0>2 and a1<width-2 and y1>8 and all(a1<=l or a0>=h or y1+8<=t or y1-8>=z for l,t,h,z in obs):
                        c.text(x0,y1,label,mask=True)
                        found=True
                        break
                if found: break
            check(found,f'连线标签 {label} 没有空间，请缩短或移入框内')
    return c.finish(y+48 if lanes or any(a[1]>y for s in segments for a in s) else y+26,p)


def sequence(p):
    fields(p,COMMON+'actors events numbered group_style')
    group_style=p.get('group_style','gray')
    check(group_style in ('gray','dashed','none'),"group_style 可选 gray、dashed、none")
    actors=items(p['actors'],2)
    n=len(actors)
    def event_count(events):
        return sum(event_count(e['events']) if 'events' in e else 1 for e in events)
    compact=event_count(p['events'])>11
    pitch_min=126 if n>=5 else 152
    width=max(680,n*pitch_min+32)
    c=Canvas(p,width)
    pitch=(width-24)/n
    centers={}
    colors={}
    ws=min(160,math.floor(pitch-(22 if n>=5 else 28)))
    heads=[]
    for i,a in enumerate(actors):
        fields(a,BOX+' id')
        key=string(a['id'])
        check(key not in centers,f"重复参与者 {key}")
        centers[key]=12+(i+.5)*pitch
        head=Box(a,ws)
        heads.append(head)
        colors[key]=head.color
    h=max(head.h for head in heads)
    for x,head in zip(centers.values(),heads):
        head.draw(c,x,22+h/2,h)
    top=22+h
    numbered=p.get('numbered',True)
    check(type(numbered) is bool or numbered=='all','numbered 可用 true、false、all')
    number=0
    ends={}

    def serial():
        nonlocal number
        number+=1
        return chr(0x245f+number)+' ' if number<=20 else f'{number}. '

    def events(group,y,level=0):
        nonlocal number
        for ev in items(group):
            if 'group' in ev:
                fields(ev,'group events style')
                style=ev.get('style',group_style)
                check(style in ('gray','dashed','none'),"style 可选 gray、dashed、none")
                if style=='none':
                    y=events(ev['events'],y,level)
                    continue
                ev={'band' if style=='gray' else 'frame':ev['group'],'events':ev['events']}
            if 'end' in ev:
                fields(ev,'end')
                who=ev['end']
                check(who in centers and who not in ends,"无效的生命线终点")
                ends[who]=y
                continue
            if 'band' in ev:
                fields(ev,'band events')
                saved=c.mask_fill
                c.mask_fill='#f5f5f5'
                start=y+2
                rect=frame_rect(c,8,start,width-16,0,True)
                y=start+18
                for s in wrap(ev['band'],width-60,14):
                    c.text(width/2,y,s,14,'#222222',True,mask=True)
                    y+=20
                y=events(ev['events'],y-5,level)+6
                rect.set("height",str(y-start))
                c.mask_fill=saved
                y+=6
                continue
            if 'parallel' in ev:
                fields(ev,'parallel')
                slots={}
                for part in items(ev['parallel'],2):
                    fields(part,BOX+' at')
                    who=part['at']
                    check(who in centers and who not in slots and who not in ends,'并排动作需要不同的活跃参与者')
                    slots[who]=Box(part,ws,colors[who],compact='detail' not in part)
                rh=max(b.h for b in slots.values())
                for who,b in slots.items():
                    b.draw(c,centers[who],y+8+rh/2,rh,6)
                y+=rh+16
                continue
            if 'caption' in ev:
                fields(ev,'caption')
                for s in wrap(ev['caption'],width-58):
                    c.text(width/2,y+12,s,mask=True)
                    y+=19
                y+=6
                continue
            if 'frame' in ev:
                fields(ev,'frame events')
                pad=12+level*9
                check(pad<min(centers.values())-ws/2-2,"嵌套框过深，请拆分阶段")
                start=y+4
                frame=element(c.under,'rect',x=pad,y=start,width=width-pad*2,rx=8,
                              fill='none',stroke='#999999',stroke_width=.7,stroke_dasharray='5 4')
                y=start+18
                for s in wrap(ev['frame'],width-2*pad-32):
                    c.text(pad+14,y,s,anchor="start",mask=True)
                    y+=17
                y=events(ev['events'],y-3,level+1)+5
                frame.set("height",str(y-start))
                y+=6
                continue
            if 'phase' in ev:
                fields(ev,'phase')
                for s in wrap(ev['phase'],width-70,14):
                    c.text(width/2,y+16,s,14,'#1a1a1a',True,mask=True)
                    y+=21
                y+=9
                continue
            if 'at' in ev:
                fields(ev,BOX+' at')
                who=ev['at']
                check(who in centers and who not in ends,f"未知参与者 {who}")
                if numbered=='all': ev=dict(ev,title=serial()+ev['title'])
                limit=2*min(centers[who]-20,width-centers[who]-20,pitch-14)
                local_w=max(ws,min(limit,size(ev['title'],12)+26,228))
                b=Box(ev,local_w,colors[who],compact='detail' not in ev)
                b.draw(c,centers[who],y+8+b.h/2,rx=6)
                y+=b.h+(10 if compact else 16)
                continue
            fields(ev,'from to text reply line alongside')
            src,dst=ev['from'],ev['to']
            check(src in centers and dst in centers and src not in ends and dst not in ends,f"未知参与者 {src} 或 {dst}")
            check(src!=dst,"内部操作请用 at 节点")
            reply=ev.get('reply',False)
            check(type(reply) is bool,'reply 需要布尔值')
            x1,x2=centers[src],centers[dst]
            prefix=serial() if numbered else ''
            label=wrap(prefix+string(ev['text']),abs(x1-x2)-20)
            if 'alongside' in ev:
                part=ev['alongside']
                fields(part,BOX+' at')
                who=part['at']
                check(who in centers and who not in ends and not min(x1,x2)<=centers[who]<=max(x1,x2),
                      '并排处理需要在消息范围之外')
                b=Box(part,ws,colors[who],compact='detail' not in part)
                rh=max(17*len(label)+25,b.h+14)
                b.draw(c,centers[who],y+rh/2,rx=6)
                y+=(rh-17*len(label)-25)/2
            for s in label:
                c.text((x1+x2)/2,y+14,s,mask=True)
                y+=17
            y+=10
            style=wire(ev.get('line'))
            if reply: style['dash']=True
            c.line([(x1,y),(x2,y)],**style)
            if 'alongside' in ev: y+=(rh-17*len(label)-25)/2
            y+=9 if compact else 15
        return y

    end=events(p['events'],top+6)+6
    for key,x in centers.items():
        c.line([(x,top),(x,ends.get(key,end))],False,True,True,True)
    return c.finish(math.ceil(end+20),p)


def canvas_size(root):
    """Logical SVG units, independent of the viewer and raster scale."""
    _, _, width, height = root.attrib['viewBox'].split()
    return int(width), int(height)


def balanced_flow(p):
    """Compare measured layouts for serial chains, without breaking splits or loops."""
    mode=p.pop('layout','auto')
    check(mode in ('auto','vertical','wrap'), "layout 可用 auto、vertical、wrap")
    steps=p.get('steps',[])
    serial=steps and all(isinstance(s,dict) and set(s)<=set((BOX+' id').split()) for s in steps)
    if mode=='wrap':
        check(serial,"仅纯串行流程可使用 wrap。分支和循环请用 auto 或 rows")
    if not serial or mode=='vertical' or (mode=='auto' and len(steps)<7):
        return flow(p)
    keys=[s.get('id',f'item_{i}') for i,s in enumerate(steps)]
    check(len(set(keys))==len(keys),"串行节点的 id 重复")
    n=len(steps)
    def score(w,h,turns,extra):
        # Penalize long edges, wasted area, extra wraps, and frequent changes of direction.
        return max(w,h)+.20*math.sqrt(w*h)+245*abs(math.log(w/h))+24*turns+32*extra
    options=[]
    if mode=='auto' or n==1:
        svg=flow(p)
        w,h=canvas_size(ET.fromstring(svg))
        content_w=min(w,90+max(max(size(s['title'],14),size(s.get('detail',''))) for s in steps))
        options.append((score(content_w,h,0,0),svg))
    for cols in range(2,min(n,5)+1):
        if cols>3 and n<12: continue
        rows=[]
        for i in range(0,n,cols):
            row=[dict(steps[j],id=keys[j]) for j in range(i,min(i+cols,n))]
            row+=[None]*(cols-len(row))
            rows.append(row[::-1] if len(rows)%2 else row)
        alt={k:v for k,v in p.items() if k!='steps'}
        alt.update(rows=rows,links=[list(pair) for pair in zip(keys,keys[1:])])
        try:
            svg=grid(alt)
        except BadgeWidthError:
            if options:
                continue
            raise
        w,h=canvas_size(ET.fromstring(svg))
        extra=max(0,svg.count(b'<text ')-sum(1+('detail' in s)+
                  (len(s['badges'].labels) if 'badges' in s else 0) for s in steps))
        # Avoid a final row consisting of one isolated node if there is a comparable fit.
        penalty=80 if n%cols==1 else 0
        # Favor a new row at a module transition over mixing unrelated stages.
        for j in range(1,n):
            if steps[j-1].get('color')!=steps[j].get('color'):
                penalty+=44 if j%cols else -18
        options.append((score(w,h,len(rows)-1,extra)+penalty,svg))
    return min(options,key=lambda pair:pair[0])[1]


def render(plan):
    plan = prepare(plan)
    plan.pop('filename', None)  # A delivery name never changes the SVG itself.
    kind=plan['type']
    check(kind in ('flow','sequence'),"type 应为 flow 或 sequence")
    draw = balanced_flow if kind=='flow' else sequence
    # Each retry moves at least one additional row inside its box. Keep layout
    # options on the caller's plan intact when balanced_flow pops its mode.
    while True:
        try:
            return draw(plan.copy())
        except RetryBadges:
            continue


def diagram_name(plan):
    name = plan.get("filename")
    check(isinstance(name, str) and re.fullmatch(r"[a-z0-9]+(?:_[a-z0-9]+)+\.svg", name),
          "请在计划中填写 filename，例如 manuscript_revision_sequence.svg。仅使用小写英文、数字和单下划线，不含路径")
    base = re.sub(r"_v[0-9]+[a-z]?$", "", name[:-4])
    words = base.split("_")
    generic = {"diagram", "image", "output", "chart", "plan", "test", "example",
               "final", "flow", "flowchart", "workflow", "sequence", "svg", "file"}
    check(len(words) >= 2 and any(w not in generic and re.search("[a-z]",w) for w in words)
          and not all(w.isdigit() for w in words[1:]),
          "文件名需体现主题和具体内容，例如 dbscan_cluster_expansion_flow.svg")
    return name


def png_bytes(svg, scale):
    """Rasterize the final SVG, preserving its layout and selectable SVG source."""
    import shutil
    import subprocess
    import struct
    root = ET.fromstring(svg)
    width, height = canvas_size(root)
    expected = width * scale, height * scale
    # Rasterizers need a concrete viewport. Size a private copy only.
    root.attrib.update(width=str(width), height=str(height))
    ET.register_namespace('', 'http://www.w3.org/2000/svg')
    svg = ET.tostring(root, encoding='utf-8')
    def validate(data):
        check(data[:8] == b'\x89PNG\r\n\x1a\n' and len(data) > 24 and
              struct.unpack('>II',data[16:24]) == expected, "PNG 尺寸异常")
        return data

    runtime = Path.home()/'.cache/codex-runtimes/codex-primary-runtime/dependencies/node'
    bundled = runtime/'node_modules/sharp'
    node = runtime/'bin/node'
    if not node.is_file():
        node = shutil.which('node')
    commands = []
    if node:
        script = """const sharp = require(process.argv[1]);
sharp(require('fs').readFileSync(0),{density:Number(process.argv[2])})
  .flatten({background:'white'}).png().toBuffer()
  .then(b=>process.stdout.write(b)).catch(e=>{console.error(e.message);process.exitCode=1});"""
        commands.append([str(node),'-e',script,str(bundled) if bundled.is_dir() else 'sharp',str(72*scale)])
    if shutil.which('rsvg-convert'):
        commands.append(['rsvg-convert','-z',str(scale)])
    if shutil.which('cairosvg'):
        commands.append(['cairosvg','-f','png','-s',str(scale),'-'])
    for command in commands:
        try:
            result = subprocess.run(command,input=svg,capture_output=True,timeout=60)
            if result.returncode == 0:
                return validate(result.stdout)
        except (OSError, subprocess.TimeoutExpired, ValueError):
            continue
    try:
        import cairosvg
        return validate(cairosvg.svg2png(bytestring=svg, scale=scale))
    except (ImportError, OSError, ValueError) as err:
        raise ValueError("PNG 导出失败。需要 Node.js + sharp、rsvg-convert 或 CairoSVG。可用 --formats svg,source 单独生成矢量图与源码。") from err


def export_plan(plan, folder, formats, scale):
    """Choose one revision for the entire set, never replacing earlier exports."""
    name = diagram_name(plan)
    svg = render(plan)
    outputs = {}
    if 'svg' in formats:
        outputs['svg'] = svg
    if 'png' in formats:
        outputs['png'] = png_bytes(svg,scale)
    if 'source' in formats:
        outputs['py'] = Path(__file__).read_bytes()
    folder.mkdir(parents=True, exist_ok=True)
    stem = name[:-4]
    m = re.fullmatch(r"(.+)_v([0-9]+)[a-z]?", stem)
    base, start = (m[1],int(m[2])) if m else (stem,1)
    pattern = re.compile(re.escape(base) + r"_v([0-9]+)[a-z]?\.(?:svg|png|json|py)")
    revisions = set()
    for other in folder.iterdir():
        match = pattern.fullmatch(other.name)
        if match and int(match[1]) >= start:
            revisions.add((int(match[1]), other.stem))
    versions = [stem] + [s for _,s in sorted(revisions,reverse=True) if s != stem]
    versions.append(f"{base}_v{max([start]+[v for v,_ in revisions])+1}")
    for candidate in versions:
        # Compare the SVG even for a PNG-only export if a sibling SVG exists.
        files = dict(outputs)
        if 'source' in formats:
            source = dict(plan,filename=candidate+'.svg')
            files['json'] = (json.dumps(source,ensure_ascii=False,indent=2)+'\n').encode()
        comparison = dict(files,svg=svg)
        def compatible(ext,data):
            path = folder/(candidate+'.'+ext)
            if path.is_symlink():
                return False
            if not path.exists():
                return True
            if not path.is_file():
                return False
            if ext=='json':
                try:
                    return json.loads(path.read_bytes()) == json.loads(data)
                except (ValueError,UnicodeError):
                    return False
            return path.read_bytes()==data
        if not all(compatible(ext,data) for ext,data in comparison.items()):
            continue
        paths = []
        for ext,data in files.items():
            out = folder/(candidate+'.'+ext)
            if not out.exists():
                with out.open('xb') as f:
                    f.write(data)
            paths.append(out)
        return paths
    raise ValueError("无法选择可用的输出名称")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path, nargs='?', help="默认读取脚本同名的 JSON")
    target = parser.add_mutually_exclusive_group()
    target.add_argument("output", type=Path, nargs="?", help="明确指定一个 SVG 或 PNG 文件路径，直接写入")
    target.add_argument("--out-dir", type=Path, help="按计划中的 filename 自动命名")
    parser.add_argument("--formats", help="逗号分隔的 svg,png,source。source 包括 JSON 和 Python")
    parser.add_argument("--scale", type=int, default=2, help="PNG 像素倍率，默认为 2")
    args = parser.parse_args()
    try:
        path = args.plan or Path(__file__).with_suffix('.json')
        plan = json.loads(path.read_text(encoding="utf-8-sig"))
        check(isinstance(plan, dict), "计划应为 JSON 对象")
        check(args.scale>0, "PNG 像素倍率必须为正数")
        if args.output is None:
            formats = set((args.formats or 'svg,png,source').split(','))
            check(formats <= {'svg','png','source'}, "可选格式为 svg,png,source")
            for out in export_plan(plan,args.out_dir or path.parent,formats,args.scale):
                print(out)
        else:
            out = args.output
            check(args.formats is None,"指定多个格式时请用 --out-dir 指定目录")
            check(out.suffix.lower() in ('.svg','.png') and out.resolve()!=path.resolve(),
                  '请指定独立的 .svg 或 .png 输出文件')
            data=render(plan)
            if out.suffix.lower()=='.png':
                data=png_bytes(data,args.scale)
            out.parent.mkdir(parents=True,exist_ok=True)
            out.write_bytes(data)
            print(out)
    except KeyError as exc:
        sys.exit(f"缺少字段 {exc}")
    except (ValueError, TypeError, OSError, ET.ParseError) as exc:
        sys.exit(f"无法生成图形：{exc}")


if __name__=='__main__':
    main()
