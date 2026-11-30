import random

WORDS = {
    "English": "the of and to in is you that it was for on are with they be at one have this from by word but what all were when your can said there use each which she how their will other about out many then them these some her would make like into time look more write see number way could people than first water been call who find long down day did get come made may part".split(),
    "Hindi": "और का में है यह वह हम आप घर पानी समय दिन रात लोग काम देश बात साथ अच्छा बहुत नया पुराना किताब साथी खाना शहर सूरज फूल नदी आसमान धरती मौसम खुशी प्यार मेहनत सपना सीखना लिखना चलना बोलना सुनना जीवन सुबह शाम दूध चाय रोटी बालक पिता भाई बहन सच खेल गीत".split(),
    "Urdu": "اور کا کی کے میں ہے یہ وہ ہم گھر پانی وقت دن رات لوگ کام ملک بات ساتھ اچھا بہت نیا پرانا کتاب دوست کھانا راستہ شہر سورج پھول دریا چاند زمین موسم خوشی پیار محنت خواب سیکھنا لکھنا پڑھنا چلنا بولنا سننا زندگی صبح شام دودھ چائے روٹی بچہ والد بھائی بہن سچ کھیل گیت".split(),
}


def make_text(lang, duration):
    return " ".join(random.choices(WORDS[lang], k=duration * 4))