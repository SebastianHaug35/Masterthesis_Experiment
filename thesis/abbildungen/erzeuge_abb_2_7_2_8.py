"""Erzeugt Abb. 2.7 (Embeddings lernen) und Abb. 2.8 (Kontextvektoren) als SVG, PNG und PDF.
Aufruf aus thesis/: python3 abbildungen/erzeuge_abb_2_7_2_8.py (braucht cairosvg). Positionen schematisch."""
from pathlib import Path
import cairosvg
BASIS = Path(__file__).resolve().parent.parent
FONT='font-family="Liberation Sans, Helvetica, Arial, DejaVu Sans, sans-serif"'
OR,BL,GR,GY,RD='#e8a33d','#4a7bbf','#3c8c5a','#9aa7b8','#c0504d'
def svg(w,h,body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" {FONT}>'
            '<defs><marker id="pf" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto">'
            '<path d="M0,0 L10,5 L0,10 z" fill="#333"/></marker>'
            '<marker id="pb" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto">'
            f'<path d="M0,0 L10,5 L0,10 z" fill="{BL}"/></marker></defs>'
            f'<rect width="{w}" height="{h}" fill="#fff"/>{body}</svg>')
def t(x,y,s,size=12,fill='#333',anchor='start',bold=False,italic=False):
    return (f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" text-anchor="{anchor}"'
            f'{" font-weight=\"bold\"" if bold else ""}{" font-style=\"italic\"" if italic else ""}>{s}</text>')
def box(x,y,w,s,fill,h=26):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="5" fill="{fill}"/>'+t(x+w/2,y+17,s,12,'#fff','middle')
def zeile(x,y,woerter,mitte,fenster):
    out,pos='',[]
    for i,wd in enumerate(woerter):
        w=max(34,9*len(wd)+14)
        col=OR if i==mitte else (BL if abs(i-mitte)<=fenster else GY)
        out+=box(x,y,w,wd,col); pos.append((x,w)); x+=w+6
    a=pos[mitte-fenster][0]-4; b=pos[mitte+fenster][0]+pos[mitte+fenster][1]+4
    out+=f'<rect x="{a}" y="{y-5}" width="{b-a}" height="36" rx="7" fill="none" stroke="#333" stroke-dasharray="5,4"/>'
    cx=pos[mitte][0]+pos[mitte][1]/2
    for j in range(mitte-fenster,mitte+fenster+1):
        if j==mitte: continue
        nx=pos[j][0]+pos[j][1]/2
        out+=f'<path d="M{cx},{y+31} Q{(cx+nx)/2},{y+48} {nx},{y+34}" fill="none" stroke="{BL}" stroke-width="1.3" marker-end="url(#pb)"/>'
    return out
def punkt(x,y,s,col,r=5,size=12,dx=9):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{col}"/>'+t(x+dx,y+4,s,size)
def panel(x,y,w,h,titel):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="#f3f6fb" stroke="#c9d3e3"/>'+t(x+w/2,y+20,titel,12,'#333','middle')

# ---------- Abb. 2.7 Embeddings lernen
b=t(20,28,'a) Lernaufgabe: Das mittlere Wort sagt die Wörter in seinem Fenster voraus',14,bold=True)
b+=zeile(30,50,['Danach','ernennt','die','Präsidentin','der','Hochschule','die','Professorin'],3,2)
b+=zeile(30,120,['Danach','ernennt','der','Rektor','der','Hochschule','die','Professorin'],3,2)
b+=t(640,126,'gestrichelt: Fenster',11,'#555')+t(640,140,'mit zwei Wörtern',11,'#555')+t(640,154,'links und rechts',11,'#555')
b+=t(30,195,'Beide Wörter müssen dieselben Nachbarn vorhersagen. Das Training passt ihre Vektoren deshalb in dieselbe Richtung an.',11.5,'#444')
b+=t(30,212,'Über Millionen Sätze entsteht so ein Raum, in dem Wörter mit ähnlichen Nachbarn nahe beieinanderliegen.',11.5,'#444')
b+=t(20,250,'b) Vektoren vor und nach dem Training (auf zwei Dimensionen verkleinert)',14,bold=True)
b+=panel(20,265,320,190,'vorher: zufällig verteilt')+panel(420,265,320,190,'nachher: ähnliche Nachbarn, ähnliche Vektoren')
for x,y,s,c in [(70,300,'BayHIG',GR),(140,305,'Kanzlerin',OR),(55,335,'Präsidentin',OR),(190,345,'Satz',BL),(55,385,'DSGVO',GR),(120,380,'Art.',BL),(185,400,'Rektor',OR),(60,425,'Abs.',BL),(140,440,'BayPVG',GR)]:
    b+=punkt(x,y,s,c)
for x,y,s,c in [(455,310,'Präsidentin',OR),(470,335,'Rektor',OR),(450,360,'Kanzlerin',OR),(640,310,'Art.',BL),(660,335,'Abs.',BL),(635,362,'Satz',BL),(520,405,'BayHIG',GR),(580,420,'BayPVG',GR),(525,440,'DSGVO',GR)]:
    b+=punkt(x,y,s,c)
b+=f'<line x1="348" y1="360" x2="412" y2="360" stroke="#333" stroke-width="1.5" marker-end="url(#pf)"/>'+t(380,350,'Training',11,'#555','middle')
b+=t(20,495,'c) Beziehungen zwischen Wörtern werden zu Richtungen im Raum',14,bold=True)
b+=panel(20,510,420,170,'gleiche Beziehung, gleiche Richtung')
pts={'Spanien':(90,640),'Madrid':(190,560),'Frankreich':(270,655),'Paris':(370,575)}
for a_,z_ in [('Spanien','Madrid'),('Frankreich','Paris')]:
    (x1,y1),(x2,y2)=pts[a_],pts[z_]
    b+=f'<line x1="{x1}" y1="{y1}" x2="{x2-7}" y2="{y2+6}" stroke="{OR}" stroke-width="2" marker-end="url(#pf)"/>'
b+=f'<line x1="{pts["Spanien"][0]}" y1="{pts["Spanien"][1]}" x2="{pts["Frankreich"][0]}" y2="{pts["Frankreich"][1]}" stroke="#999" stroke-dasharray="4,4"/>'
b+=f'<line x1="{pts["Madrid"][0]}" y1="{pts["Madrid"][1]}" x2="{pts["Paris"][0]}" y2="{pts["Paris"][1]}" stroke="#999" stroke-dasharray="4,4"/>'
for s_,(x,y) in pts.items():
    b+=f'<circle cx="{x}" cy="{y}" r="5" fill="{BL if s_ in ("Spanien","Frankreich") else GR}"/>'+t(x,y-12 if s_ in ('Madrid','Paris') else y+20,s_,12,'#333','middle')
b+=t(105,595,'Hauptstadt von',11,OR,'middle',italic=True)
b+=t(470,560,'Madrid − Spanien + Frankreich',13)+t(470,582,'liegt am nächsten an  Paris',13)
b+=t(470,615,'Der Pfeil von einem Land zu seiner Hauptstadt',11.5,'#444')+t(470,632,'zeigt in jedem Paar ungefähr in dieselbe Richtung.',11.5,'#444')
A=svg(760,700,b)

# ---------- Abb. 2.8 Kontextvektoren
b=t(20,28,'a) Dasselbe Wort in zwei Zusammenhängen',14,bold=True)
s1=['Die','Berufung','auf','die','Professur','erteilt','die','Präsidentin']
s2=['Die','Berufung','gegen','das','Urteil','ist','binnen','Monatsfrist','einzulegen']
def satz(x,y,ws,hl,col):
    out=''
    for wd in ws:
        w=max(30,8.5*len(wd)+14); c=OR if wd=='Berufung' else (col if wd in hl else GY)
        out+=box(x,y,w,wd,c); x+=w+5
    return out
b+=t(30,64,'Satz 1',11,'#555')+satz(80,48,s1,{'Professur','Präsidentin'},BL)
b+=t(30,104,'Satz 2',11,'#555')+satz(80,88,s2,{'Urteil','Monatsfrist'},GR)
b+=t(20,155,'b) Vektoren vor und nach den Transformer-Schichten (auf zwei Dimensionen verkleinert)',14,bold=True)
b+=panel(20,170,330,230,'Tabelle: ein Vektor je Token')+panel(420,170,330,230,'nach den Schichten: ein Vektor je Vorkommen')
def wolken(ox):
    o=''
    for x,y,s in [(40,215,'Professur'),(70,243,'Ruf'),(30,271,'Ausschuss')]: o+=punkt(ox+x,y,s,BL)
    for x,y,s in [(215,300,'Urteil'),(240,328,'Gericht'),(210,356,'Frist')]: o+=punkt(ox+x,y,s,GR)
    return o
b+=wolken(20)+f'<circle cx="160" cy="290" r="7" fill="{OR}"/>'+t(160,315,'Berufung',12,'#333','middle')
b+=t(160,385,'ein Punkt für beide Sätze',11,'#555','middle',italic=True)
b+=wolken(420)+punkt(540,265,'Berufung (Satz 1)',OR,r=7,size=11)+punkt(590,325,'Berufung (Satz 2)',OR,r=7,size=11,dx=-118)
b+=f'<line x1="358" y1="285" x2="412" y2="285" stroke="#333" stroke-width="1.5" marker-end="url(#pf)"/>'
b+=t(385,265,'Self-',11,'#555','middle')+t(385,277,'Attention',11,'#555','middle')
b+=t(20,430,'Die Self-Attention mischt in den Vektor von „Berufung“ Information aus den übrigen Wörtern des Satzes.',11.5,'#444')
b+=t(20,447,'In Satz 1 rückt er dadurch zu „Professur“ und „Ruf“, in Satz 2 zu „Urteil“ und „Frist“.',11.5,'#444')
C=svg(770,465,b)
for name,s in [('abb_2_7_embeddings_lernen',A),('abb_2_8_kontextvektoren',C)]:
    open(BASIS/'abbildungen'/f'{name}.svg','w').write(s)
    cairosvg.svg2pdf(bytestring=s.encode(),write_to=str(BASIS/'latex'/'figures'/f'{name}.pdf'))
    cairosvg.svg2png(bytestring=s.encode(),write_to=str(BASIS/'abbildungen'/f'{name}.png'),scale=2)
