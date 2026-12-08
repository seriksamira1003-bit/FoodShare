"""Kazakh Word addendum for admin, moderator, password and AI functionality."""
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT=Path(__file__).resolve().parent
doc=Document()
sec=doc.sections[0]
sec.page_width=Cm(21);sec.page_height=Cm(29.7)
sec.top_margin=Cm(1.7);sec.bottom_margin=Cm(1.7)
sec.left_margin=Cm(2.3);sec.right_margin=Cm(1.7)
for name in ("Normal","Title","Heading 1"):
    style=doc.styles[name]
    style.font.name="Times New Roman"
    style.font.color.rgb=RGBColor(0,0,0)
doc.styles["Normal"].font.size=Pt(12)
doc.styles["Normal"].paragraph_format.space_after=Pt(6)
doc.styles["Normal"].paragraph_format.line_spacing=1.25
doc.styles["Title"].font.size=Pt(18)
doc.styles["Heading 1"].font.size=Pt(14)
doc.styles["Heading 1"].paragraph_format.space_before=Pt(8)


def paragraph(text,align=WD_ALIGN_PARAGRAPH.JUSTIFY):
    p=doc.add_paragraph(text)
    p.alignment=align
    return p


def heading(text):doc.add_heading(text,1)


def screenshot(file,caption):
    p=doc.add_paragraph()
    p.alignment=WD_ALIGN_PARAGRAPH.CENTER
    p.add_run().add_picture(str(ROOT/"screenshots"/file),width=Cm(13.9))
    p=paragraph(caption,WD_ALIGN_PARAGRAPH.CENTER)
    p.paragraph_format.space_after=Pt(8)
    for run in p.runs:run.font.size=Pt(10)


title=doc.add_paragraph(style="Title")
title.alignment=WD_ALIGN_PARAGRAPH.CENTER
title.add_run("FoodShare қосымшасындағы әкімші рөлдері және ИИ-көмекші")
bdr=OxmlElement("w:pBdr")
edge=OxmlElement("w:bottom");edge.set(qn("w:val"),"nil")
bdr.append(edge)
title._p.get_or_add_pPr().append(bdr)
paragraph("Қосымша техникалық есеп  |  2026 жыл",WD_ALIGN_PARAGRAPH.CENTER)
paragraph("Орындаған: _____________________     Тобы: _____________________",WD_ALIGN_PARAGRAPH.LEFT)

heading("1 Жұмыстың мақсаты")
paragraph("FoodShare қосымшасының бұрынғы 14 экраны мен SQLite дерекқоры сақталды. Қосымшада төрт жаңа экран іске асырылды: бастапқы суперадминді құру, пайдаланушыларды басқару, модерация және OpenAI ИИ-көмекшісі. Экрандардың жалпы саны 18-ге жетті. Жасыл-крем түс схемасы, тағам фотосуреттері, үш тіл мен қолжетімділік баптаулары өзгерген жоқ.")
heading("2 Рөлдер және рұқсаттар")
for text in (
    "Тұтынушы: каталогты іздейді, таңдаулыларды басқарады және тағам брондайды.",
    "Мекеме: ұсыныстар жариялайды, өзгертіп/жабады және берілген тапсырыстарды белгілейді.",
    "Модератор: жарияланымдарды жасырады немесе каталогқа қайта шығарады; басқа пайдаланушылардың рөлдерін өзгерте алмайды.",
    "Суперадмин: модератор тағайындайды немесе құқықтарын алады, пайдаланушыларды бұғаттайды және ұсыныстарды тексереді немесе жояды.",
):paragraph("• "+text)
paragraph("Суперадмин тіркелгісі бағдарламаның өзінде қауіпсіз құпиясөзбен тек бір рет жасалады. Кодта дайын әкімші құпиясөзі жоқ. Сол жақ төменгі бұрышта кірген пайдаланушының аты мен рөлі көрсетіледі.")
heading("3 Құпиясөзді қорғау")
paragraph("Жаңа тіркелген аккаунттың құпиясөзі 10–64 таңбадан тұрады және бас әріп, кіші әріп, цифр мен арнайы белгіні қамтуы тиіс. Генератор secrets кітапханасын пайдаланып 18 таңбалық кездейсоқ құпиясөз жасайды. Бұрын тіркелген адамдардың құпиясөздері өзгертілмейді. Құпиясөздің хэші бұрынғыдай PBKDF2-SHA256 арқылы SQLite файлында сақталады.")
heading("4 Дерекқордың жаңартылуы")
paragraph("Бұрынғы users және listings кестелеріне қосымша өрістер жоймай қосылады: is_blocked, is_hidden және moderation_note. staff_roles жаңа кестесі модератор мен суперадминді негізгі пайдаланушы жазбасымен байланыстырады. SQL сұрауларында рұқсаттар әр әрекетте қайта тексеріледі; бұғатталған аккаунт кіре алмайды, жасырылған ұсыныс каталогта шықпайды.")
doc.add_page_break()

heading("5 Алғашқы әкімшіні құру және OpenAI кілтін енгізу")
screenshot("10_admin_setup.png","Сурет 1. Суперадминді бір рет тіркеу және құпиясөз генераторы.")
screenshot("11_ai_setup.png","Сурет 2. OpenAI API кілтін енгізуге арналған ИИ-көмекші экраны.")
doc.add_page_break()

heading("6 Модерация мен тіркелгілерді басқару")
screenshot("12_users.png","Сурет 3. Суперадминнің пайдаланушылар мен рөлдерді басқару беті.")
screenshot("13_moderation.png","Сурет 4. Ұсыныстарды жасыру, қалпына келтіру және өшіру экраны.")
doc.add_page_break()

heading("7 ИИ-көмекшінің жұмыс тәртібі")
paragraph("OpenAI Responses API қосылымы ai_assistant.py файлында жүзеге асырылған. Суперадмин өзінің OpenAI Platform есептік жазбасынан API кілтін алып, қолданбадағы жасырын өріске енгізеді. Кілт Windows жүйесінің құпиясөз қоймасында keyring арқылы сақталады; SQLite, Word және ZIP архивіне жазылмайды. Қойма қолжетімсіз болса, кілт тек ағымдағы бағдарлама сеансында сақталады.")
paragraph("Пайдаланушы сұрағы шектеулі хабарлама тарихымен OpenAI API қызметіне жіберіледі. Жауап бағдарлама терезесінде көрсетіледі; негізгі интерфейс желі сұрауын күткенде тоқтап қалмауы үшін QThread қолданылады. ИИ нақты SQLite деректерін өздігінен көрмейді және брондау әрекетін орындамайды. OpenAI API пайдалануы ақылы болуы мүмкін.")
heading("8 Тексеру нәтижелері және шектеулер")
paragraph("Unit test құралымен 13 автоматтандырылған тексеру сәтті орындалды: рөлге байланысты рұқсаттар, бұғаттау, модерация, құпиясөз генерациясы, ескі SQLite базасын көшіру, брондау мен қорды тексеру, үш тілдегі 18 экран, кілтті жүйелік сақтау және OpenAI API сұрауын модельдеу. Бұл соңғы екі сынақ шынайы төлемді қолданбай орындалды.")
paragraph("Маңызды шектеу: нақты OpenAI сұрауын студент өз компьютерінде жеке API кілті мен интернет бар кезде тексеруі қажет. Жұмыс істейтін серверлік веб-сайт, онлайн төлем және барлық компьютерлерге ортақ дерекқор бұл нұсқада жоқ. Жобаның бағдарламалық бөлігі жергілікті PySide6 және SQLite қосымшасы болып қалады.")
heading("Қорытынды")
paragraph("FoodShare нұсқасына суперадмин, модератор, ИИ-көмекші, қауіпсіз құпиясөз генераторы және сол жақ төмендегі пайдаланушы панелі қосылды. Бұрынғы фотокаталог пен деректер сақталды. Енгізілген өзгерістер автоматтандырылған тесттермен және экран суреттерімен расталды.")

output=ROOT/"FoodShare_admin_ai_esep.docx"
doc.save(output)
print(output)
