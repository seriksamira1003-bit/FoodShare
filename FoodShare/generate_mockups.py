"""Generate editable SVG screen concepts suitable for import into Figma."""
from pathlib import Path
from html import escape

ROOT=Path(__file__).parent / "design"
ROOT.mkdir(exist_ok=True)
GREEN="#245C47"; INK="#20372C"; MUTED="#668075"; PALE="#F7F8F2"; MINT="#E4F1E7"; LINE="#DFE9DF"
NAV=["Басты бет","Тағамдар каталогы","Тағам қосу","Менің ұсыныстарым","Таңдаулылар","Профиль және баптаулар"]
SCREENS=["Басты бет","Тағамдар каталогы","Тағам қосу","Тағам туралы ақпарат","Ұсынысты өңдеу","Менің ұсыныстарым","Таңдаулылар","Профиль және баптаулар"]
ITEMS=[("Нан себеті","Green Bakery","Тегін","20:00–21:00","🥐"),("Көкөніс салаты","Dala Cafe","750 ₸","19:30–20:30","🥗"),("Пицца тілімдері","Basil Pizza","1100 ₸","21:00–22:00","🍕"),("Жеміс қорабы","Eco Market","Тегін","18:00–19:00","🍎"),("Сэндвич","City Lunch","600 ₸","18:30–19:30","🥪"),("Тәтті тоқаш","Green Bakery","300 ₸","20:00–21:00","🧁")]

class Canvas:
 def __init__(self): self.parts=[]
 def rect(self,x,y,w,h,fill,r=0,stroke="none"):
  self.parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{stroke}"/>')
 def txt(self,x,y,s,size=21,color=INK,bold=False):
  self.parts.append(f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" font-weight="{700 if bold else 400}" font-family="DejaVu Sans, Arial, sans-serif">{escape(s)}</text>')
 def button(self,x,y,s,w=188,dark=True):
  self.rect(x,y,w,52,GREEN if dark else MINT,12)
  self.txt(x+18,y+33,s,18,"#FFFFFF" if dark else GREEN,True)
 def base(self,title,active):
  self.rect(0,0,1440,900,PALE); self.rect(0,0,280,900,GREEN)
  self.txt(30,64,"✳  foodshare",28,"#FFFFFF",True)
  for i,n in enumerate(NAV):
   y=140+i*76
   if n==active:self.rect(20,y-35,240,56,"#E5F3E7",12)
   self.txt(36,y,n,17,GREEN if n==active else "#FFFFFF",n==active)
  self.txt(30,830,"♻  Табиғатты қорғайық",16,"#D4E9D7")
  self.txt(320,75,title,29,INK,True)
  for x,s in [(1130,"ҚАЗ"),(1210,"РУС"),(1290,"ENG")]:
   self.rect(x,35,74,44,GREEN if s=="ҚАЗ" else "#EDF4EC",10)
   self.txt(x+13,63,s,16,"#FFFFFF" if s=="ҚАЗ" else GREEN,True)
 def item(self,x,y,item,w=320):
  name,place,price,time,emoji=item
  self.rect(x,y,w,215,"#FFFFFF",18,LINE);self.rect(x+16,y+16,74,74,"#E7F1E8",16)
  self.txt(x+26,y+66,emoji,34)
  self.txt(x+105,y+41,name,18,INK,True);self.txt(x+105,y+72,place,15,MUTED)
  self.txt(x+18,y+130,"Алып кету: "+time,14,MUTED)
  self.txt(x+18,y+165,price,20,GREEN,True)
  self.button(x+w-160,y+156,"Толығырақ",142)
 def field(self,x,y,label,value="",width=420):
  self.txt(x,y,label,16,INK,True); self.rect(x,y+15,width,51,"#FFFFFF",10,"#A7C2AC")
  if value:self.txt(x+15,y+48,value,17,MUTED)
 def final(self):
  return '<svg xmlns="http://www.w3.org/2000/svg" width="1440" height="900" viewBox="0 0 1440 900">'+''.join(self.parts)+'</svg>'

for no,title in enumerate(SCREENS):
 c=Canvas();c.base(title,NAV[{0:0,1:1,2:2,3:1,4:3,5:3,6:4,7:5}[no]])
 if no==0:
  c.rect(320,120,1070,320,"#E5F2E5",24)
  c.txt(358,176,"FOODSHARE  /  ТАҒАМДЫ САҚТАЙЫҚ",16,GREEN,True)
  c.txt(358,242,"Артық тағам —",42,INK,True);c.txt(358,298,"жаңа мүмкіндік",42,INK,True)
  c.txt(358,349,"Кафе мен мейрамханалардағы тағамды ысырап етпейік.",20,MUTED)
  c.button(358,371,"Тағамдарды көру",207);c.button(580,371,"Ұсыныс жариялау",227,False)
  c.txt(320,495,"Бүгінгі ұсыныстар",26,INK,True)
  for i in range(3):c.item(320+i*360,520,ITEMS[i],344)
 elif no==1:
  c.field(320,130,"Іздеу","Тағамды немесе мекемені іздеу",720)
  c.button(1060,145,"Барлығы",140,False);c.button(1215,145,"Тегін",140,False)
  for i,item in enumerate(ITEMS):c.item(320+(i%3)*360,240+(i//3)*260,item,344)
 elif no in (2,4):
  c.rect(320,125,1070,700,"#FFFFFF",22,LINE)
  c.txt(355,180,"Ұсыныс мәліметтері" if no==2 else "Жарияланымды өзгерту",24,INK,True)
  vals=["" if no==2 else "Нан себеті","" if no==2 else "Green Bakery","","" if no==2 else "0","" if no==2 else "4","" if no==2 else "20:00–21:00"]
  for j,(field,value) in enumerate(zip(["Тағам атауы","Мекеме","Мекенжай","Бағасы, ₸","Саны","Алып кету уақыты"],vals)):
   c.field(355+(j%2)*505,220+(j//2)*120,field,value,455)
  c.field(355,590,"Сипаттама","Тағам күйі және алу шарты",960)
  c.button(355,725,"Сақтау",190);c.button(560,725,"Бас тарту",200,False)
 elif no==3:
  c.rect(320,120,1070,615,"#FFFFFF",22,LINE)
  c.rect(355,160,320,320,MINT,20);c.txt(453,340,"🥐",100)
  c.txt(720,205,"Нан себеті",34,INK,True)
  for i,s in enumerate(["Мекеме: Green Bakery","Бағасы: Тегін","Саны: 4","Алып кету: 20:00–21:00","Мәртебе: Белсенді"]):c.txt(720,257+i*56,s,20,MUTED)
  c.button(720,580,"Брондау",190);c.button(930,580,"♡ Таңдаулыға",203,False)
 elif no==5:
  c.button(1140,126,"+ Тағам қосу",236)
  for i,item in enumerate(ITEMS[:3]):
   y=215+i*190;c.rect(320,y,1070,166,"#FFFFFF",18,LINE)
   c.txt(360,y+45,item[0],23,INK,True);c.txt(360,y+86,item[1]+"  •  Белсенді",17,MUTED)
   c.button(960,y+50,"Өңдеу",140);c.button(1120,y+50,"Жою",145,False)
 elif no==6:
  c.txt(320,150,"Сақталған ұсыныстар",23,INK,True)
  for i,item in enumerate([ITEMS[0],ITEMS[2],ITEMS[3]]):c.item(320+i*360,200,item,344)
  c.txt(320,505,"♡  Ұнаған тағамдарды осы жерден табасыз",20,MUTED)
 elif no==7:
  c.rect(320,130,1070,660,"#FFFFFF",22,LINE)
  c.txt(365,195,"◯  FoodShare Demo",26,INK,True)
  c.txt(365,270,"Тіл",23,INK,True)
  for i,s in enumerate(["Қазақша","Русский","English"]):c.button(365+i*230,295,s,210,i==0)
  c.txt(365,425,"Қолжетімділік",23,INK,True)
  c.button(365,462,"A+ Үлкен мәтін",240,False);c.button(620,462,"◐ Жоғары контраст",270,False)
  c.txt(365,608,"Байланыс: hello@foodshare.example",18,MUTED)
  c.txt(365,665,"Демонстрациялық нұсқа • Нақты деректер сақталмайды",17,MUTED)
 (ROOT / f"{no+1:02d}_{['home','catalog','add','details','edit','mine','favorites','profile'][no]}.svg").write_text(c.final(),encoding="utf-8")
print("Generated",len(SCREENS),"SVG layouts in",ROOT)
