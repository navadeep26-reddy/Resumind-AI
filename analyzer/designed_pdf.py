"A4 resume layouts. Coordinates use a 500-unit page with a top-left origin."
from io import BytesIO
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import simpleSplit
from reportlab.lib.colors import HexColor
from .report_generator import FONT


def designed_pdf(layout, title, contacts, sections, *, word=False):
    timeline, navy, peach, ledger, blue = [layout == k for k in
        ('timeline', 'navy', 'peach', 'ledger', 'blue')]
    red, dark, accent = '#801b1b', '#233f5d', '#1978df'
    pages = [[]]
    def put(y, kind, *args):
        page = max(0, int((y-15)//675))
        while len(pages) <= page:
            pages.append([])
        pages[page].append((kind, y-675*page, *args))

    def line(x, y, w, color='#aaaaaa'):
        put(y, 'rect', x, w, .65, color)

    def text(x, y, w, value, size=8, bold=False, color='#242424', align='left', serif=False, step=None):
        face = ('Times-Bold' if bold else 'Times-Roman') if serif else ('Helvetica-Bold' if bold else 'Helvetica')
        if any(ord(c)>255 and c not in '–—•’“”' for c in value):
            face = FONT
        for s in simpleSplit(value, face, size, w):
            while len(s)>1 and canvas.stringWidth(s, face, size)>w:
                n = max(1,int(len(s)*w/canvas.stringWidth(s, face, size)))
                put(y,'text',x,s[:n],face,size,color)
                y += step or size*1.33
                s = s[n:]
            offset = (w-canvas.stringWidth(s,face,size))*dict(left=0,center=.5,right=1)[align]
            if word and align != 'left' and canvas.stringWidth(s,face,size)*1.06+2 < w:
                put(y,'text',x,s,face,size,color,x,w,align)
            else:
                put(y,'text',x+offset,s,face,size,color)
            y += step or size*1.33
        return y

    buf = BytesIO()
    canvas = Canvas(buf,pagesize=A4)
    initials = ''.join(t[0] for t in title.split()[:2]).upper()
    if timeline:
        put(41,'rect',48,91,91,red)
        text(48,71,91,initials,29,False,'#ffffff','center')
        first, _, rest = title.partition(' ')
        span = canvas.stringWidth(first+' ','Helvetica',26)
        if rest and canvas.stringWidth(title,'Helvetica',26)<299:
            text(154,51,span,first,26)
            y = text(154+span,51,299-span,rest,26,False,'#888888')
        else:
            y = text(154,51,299,title,26)
        y = text(154,y,299,contacts[0] if contacts else '',11,True,red)
        y = max(150,text(154,y+6,299,'    '.join(contacts[1:]),7)+20)
    elif navy:
        put(42,'circle',404,32,accent)
        text(374,57,60,initials,24,True,'#ffffff','center',True)
        y = text(39,38,260,title.upper(),20,serif=True)
        y = text(39,y,260,contacts[0] if contacts else '',9,False,accent)
        y = text(39,y+6,260,' | '.join(contacts[1:]),7.4)+14
    else:
        y = text(24,42 if ledger else 29,452,title.upper(),28 if ledger else 23,not peach,align='center')
        y = text(25,y-4,450,contacts[0] if contacts else '',15 if ledger else 10 if blue else 8,not ledger,align='center')
        if blue:
            line(10,y+5,480,'#dddddd')
        contact = ' | '.join(contacts[1:])
        if ledger and contact.count('|')==2 and all(len(t)<30 for t in contact.split('|')):
            for i,t in enumerate(contact.split('|')):
                text(40+i*143,y+6,138,['☎  ','✉  ','●  '][i]+t.strip(),8,False,'#414141','center')
            y += 17
        else:
            y = text(32,y+(14 if blue else 6 if ledger else 2),436,contact,9 if not peach else 7.5,align='center')
        y += 18 if blue else 7
    sy = 127 if navy else y
    start = y
    def order(pair):
        names = ['summary','experience','education','skills','certifications','languages','interests','links','referees']
        k = pair[0].lower()
        return names.index(k) if k in names else len(names)
    if timeline or navy:
        sections = sorted(sections,key=order)
    for label, lines in sections:
        key = label.lower()
        skills = key in ('skills','technical skills','key skills')
        side = (timeline or navy) and (key in ('education','certifications','languages','links','profile links','training / courses') or timeline and (skills or key=='interests'))
        if side:
            y, sy = sy, y
        x,w = ((48,116) if side else (197,253)) if timeline else ((332,142) if side else (39,260)) if navy else (55,390) if peach else (42,416) if ledger else (29,442)
        ink = '#ffffff' if navy and side else '#262626'
        size = 9.25 if blue else 9.7 if ledger else 7.8
        if y%675 > 630:
            y += 700-y%675
        if timeline:
            text(x,y,8,'/',11,False,red)
            y = text(x+8,y,w-8,label,11.5)+7
        elif navy:
            y = text(x,y,w,'TRAINING / COURSES' if key=='certifications' else label.upper(),11,False,ink,serif=True)
            line(x,y+2,w,'#cccccc')
            y += 9
        elif ledger:
            line(x,y,w,'#666666')
            y = text(x,y+12,w,label.upper(),12,True)+10
        else:
            put(y,'rect',11 if blue else 48,478 if blue else 404,20 if blue else 12,'#d5e2e7' if blue else '#f5c2b5')
            heading = {'summary':'Professional Summary','experience':'Work History','links':'Social Links'}.get(key,label) if peach else label
            y = text(x,y+(5 if blue else 1),w,heading.upper(),10 if blue else 8.5,True)+ (9 if blue else 6)
        body = '\n'.join(lines).strip()
        if peach and key=='links' and all('|' in s for s in lines):
            for i,s in enumerate(lines):
                a,b = s.split('|',1)
                left = x+130*(i%3)
                if i and i%3==0: y += 13
                put(y,'rect',left,24,10,'#cb7969')
                text(left,y,24,{'Twitter':'t','LinkedIn':'in','Website':'www'}.get(a.strip(),a.strip()),7,True,'#ffffff','center')
                text(left+28,y,100,b.strip(),7.5)
            y += 11
        elif skills or peach and key=='languages':
            items = [s.strip() for s in body.replace('\n',',').split(',') if s.strip()]
            cols = 1 if timeline else 2 if peach else 3
            if navy:
                y = text(x,y,w,'   ·   '.join(items),size)
            else:
                heights = [y]*cols
                for i,item in enumerate(items):
                    j = i%cols
                    heights[j] = text(x+j*w/cols,heights[j],w/cols-5,'•  '+item,size,False,ink)+(6 if timeline else 1)
                y = max(heights)
        elif key=='referees' and (timeline or navy):
            heights = [y,y]
            for i,entry in enumerate(body.split('\n\n')):
                j = i%2
                for n,s in enumerate(entry.splitlines()):
                    heights[j] = text(x+j*w/2,heights[j],w/2-4,s,7.3,n==0)
            y = max(heights)
        elif key in ('experience','work experience','work history','education'):
            for i,entry in enumerate(body.split('\n\n')):
                if not entry: continue
                if i: y += 8 if blue else 12 if not peach else 5
                head,*details = entry.splitlines()
                parts = [s.strip() for s in head.split('|')]
                date = parts.pop() if len(parts)>1 else ''
                role = parts.pop(0)
                org = ' | '.join(parts)
                dx,dw = x,w
                if ledger:
                    y = text(x,y,w,' | '.join(filter(None,[org,date])),9,False,'#666666')
                    y = text(x,y,w,role,10,True)
                elif peach and key!='education':
                    top = y
                    for s in (date,role,org):
                        y = text(x,y,125,s,size,s==role)
                    end,y = y,top
                    dx,dw = x+135,w-135
                elif timeline or peach:
                    if timeline and not side:
                        put(y,'circle',175,3,'#ffffff')
                        line(178,y+3,9,red)
                    for s in (role,org,date):
                        y = text(x,y,w,s,size,s==role,red if timeline and s==date else ink)
                    if details: y += 5
                else:
                    reserve = (115 if blue else 85) if date and not side else 0
                    if reserve:
                        text(x+w-reserve,y,reserve,date,size,blue,ink,'right')
                    y = text(x,y,w-reserve,role,10,blue,ink,serif=navy)
                    if org: y = text(x,y,w,org,9,False,accent if not side else ink,serif=navy)
                    if side: y = text(x,y,w,date,size,False,ink)
                    y += 2
                for s in details:
                    bullet = s.startswith('•')
                    if bullet: text(dx,y,9,'•',size)
                    y = text(dx+10 if bullet else dx,y,dw-10 if bullet else dw,s.lstrip('• '),size,False,ink,step=14 if ledger else None)
                if peach and key!='education': y = max(end,y)
        else:
            for s in lines:
                if navy and key=='languages' and '(' in s:
                    lang,level = s.split('(',1)
                    level = level.rstrip(')')
                    text(x,y,65,lang,8,False,ink)
                    text(x+65,y,45,level,7.5,False,ink,'right')
                    put(y+4,'rect',x+115,27,3,'#7991aa')
                    put(y+4,'rect',x+115,{'Expert':27,'Proficient':21,'Beginner':10}.get(level,0),3,accent)
                    y += 18
                elif key=='links' and '|' in s:
                    a,b = s.split('|',1)
                    text(x,y,41,a,7.5,True,ink)
                    y = text(x+42,y,w-42,b.strip(),7.5,False,ink)
                else:
                    y = text(x,y,w,s.replace(' | ',' – '),size,False,ink,step=14 if ledger else None)
                    if side: y += 6
        y += 18 if ledger else 10 if blue else 15 if timeline or navy else 7
        if side: y, sy = sy, y
    if word:
        from .designed_word import editable_word
        for i, commands in enumerate(pages):
            if navy:
                commands.insert(0, ('rect',20,316,173,675,dark))
            if timeline:
                top = start if not i else 20
                commands.insert(0, ('rect',top,174.75,.5,min(690,max(y,sy)-675*i)-top,red))
        return editable_word(pages)
    for i,commands in enumerate(pages):
        canvas.scale(A4[0]/500,A4[0]/500)
        if navy:
            canvas.setFillColor(HexColor(dark))
            canvas.rect(316,12,173,675,fill=1,stroke=0)
        if timeline:
            canvas.setStrokeColor(HexColor(red))
            canvas.setLineWidth(.5)
            canvas.line(175,707-(start if not i else 20),175,707-min(690,max(y,sy)-675*i))
        for kind,top,x,*args in commands:
            if kind=='text':
                s,face,sz,c = args
                canvas.setFillColor(HexColor(c))
                canvas.setFont(face,sz)
                canvas.drawString(x,707-top-sz,s)
            elif kind=='rect':
                width,height,c = args
                canvas.setFillColor(HexColor(c))
                canvas.rect(x,707-top-height,width,height,fill=1,stroke=0)
            else:
                radius,c = args
                canvas.setFillColor(HexColor(c))
                canvas.setStrokeColor(HexColor(red if timeline else '#ffffff'))
                canvas.circle(x,707-top-radius,radius,fill=1)
        canvas.showPage()
    canvas.save()
    return buf.getvalue()
