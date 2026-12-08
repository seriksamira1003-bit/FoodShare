"""Бесінші кезеңнің қазақ тіліндегі Word есебін құру."""
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor


ROOT = Path(__file__).resolve().parent
doc = Document()
section = doc.sections[0]
section.page_width, section.page_height = Cm(21), Cm(29.7)
section.top_margin, section.bottom_margin = Cm(1.8), Cm(1.8)
section.left_margin, section.right_margin = Cm(2.2), Cm(1.8)
section.header_distance, section.footer_distance = Cm(0.8), Cm(0.8)
for name in ('Normal', 'Title', 'Heading 1', 'Heading 2', 'Caption'):
    style = doc.styles[name]
    style.font.name = 'Times New Roman'
    fonts = style._element.get_or_add_rPr().find(qn('w:rFonts'))
    for attribute in ('asciiTheme', 'hAnsiTheme', 'eastAsiaTheme', 'cstheme'):
        fonts.attrib.pop(qn('w:' + attribute), None)
    for attribute in ('ascii', 'hAnsi', 'eastAsia', 'cs'):
        fonts.set(qn('w:' + attribute), 'Times New Roman')
    style.font.color.rgb = RGBColor(0, 0, 0)
    style.paragraph_format.space_after = Pt(6)
doc.styles['Normal'].font.size = Pt(12)
doc.styles['Normal'].paragraph_format.line_spacing = 1.12
doc.styles['Title'].font.size = Pt(19)
doc.styles['Title'].font.bold = True
doc.styles['Heading 1'].font.size = Pt(15)
doc.styles['Heading 1'].paragraph_format.space_before = Pt(8)
doc.styles['Heading 2'].font.size = Pt(12)
doc.styles['Heading 2'].font.bold = True
doc.styles['Caption'].font.size = Pt(10)
doc.styles['Caption'].font.italic = True
doc.styles['Caption'].font.bold = False
for style_name in ('Normal', 'Title', 'Heading 1', 'Heading 2', 'Caption'):
    lang = OxmlElement('w:lang'); lang.set(qn('w:val'), 'kk-KZ')
    doc.styles[style_name]._element.get_or_add_rPr().append(lang)


def paragraph(text, *, align=WD_ALIGN_PARAGRAPH.JUSTIFY):
    p = doc.add_paragraph(text)
    p.alignment = align
    return p


def heading(text):
    doc.add_heading(text, level=1)


def subheading(text):
    doc.add_heading(text, level=2)


def page(title):
    doc.add_page_break()
    heading(title)


def table(headers, rows, widths):
    tab = doc.add_table(rows=1, cols=len(headers))
    tab.alignment = WD_TABLE_ALIGNMENT.CENTER
    tab.autofit = False
    for col, width in zip(tab.columns, widths):
        col.width = Cm(width)
    for cell, text in zip(tab.rows[0].cells, headers):
        cell.text = text
        shading = OxmlElement('w:shd'); shading.set(qn('w:fill'), 'EEF2EF')
        cell._tc.get_or_add_tcPr().append(shading)
        for run in cell.paragraphs[0].runs:
            run.bold = True
    repeat = OxmlElement('w:tblHeader')
    tab.rows[0]._tr.get_or_add_trPr().append(repeat)
    for values in rows:
        for cell, text in zip(tab.add_row().cells, values):
            cell.text = text
    for row in tab.rows:
        row._tr.get_or_add_trPr().append(OxmlElement('w:cantSplit'))
        for cell, width in zip(row.cells, widths):
            cell.width = Cm(width)
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            tcpr = cell._tc.get_or_add_tcPr()
            margins = OxmlElement('w:tcMar')
            for side in ('top', 'left', 'bottom', 'right'):
                item = OxmlElement('w:' + side)
                item.set(qn('w:w'), '75'); item.set(qn('w:type'), 'dxa')
                margins.append(item)
            tcpr.append(margins)
            borders = OxmlElement('w:tcBorders')
            for side in ('top', 'left', 'bottom', 'right'):
                edge = OxmlElement('w:' + side)
                edge.set(qn('w:val'), 'single'); edge.set(qn('w:sz'), '5')
                edge.set(qn('w:color'), 'C8D2CB'); borders.append(edge)
            tcpr.append(borders)
            for p in cell.paragraphs:
                p.paragraph_format.space_after = Pt(2)
                p.paragraph_format.line_spacing = 1.0
                for run in p.runs:
                    run.font.name = 'Times New Roman'; run.font.size = Pt(10.5)
    doc.add_paragraph().paragraph_format.space_after = Pt(0)
    return tab


def screenshot(name, caption, width=16.5):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(str(ROOT / 'screenshots' / name), width=Cm(width))
    p = doc.add_paragraph(caption, style='Caption')
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER


footer = section.footer.paragraphs[0]
footer.alignment = WD_ALIGN_PARAGRAPH.RIGHT
footer.add_run('FoodShare • 5-кезең    |    ')
field = OxmlElement('w:fldSimple'); field.set(qn('w:instr'), 'PAGE')
footer._p.append(field)
for run in footer.runs:
    run.font.name = 'Times New Roman'; run.font.size = Pt(9)

title = doc.add_paragraph('FoodShare десктоп қосымшасын кеңейту', style='Title')
title.alignment = WD_ALIGN_PARAGRAPH.CENTER
border = OxmlElement('w:pBdr')
bottom = OxmlElement('w:bottom'); bottom.set(qn('w:val'), 'nil')
border.append(bottom); title._p.get_or_add_pPr().append(border)
paragraph('Бесінші кезең бойынша техникалық есеп', align=WD_ALIGN_PARAGRAPH.CENTER)
paragraph('Орындаған: Самира   •   15 қараша 2026 жыл', align=WD_ALIGN_PARAGRAPH.CENTER)
heading('1 Жобаның мақсаты және осы кезеңнің көлемі')
paragraph('FoodShare — кафелер мен мейрамханалардың күн соңында қалған, тұтынуға жарамды тағамын жеңілдікпен немесе тегін ұсынуына арналған десктоп қосымшасы. Тұтынушы ұсынысты таңдап, брондайды; мекеме тапсырысты тексеріп, тағамды береді. Жобаның мақсаты — тағам ысырабының азаюына және қолжетімді ұсыныстарды табуға көмектесу.')
paragraph('Қолданба Python және PySide6 арқылы жасалып, деректер жергілікті SQLite базасында сақталады. Бұл браузерде ашылатын сайт емес. Жасыл-крем дизайн, тағам фотокарточкалары, қазақша негізгі интерфейс және орысша/ағылшынша нұсқалар сақталды.')
screenshot('phase5_home_kk.png', 'Сурет 1. Жаңартылған басты бет. Мекемелер мен ұсыныстар — белгіленген оқу мысалдары.')
paragraph('Бұл кезеңде профиль мен құпиясөзді өңдеу, аккаунтты жою, QR арқылы беру, тағам құрамы мен жарамдылығы, аналитика, пікірлер, анықтамалық және жергілікті қолдау қосылды. Пайдаланушының шешімі бойынша SMS пен хабарландыру жүйесі енгізілген жоқ.')

page('2 Модульдік құрылым және дерекқор')
paragraph('Бұрын бір файлда жиналған интерфейс пен дерекқор логикасы мүмкіндіктер бойынша модульдерге бөлінді. Қайталанатын батырма, аударма немесе тексеру коды ортақ модульден импортталады. Осылайша бір экранды өзгерту үшін бүкіл қолданбаны қайта жазу қажет емес.')
table(('Модуль', 'Жауапкершілігі'), (
    ('main.py, app.py', 'Іске қосу; негізгі терезеге қысқа кіріс нүктесі.'),
    ('ui/window.py, widgets.py, theme.py', 'Навигация, рөл панелі, ортақ виджеттер және түс стилі.'),
    ('ui/catalog.py, listing_editor.py, listings.py', 'Каталог, карточкалар, ұсыныс қосу және өңдеу.'),
    ('ui/authentication.py, profile.py', 'Кіру, тіркелу, профиль, құпиясөз және аккаунтты жою.'),
    ('ui/orders.py, qr_pickup.py', 'Брондау, QR билеті, кодты тексеру және тағам беру.'),
    ('ui/analytics.py, charts.py, reviews.py', 'Статистика, Qt диаграммалары және пікірлер.'),
    ('ui/help_center.py, support.py', 'Іздеуі бар анықтамалық және қолдау диалогтары.'),
    ('ui/administration.py, assistant.py', 'Модерация, рөлдер және бұрынғы қосымша ИИ чаты.'),
    ('database.py, storage/', 'SQL: accounts, listings, reservations, favorites, admin, analytics, reviews, support; миграция және қосылым.'),
    ('languages/kk.py, ru.py, en.py', 'Әр тілге жеке мәтіндер, қателер және 12 сұрақ-жауап.'),
    ('localization.py, security.py', 'Аударма маршрутизаторы, құпиясөз тексеруі және генератор.'),
    ('services/qr_service.py, tests/', 'QR жасау/оқу және автоматтандырылған тексерулер.'),
), (7.1, 9.9))
subheading('Тілдер мен экрандар')
paragraph('Қосымшада 29 маршрут бар; кейбірі рөлге немесе таңдалған жазбаға тәуелді. Үш тілдің әрқайсысында 288 интерфейс мәтіні, 62 қате аудармасы және 12 анықтамалық жауабы бар. Тіл ауыстырғанда батырмалар мен күнтізбе интерфейсі жаңарады; пайдаланушы енгізген тағам атауы автоматты аударылмайды.')
subheading('Дерекқордың бесінші нұсқасы')
paragraph('users кестесіне phone және is_deleted; listings кестесіне ingredients, allergens, storage_conditions, expires_at; reservations кестесіне pickup_token, баға көшірмелері және completed_at өрістері қосылады. reviews, support_tickets және support_messages жаңа кестелері енгізілді. Бұрынғы users, listings, reservations, favorites, app_meta және staff_roles сақталады.')
paragraph('Миграция ескі базаны өзгертудің алдында backups бумасына резервтік көшірме жасайды. schema_version=5 белгісі қайталанған көшірме жасауды болдырмайды. Бұрын белгісіз болған жарамдылық мерзімі ойдан толтырылмайды.')

page('3 Жеке кабинет, рөлдер және құпиясөз')
paragraph('Профильден аты-жөнді, email, мекеме атауын және қосымша байланыс телефонын өзгертуге болады. Email мен құпиясөзді ауыстыру кезінде ағымдағы құпиясөз тексеріледі. Телефон расталмайды: ол тек байланыс дерегі, SMS немесе хабарландыру жіберілмейді. Пайдаланушы рөлді профиль арқылы өзі өзгерте алмайды.')
screenshot('phase5_password_kk.png', 'Сурет 2. Құпиясөзді өзгерту, талаптар, генератор және көрсету/жасыру батырмасы.', width=15.6)
paragraph('Жаңа құпиясөз 10–64 таңбадан тұрып, бас және кіші әріп, цифр және ! @ # $ % & * ? белгілерінің кемінде бірін қамтиды. secrets генераторы 18 таңбалық кездейсоқ нұсқа жасайды. Базада ашық құпиясөз емес, salt және PBKDF2-SHA256 хэші сақталады.')
table(('Рөл', 'Негізгі рұқсаттар'), (
    ('Тұтынушы', 'Брондау, QR билеті, өз статистикасы, алынған тағамға пікір.'),
    ('Мекеме', 'Өз ұсыныстары, өз тапсырыстары, QR тексеруі, өз статистикасы.'),
    ('Модератор', 'Ұсыныстар мен пікірлерді тексеру, қолдау өтініштеріне жауап.'),
    ('Суперадмин', 'Пайдаланушыларды басқару, рөлдер, модерация, жалпы статистика.'),
), (3.6, 13.4))
paragraph('Аккаунтты жою үшін құпиясөз және саналы растау қажет. Жеке профиль анонимделіп, белсенді брондаулар тоқтайды; орындалған тапсырыстардың сандық тарихы сақталады. Бұрынғы резервтік көшірмелер мен uploads ішіндегі сурет файлдары автоматты өшпейді. Соңғы белсенді суперадминді жоюға болмайды.')

page('4 Тағам туралы мәлімет және QR арқылы беру')
paragraph('Мекеме ұсыныс пішінінде құрамды, аллергендерді, сақтау шарттарын және жарамдылық мерзімін енгізеді. Жарамдылық мерзімі алып кету уақытының соңынан ерте болмауы тиіс. Уақыты өткен тағам каталогтан алынып, брондауға және беруге жіберілмейді. Бос аллерген өрісі аллерген жоқ дегенді білдірмейді; мәліметті мекемеден нақтылау қажет.')
paragraph('QR сценарийі: 1) тұтынушы брондайды; 2) PNG билетін сақтайды немесе кодты көшіреді; 3) сол ұсыныстың иесі — мекеме аккаунтына кіреді; 4) кодты енгізеді немесе суретті оқиды; 5) тексерілген тапсырыстың берілгенін растайды.')
screenshot('phase5_qr_kk.png', 'Сурет 3. Уақытша оқу дерекқорындағы QR билеті. Суреттегі код нақты тапсырысқа жатпайды.')
paragraph('QR ішінде email, телефон немесе аты-жөн жоқ: криптографиялық кездейсоқ мәнге негізделген құпия токен қолданылады. Кодты тапсырысты беретін мекеме қызметкеріне ғана көрсетіңіз. Код алдымен тексеріледі, ал беру сәтінде рұқсат, мәртебе және уақыт қайта тексеріледі.')
paragraph('Бір тапсырыс бір рет қана беріледі. Басқа мекеменің, тоқтатылған, мерзімі өткен немесе өзгертілген коды қабылданбайды. QR жасау үшін qrcode, ал суреттен оқу үшін Pillow және zxing-cpp қолданылады. Камерадан тікелей сканерлеу бұл нұсқаға кірмейді.')

page('5 Статистика, аналитика және пікірлер')
paragraph('Тұтынушы жеке нәтижелерін, мекеме өзінің ұсыныстары бойынша нәтижелерін, суперадмин жалпы нәтижені көреді. Кезең ұзақтығы таңдалады. Оқу мысалдары әдепкіде есепке кірмейді; оларды қосуға арналған белгі бөлек көрсетілген. Модераторға жалпы қаржылық статистика ашылмайды.')
screenshot('phase5_analytics_kk.png', 'Сурет 4. Тесттік 7 тапсырыс пен 10 порциядан алынған диаграмма. Бұл нақты сатылым есебі емес.')
paragraph('Күндер бойынша сызықтық және санаттар бойынша жолақ диаграммасы Qt QPainter арқылы салынады. Диаграмма мәндері жеке кестеде де қолжетімді: мәліметті тек түс пен суретке қарап түсіну міндетті емес.')
paragraph('Берілген порциялар — аяқталған тапсырыстардағы порция сандарының қосындысы. Үнем = max(0, бастапқы баға − брондау бағасы) × порция саны. Бағалар брондау сәтінде көшіріледі, сондықтан мекеме кейін бағаны өзгертсе, бұрынғы есеп өзгермейді. Ескі тапсырыстардың бағасы немесе нақты орындалу күні белгісіз болса, шамамен қалпына келтірілгені көрсетіледі.')
paragraph('Пікір тек тағамы берілген жеке брондауға жазылады. Бір брондауға бір пікір және 1–5 баға беріледі. Мекеме рейтингі көрінетін пікірлерден есептеледі; модератор жасырған пікір орташа мәнге кірмейді. Тапсырыс сомалары банк төлемін растамайды: онлайн төлем қосылмаған.')

page('6 Анықтамалық және қолдау қызметі')
paragraph('Анықтамалықта 12 сұрақ пен жауап қазақша, орысша және ағылшынша сақталған. Іздеу таңдалған тілдегі сұрақ пен жауап мәтінін сүзеді. Бұл бөлім интернетсіз және OpenAI кілтінсіз жұмыс істейді.')
paragraph('Қолдау бетінде тақырып пен хабарлама арқылы өтініш ашылады. Пайдаланушы өз өтініштерін, ал модератор мен суперадмин барлық өтініштерді қарайды. Диалогта автор, рөл және уақыт бар; жауап жазу, жабу және қайта ашу әрекеттері сақталады.')
screenshot('phase5_support_kk.png', 'Сурет 5. Бір жергілікті базадағы оқу диалогы: тұтынушы сұрағы және суперадмин жауабы.')
paragraph('Қолдау — сыртқы операторға хат жіберу қызметі емес. Хабарламалар осы компьютердегі SQLite ішінде қалады. Қорғау кезінде тұтынушыдан шығып, модератор не суперадмин аккаунтына кіріп жауап беруге, кейін тұтынушы болып сол жауапты ашуға болады. Өзге пайдаланушыға бөтен өтініш көрсетілмейді.')
paragraph('Бұрынғы OpenAI чаты қосымша мүмкіндік ретінде сақталды. Ол үшін интернет пен қолжетімді API балансы қажет болуы мүмкін; бұл кезеңде ақылы сұрау тексерілмеді. Кілт жүйелік құпиясөз қоймасында, ол қолжетімсіз болса тек сеанс жадында сақталады; SQLite мен архивке жазылмайды.')

page('7 Іске қосу, жаңарту және көрсету тәртібі')
subheading('Windows жүйесінде іске қосу')
paragraph('Компьютерде Python 3.10 немесе одан жаңа 64 биттік нұсқасы болуы керек. ZIP архивін толық шығарып, ішіндегі FoodShare бумасын ашыңыз. install_windows.bat файлын бір рет іске қосыңыз: ол .venv ортасын жасап, requirements.txt тәуелділіктерін орнатады. Кейін start_windows.bat файлы арқылы қосымшаны ашыңыз. Алғашқы орнатуға интернет керек; негізгі жұмыс жергілікті орындалады.')
subheading('Ескі деректерді жоғалтпай жаңарту')
for text in (
    '1. FoodShare мен DB Browser for SQLite терезелерін жабыңыз. Ескі FoodShare бумасын тұтас бөлек жерге көшіріп сақтаңыз.',
    '2. Жаңа ZIP архивін бөлек бумаға шығарыңыз. Ескі нұсқаны үстінен жаппай ауыстырмаңыз.',
    '3. Ескі foodshare.db файлын және бар болса uploads бумасын жаңа FoodShare ішіне көшіріңіз. Жабылғаннан кейін -wal немесе -shm файлдары қалса, оларды да базамен бірге көшіріңіз.',
    '4. Жаңа қолданбаны іске қосыңыз. Ол резервтік көшірме жасап, кестелерді жаңартады. Бұрынғы аккаунтпен кіруге болады.',
):
    paragraph(text)
paragraph('Архивте дайын foodshare.db жоқ: бұл нақты пайдаланушы базасын үстінен жазуды болдырмайды. Ескі база көшірілмесе, алғашқы іске қосуда жаңа база және 10 белгіленген оқу ұсынысы жасалады. Жұмыс базасын немесе резервтік көшірмелерді бөгде адамдарға бермеңіз.')
subheading('Қорғауда көрсетуге болатын сценарий')
table(('Қадам', 'Көрсетілетін нәтиже'), (
    ('1', 'Тұтынушы ретінде кіру, тіл мен қолжетімділік баптауларын ауыстыру.'),
    ('2', 'Профильді өңдеу; жаңа құпиясөз талаптары мен генераторды көрсету.'),
    ('3', 'Құрам, аллерген, жарамдылық мәліметін қарап, тағам брондау.'),
    ('4', 'QR сақтау; мекеме аккаунтымен кодты оқып, беруді растау.'),
    ('5', 'Тұтынушы аккаунтымен пікір жазу; рейтинг пен статистиканы көрсету.'),
    ('6', 'Анықтамалықтан жауап іздеу; қолдауға жазып, қызметкер ретінде жауап беру.'),
), (1.6, 15.4))
subheading('Базаны көру')
paragraph('DB Browser for SQLite ішінде foodshare.db файлын ашып, Browse Data қойындысына өтіңіз. Table тізімінен listings, reservations, reviews, support_tickets немесе support_messages таңдаңыз. Бұл — қолданба сақтаған жазбалар. Күнделікті әрекетті кестені қолмен өзгертпей, FoodShare интерфейсінен орындаған дұрыс.')

page('8 Тексеру нәтижесі және шектеулер')
paragraph('Linux жүйесінде Python 3.12.14 және PySide6 6.12.0 арқылы 47 автоматтандырылған тест сәтті өтті. Интерфейс offscreen режимінде тек сурет ретінде емес, батырмаларды басу және өрістерді толтыру сценарийлерімен тексерілді. Толық сипаттама TEST_RESULTS.txt ішінде берілген.')
table(('Тексеру тобы', 'Саны', 'Негізгі қамту'), (
    ('SQLite және бизнес логика', '30', 'Миграция, рөлдер, профиль, QR, мерзім, брондау бәсекесі, пікір, қолдау, аналитика.'),
    ('Локализация', '6', 'Үш тілдегі кілттер, параметрлер, қателер және анықтамалық.'),
    ('QR қызметі', '4', 'Жасау/оқу, қате сурет, бөтен мәтін, бірнеше код.'),
    ('PySide6 интерфейсі', '5', '29 маршрут; нақты енгізу, басу, QR, қолдау және шағын терезе сценарийлері.'),
    ('OpenAI модулі', '2', 'API клиенті мен жүйелік сақтау имитациясы; ақылы сұраусыз.'),
    ('Барлығы', '47', 'Барлығы сәтті өтті.'),
), (5.1, 1.3, 10.6))
paragraph('Бастапқы базаның бөлек көшірмесін жаңарту кезінде 4 пайдаланушы мен 10 ұсыныс сақталды. integrity_check нәтижесі — ok; сыртқы кілт қатесі жоқ. Оқу аккаунтымен кіру және резервтік көшірменің жасалуы тексерілді. Бастапқы файл өзгермеді. Жаңа 11 экран суреті көзбен қаралды, оның ішінде 990×650 өлшемдегі жоғары контраст режимі бар.')
subheading('Нұсқаның нақты шекарасы')
for text in (
    '• Windows орнатқыш командалары дайын, бірақ пайдаланушының жеке Windows компьютеріндегі іске қосу әлі тексерілмеген.',
    '• Бір компьютердің SQLite базасы қолданылады; бірнеше құрылғыға ортақ сервер және интернет арқылы синхрондау жоқ.',
    '• SMS, хабарландыру, онлайн төлем және камерадан QR оқу енгізілмеді. Қолдау сыртқы қызметке автоматты жіберілмейді.',
    '• Үлкен мәтін, контраст, пернетақтамен қолжетімді элементтер және диаграмма кестесі бар; толық экран оқу бағдарламасы аудиті жүргізілмеді.',
    '• Тағам құрамы мен мерзімін мекеме енгізеді; қосымша нақты сақтау жағдайын немесе тағам қауіпсіздігін тексере алмайды.',
    '• Бастапқы Figma материалдары сақталды. Осы кезеңде жаңа экрандар PySide6 ішінде жасалды; Figma файлы автоматты жаңартылған жоқ.',
):
    paragraph(text)
subheading('Қолданылған негізгі технологиялар')
paragraph('Python және sqlite3; PySide6 (Qt Widgets, QPainter, QThread); qrcode және Pillow; zxing-cpp; secrets; бұрынғы қосымша openai және keyring. Word есебі python-docx арқылы жасалды. Бағдарламаны іске қосуға есеп құру кітапханасы міндетті емес.')
paragraph('Ресми анықтамалар: doc.qt.io/qtforpython/ · docs.python.org/3/library/sqlite3.html · pypi.org/project/qrcode/ · github.com/zxing-cpp/zxing-cpp · python-docx.readthedocs.io', align=WD_ALIGN_PARAGRAPH.LEFT)

doc.core_properties.title = 'FoodShare десктоп қосымшасын кеңейту'
doc.core_properties.subject = 'Бесінші кезең: модульдер, QR, профиль, аналитика және қолдау'
doc.core_properties.author = 'Самира'
doc.core_properties.keywords = 'FoodShare, PySide6, SQLite, қазақша, десктоп'
output = ROOT / 'FoodShare_5_kezen_esep.docx'
doc.save(output)
print(output)
