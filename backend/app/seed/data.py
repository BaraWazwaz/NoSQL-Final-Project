"""Static sample data (bilingual). Ids are readable on purpose so the frontend team can hard-code them in demos."""
from __future__ import annotations

from ..models.common import LocalizedText


def L(ar: str, en: str) -> LocalizedText:
    return LocalizedText(ar=ar, en=en)


CITIES = [
    ("city-jerusalem", L("القدس", "Jerusalem"), L("القدس", "Jerusalem"), 31.7683, 35.2137),
    ("city-bethlehem", L("بيت لحم", "Bethlehem"), L("الضفة الغربية", "West Bank"), 31.7054, 35.2024),
    ("city-hebron", L("الخليل", "Hebron"), L("الضفة الغربية", "West Bank"), 31.5326, 35.0998),
    ("city-jericho", L("أريحا", "Jericho"), L("الضفة الغربية", "West Bank"), 31.8667, 35.4500),
    ("city-nablus", L("نابلس", "Nablus"), L("الضفة الغربية", "West Bank"), 32.2211, 35.2544),
    ("city-ramallah", L("رام الله", "Ramallah"), L("الضفة الغربية", "West Bank"), 31.9038, 35.2034),
    ("city-jenin", L("جنين", "Jenin"), L("الضفة الغربية", "West Bank"), 32.4610, 35.3000),
]

# Where each place is listed officially. Sources are cited in the backend README; the descriptions are our own words.
UNESCO_LIST = "https://whc.unesco.org/en/statesparties/ps"  # World Heritage list and Tentative list of the State of Palestine
SOURCES = {
    "site-church-of-nativity": "UNESCO World Heritage 2012: Birthplace of Jesus, Church of the Nativity and the Pilgrimage Route, Bethlehem",
    "site-ibrahimi-mosque": "Inside the UNESCO World Heritage property (2017) Hebron/Al-Khalil Old Town",
    "site-tell-es-sultan": "UNESCO World Heritage 2023: Ancient Jericho/Tell es-Sultan",
    "site-battir": "UNESCO World Heritage 2014: Palestine, Land of Olives and Vines, Cultural Landscape of Southern Jerusalem, Battir",
    "site-sebastia": "UNESCO World Heritage (State of Palestine list); travelpalestine.ps (Ministry of Tourism and Antiquities) page for Sebastia",
    "site-hishams-palace": "UNESCO Tentative List 2020: Hisham's Palace/Khirbet al-Mafjar",
    "site-herodion": "UNESCO Tentative List 2026: Jabal al-Fureidis/Herodium",
    "site-nablus-old-city": "UNESCO Tentative List 2026: The Historic City of Nablus and its environs",
    "site-old-city-jerusalem": "UNESCO World Heritage 1981 (nominated by Jordan): Old City of Jerusalem and its Walls. Not on Palestine's own list",
    "site-palestinian-museum": "No official list: a public museum in Birzeit. Details from general knowledge, check before demoing",
    "site-burqin-church": "No official list: Burqin church near Jenin. Details from general knowledge, check before demoing",
}

# id, city, lat, lng, name, description
SITES = [
    ("site-old-city-jerusalem", "city-jerusalem", 31.7767, 35.2345,
     L("البلدة القديمة في القدس", "Old City of Jerusalem"),
     L("مدينة محاطة بالأسوار تضم أماكن مقدسة وأسواقاً وحارات تعود إلى آلاف السنين.",
       "A walled city of holy places, bustling markets and lanes that go back thousands of years.")),
    ("site-church-of-nativity", "city-bethlehem", 31.7041, 35.2074,
     L("كنيسة المهد", "Church of the Nativity"),
     L("من أقدم الكنائس العاملة في العالم، بُنيت فوق المغارة التي يُعتقد أن المسيح وُلد فيها.",
       "One of the oldest working churches in the world, built over the cave where Jesus is believed to have been born.")),
    ("site-ibrahimi-mosque", "city-hebron", 31.5246, 35.1105,
     L("الحرم الإبراهيمي", "Ibrahimi Mosque"),
     L("مجمع تاريخي من العصور الرومانية والمملوكية يقع في قلب البلدة القديمة في الخليل.",
       "A historic Roman and Mamluk complex in the heart of Hebron's old town.")),
    ("site-hishams-palace", "city-jericho", 31.8845, 35.4423,
     L("قصر هشام", "Hisham's Palace"),
     L("قصر أموي من القرن الثامن اشتهر بفسيفسائه الأرضية الرائعة وشجرة الحياة.",
       "An eighth-century Umayyad palace famous for its spectacular floor mosaics and the Tree of Life.")),
    ("site-tell-es-sultan", "city-jericho", 31.8714, 35.4440,
     L("تل السلطان", "Tell es-Sultan"),
     L("بقايا أقدم مدينة محصنة في العالم، تعود إلى نحو عشرة آلاف عام.",
       "The remains of one of the oldest fortified cities in the world, some ten thousand years old.")),
    ("site-sebastia", "city-nablus", 32.2760, 35.1928,
     L("سبسطية", "Sebastia"),
     L("موقع أثري يضم بقايا مدينة رومانية وكنيسة بيزنطية وعاصمة مملكة إسرائيل القديمة.",
       "An archaeological site with a Roman city, a Byzantine church and the ancient capital of Israel.")),
    ("site-nablus-old-city", "city-nablus", 32.2217, 35.2610,
     L("البلدة القديمة في نابلس", "Nablus Old City"),
     L("متاهة من الأزقة والحمامات التركية ومصانع الصابون الشهيرة.",
       "A maze of alleys, Ottoman hammams and the celebrated olive-oil soap factories.")),
    ("site-battir", "city-bethlehem", 31.7217, 35.1347,
     L("بتير", "Battir"),
     L("مدرجات زراعية قديمة ونظام ري روماني ما زال يعمل، مدرجة على قائمة التراث العالمي.",
       "Ancient agricultural terraces and a Roman irrigation system still in use, a World Heritage Site.")),
    ("site-herodion", "city-bethlehem", 31.6657, 35.2411,
     L("الهيروديون", "Herodion"),
     L("قلعة وقصر على قمة جبل صناعي بناه الملك هيرودس.",
       "A fortress and palace on an artificial hilltop built by King Herod.")),
    ("site-palestinian-museum", "city-ramallah", 31.9608, 35.1959,
     L("المتحف الفلسطيني", "The Palestinian Museum"),
     L("متحف حديث قرب بيرزيت يروي تاريخ فلسطين وثقافتها بمعارض متجددة.",
       "A modern museum near Birzeit telling the story of Palestinian history and culture through changing exhibitions.")),
    ("site-burqin-church", "city-jenin", 32.4400, 35.2540,
     L("كنيسة برقين", "Burqin Church"),
     L("من أقدم الكنائس في العالم، ويُعتقد أن المسيح شفى فيها عشرة برص.",
       "One of the oldest churches in the world, where Jesus is said to have healed ten lepers.")),
]

# Where each place is listed officially. Sources are cited in the backend README; the descriptions are our own words.
UNESCO_LIST = "https://whc.unesco.org/en/statesparties/ps"  # World Heritage list and Tentative list of the State of Palestine
SOURCES = {
    "site-church-of-nativity": "UNESCO World Heritage 2012: Birthplace of Jesus, Church of the Nativity and the Pilgrimage Route, Bethlehem",
    "site-ibrahimi-mosque": "Inside the UNESCO World Heritage property (2017) Hebron/Al-Khalil Old Town",
    "site-tell-es-sultan": "UNESCO World Heritage 2023: Ancient Jericho/Tell es-Sultan",
    "site-battir": "UNESCO World Heritage 2014: Palestine, Land of Olives and Vines, Cultural Landscape of Southern Jerusalem, Battir",
    "site-sebastia": "UNESCO World Heritage (State of Palestine list); travelpalestine.ps (Ministry of Tourism and Antiquities) page for Sebastia",
    "site-hishams-palace": "UNESCO Tentative List 2020: Hisham's Palace/Khirbet al-Mafjar",
    "site-herodion": "UNESCO Tentative List 2026: Jabal al-Fureidis/Herodium",
    "site-nablus-old-city": "UNESCO Tentative List 2026: The Historic City of Nablus and its environs",
    "site-old-city-jerusalem": "UNESCO World Heritage 1981 (nominated by Jordan): Old City of Jerusalem and its Walls. Not on Palestine's own list",
    "site-palestinian-museum": "No official list: a public museum in Birzeit. Details from general knowledge, check before demoing",
    "site-burqin-church": "No official list: Burqin church near Jenin. Details from general knowledge, check before demoing",
}

# id, city, lat, lng, name, description, services, contacts, room types
GUESTHOUSES = [
    ("gh-beit-sahour", "city-bethlehem", 31.7040, 35.2260,
     L("بيت الضيافة في بيت ساحور", "Beit Sahour Guesthouse"),
     L("بيت حجري تقليدي بحديقة زيتون وإفطار فلسطيني من إنتاج العائلة.",
       "A traditional stone house with an olive garden and a Palestinian breakfast from the family kitchen."),
     [L("إفطار", "Breakfast"), L("واي فاي", "Wi-Fi"), L("مواقف سيارات", "Parking")],
     [("Reception", "phone", "+970-2-555-0101"), ("Bookings", "email", "stay@beit-sahour.example")],
     [("double", L("غرفة مزدوجة", "Double room"), 2, 4, 280), ("family", L("غرفة عائلية", "Family room"), 4, 2, 450)]),
    ("gh-nablus-khan", "city-nablus", 32.2225, 35.2598,
     L("نزل الخان في نابلس", "Al-Khan Inn, Nablus"),
     L("نزل في خان عثماني مرمم في قلب البلدة القديمة.",
       "An inn in a restored Ottoman khan in the middle of the old city."),
     [L("إفطار", "Breakfast"), L("جولات مشي", "Walking tours")],
     [("Reception", "phone", "+970-9-555-0102"), ("WhatsApp", "whatsapp", "+970-59-555-0102")],
     [("single", L("غرفة فردية", "Single room"), 1, 3, 180), ("double", L("غرفة مزدوجة", "Double room"), 2, 5, 260)]),
    ("gh-jericho-palms", "city-jericho", 31.8650, 35.4600,
     L("بيت ضيافة نخيل أريحا", "Jericho Palms Guesthouse"),
     L("بيت ضيافة هادئ بين أشجار النخيل والحمضيات قرب تل السلطان.",
       "A quiet guesthouse among palms and citrus trees near Tell es-Sultan."),
     [L("مسبح", "Pool"), L("عشاء", "Dinner"), L("واي فاي", "Wi-Fi")],
     [("Reception", "phone", "+970-2-555-0103"), ("Bookings", "email", "hello@jericho-palms.example")],
     [("double", L("غرفة مزدوجة", "Double room"), 2, 6, 300)]),
    ("gh-jerusalem-courtyard", "city-jerusalem", 31.7790, 35.2300,
     L("بيت ضيافة الساحة في القدس", "Courtyard Guesthouse, Jerusalem"),
     L("بيت ضيافة بساحة داخلية على بعد دقائق مشياً من أبواب البلدة القديمة.",
       "A guesthouse with an inner courtyard minutes' walk from the Old City gates."),
     [L("إفطار", "Breakfast"), L("واي فاي", "Wi-Fi")],
     [("Reception", "phone", "+970-2-555-0104"), ("WhatsApp", "whatsapp", "+970-59-555-0104")],
     [("double", L("غرفة مزدوجة", "Double room"), 2, 4, 350), ("suite", L("جناح", "Suite"), 3, 1, 600)]),
]

# id, role, name, email, interests/expertise, languages
GUIDES = [
    ("acc-guide-omar", L("عمر حداد", "Omar Haddad"), "omar@guides.example", ["ar", "en", "fr"],
     ["site-old-city-jerusalem", "site-church-of-nativity", "site-herodion", "site-battir"],
     L("مرشد مرخص متخصص في تاريخ القدس وبيت لحم.", "Licensed guide specialised in the history of Jerusalem and Bethlehem.")),
    ("acc-guide-layla", L("ليلى مصري", "Layla Masri"), "layla@guides.example", ["ar", "en"],
     ["site-hishams-palace", "site-tell-es-sultan", "site-sebastia", "site-nablus-old-city"],
     L("عالمة آثار سابقة تحب الحكايات خلف الحجارة.", "A former archaeologist who loves the stories behind the stones.")),
    ("acc-guide-yousef", L("يوسف قاسم", "Yousef Qasem"), "yousef@guides.example", ["ar", "en", "de"],
     ["site-ibrahimi-mosque", "site-church-of-nativity", "site-battir"],
     L("ابن الخليل ويعرف كل زقاق فيها.", "A son of Hebron who knows every lane of it.")),
    ("acc-guide-hiba", L("هبة نتشة", "Hiba Natsheh"), "hiba@guides.example", ["ar", "en"],
     ["site-palestinian-museum", "site-burqin-church", "site-sebastia"],
     L("مرشدة ثقافية تركز على الفن والذاكرة.", "A cultural guide focused on art and memory.")),
]

VISITORS = [
    ("acc-visitor-sara", L("سارة العلي", "Sara Al-Ali"), "sara@visitors.example", "ar", ["archaeology", "history", "photography"]),
    ("acc-visitor-john", L("جون ميلر", "John Miller"), "john@visitors.example", "en", ["history", "religion", "architecture"]),
    ("acc-visitor-mariam", L("مريم صالح", "Mariam Saleh"), "mariam@visitors.example", "ar", ["religion", "history", "food"]),
    ("acc-visitor-lukas", L("لوكاس بيرغر", "Lukas Berger"), "lukas@visitors.example", "en", ["hiking", "nature", "photography"]),
    ("acc-visitor-dina", L("دينا حمدان", "Dina Hamdan"), "dina@visitors.example", "ar", ["museums", "art", "history"]),
    ("acc-visitor-amir", L("أمير نصار", "Amir Nassar"), "amir@visitors.example", "ar", ["archaeology", "architecture"]),
    ("acc-visitor-elena", L("إيلينا روسي", "Elena Rossi"), "elena@visitors.example", "en", ["food", "architecture", "history"]),
    ("acc-visitor-yara", L("يارا سويدان", "Yara Suwaidan"), "yara@visitors.example", "ar", ["hiking", "nature", "archaeology"]),
]

# id, guide, sites, title, description, days_from_now, hours, capacity, price
TOURS = [
    ("tour-jerusalem-old-city", "acc-guide-omar", ["site-old-city-jerusalem"],
     L("جولة في البلدة القديمة بالقدس", "Old City of Jerusalem Walk"),
     L("نصف يوم بين الأسواق والكنائس والمساجد وحارات القدس القديمة.", "Half a day through the markets, churches, mosques and lanes of the old city."),
     [-300, -240, -120, -40, 12], 5, 15, 120),
    ("tour-bethlehem-heritage", "acc-guide-omar", ["site-church-of-nativity", "site-herodion"],
     L("بيت لحم والهيروديون", "Bethlehem and Herodion"),
     L("كنيسة المهد ثم قلعة هيرودس على قمة الجبل.", "The Church of the Nativity followed by Herod's hilltop fortress."),
     [-280, -150, -20, 19], 7, 12, 150),
    ("tour-battir-hike", "acc-guide-yousef", ["site-battir"],
     L("مسار بتير بين المدرجات", "Battir Terraces Hike"),
     L("مشي هادئ بين المدرجات الزراعية وقنوات الري الرومانية.", "A gentle walk among the terraces and Roman irrigation channels."),
     [-200, -75, 26], 4, 10, 90),
    ("tour-hebron-old-town", "acc-guide-yousef", ["site-ibrahimi-mosque"],
     L("البلدة القديمة في الخليل", "Hebron Old Town"),
     L("جولة في الأسواق القديمة والحرم الإبراهيمي مع مرشد من أهل الخليل.", "A walk through the old markets and the Ibrahimi Mosque with a local guide."),
     [-210, -95], 4, 12, 110),
    ("tour-jericho-ancient", "acc-guide-layla", ["site-tell-es-sultan", "site-hishams-palace"],
     L("أريحا: أقدم مدينة في العالم", "Jericho: the Oldest City"),
     L("تل السلطان وقصر هشام وفسيفساؤه الشهيرة.", "Tell es-Sultan and Hisham's Palace with its famous mosaics."),
     [-330, -180, -60, -8, 33], 6, 14, 140),
    ("tour-nablus-sebastia", "acc-guide-layla", ["site-nablus-old-city", "site-sebastia"],
     L("نابلس وسبسطية", "Nablus and Sebastia"),
     L("البلدة القديمة وحماماتها وصابونها ثم آثار سبسطية.", "The old city, its hammams and soap, then the ruins of Sebastia."),
     [-160, -55, -3, 0], 8, 12, 130),  # the offset-0 tour is RUNNING today
    ("tour-art-and-memory", "acc-guide-hiba", ["site-palestinian-museum"],
     L("الفن والذاكرة في المتحف الفلسطيني", "Art and Memory at the Palestinian Museum"),
     L("جولة في المعارض مع نقاش عن الفن الفلسطيني.", "A guided visit through the exhibitions with a discussion of Palestinian art."),
     [-110, -30, 40], 3, 20, 70),
    ("tour-jenin-burqin", "acc-guide-hiba", ["site-burqin-church", "site-sebastia"],
     L("برقين وسبسطية", "Burqin and Sebastia"),
     L("كنيسة برقين القديمة ثم سبسطية.", "The ancient church of Burqin, then Sebastia."),
     [-90], 6, 8, 100),
]

# id, guesthouse, room type, rooms, guests, visitor, arrival days, nights
STAYS = [
    ("stay-1", "gh-beit-sahour", "double", 1, 2, "acc-visitor-john", -145, 2),
    ("stay-2", "gh-beit-sahour", "family", 1, 4, "acc-visitor-elena", -70, 3),
    ("stay-3", "gh-nablus-khan", "double", 1, 2, "acc-visitor-lukas", -58, 1),
    ("stay-4", "gh-jericho-palms", "double", 2, 4, "acc-visitor-mariam", -183, 2),
    ("stay-5", "gh-jerusalem-courtyard", "double", 1, 2, "acc-visitor-sara", -35, 2),
    ("stay-6", "gh-jerusalem-courtyard", "suite", 1, 3, "acc-visitor-dina", -18, 2),
]

REVIEW_TEXT = {
    "POSITIVE": [
        ("ar", "تجربة رائعة، المعلومات غنية والتنظيم ممتاز."), ("ar", "من أجمل ما رأيت، أنصح به بشدة."),
        ("ar", "المرشد يعرف كل تفصيلة ويحكي بشغف."), ("ar", "مكان ساحر وأجواء لا تُنسى."),
        ("en", "A wonderful experience, rich in history and very well organised."), ("en", "Beautiful place and a guide who truly loves the stories."),
        ("en", "Absolutely worth it, I learned so much."), ("en", "Stunning views and a warm welcome from everyone."),
    ],
    "NEUTRAL": [("ar", "جيد بشكل عام لكن كان الوقت قصيراً."), ("en", "Good overall, though the schedule felt rushed.")],
    "NEGATIVE": [
        ("ar", "كان المكان مزدحماً جداً ولم نستمتع كما توقعنا."), ("ar", "تأخر البدء ولم تكن الشروحات كافية."),
        ("en", "Too crowded and we started late."), ("en", "The explanations were thin for the price."),
    ],
}

# Nearby places, picked by hand the way the desk does it: id -> (nearby sites, nearby guesthouses)
NEARBY = {
    "site-old-city-jerusalem": (["site-palestinian-museum"], ["gh-jerusalem-courtyard"]),
    "site-church-of-nativity": (["site-herodion", "site-battir", "site-old-city-jerusalem"], ["gh-beit-sahour"]),
    "site-ibrahimi-mosque": (["site-herodion"], []),
    "site-hishams-palace": (["site-tell-es-sultan"], ["gh-jericho-palms"]),
    "site-tell-es-sultan": (["site-hishams-palace"], ["gh-jericho-palms"]),
    "site-sebastia": (["site-nablus-old-city"], ["gh-nablus-khan"]),
    "site-nablus-old-city": (["site-sebastia"], ["gh-nablus-khan"]),
    "site-battir": (["site-church-of-nativity", "site-herodion"], ["gh-beit-sahour"]),
    "site-herodion": (["site-church-of-nativity", "site-battir"], ["gh-beit-sahour"]),
    "site-palestinian-museum": (["site-old-city-jerusalem"], []),
    "site-burqin-church": (["site-sebastia"], []),
    "gh-beit-sahour": (["site-church-of-nativity", "site-herodion", "site-battir"], []),
    "gh-nablus-khan": (["site-nablus-old-city", "site-sebastia"], []),
    "gh-jericho-palms": (["site-tell-es-sultan", "site-hishams-palace"], []),
    "gh-jerusalem-courtyard": (["site-old-city-jerusalem", "site-church-of-nativity"], []),
}
