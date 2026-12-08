"""Generate the Kazakh Word addendum describing FoodShare's photo-card update."""
from pathlib import Path

from docx import Document
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor


ROOT=Path(__file__).resolve().parent
DOC=Document()
section=DOC.sections[0]
section.page_width=Cm(21)
section.page_height=Cm(29.7)
section.top_margin=Cm(2.0)
section.bottom_margin=Cm(1.8)
section.left_margin=Cm(2.5)
section.right_margin=Cm(2.0)

for name in ("Normal","Title","Heading 1","Heading 2"):
    style=DOC.styles[name]
    style.font.name="Times New Roman"
    style.font.color.rgb=RGBColor(0,0,0)
DOC.styles["Normal"].font.size=Pt(12)
DOC.styles["Normal"].paragraph_format.space_after=Pt(6)
DOC.styles["Normal"].paragraph_format.line_spacing=1.3
DOC.styles["Title"].font.size=Pt(20)
DOC.styles["Title"].font.bold=True
DOC.styles["Heading 1"].font.size=Pt(15)
DOC.styles["Heading 1"].paragraph_format.space_before=Pt(10)
DOC.styles["Heading 1"].paragraph_format.space_after=Pt(7)


def p(text="", align=WD_ALIGN_PARAGRAPH.JUSTIFY):
    para=DOC.add_paragraph(text)
    para.alignment=align
    return para


def heading(text):
    DOC.add_heading(text,1)


def bullet(text):
    paragraph=DOC.add_paragraph(style="List Bullet")
    paragraph.add_run(text)
    paragraph.paragraph_format.space_after=Pt(6)
    return paragraph


def fill(cell, hex_value):
    properties=cell._tc.get_or_add_tcPr()
    item=OxmlElement("w:shd")
    item.set(qn("w:fill"),hex_value)
    properties.append(item)


def borders(cell):
    properties=cell._tc.get_or_add_tcPr()
    tag=OxmlElement("w:tcBorders")
    for side in ("top","left","bottom","right"):
        edge=OxmlElement("w:"+side)
        edge.set(qn("w:val"),"single")
        edge.set(qn("w:sz"),"5")
        edge.set(qn("w:color"),"D9D9D9")
        tag.append(edge)
    properties.append(tag)


def table(headers,rows):
    t=DOC.add_table(rows=1,cols=len(headers))
    t.autofit=True
    for i,item in enumerate(headers):
        t.rows[0].cells[i].text=item
    for line in rows:
        cells=t.add_row().cells
        for i,item in enumerate(line):
            cells[i].text=str(item)
    for row_index,row in enumerate(t.rows):
        for cell in row.cells:
            cell.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
            borders(cell)
            if row_index==0:fill(cell,"3F4A44")
            elif row_index%2==0:fill(cell,"F4F6F3")
            for paragraph in cell.paragraphs:
                paragraph.paragraph_format.space_after=Pt(2)
                paragraph.paragraph_format.space_before=Pt(2)
                for run in paragraph.runs:
                    run.font.size=Pt(10.5)
                    run.font.name="Times New Roman"
                    if row_index==0:
                        run.font.bold=True
                        run.font.color.rgb=RGBColor(255,255,255)
    return t


def picture(filename,description,width=14.6):
    image=ROOT/"screenshots"/filename
    paragraph=DOC.add_paragraph()
    paragraph.alignment=WD_ALIGN_PARAGRAPH.CENTER
    paragraph.add_run().add_picture(str(image),width=Cm(width))
    caption=p(description,WD_ALIGN_PARAGRAPH.CENTER)
    caption.paragraph_format.space_after=Pt(12)
    for run in caption.runs:
        run.font.size=Pt(10)


# Cover: consistent with the second-stage report, but shorter and more focused.
for _ in range(4):p("")
title=DOC.add_paragraph(style="Title")
title.alignment=WD_ALIGN_PARAGRAPH.CENTER
title.add_run("FOODSHARE")
# Override the built-in Word Title style's decorative bottom rule.
border_container=OxmlElement("w:pBdr")
bottom_border=OxmlElement("w:bottom")
bottom_border.set(qn("w:val"),"nil")
border_container.append(bottom_border)
title._p.get_or_add_pPr().append(border_container)
p("Фотосуретті карточкалар және үлгі деректер",WD_ALIGN_PARAGRAPH.CENTER)
p("Үшінші кезең бойынша толықтыру есебі",WD_ALIGN_PARAGRAPH.CENTER)
for _ in range(6):p("")
p("Пәні: Жүйелік талдау және шешім қабылдау теориясы",WD_ALIGN_PARAGRAPH.LEFT)
p("Орындаған: ______________________________________",WD_ALIGN_PARAGRAPH.LEFT)
p("Тобы: ___________________________________________",WD_ALIGN_PARAGRAPH.LEFT)
p("Тексерген: _______________________________________",WD_ALIGN_PARAGRAPH.LEFT)
for _ in range(5):p("")
p("2026 жыл",WD_ALIGN_PARAGRAPH.CENTER)
DOC.add_page_break()

heading("1 Жаңартудың мақсаты")
p("FoodShare қолданбасының екінші кезеңінде 14 экран, екі пайдаланушы рөлі және SQLite дерекқоры іске асырылды. Осы толықтырудың мақсаты — бос көрінген басты бет пен каталогты шынайы пайдаланушыға түсініктірек ету. Сондықтан тағамдарға фотосуретті карточкалар, айқын бағалар мен жеңілдік белгілері және мұғалімге көрсетілетін оқу деректері қосылды. Негізгі рөлдер, брондау логикасы және үш тілдегі интерфейс сақталды.")
heading("2 Интерфейстегі өзгерістер")
for line in (
    "Басты бетке жасыл-крем түсті үлкен фотобаннер және тағамдарды қарау батырмасы орналастырылды.",
    "Каталог карточкаларына тағам суреті, санаты, атауы, мекемесі, жаңа және бастапқы бағасы, жеңілдік пайызы, алып кету уақыты және қалған саны енгізілді.",
    "Толық ақпарат бетіне тағамның кең фотосуреті және ұсыныстың оқу мысалы екенін түсіндіретін белгі қосылды.",
    "Жариялау және өңдеу пішінінде мекемелер PNG, JPG немесе WebP фотосын 12 МБ көлеміне дейін таңдай алады.",
    "Қазақша, орысша және ағылшынша тілдер; мәтінді үлкейту, жоғары контраст және батырмалардың фокус белгілері жұмысын жалғастырады.",
):bullet(line)
heading("3 Фотосуреттер және деректерді дайындау")
p("Жобаға көркемделген алты тағам фотосуреті енгізілді: нан-тоқаш, салат пен жеміс, пицца мен паста, ыстық тағам, сэндвич пен бәліш және басты беттің баннері. Он оқу ұсынысында осы фотосуреттер санатқа сәйкес қайта қолданылады. Үлгілер ойдан шығарылғандықтан, олардың әр карточкасында «ҮЛГІ / ПРИМЕР / SAMPLE» белгісі көрсетіледі.")
table(["Мәлімет", "Нәтиже"],[
    ("Тағамның үлгі ұсыныстары", "10 жазба, 3 ойдан шығарылған мекеме"),
    ("Көрнекі фотосуреттер", "6 сурет, assets бумасында"),
    ("Пайдаланушы суреттері", "uploads бумасына көшіріледі"),
    ("Алғашқы іске қосу", "Бос SQLite базасына үлгілер бір рет қосылады"),
])
DOC.add_page_break()

heading("4 Жаңартылған экрандар")
picture("07_new_home_cards.png","Сурет 1. Фотобаннері және тағам карточкалары бар басты бет.")
picture("08_new_catalog_cards.png","Сурет 2. Іздеу және сүзгілері сақталған фотокаталог.")
DOC.add_page_break()

heading("5 SQLite дерекқорына енгізілген өзгерістер")
p("listings кестесіне image_path және is_sample өрістері қосылды. Біріншісі тағам суретіне қатысты қауіпсіз салыстырмалы жолды сақтайды, екіншісі оқу мысалын нақты ұсыныстан ажыратады. app_meta кестесі алғашқы үлгілердің бір рет қосылғанын белгілейді. Ескі база ашылғанда жетіспейтін өрістер ALTER TABLE арқылы қосылады; бұрынғы пайдаланушылар мен жарияланымдар жойылмайды.")
p("Үлгілердің алып кету мерзімі өтіп кетсе, брондауы жоқ үлгілер ғана келесі іске қосқанда жаңартылған уақытпен көрсетіледі. Нақты пайдаланушылардың ұсыныстары өзгермейді. Жарияланым фотосын таңдау кезінде қолданба файлдың кеңейтімін, өлшемін және оқылуын тексереді.")
heading("6 Сынақ және қорытынды")
p("Автоматты тестілеу нәтижесінде 9 сынақ сәтті өтті. Тексерулер тіркелу, рөлге қатысты рұқсаттар, іздеу, SQL-ға қауіпсіз енгізу, баға мен уақыт валидациясы, брондаулар, фотосуретті сақтау, оқу жазбаларының қайталанбауы және ескі базаның қауіпсіз жаңартылуын қамтиды. Қосымша барлық 14 экранмен үш тілде PySide6 арқылы көрсетілді. Басты бет, каталог және толық ақпарат экрандарының скриншоттары көзбен тексерілді.")
p("Шектеу: FoodShare әлі де жергілікті PySide6 десктоптық қосымшасы. SQLite деректері осы компьютерде сақталады; интернет арқылы ортақ сайт және төлем жүйесі іске асырылған жоқ. Бұл сипаттама оқу жобасының қазіргі жағдайын нақты көрсетеді.")
picture("09_new_details_photo.png","Сурет 3. Тағам туралы толық ақпарат және үлкен фотосурет.",13.1)

output=ROOT/"FoodShare_3_kezen_esep.docx"
DOC.save(output)
print(output)
