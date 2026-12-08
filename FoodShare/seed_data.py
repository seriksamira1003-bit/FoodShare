"""Fictional classroom examples with pictures, inserted once in a new database."""
import argparse
from datetime import datetime, timedelta
from pathlib import Path

from database import Database

SAMPLES = [
    ("Нан себеті", "Green Bakery", "bakery", 0, 750, 4, "bakery.png"),
    ("Көкөніс салаты", "Dala Cafe", "meal", 750, 1500, 6, "salad.png"),
    ("Пицца тілімдері", "Basil Pizza", "meal", 1100, 2300, 3, "italian.png"),
    ("Жеміс қорабы", "Dala Cafe", "produce", 0, 1250, 5, "salad.png"),
    ("Күріш пен тауық", "Dala Cafe", "meal", 950, 1900, 4, "bowl.png"),
    ("Сэндвич", "Green Bakery", "meal", 600, 1200, 8, "cafe.png"),
    ("Сорпа", "Dala Cafe", "meal", 500, 1100, 3, "bowl.png"),
    ("Тәтті тоқаш", "Green Bakery", "dessert", 300, 800, 9, "bakery.png"),
    ("Паста", "Basil Pizza", "meal", 1200, 2400, 2, "italian.png"),
    ("Шай мен бәліш", "Green Bakery", "dessert", 650, 1300, 5, "cafe.png"),
]

# Тек ойдан шығарылған оқу карточкаларына арналған құрам туралы мәліметтер.
SAMPLE_FOOD_INFO = {
    "Нан себеті": ("Бидай ұны, су, ашытқы, тұз", "Бидай және глютен"),
    "Көкөніс салаты": ("Қызанақ, қияр, салат жапырағы, зәйтүн майы, күнжіт", "Күнжіт"),
    "Пицца тілімдері": ("Бидай ұны, қызанақ тұздығы, ірімшік, көкөністер", "Бидай, глютен, сүт"),
    "Жеміс қорабы": ("Алма, алмұрт, банан", "Қаптамадағы ақпаратты мекемеден нақтылау қажет"),
    "Күріш пен тауық": ("Күріш, тауық еті, сәбіз, дәмдеуіштер", "Тұздықтың құрамын мекемеден нақтылау қажет"),
    "Сэндвич": ("Бидай наны, ірімшік, қызанақ, салат жапырағы", "Бидай, глютен, сүт"),
    "Сорпа": ("Картоп, сәбіз, пияз, балдыркөк, көкөніс сорпасы", "Балдыркөк"),
    "Тәтті тоқаш": ("Бидай ұны, сүт, жұмыртқа, қант, сары май", "Бидай, глютен, сүт, жұмыртқа"),
    "Паста": ("Бидай макароны, қызанақ тұздығы, ірімшік", "Бидай, глютен, сүт"),
    "Шай мен бәліш": ("Шай, бидай ұны, жұмыртқа, сүт, қант", "Бидай, глютен, сүт, жұмыртқа"),
}


def sample_food_info(title):
    ingredients, allergens = SAMPLE_FOOD_INFO.get(title, ("", ""))
    return {
        "ingredients": ingredients,
        "allergens": allergens,
        "storage_conditions": "Оқу үлгісі. Нақты сақтау шарттарын тағамды беретін мекеме көрсетеді.",
    }


def populate_database(db: Database) -> int:
    """Add only absent fictional listings; leave all real user records unchanged."""
    accounts={}
    for index,name in enumerate(("Green Bakery","Dala Cafe","Basil Pizza")):
        email=f"sample{index+1}@foodshare.example"
        row=db.connection.execute("SELECT id FROM users WHERE email=?",(email,)).fetchone()
        account=db.user(row["id"]) if row else None
        if not account:
            account=db.register(name,email,"SampleFood123!","restaurant",name)
        accounts[name]=account
    if not db.connection.execute("SELECT 1 FROM users WHERE email=?",("student@foodshare.example",)).fetchone():
        db.register("Студент","student@foodshare.example","SampleFood123!","customer")
    created=0
    start=datetime.now()-timedelta(minutes=15)
    for i,(title,restaurant,category,price,original,quantity,photo) in enumerate(SAMPLES):
        owner=accounts[restaurant]
        existing={x["title"] for x in db.my_listings(owner["id"])}
        if title in existing:continue
        db.create_listing(owner["id"],{
            "title":title,"description":"Оқу жобасына арналған мысал. Бұл нақты мекеме ұсынысы емес.",
            "category":category,"price":price,"original_price":original,"quantity":quantity,
            "image_path":"assets/"+photo,
            "address":"Астана, үлгі мекенжайы, 10",
            "pickup_start":(start+timedelta(minutes=i)).isoformat(timespec="seconds"),
            "pickup_end":(start+timedelta(hours=3,minutes=i*5)).isoformat(timespec="seconds"),
            "expires_at":(start+timedelta(hours=4,minutes=i*5)).isoformat(timespec="seconds"),
            **sample_food_info(title),
        },is_sample=True)
        created+=1
    return created


def prepare_first_launch(db: Database) -> int:
    """Seed a never-before-used database exactly once; do not duplicate on restart."""
    if db.get_meta("classroom_examples_initialized") is not None:
        refresh_sample_times(db)
        return 0
    count=db.connection.execute("SELECT COUNT(*) FROM listings").fetchone()[0]
    created=populate_database(db) if count==0 else 0
    db.set_meta("classroom_examples_initialized","1")
    return created


def refresh_sample_times(db: Database):
    """Keep *unreserved* teaching examples visible for later classroom sessions."""
    start=datetime.now()-timedelta(minutes=15)
    expired=db.connection.execute("""SELECT id FROM listings WHERE is_sample=1
        AND status='active' AND pickup_end<? AND NOT EXISTS
        (SELECT 1 FROM reservations WHERE listing_id=listings.id AND status IN ('reserved','completed'))""",
        (datetime.now().isoformat(timespec="seconds"),)).fetchall()
    for i,item in enumerate(expired):
        begin=start+timedelta(minutes=i)
        db.connection.execute("UPDATE listings SET pickup_start=?,pickup_end=?,expires_at=?,updated_at=? WHERE id=?",
            (begin.isoformat(timespec="seconds"),(begin+timedelta(hours=3)).isoformat(timespec="seconds"),
             (begin+timedelta(hours=4)).isoformat(timespec="seconds"),
             datetime.now().isoformat(timespec="seconds"),item["id"]))
    # Толықтыру тек бос оқу өрістеріне жасалады, пайдаланушы мәліметтері өзгермейді.
    for row in db.connection.execute("SELECT id,title,ingredients,allergens,storage_conditions FROM listings WHERE is_sample=1").fetchall():
        values = sample_food_info(row["title"])
        for key in ("ingredients", "allergens", "storage_conditions"):
            if not row[key] and values[key]:
                db.connection.execute(f"UPDATE listings SET {key}=? WHERE id=?",(values[key],row["id"]))


def populate(path):
    db=Database(path)
    try:
        created=populate_database(db)
        db.set_meta("classroom_examples_initialized","1")
    finally:
        db.close()
    print(f"Added {created} sample listings. This dataset is fictional and for testing only.")
    print("Sample sign-in: student@foodshare.example / SampleFood123!")
    print("Restaurant: sample1@foodshare.example / SampleFood123!")


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--db",default=str(Path(__file__).parent/"foodshare.db"))
    args=parser.parse_args()
    populate(args.db)
