from django.core.management.base import BaseCommand

from typingtest.models import Lesson

# (title, language, text)
LESSONS = [
    # ---------- English ----------
    ("English 01 - Home row basics", "English",
     "asdf jkl asdf jkl ask a dad all lads add a salad glad flask half dash flag glass shall slash"),
    ("English 02 - Top row", "English",
     "quiet power write your true story type pretty words with ease you were out to try"),
    ("English 03 - Bottom row", "English",
     "zebra voice never maybe combine zoom cabin exam brave next man can move back and mix"),
    ("English 04 - Common words", "English",
     "the of and to in is you that it was for on are as with his they at be this have from or one had by word but not what all were we when your can said there use"),
    ("English 05 - Short sentences", "English",
     "The quick brown fox jumps over the lazy dog. Pack my box with five dozen liquor jugs. How vexingly quick daft zebras jump."),
    ("English 06 - Daily practice", "English",
     "Typing is a skill that gets better with daily practice. Start slow and focus on accuracy first. Speed will come naturally when your fingers learn where every key is."),
    ("English 07 - Numbers and punctuation", "English",
     "Order 12 books, 3 pens and 45 notebooks by 6 pm. The total is 150 rupees, but you save 20 percent today!"),
    ("English 08 - Speed builder", "English",
     "Every great typist started with small steps. Keep your wrists relaxed, your back straight and your eyes on the screen. Do not look at the keys. Trust your fingers, fix mistakes quickly and keep a steady rhythm. A calm pace with few errors is faster than a rushed pace with many."),

    # ---------- Hindi ----------
    ("Hindi 01 - Daily routine", "Hindi",
     "मैं रोज सुबह जल्दी उठता हूं और पानी पीता हूं"),
    ("Hindi 02 - Daily practice", "Hindi",
     "टाइपिंग एक कला है जो रोज अभ्यास करने से सुधरती है पहले धीरे लिखें और सही लिखने पर ध्यान दें"),
    ("Hindi 03 - My family", "Hindi",
     "मेरे घर में माता पिता भाई और बहन रहते हैं हम सब साथ मिलकर खाना खाते हैं"),
    ("Hindi 04 - Weather", "Hindi",
     "आज मौसम बहुत अच्छा है आसमान साफ है और ठंडी हवा चल रही है"),

    # ---------- Urdu ----------
    ("Urdu 01 - Daily routine", "Urdu",
     "میں روز صبح جلدی اٹھتا ہوں اور پانی پیتا ہوں"),
    ("Urdu 02 - Daily practice", "Urdu",
     "ٹائپنگ ایک ہنر ہے جو روز مشق کرنے سے بہتر ہوتا ہے پہلے آہستہ لکھیں اور درست لکھنے پر توجہ دیں"),
    ("Urdu 03 - My family", "Urdu",
     "میرے گھر میں والدین بھائی اور بہن رہتے ہیں ہم سب مل کر کھانا کھاتے ہیں"),
    ("Urdu 04 - Weather", "Urdu",
     "آج موسم بہت اچھا ہے آسمان صاف ہے اور ٹھنڈی ہوا چل رہی ہے"),
]


class Command(BaseCommand):
    help = "Add the starter typing lessons. Safe to run more than once."

    def handle(self, *args, **options):
        created = 0
        for title, language, text in LESSONS:
            _, is_new = Lesson.objects.get_or_create(
                title=title, language=language, defaults={"text": text}
            )
            created += int(is_new)
        self.stdout.write(self.style.SUCCESS(
            "Lessons added: %d, already present: %d" % (created, len(LESSONS) - created)
        ))