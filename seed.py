"""Editorial pilot data and a growing India region/district directory.

The records are intentionally marked as needs_review. Place cards use local,
destination-specific photographs sourced from Wikimedia Commons and Unsplash.
Each state features its most iconic landmark photograph.
"""

import json
from pathlib import Path

from data_pipeline import load_all_state_datasets, normalize_place

ROOT = Path(__file__).resolve().parent

STATE_COVER_IMAGES = {
    'odisha': '/assets/states/odisha.jpg',
    'kerala': '/assets/states/kerala.jpg',
    'rajasthan': '/assets/states/rajasthan.jpg',
    'goa': '/assets/states/goa.jpg',
    'himachal-pradesh': '/assets/states/himachal-pradesh.jpg',
    'tamil-nadu': '/assets/states/tamil-nadu.jpg',
    'andhra-pradesh': '/assets/states/andhra-pradesh.jpg',
    'karnataka': '/assets/states/karnataka.jpg',
    'uttar-pradesh': '/assets/states/uttar-pradesh.jpg',
    'west-bengal': '/assets/states/west-bengal.jpg',
    'uttarakhand': '/assets/states/uttarakhand.jpg',
    'maharashtra': '/assets/states/maharashtra.jpg',
    'delhi': '/assets/states/delhi.jpg',
    'jammu-and-kashmir': '/assets/states/jammu-and-kashmir.jpg',
    'ladakh': '/assets/states/ladakh.jpg',
    'punjab': '/assets/states/punjab.jpg',
    'gujarat': '/assets/states/gujarat.jpg',
    'assam': '/assets/states/assam.jpg',
    'bihar': '/assets/states/bihar.jpg',
    'chhattisgarh': '/assets/states/chhattisgarh.jpg',
    'haryana': '/assets/states/haryana.jpg',
    'jharkhand': '/assets/states/jharkhand.jpg',
    'madhya-pradesh': '/assets/states/madhya-pradesh.jpg',
    'manipur': '/assets/states/manipur.jpg',
    'meghalaya': '/assets/states/meghalaya.jpg',
    'mizoram': '/assets/states/mizoram.jpg',
    'nagaland': '/assets/states/nagaland.jpg',
    'sikkim': '/assets/states/sikkim.jpg',
    'telangana': '/assets/states/telangana.jpg',
    'tripura': '/assets/states/tripura.jpg',
    'arunachal-pradesh': '/assets/states/arunachal-pradesh.jpg',
    'andaman-and-nicobar-islands': '/assets/states/andaman-and-nicobar-islands.jpg',
    'chandigarh': '/assets/states/chandigarh.jpg',
    'dadra-and-nagar-haveli-and-daman-and-diu': '/assets/states/dadra-and-nagar-haveli-and-daman-and-diu.jpg',
    'lakshadweep': '/assets/states/lakshadweep.jpg?v=20261127',
    'puducherry': '/assets/states/puducherry.jpg',
}

STATE_COVER_IMAGE = '/assets/state-cover.svg'

PLACE_IMAGE_PATHS = {
    'fort-kochi': '/assets/places/fort-kochi.jpg',
    'mattancherry-palace': '/assets/places/mattancherry-palace.jpg',
    'alappuzha-backwaters': '/assets/places/alappuzha-backwaters.jpg',
    'alappuzha-beach': '/assets/places/alappuzha-beach.jpg',
    'amber-fort': '/assets/places/amber-fort.jpg',
    'jantar-mantar': '/assets/places/jantar-mantar.jpg',
    'jaisalmer-fort': '/assets/places/jaisalmer-fort.jpg',
    'gadisar-lake': '/assets/places/gadisar-lake.jpg',
    'basilica-bom-jesus': '/assets/places/basilica-bom-jesus.jpg',
    'fontainhas': '/assets/places/fontainhas.jpg',
    'palolem-beach': '/assets/places/palolem-beach.jpg',
    'dudhsagar-falls': '/assets/places/dudhsagar-falls.jpg',
    'shimla-ridge': '/assets/places/shimla-ridge.jpg',
    'jakhu-temple': '/assets/places/jakhu-temple.jpg',
    'masroor-temple': '/assets/places/masroor-temple.jpg',
    'marina-beach': '/assets/places/marina-beach.jpg',
    'kapaleeshwarar-temple': '/assets/places/kapaleeshwarar-temple.jpg',
    'meenakshi-temple': '/assets/places/meenakshi-temple.jpg',
    'thirumalai-nayak-palace': '/assets/places/thirumalai-nayak-palace.jpg',
    'konark-sun-temple': '/assets/places/konark-sun-temple.jpg',
    'puri-jagannath-temple': '/assets/places/puri-jagannath-temple.jpg',
    'chilika-lake': '/assets/places/chilika-lake.jpg',
    'lingaraj-temple': '/assets/places/lingaraj-temple.jpg',
    'aguada-fort': '/assets/places/aguada-fort.jpg',
    'se-cathedral': '/assets/places/se-cathedral.jpg',
    'anjuna-beach': '/assets/places/anjuna-beach.jpg',
    'mangueshi-temple': '/assets/places/mangueshi-temple.jpg',
    'cabo-de-rama-fort': '/assets/places/cabo-de-rama-fort.jpg',
    'shanta-durga-temple': '/assets/places/shanta-durga-temple.jpg',
    'agonda-beach': '/assets/places/agonda-beach.jpg',
    'tsomgo-lake': '/assets/places/tsomgo-lake.jpg',
    'rumtek-monastery': '/assets/places/rumtek-monastery.jpg',
    'gurudongmar-lake': '/assets/places/gurudongmar-lake.jpg',
    'yumthang-valley': '/assets/places/yumthang-valley.jpg',
    'pemayangtse-monastery': '/assets/places/pemayangtse-monastery.jpg',
    'solophok-char-dham': '/assets/places/solophok-char-dham.jpg',
    'khangchendzonga-national-park': '/assets/places/khangchendzonga-national-park.jpg',
    'ujjayanta-palace': '/assets/places/ujjayanta-palace.jpg',
    'neermahal-water-palace': '/assets/places/neermahal-water-palace.jpg',
    'unakoti-rock-carvings': '/assets/places/unakoti-rock-carvings.jpg',
    'tripura-sundari-temple': '/assets/places/tripura-sundari-temple.jpg',
    'chabimura-rock-carvings': '/assets/places/chabimura-rock-carvings.jpg',
    'jampui-hills': '/assets/places/jampui-hills.jpg',
    'pilak-archaeological-site': '/assets/places/pilak-archaeological-site.jpg',
    'dumboor-lake': '/assets/places/dumboor-lake.jpg',
    'hidimba-devi-temple': '/assets/places/hidimba-devi-temple.jpg',
    'rohtang-pass': '/assets/places/rohtang-pass.jpg',
    'key-monastery': '/assets/places/key-monastery.jpg',
    'chandratal-lake': '/assets/places/chandratal-lake.jpg',
    'tabo-monastery': '/assets/places/tabo-monastery.jpg',
    'khajjiar-lake': '/assets/places/khajjiar-lake.jpg',
    'prashar-lake': '/assets/places/prashar-lake.jpg',
    'taj-mahal': '/assets/places/taj-mahal.jpg',
    'qutub-minar': '/assets/places/qutub-minar.jpg',
    'humayuns-tomb': '/assets/places/humayuns-tomb.jpg',
    'promenade-beach-pondicherry': '/assets/places/promenade-beach-pondicherry.jpg',
    'aurobindo-ashram': '/assets/places/aurobindo-ashram.jpg',
    'white-town-pondicherry': '/assets/places/white-town-pondicherry.jpg',
    'paradise-beach-pondicherry': '/assets/places/paradise-beach-pondicherry.jpg',
    'sacred-heart-basilica-pondicherry': '/assets/places/sacred-heart-basilica-pondicherry.jpg',
    'sukhna-lake': '/assets/places/sukhna-lake.jpg',
    'rose-garden-chandigarh': '/assets/places/rose-garden-chandigarh.jpg',
    'capitol-complex-open-hand': '/assets/places/capitol-complex-open-hand.jpg',
    'akshardham-temple-delhi': '/assets/places/akshardham-temple-delhi.jpg',
    'lotus-temple-delhi': '/assets/places/lotus-temple-delhi.jpg',
    'jama-masjid-delhi': '/assets/places/jama-masjid-delhi.jpg',
    'bangla-sahib-delhi': '/assets/places/bangla-sahib-delhi.jpg',
    'pahalgam-betaab-valley': '/assets/places/pahalgam-betaab-valley.jpg',
    'shankaracharya-temple': '/assets/places/shankaracharya-temple.jpg',
    'nishat-shalimar-gardens': '/assets/places/nishat-shalimar-gardens.jpg',
    'khardung-la-pass': '/assets/places/khardung-la-pass.jpg',
    'hemis-monastery': '/assets/places/hemis-monastery.jpg',
    'agatti-island-lagoon': '/assets/places/agatti-island-lagoon.jpg',
    'kavaratti-island': '/assets/places/kavaratti-island.jpg',
    'kadmat-island-diving': '/assets/places/kadmat-island-diving.jpg',
    'leisure-valley-chandigarh': '/assets/places/leisure-valley-chandigarh.jpg',
    'garden-of-fragrance': '/assets/places/garden-of-fragrance.jpg',
    'hibiscus-garden': '/assets/places/hibiscus-garden.jpg',
    'garden-of-palms': '/assets/places/garden-of-palms.jpg',
    'topiary-park': '/assets/places/topiary-park.jpg',
    'terrace-garden-chandigarh': '/assets/places/terrace-garden-chandigarh.jpg',
    'shanti-kunj': '/assets/places/shanti-kunj.jpg',
    'bougainvillea-garden': '/assets/places/bougainvillea-garden.jpg',
    'war-memorial-chandigarh': '/assets/places/war-memorial-chandigarh.jpg',
    'sector-17-plaza': '/assets/places/sector-17-plaza.jpg',
    'government-museum-art-gallery': '/assets/places/government-museum-art-gallery.jpg',
    'natural-history-museum-chandigarh': '/assets/places/natural-history-museum-chandigarh.jpg',
    'chandigarh-architecture-museum': '/assets/places/chandigarh-architecture-museum.jpg',
    'iaf-heritage-centre-chandigarh': '/assets/places/iaf-heritage-centre-chandigarh.jpg',
    'le-corbusier-centre-chandigarh': '/assets/places/le-corbusier-centre-chandigarh.jpg',
    'maison-jeanneret': '/assets/places/maison-jeanneret.jpg',
    'garden-of-silence': '/assets/places/garden-of-silence.jpg',
    'japanese-garden-chandigarh': '/assets/places/japanese-garden-chandigarh.jpg',
    'butterfly-park-chandigarh': '/assets/places/butterfly-park-chandigarh.jpg',
    'dhauli-shanti-stupa': '/assets/places/dhauli-shanti-stupa.jpg',
    'udayagiri-khandagiri-caves': '/assets/places/udayagiri-khandagiri-caves.jpg',
    'mukteswara-temple': '/assets/places/mukteswara-temple.jpg',
    'rajarani-temple': '/assets/places/rajarani-temple.jpg',
    'nandankanan-zoological-park': '/assets/places/nandankanan-zoological-park.jpg',
    'raghurajpur-craft-village': '/assets/places/raghurajpur-craft-village.jpg',
    'pipili': '/assets/places/pipili.jpg',
    'puri-golden-beach': '/assets/places/puri-golden-beach.jpg',
    'chandrabhaga-beach': '/assets/places/chandrabhaga-beach.jpg',
    'bhitarkanika-national-park': '/assets/places/bhitarkanika-national-park.jpg',
    'similipal-national-park': '/assets/places/similipal-national-park.jpg',
    'barabati-fort': '/assets/places/barabati-fort.jpg',
    'ratnagiri-monastery': '/assets/places/ratnagiri-monastery.jpg',
    'deomali-hills': '/assets/places/deomali-hills.jpg',
    'duduma-waterfall': '/assets/places/duduma-waterfall.jpg',
    'gupteswar-cave': '/assets/places/gupteswar-cave.jpg',
    'padma-sambhava-maha-vihara': '/assets/places/padma-sambhava-maha-vihara.jpg',
    'daringbadi-hill-station': '/assets/places/daringbadi-hill-station.jpg',
    'gopalpur-sea-beach': '/assets/places/gopalpur-sea-beach.jpg',
    'tara-tarini-temple': '/assets/places/tara-tarini-temple.jpg',
    'hirakud-dam': '/assets/places/hirakud-dam.jpg',
    'maa-samaleswari-temple': '/assets/places/maa-samaleswari-temple.jpg',
    'chandipur-beach': '/assets/places/chandipur-beach.jpg',
    'satkosia-gorge': '/assets/places/satkosia-gorge.jpg',
}


def state_image(slug, filename=None):
    return STATE_COVER_IMAGES.get(slug) or STATE_COVER_IMAGE


def place_image(slug):
    if slug in PLACE_IMAGE_PATHS:
        return PLACE_IMAGE_PATHS[slug]
    svg_path = ROOT / 'public' / 'assets' / 'places' / f'{slug}.svg'
    if svg_path.exists():
        return f'/assets/places/{slug}.svg'
    if (ROOT / 'public' / 'assets' / 'places' / f'{slug}.png').exists():
        return f'/assets/places/{slug}.png'
    return f'/assets/places/{slug}.jpg'


def seed(db):
    regions = [
        (1, 'Kerala', 'kerala', 'state', 'Backwaters, coastal neighbourhoods and living traditions along the Malabar coast.', 'https://www.keralatourism.org/', state_image('kerala')),
        (2, 'Rajasthan', 'rajasthan', 'state', 'Explore desert landscapes, historic cities, forts and colourful local celebrations.', 'https://www.tourism.rajasthan.gov.in/', state_image('rajasthan')),
        (3, 'Goa', 'goa', 'state', 'A radiant coastal state along the Arabian Sea, Goa blends over 450 years of Portuguese heritage with Konkani traditions. Known for golden beaches, UNESCO World Heritage cathedrals of Velha Goa, ancient Sahyadri spice plantations, hidden waterfall sanctuaries, and a vibrant susegad lifestyle.', 'https://www.goa-tourism.com/', state_image('goa')),
        (4, 'Himachal Pradesh', 'himachal-pradesh', 'state', 'Revered as Devbhumi ("Land of Gods"), Himachal Pradesh unfolds across the Western Himalaya from sub-tropical apple valleys and pine ridges to the stark, windswept Tibetan Buddhist moonscapes of Spiti. Famous for historic hill towns, the UNESCO Kalka-Shimla mountain railway, ancient pagoda wooden temples, hot sulphur springs, and dramatic mountain passes.', 'https://himachaltourism.gov.in/', state_image('himachal-pradesh')),
        (5, 'Tamil Nadu', 'tamil-nadu', 'state', 'Temple cities, coastal neighbourhoods, classical traditions and a deep food culture.', 'https://www.tamilnadutourism.com/', state_image('tamil-nadu')),
        (6, 'Andhra Pradesh', 'andhra-pradesh', 'state', 'Coastal landscapes, historic cities, temples and a rich food culture.', 'https://tourism.ap.gov.in/', state_image('andhra-pradesh')),
        (7, 'Arunachal Pradesh', 'arunachal-pradesh', 'state', 'Mountain valleys, monasteries and living traditions in India’s eastern Himalaya.', 'https://arunachaltourism.com/', state_image('arunachal-pradesh')),
        (8, 'Assam', 'assam', 'state', 'River landscapes, tea country, wildlife and distinctive cultural traditions.', 'https://tourism.assam.gov.in/', state_image('assam')),
        (9, 'Bihar', 'bihar', 'state', 'Ancient learning centres, Buddhist heritage and river plains.', 'https://tourism.bihar.gov.in/', state_image('bihar')),
        (10, 'Chhattisgarh', 'chhattisgarh', 'state', 'Forests, waterfalls, tribal arts and archaeological landscapes.', 'https://tourism.cgstate.gov.in/', state_image('chhattisgarh')),
        (11, 'Gujarat', 'gujarat', 'state', 'Craft traditions, historic cities, coastlines and wildlife landscapes.', 'https://www.gujarattourism.com/', state_image('gujarat')),
        (12, 'Haryana', 'haryana', 'state', 'Historic pilgrimage routes, wetlands and a landscape close to Delhi.', 'https://haryanatourism.gov.in/', state_image('haryana')),
        (13, 'Jharkhand', 'jharkhand', 'state', 'Waterfalls, forests, plateau landscapes and living cultural traditions.', 'https://tourism.jharkhand.gov.in/', state_image('jharkhand')),
        (14, 'Karnataka', 'karnataka', 'state', 'Home to UNESCO World Heritage Sites at Hampi, Pattadakal and the Hoysala temples, Karnataka spans the Western Ghats coffee country of Coorg and Chikkamagaluru, the Arabian Sea coastline from Karwar to Mangaluru, and historic Deccan cities including Mysuru, Bidar and Vijayapura. The state\'s wildlife reserves — Bandipur, Nagarhole and Bhadra — form part of the Nilgiri Biosphere, while Bengaluru anchors India\'s technology economy.', 'https://karnatakatourism.org/', state_image('karnataka')),
        (15, 'Madhya Pradesh', 'madhya-pradesh', 'state', 'Wildlife, historic cities, temples and central Indian heritage.', 'https://www.mptourism.com/', state_image('madhya-pradesh')),
        (16, 'Maharashtra', 'maharashtra', 'state', 'Urban culture, hill stations, forts, caves and a long western coastline.', 'https://aai-portal.maharashtratourism.gov.in/', state_image('maharashtra')),
        (17, 'Manipur', 'manipur', 'state', 'Hills, lakes, handloom traditions and distinctive performing arts.', 'https://manipurtourism.gov.in/', state_image('manipur')),
        (18, 'Meghalaya', 'meghalaya', 'state', 'Living root bridges, waterfalls, caves and highland villages.', 'https://www.meghalayatourism.in/', state_image('meghalaya')),
        (19, 'Mizoram', 'mizoram', 'state', 'Hills, bamboo craft, community traditions and scenic roads.', 'https://tourism.mizoram.gov.in/', state_image('mizoram')),
        (20, 'Nagaland', 'nagaland', 'state', 'Hill communities, craft traditions and seasonal cultural gatherings.', 'https://tourism.nagaland.gov.in/', state_image('nagaland')),
        (21, 'Odisha', 'odisha', 'state', 'Land of temples, classical Odissi dance, tribal crafts, coastal wetlands and one of the world\'s largest annual pilgrimages at Puri.', 'https://odishatourism.gov.in/en', state_image('odisha')),
        (22, 'Punjab', 'punjab', 'state', 'Living Sikh heritage, farms, food traditions and historic cities.', 'https://punjabtourism.punjab.gov.in/', state_image('punjab')),
        (23, 'Sikkim', 'sikkim', 'state', 'Nestled under the majestic shadow of Mount Kangchenjunga, Sikkim is India’s first fully organic state. A wonderland of ancient Tibetan Buddhist monasteries, sacred glacial lakes, rhododendron valleys, and vibrant Bhutia, Lepcha and Nepali traditions.', 'https://www.sikkimtourism.gov.in/', state_image('sikkim')),
        (24, 'Telangana', 'telangana', 'state', 'Deccan history, food, lakes and the layered city of Hyderabad.', 'https://tourism.telangana.gov.in/', state_image('telangana')),
        (25, 'Tripura', 'tripura', 'state', 'An enchanting northeastern state of royal palaces, rock-cut archaeological wonders, and emerald hill valleys. Steeped in the legacy of the Manikya dynasty, Tripura harmoniously unites 19 indigenous tribal cultures with Bengali traditions, famed for sacred Shakti shrines, bamboo and cane craft, and the lush orange ridges of Jampui Hills.', 'https://tripuratourism.gov.in/', state_image('tripura')),
        (26, 'Uttar Pradesh', 'uttar-pradesh', 'state', 'Sacred rivers, Mughal heritage, craft cities and living pilgrimage routes.', 'https://www.uptourism.gov.in/', state_image('uttar-pradesh')),
        (27, 'Uttarakhand', 'uttarakhand', 'state', 'Himalayan towns, pilgrimage routes, forests and alpine landscapes.', 'https://uttarakhandtourism.gov.in/', state_image('uttarakhand')),
        (28, 'West Bengal', 'west-bengal', 'state', 'River deltas, cultural cities, tea hills and coastal landscapes.', 'https://wbtourism.gov.in/', state_image('west-bengal')),
        (29, 'Andaman and Nicobar Islands', 'andaman-and-nicobar-islands', 'union_territory', 'An emerald archipelago of over 570 tropical islands in the Bay of Bengal, fringed by coral reefs, active volcanoes, dense virgin rainforests, indigenous tribal homelands, and the historic freedom-struggle monument of Cellular Jail.', 'https://tourism.andamannicobar.gov.in/', state_image('andaman-and-nicobar-islands')),
        (30, 'Chandigarh', 'chandigarh', 'union_territory', 'India’s premier planned modernist city, envisioned by Swiss-French architect Le Corbusier at the foothills of the Shivaliks. Celebrated for wide tree-lined boulevards, public parks, the whimsical Rock Garden, and vibrant Punjabi and North Indian culinary life.', 'https://chandigarhtourism.gov.in/', state_image('chandigarh')),
        (31, 'Dadra and Nagar Haveli and Daman and Diu', 'dadra-and-nagar-haveli-and-daman-and-diu', 'union_territory', 'A sun-drenched coastal union territory blending Portuguese maritime architecture, 16th-century fortress ramparts, golden Arabian Sea beaches in Daman and Diu, and lush tribal forests and rivers in Dadra and Nagar Haveli.', 'https://dnhddtourism.in/', state_image('dadra-and-nagar-haveli-and-daman-and-diu')),
        (32, 'Delhi', 'delhi', 'union_territory', 'India’s historic national capital territory, layered with eight imperial cities spanning over a millennium. Renowned for monumental UNESCO World Heritage complexes, bustling medieval lanes of Old Delhi, Lutyens’ neoclassical avenues, and an iconic street-food culture.', 'https://delhitourism.gov.in/', state_image('delhi')),
        (33, 'Jammu and Kashmir', 'jammu-and-kashmir', 'union_territory', 'Revered as Paradise on Earth, Jammu and Kashmir transitions from the ancient temple foothills and sacred shrines of Jammu along the Tawi to the postcard-perfect valley of Kashmir, framed by snow-clad Pir Panjal ridges, shimmering Dal Lake, and blooming saffron and apple orchards.', 'https://jandktourism.jk.gov.in/', state_image('jammu-and-kashmir')),
        (34, 'Ladakh', 'ladakh', 'union_territory', '"The Land of High Passes", a majestic trans-Himalayan high-altitude desert realm of Tibetan Buddhist monasteries perched on sheer cliffs, windswept cold-desert dunes with double-humped camels, sacred sapphire glacial lakes, and timeless Silk Route crossroads.', 'https://tourism.ladakh.gov.in/', state_image('ladakh')),
        (35, 'Lakshadweep', 'lakshadweep', 'union_territory', 'An untouched tropical archipelago of 36 coral islands and turquoise lagoons in the Arabian Sea, known for pristine white-sand shores, rich marine biodiversity, scuba diving over living coral atolls, and warm islander hospitality.', 'https://lakshadweep.gov.in/tourism', state_image('lakshadweep')),
        (36, 'Puducherry', 'puducherry', 'union_territory', 'A charming coastal union territory comprising four historic French and Tamil enclaves on India’s coastlines. Famous for the French Quarter’s mustard-yellow colonial villas, shaded boulevards, peaceful seaside promenade, spiritual haven of Auroville, and rich Franco-Tamil gastronomy.', 'https://tourism.py.gov.in/', state_image('puducherry')),
    ]
    db.executemany('''INSERT OR IGNORE INTO regions
        (id,name,slug,kind,description,source_url,cover_image_url) VALUES (?,?,?,?,?,?,?)''', regions)
    db.executemany('UPDATE regions SET cover_image_url=?, source_url=? WHERE id=?', [(r[6], r[5], r[0]) for r in regions])

    districts = [
        (1, 1, 'Ernakulam', 'ernakulam', 'A starting point for Kochi’s maritime heritage and coastal communities.', 'Try puttu with kadala curry and Kerala-style meals.', 'https://ernakulam.nic.in/'),
        (2, 1, 'Alappuzha', 'alappuzha', 'Slow down beside canals, backwaters and the Arabian Sea.', 'Look for appam, vegetable stew and local rice dishes.', 'https://alappuzha.nic.in/'),
        (3, 2, 'Jaipur', 'jaipur', 'Discover the Pink City’s architecture, observatory and nearby hill forts.', 'Try dal baati churma, ghewar and regional thalis.', 'https://www.tourism.rajasthan.gov.in/jaipur.html'),
        (4, 2, 'Jaisalmer', 'jaisalmer', 'A living sandstone fort city at the edge of the Thar Desert.', 'Try ker sangri, bajra roti and local sweets.', 'https://www.tourism.rajasthan.gov.in/jaisalmer.html'),
        (5, 3, 'North Goa', 'north-goa', 'Goa’s vibrant northern district encompasses the state capital Panaji, the historic Latin Quarter of Fontainhas, the UNESCO World Heritage monuments of Old Goa, and a world-renowned coastline from Candolim and Calangute to Anjuna, Vagator, and the serene beaches of Morjim and Arambol. Inland, the laterite uplands of Ponda — Goa’s temple heartland — hold great shrines such as Shree Manguesh at Priol and Shanta Durga at Guelim, alongside spice plantations and the cascading Tambdi Surla waterfall. North Goa is defined by dramatic red-laterite sea forts like Fort Aguada and Chapora Fort, 16th-century Portuguese-Manueline cathedrals, mangrove estuarine sanctuaries along the Mandovi River, bustling night markets, and an energetic coastal arts and music scene.', 'Indulge in authentic Goan coastal fare: prawn and fish curry rice with crispy rava-fried kingfish, pork vindaloo (slow-cooked with coconut vinegar, garlic and Kashmiri chillies), chicken cafreal (marinated in coriander, green chillies and whole spices), choris pav (spiced Goan pork sausage stuffed in warm crusty poi bread), crab xacuti with roasted coconut, and traditional multi-layered bebinca and serradura for dessert. Don’t miss freshly tapped cashew urrak and feni during spring.', 'https://www.goa-tourism.com/'),
        (6, 3, 'South Goa', 'south-goa', 'Quieter, greener, and culturally profound, present-day South Goa — narrowed after the Kushavati district was carved out on 31 December 2025 — centres on the historic commercial hub of Margao and the Salcete and Mormugao talukas. Its long, palm-fringed swimmable beaches of Colva, Benaulim, Betalbatim, Majorda, Cavelossim and Mobor face the Luncua, Sal and Betul estuaries, while Vasco da Gama’s Mormugao harbour keeps the district’s centuries-old seafaring trade alive. Indo-Portuguese palacios in Chandor and Raichiper-Frem, the lively Margao Saturday Bazaar and a string of heritage Catholic villages define its laid-back character.', 'Explore rich Saraswat Hindu and Catholic culinary traditions: authentic South Goan fish thali with kismoor (dried prawn coconut relish), prawn balchão (tangy-sweet fiery pickle curry), crab xec xec (rich roasted-coconut crab gravy), freshly baked village poi and unndo from local padeiros of Salcete, sol kadhi (kokum and coconut milk digestive), and alle belle (Goan coconut and jaggery crepes).', 'https://www.goa-tourism.com/'),
        (7, 4, 'Shimla', 'shimla', 'The historic summer capital of British India, Shimla is perched along a high mountain ridge surrounded by rhododendron, oak and deodar forests. Famous for the bustling pedestrian Mall Road, the broad hilltop promenade of The Ridge, Tudor-baronial Viceregal Lodge, the sacred hilltop Jakhu Temple, and the UNESCO-inscribed Kalka-Shimla mountain railway route.', 'Savour authentic Pahari delicacies: warm steaming Siddu served with fragrant ghee and dal, Sepu Badi in curd gravy, Chha Gosht, traditional Himachali Dham, freshly baked goods from heritage bakeries on Mall Road, and local apple preserves.', 'https://himachaltourism.gov.in/destination/shimla/'),
        (8, 4, 'Kangra', 'kangra', 'A magnificent valley cradled by the jagged Dhauladhar range, Kangra is a landscape of ancient temples, lush tea gardens, and vibrant spiritual cultures. Home to Dharamshala and McLeod Ganj (the exile residence of the Dalai Lama), the 8th-century monolithic rock-cut temples of Masroor, the thousand-year-old Kangra Fort overlooking the Banganga River, and the sacred Chamunda Devi shrine.', 'Indulge in authentic Kangri Dham: slow-cooked Madra (chickpeas in spiced yogurt gravy), Telia Maah (black lentils slow-cooked with mustard oil and whole spices), tangy Khatta pumpkin, sweet meethe bhat, and aromatic freshly brewed Kangra green and orthodox black teas.', 'https://himachaltourism.gov.in/destination/kangra/'),
        (9, 5, 'Chennai', 'chennai', 'A coastal city of music, temples, food and neighbourhood histories.', 'Try idli, dosa, filter coffee and seasonal local dishes.', 'https://www.tamilnadutourism.com/'),
        (10, 5, 'Madurai', 'madurai', 'A temple city shaped by ritual, markets, architecture and long food traditions.', 'Try jigarthanda, parotta and a Madurai-style meal.', 'https://www.tamilnadutourism.com/'),
        (11, 14, 'Bengaluru Urban', 'bengaluru-urban', 'India\'s technology capital and the Silicon Valley of the East. The district encompasses Vidhana Soudha, the neo-Dravidian state legislature; the 240-acre Lalbagh Botanical Garden established by Hyder Ali; Cubbon Park; Bangalore Palace; ISKCON Bengaluru; and the Bannerghatta Biological Park at the city\'s southern edge.', 'Bengaluru\'s food scene spans Udupi darshini breakfasts (idli-vada, filter coffee), Iyengar bakery bread-omelette, masala dosas, and the city\'s thriving craft brewery and restaurant culture.', 'https://karnatakatourism.org/'),
        (12, 14, 'Mysuru', 'mysuru', 'The cultural capital of Karnataka, renowned for the Indo-Saracenic Mysuru Palace, the tutelary Chamundeshwari Temple on Chamundi Hills, and the grand Dasara procession held every October. The district also encompasses Sri Chamarajendra Zoological Gardens, Jaganmohan Palace Art Gallery, Karanji Lake and Nagarhole Tiger Reserve.', 'Mysuru is famous for Mysuru Pak (a rich gram-flour and ghee sweet), Mysuru dosa, Mysuru masala, and the varied spreads at the traditional Obbattu and Chitranna.', 'https://karnatakatourism.org/'),
        (13, 16, 'Mumbai', 'mumbai', 'A dense island-city district of waterfronts, markets, food and historic architecture. The city blends Koli fishing traditions, Victorian gothic buildings, art deco boulevards and Irani café culture.', 'Try vada pav, coastal seafood and Irani café traditions.', 'https://aai-portal.maharashtratourism.gov.in/'),
        (14, 16, 'Pune', 'pune', 'A cultural and educational city with forts and food traditions nearby.', 'Try misal, bhakri and seasonal Maharashtrian dishes.', 'https://aai-portal.maharashtratourism.gov.in/'),
        (15, 26, 'Agra', 'agra', 'A historic city shaped by Mughal architecture, river landscapes and craft markets.', 'Try petha, Mughlai dishes and local street food.', 'https://www.uptourism.gov.in/'),
        (16, 26, 'Varanasi', 'varanasi', 'A river city of ghats, music, craft and pilgrimage traditions.', 'Try kachori-sabzi, local sweets and seasonal drinks.', 'https://www.uptourism.gov.in/'),
        (17, 28, 'Kolkata', 'kolkata', 'A cultural capital of books, theatre, colonial-era streets and Bengali food.', 'Try mishti doi, fish preparations and Kolkata street food.', 'https://wbtourism.gov.in/'),
        (18, 28, 'Darjeeling', 'darjeeling', 'A hill town of tea gardens, mountain views and railway heritage.', 'Try Darjeeling tea, momos and local bakery cafés.', 'https://wbtourism.gov.in/'),
        (19, 27, 'Dehradun', 'dehradun', 'A valley city connecting the foothills, institutions and routes toward the hills.', 'Try local bakery treats, garhwali dishes and seasonal fruits.', 'https://uttarakhandtourism.gov.in/'),
        (20, 27, 'Nainital', 'nainital', 'A lakeside town framed by forested ridges and mountain views.', 'Try bal mithai, ras and kumaoni food in town markets.', 'https://uttarakhandtourism.gov.in/'),
        (21, 32, 'New Delhi', 'new-delhi', 'The ceremonial, diplomatic and institutional heart of the Indian Republic. Designed by Sir Edwin Lutyens and Herbert Baker, it features the grand axis of Kartavya Path leading from Rashtrapati Bhavan to India Gate, the National Museum, National Gallery of Modern Art, Connaught Place\'s Georgian colonnades, and the sublime 16th-century Humayun’s Tomb (a UNESCO World Heritage Site).', 'Elite dining and pan-Indian culinary mastery: butter chicken at Pandara Road, melt-in-mouth galouti kebabs, chole bhature from CP, filter coffee at state bhavans, and regional delicacies from every Indian state.', 'https://delhitourism.gov.in/'),
        (22, 33, 'Srinagar', 'srinagar', 'The summer capital of Jammu and Kashmir, set in the heart of the Kashmir Valley along the Jhelum River. Renowned for Dal Lake and Nigeen Lake with their iconic wooden houseboats and gliding shikaras, the tiered terraces of Mughal Gardens (Shalimar, Nishat, Chashme Shahi), the hilltop Shankaracharya Temple, and the historic wooden Jamia Masjid and Shah-e-Hamadan shrines in the old city.', 'The legendary royal Kashmiri Wazwan feast: Gushtaba (velvety mutton meatballs in curd gravy), Rista in saffron-chilli gravy, Rogan Josh, Tabak Maaz (crisp fried ribs), alongside pink salty Nun Chai with crisp girda and baqerkhani breads, and aromatic Kahwa tea brewed with saffron and crushed almonds.', 'https://jandktourism.jk.gov.in/'),
        (23, 33, 'Jammu', 'jammu', 'The winter capital of J&K, known as the "City of Temples" situated on the banks of the Tawi River overlooking the Trikuta Hills. Centered around the revered Raghunath Temple complex, the ancient Bahu Fort and its sacred Bawe Wali Mata shrine, the royal Mubarak Mandi Palace blending Rajasthani and European architecture, and the Jammu Ropeway over the Tawi.', 'Authentic Dogra culinary specialties: steaming Rajma Chawal with generous ghee and wild pomegranate anardana chutney, Kaladi Kulcha (indigenous pan-seared salted cheese patty in crusty bread), Ambal (sweet and sour pumpkin curry), and chocolate burfi from Jammu old bazaars.', 'https://jandktourism.jk.gov.in/'),
        (24, 34, 'Leh', 'leh', 'The high-altitude heart of Ladakh, set in the upper Indus River valley at 3,500 metres. Dominated by the 17th-century nine-story Leh Palace, Shanti Stupa, the monumental hilltop Thiksey and Hemis monasteries, the crystal-clear azure waters of Pangong Tso Lake (stretching across the Indo-Tibetan border at 4,350 m), and Khardung La (one of the world\'s highest motorable passes at 5,359 m).', 'Authentic Ladakhi mountain specialties: steaming Skyu (traditional thumb-pressed pasta stew with root vegetables), Thukpa noodle soup, steamed momos with spicy red chilli paste, Tingmo steamed buns, salted Tibetan butter tea (gur gur cha), and sun-dried organic Ladakhi apricots.', 'https://tourism.ladakh.gov.in/'),
        (25, 36, 'Puducherry', 'puducherry-district', 'The coastal capital and cultural soul of the union territory, formerly known as Pondicherry. Characterized by the French Quarter (White Town) with its mustard-yellow colonial mansions, bougainvillea-draped balconies, and Rue de la Marine promenade, alongside the vibrant Tamil Quarter with traditional thinnai courtyards. Home to the international township of Auroville and the golden sphere of Matrimandir, Sri Aurobindo Ashram, and Paradise Beach.', 'Renowned Franco-Tamil Creole fusion: fresh croissants and baguettes from French bakeries, Poulet Crevette, prawn masala cooked in coconut milk with French herbs, crispy dosas and idlis with filter coffee, and artisan chocolate and gelato.', 'https://tourism.py.gov.in/'),
        (26, 30, 'Chandigarh', 'chandigarh-district', 'India’s premier planned city, conceived by visionary architect Le Corbusier as a living symbol of modern India. Organized into self-contained grid sectors, Chandigarh is celebrated for Nek Chand\'s world-famous Rock Garden (crafted entirely from recycled urban waste and ceramics), the serene man-made Sukhna Lake framed by the Shivaliks, the fragrant Zakir Hussain Rose Garden (Asia’s largest), and the UNESCO-recognized Capitol Complex.', 'Rich Punjabi and North Indian culinary feasts: legendary butter chicken with crisp garlic naan, creamy dal makhani, chole bhature from Sector 17, makki di roti with sarson ka saag in winter, dahi bhalla, stuffed kulchas, and tall brass tumblers of sweet dry-fruit lassi.', 'https://chandigarhtourism.gov.in/'),
        (27, 21, 'Puri', 'puri', 'Home to the sacred Shree Jagannath Temple, the ancient Sun Temple at nearby Konark, and sweeping Bay of Bengal beaches. One of India’s four holy Char Dham pilgrimage sites, famous worldwide for the grand Rath Yatra.', 'Taste Mahaprasad from the Jagannath Temple’s Anand Bazar (dalma, kanika rice, besara), crisp Puri khaja, rasabali, and fresh coastal seafood.', 'https://odishatourism.gov.in/content/tourism/en/discover/districts/puri.html'),
        (28, 21, 'Khordha', 'khordha', 'Encompassing Bhubaneswar—the City of Temples—with over 500 historic shrines including Lingaraj and Mukteshwar, alongside the ancient rock-cut caves of Udayagiri & Khandagiri and Ashoka’s edicts at Dhauli Hill.', 'Savour authentic Odia cuisine: dalma, pakhala bhata with badi chura, chhena poda (baked cheese cake), rasagola, and street delicacies.', 'https://odishatourism.gov.in/content/tourism/en/discover/districts/khurdha.html'),
        (29, 23, 'Gangtok', 'gangtok', 'Surrounding the capital town on a forested Himalayan ridge, Gangtok district is the cultural and administrative hub of Sikkim. Known for sweeping views of Mount Kangchenjunga, the Namgyal Institute of Tibetology, bustling MG Marg, Enchey Monastery, and the sacred high-altitude alpine lake of Tsomgo leading to the historic Silk Route at Nathu La.', 'Try authentic steamed momos with fiery dalle khursani chili paste, hearty thukpa noodle soup, sha phaley (crispy beef or chicken stuffed pastry), fermented gundruk jhol, chhurpi soup with fiddlehead ferns (ningro), and warming tongba (fermented millet beer in wooden casks).', 'https://www.sikkimtourism.gov.in/'),
        (30, 23, 'Gyalshing', 'gyalshing', 'The historical and spiritual cradle of Sikkim where the first Chogyal was crowned at Yuksom in 1642. Gyalshing is home to Pemayangtse Monastery (premier seat of the Nyingma order), the ancient royal stone palace ruins of Rabdentse, the sacred wish-fulfilling Khecheopalri Lake, and the dizzying Singshore Bridge. It is also the gateway for the legendary Goecha La trek toward Kangchenjunga.', 'Savour traditional Bhutia and Lepcha delicacies: buckwheat pancakes, ningro chhurpi (wild fiddlehead ferns cooked with indigenous cottage cheese), sinki soup, kinema (fermented soybean curry), and country chicken curry infused with timur (Himalayan Sichuan pepper).', 'https://www.sikkimtourism.gov.in/'),
        (31, 23, 'Mangan', 'mangan', 'Sikkim’s largest district by area, spanning monumental Himalayan landscapes from sub-tropical river gorges to arctic glacial summits. Mangan encompasses the breathtaking Yumthang Valley of Flowers, natural thermal springs, the high-altitude tribal villages of Lachen and Lachung, and the sacred glacial waters of Gurudongmar Lake at 5,430 metres near the Tibetan frontier. It also holds the core wilderness of Khangchendzonga National Park.', 'Enjoy robust high-altitude mountain meals: hot bowls of thenthuk (hand-pulled square pasta in rich broth), gyathuk, dried yak cheese (chhurpi), salted Tibetan butter tea (po cha), tsampa (roasted barley flour porridge), and momos with hot broth.', 'https://www.sikkimtourism.gov.in/'),
        (32, 23, 'Namchi', 'namchi', 'The cultural and pilgrimage heartland of southern Sikkim, set against rolling hills and tea gardens. Renowned for Siddhesvara Dhaam at Solophok (featuring a 108-foot statue of Lord Shiva and replicas of India’s four holy Char Dham shrines), Samdruptse Hill with its 138-foot gilded statue of Guru Padmasambhava, Ngadak Monastery, and Temi Tea Estate—Sikkim’s only tea garden producing prize-winning organic orthodox teas.', 'Sip fresh organic Temi black tea paired with golden sel roti (crisp Nepali rice doughnuts), spicy aloo dum in sesame gravy, sisnu (wild stinging nettle soup rich in iron), fermented kinema with rice, and momos accompanied by fresh tomato-dalle chutney.', 'https://www.sikkimtourism.gov.in/'),
        (33, 23, 'Pakyong', 'pakyong', 'A verdant eastern district hosting Sikkim’s greenfield airport perched atop mountain terraces. Home to the world-renowned Rumtek Monastery (Dharma Chakra Centre), the sacred 16th-century seat of the Gyalwang Karmapa. Pakyong also encompasses the peaceful hamlet of Aritar with its boot-shaped Lampokhari Lake, lush orchid cultivation centers, and the dramatic zigzag loops of the Old Silk Route at Zuluk.', 'Indulge in organic village thalis: dal bhat tarkari with seasonal wild mushrooms, smoked pork stir-fried with tender bamboo shoots, fermented mustard greens (gundruk), phagshapa (pork stewed with radishes and dried chillies), and festive sweet khapse pastries.', 'https://www.sikkimtourism.gov.in/'),
        (34, 23, 'Soreng', 'soreng', 'A tranquil southwestern district blessed with close-up panoramas of Mount Kangchenjunga and lush forest ridges. Soreng is celebrated for the Barsey Rhododendron Sanctuary, where dense canopy forests blaze with over 40 species of blooming rhododendrons in spring. Also known for Jorethang town along the Rangeet River, Chakung viewpoint, and peaceful eco-villages pioneering organic agriculture and community homestays.', 'Experience true farm-to-table village food: wholesome millet rotis (kodo ko roti) with fresh churned cow butter, stinging nettle broth (sisnu ko jhol), wild forest ferns with churpi, spicy radish gorkhali achar, and wild mountain berry fruit wines.', 'https://www.sikkimtourism.gov.in/'),
        (35, 25, 'West Tripura', 'west-tripura', 'Anchored by the capital city of Agartala, West Tripura is the royal, administrative and cultural heart of the state. It is celebrated for the majestic neoclassical Ujjayanta Palace set amidst Mughal-style formal gardens, the sacred temple of Chaturdash Devata at Old Agartala (famed for the annual Kharchi Puja), the serene lakeside sanctuary of Heritage Park, and the bustling Akhaura border crossing connecting India and Bangladesh.', 'Relish authentic Mui Borok and Bengali specialties: steaming Bangui rice (sun-dried aromatic sticky rice wrapped in Lairu leaves), spicy Wahan Mosdeng (roasted pork salad with green chillies, ginger, and coriander), Berma-based curries, crispy fish fry from Agartala markets, and sweet rasagolas and chamcham from traditional sweetmakers.', 'https://tripuratourism.gov.in/'),
        (36, 25, 'Gomati', 'gomati', 'The sacred temple capital of Tripura, named after the holy Gomati River that flows through it. Known historically as Udaipur, it is home to the 500-year-old Tripura Sundari Temple (Matabari)—one of India\'s 51 sacred Shakti Peethas—and its holy Kalyan Sagar lake with giant freshwater turtles. Upstream along the river gorge lies Chabimura (Chakhwtrakma), where massive 15th-century rock-cut carvings of Goddess Durga and Shiva are sculpted directly onto vertical sandstone cliffs rising from the river.', 'Taste famous Matabari peda (golden milk sweet offered as prasad), Chakhwi (traditional pork or fresh river fish stewed with bamboo shoots, jackfruit seeds, and indigenous alkaline herb water), fresh roasted river fish (Awandru), and spicy fermented fish chutney (Mosdeng Serma).', 'https://tripuratourism.gov.in/'),
        (37, 25, 'Sepahijala', 'sepahijala', 'A rich biodiversity and heritage district south of Agartala. Its crowning jewel is Neermahal (\'Water Palace\') at Melaghar, the only lake palace in Eastern India, constructed in 1930 by Maharaja Bir Bikram Kishore Manikya in the center of the vast Rudrasagar Lake (a Ramsar wetland). The district also shelters the Sepahijala Wildlife Sanctuary and Clouded Leopard National Park, famous for its captive breeding program of the rare clouded leopard and spectacled langurs.', 'Enjoy freshly caught Rudrasagar lake carp curry in mustard gravy, Gudok (traditional mashed dish of fermented fish, string beans, boiled potatoes, and wild greens served in bamboo hollows), bamboo-shoot pork stir-fry, and sweet local papayas and pineapples.', 'https://tripuratourism.gov.in/'),
        (38, 25, 'Unakoti', 'unakoti', 'Famous worldwide for its ancient rock-cut pilgrimage sanctuary carved into a lush forested gorge, dating from the 7th to 9th centuries. Meaning \'one less than a crore\' (99,99,999), the site features monumental Shaivite rock reliefs including the 30-foot head of Unakotiswara Kal Bhairava, gigantic Ganesha figures, and mountain springs. The district headquarters at Kailashahar is an ancient royal seat bordered by rolling tea gardens and the Manu River.', 'Sample authentic indigenous North Tripuri fare: Muya Awandru (tender bamboo shoot gravy with local rice flour), smoked river prawn salad with roasted garlic and green chillies, steamed sticky rice, and wild citrus and elephant apple (chalta) chutneys.', 'https://tripuratourism.gov.in/'),
        (39, 25, 'North Tripura', 'north-tripura', 'Encompassing the dramatic Jampui Hills range (rising to 3,200 ft at Betlingchhip peak) along the Mizoram border, celebrated as the \'Land of Eternal Spring\' for its cool climate, fragrant orange groves, and peaceful Mizo tribal hamlets such as Vanghmun. The district headquarters at Dharmanagar is a historic gateway town known for tea plantations, historic Kali temples, and scenic river valleys.', 'Enjoy fresh sweet Jampui oranges in season, traditional Mizo and Tripuri fusion meals: Bai (boiled pork or chicken with local greens, bamboo shoots and green chillies), roasted corn, spicy sesame and fermented fish chutneys, and freshly prepared local bamboo shoot curries.', 'https://tripuratourism.gov.in/'),
        (40, 25, 'South Tripura', 'south-tripura', 'Steeped in ancient archaeology and natural sanctuaries, South Tripura borders Bangladesh on three sides. It is internationally known for the Pilak Archaeological Site at Jolaibari, where 8th–12th century Buddhist stupas, terracotta plaques, and colossal stone sculptures of Avalokiteshvara and Surya illustrate a golden age of Hindu-Buddhist harmony. The district also encompasses Trishna Wildlife Sanctuary, a premier natural habitat of the Indian Gaur (bison).', 'Taste authentic southern Tripura rural delicacies: Chakhwi made with green papaya and dried fish, spicy crab curry cooked in mustard paste, country chicken with crushed wild pepper, and sweet pithe-puli rice cakes prepared during harvest celebrations.', 'https://tripuratourism.gov.in/'),
        (41, 25, 'Dhalai', 'dhalai', 'A verdant central highland district of dense forests, mountain ranges, and water bodies. Dhalai is famous for the vast Dumboor Lake—a 41 sq km reservoir dotted with 48 emerald-green hillock islands where the Raima and Sarma rivers meet. At Tirthamukh, the holy confluence hosts the ancient Pous Sankranti fair. The district is also known for producing Tripura\'s famous GI-tagged Queen Pineapple in the fertile valleys of Kamalpur.', 'Taste the world-famous sweet and aromatic Queen Pineapple fresh from the orchard, river fish curry with wild ferns (dhekia saak), mashed fermented fish chutney (Mosdeng), boiled taro root with green chillies, and aromatic sticky rice cakes.', 'https://tripuratourism.gov.in/'),
        (42, 25, 'Khowai', 'khowai', 'Named after the picturesque Khowai River, this district features rolling tea garden hills, tribal art settlements, and the lush Baramura Eco Park (Hathai Kotor) nestled in the Boromura mountain range. Khowai is a vibrant center for traditional bamboo and cane handicraft artisans and preserves peaceful rural landscapes ideal for eco-tourism and nature walks.', 'Enjoy fresh river fish curries with mustard oil and turmeric, boiled seasonal wild vegetables with berma, spicy mashed potato and dried fish bharta, crisp banana flower fritters, and sweet regional jaggery sweets.', 'https://tripuratourism.gov.in/'),
        (43, 4, 'Kullu', 'kullu', 'Famed as the "Valley of the Gods", Kullu spans the emerald Beas River valley framed by pine and deodar forests, apple orchards, and snow-crested Himalayan peaks. Home to the legendary resort town of Manali, the ancient 1553 AD pagoda-style wooden Hidimba Devi Temple, Naggar Castle, Solang Valley adventure slopes, and the majestic Rohtang Pass (3,978 m) leading into Lahaul.', 'Delight in authentic Kullu mountain cuisine: warm steamed Siddu (yeasted wheat flour dough stuffed with spiced crushed walnuts, poppy seeds, and paneer, soaked in desi ghee), fresh Himalayan river trout fried in butter and herbs, Khatta (tangy pumpkin preparation with dry mango powder), and festive Babru (stuffed kachori with black gram paste).', 'https://himachaltourism.gov.in/destination/kullu/'),
        (44, 4, 'Lahaul and Spiti', 'lahaul-and-spiti', 'A high-altitude Himalayan district of raw trans-Himalayan wilderness, ancient Buddhist monasteries, and jagged glaciated massifs. The Lahaul valley centers around Keylong along the Bhaga River, featuring the ancient Shashur and Kardang monasteries. Beyond the Atal Tunnel and Kunzum Pass (4,590 m) lies Spiti, a high-altitude cold desert sheltering thousand-year-old Buddhist monasteries and sapphire lakes.', 'Savour hearty high-altitude Tibetan and Lahauli winter dishes: steaming bowls of Thukpa (hand-pulled noodle soup with mountain greens), Tsampa (roasted highland barley flour mixed with warm butter tea), dried yak cheese (chhurpi), momos with fiery chutney, and local seabuckthorn berry tea.', 'https://himachaltourism.gov.in/destination/lahaul-spiti/'),
        (46, 4, 'Chamba', 'chamba', 'A timeless valley district nestled on the banks of the Ravi River, Chamba is famed for its 10th-century wooden temples of Bharmaur, Chamba rumal embroidery, and the idyllic alpine meadow of Khajjiar ("Mini Switzerland of India"). The town of Chamba features the ancient Lakshmi Narayan temple complex and the Akhand Chandi Palace overlooking the Chaugan promenade.', 'Experience the royal Chamba Dham: authentic Madra (slow-cooked chickpeas or kidney beans in spiced yogurt and dry fruits), Chha Gosht (tender lamb simmered in gram flour and curd gravy), Maah ki Dal, and sweet meethe chawal flavored with saffron and raisins.', 'https://himachaltourism.gov.in/destination/chamba/'),
        (47, 4, 'Kinnaur', 'kinnaur', 'A land of myths bordering Tibet, Kinnaur is famed for the sacred 6,050-metre Kinner Kailash peak, dramatic river gorges carved by the Sutlej, and picturesque villages like Kalpa and Sangla with traditional slate-roofed wooden architecture and fragrant apple and walnut orchards.', 'Enjoy authentic tribal Kinnauri cuisine: Ogla and Phafra (wholesome buckwheat rotis) with homemade churned butter, red rice with rajma, dry apple and apricot preparations, and traditional local fruit wines.', 'https://himachaltourism.gov.in/destination/kinnaur/'),
        (48, 4, 'Mandi', 'mandi', 'Known as the "Varanasi of the Hills", Mandi is an ancient sacred hub along the Beas River home to over 81 historic carved stone Shiva temples. The district encompasses the mystical high-altitude Prashar Lake at 2,730 m with its floating island and three-tiered pagoda temple, and the sacred multi-faith lake of Rewalsar revered by Buddhists, Hindus, and Sikhs.', 'Relish the famous Mandyali Dham feast: Sepu Badi (urad dal dumplings boiled, fried, and slow-cooked in a tangy spinach and curd gravy), Kaddu ka Khatta, Mah ki dal, and Jhol.', 'https://himachaltourism.gov.in/destination/mandi/'),
        (49, 4, 'Solan', 'solan', 'Known as the "Mushroom City of India", Solan is a picturesque gateway district in the lower Shivalik hills. It is home to the historic Kalka-Shimla Toy Train (a UNESCO World Heritage railway), the ancient Shoolini Mata Temple, the cantonment hill station of Kasauli with its colonial Christ Church, and Mohan Shakti Heritage Park.', 'Savour traditional Himachali food: Siddu with ghee, lushun ki chutney, poppy seed halwa, sweet and spicy roadside corn, and fresh locally grown button and oyster mushroom curries.', 'https://himachaltourism.gov.in/destination/solan/'),
        (50, 4, 'Sirmaur', 'sirmaur', 'A scenic southern district bordering Uttarakhand, Sirmaur is cradled by the Giri and Yamuna rivers. It features Renuka Lake—Himachal Pradesh’s largest natural water body shaped like a reclining woman—the historic royal capital of Nahan, the fossil park at Suketi, and panoramic views from Churdhar Peak (3,647 m).', 'Try rustic Sirmauri mountain recipes: Patande (thin wheat pancakes known as the crepes of Himachal), Rott (thick sweet baked wheat bread offered as auspicious food), and local black lentil madra.', 'https://himachaltourism.gov.in/destination/sirmaur/'),
        (51, 4, 'Bilaspur', 'himachal-pradesh-bilaspur', 'Situated in the Sutlej River valley, Bilaspur is famous for the vast Gobind Sagar Lake created by the monumental Bhakra Dam—one of the highest straight gravity dams in the world. The district is also renowned for the hilltop Naina Devi Temple, water sports on the lake, and the historic town of Bilaspur.', 'Enjoy freshly prepared freshwater river fish fry from Gobind Sagar, makki di roti with sarson ka saag, rajma madra, and traditional hill kheer.', 'https://himachaltourism.gov.in/destination/bilaspur/'),
        (52, 4, 'Hamirpur', 'hamirpur', 'A central sub-mountainous district surrounded by pine forests and rolling ridges. It is celebrated for the historic Sujanpur Tira fort with its 18th-century Katoch dynasty wall murals, the widely revered cave shrine of Baba Balak Nath at Deotsidh, and peaceful rural temples.', 'Taste traditional Hamirpuri specialties: Bhey (spicy lotus stem sautéed with gram flour and coriander), spiced Babru, urad dal madra, and kachori.', 'https://himachaltourism.gov.in/destination/hamirpur/'),
        (53, 4, 'Una', 'una', 'The southwestern gateway to Himachal Pradesh in the Swan River valley, Una is renowned for the holy Chintpurni Devi Temple (one of the 51 sacred Shakti Peethas where Goddess Sati’s feet fell), Dera Baba Barbhag Singh, and the quiet foothills of the Shivaliks.', 'Sample sacred temple prasad: desi ghee boondi laddoos, rich kadhi chawal flavored with fenugreek and mustard seeds, and freshly roasted river corn.', 'https://himachaltourism.gov.in/destination/una/'),
        # Andaman and Nicobar Islands (region 29)
        (54, 29, 'South Andamans', 'south-andamans', 'The administrative, commercial and tourism hub of the archipelago, centered on Port Blair. Home to the sacred National Memorial Cellular Jail, the historic British settlement on Ross Island (Netaji Subhash Chandra Bose Dweep), Chidiyatapu sunset point, and the world-famous white sands and turquoise waters of Havelock Island (Swaraj Dweep) and Neil Island (Shaheed Dweep).', 'Fresh island seafood: grilled lobster, crab masala, fish curry in coconut milk with coastal spices, tandoori kingfish, banana flower thoran, tropical coconut puddings, and beachside café continental breakfasts on Havelock.', 'https://tourism.andamannicobar.gov.in/'),
        (55, 29, 'North And Middle Andaman', 'north-and-middle-andaman', 'A wild and rugged tropical paradise of dense virgin rainforests, mangrove creeks, and secluded beaches. Spans Rangat, Mayabunder, and Diglipur, home to the architectural wonder of the twin Ross & Smith Islands connected by a natural sandbar, the limestone caves of Baratang Island, active mud volcanoes, and Saddle Peak (732 m), the highest summit in the archipelago.', 'Traditional Bengali and Tamil settler coastal cuisine: spicy mud crab curry, prawn jhol with mustard paste, fried mackerel, steamed rice with leafy wild greens (saag), and fresh coconut water.', 'https://tourism.andamannicobar.gov.in/'),
        (56, 29, 'Nicobars', 'nicobars', 'The southernmost and environmentally sensitive district of India, stretching toward Sumatra and separated from the Andamans by the Ten Degree Channel. Comprising Car Nicobar and Great Nicobar—home to the Great Nicobar Biosphere Reserve and Indira Point (the southernmost tip of Indian territory). Closed to mass commercial tourism to protect indigenous Nicobarese and Shompen tribal communities and fragile pristine rainforest ecosystems.', 'Traditional indigenous staple foods: pandanus fruit paste, wild yams, tender roasted pork with coconut, breadfruit preparations, and fresh coastal fish cooked in banana leaves over open fires.', 'https://tourism.andamannicobar.gov.in/'),
        # Dadra and Nagar Haveli and Daman and Diu (region 31)
        (57, 31, 'Diu', 'diu', 'A tranquil island gem off the southern coast of Gujarat\'s Saurashtra peninsula, Diu preserves over four centuries of Portuguese maritime history. Dominated by the colossal 1535 AD Diu Fort with sea-facing cannon bastions and lighthouse, the whitewashed St. Paul\'s Church, the mystical Naida Caves with sunlit limestone chasms, and golden sweeping beaches like Nagoa Beach lined with rare African Hoka palms.', 'A unique Portuguese-Gujarati coastal fusion: spicy fresh lobster and tiger prawns grilled with garlic-herb butter, fish koliwada, crab masala, Cozido de peixe (Portuguese-style fish stew), and mild Gujarati vegetarian thalis.', 'https://dnhddtourism.in/'),
        (58, 31, 'Daman', 'daman', 'A historic twin-fort port city on the Gulf of Khambhat, divided by the Daman Ganga River into Moti Daman and Nani Daman. Moti Daman features massive stone ramparts, ten bastions, and the gilded 17th-century Church of Bom Jesus; Nani Daman features St. Jerome Fort and bustling fisher settlements. Coastal promenades line Devka and Jampore beaches.', 'Distinctive Damanese seafood and Parsi-Portuguese snacks: chicken xacuti, fish cutlets, prawn fry in toddy vinegar marinade, chicken farcha, and sweet regional coconut dodol.', 'https://dnhddtourism.in/'),
        (59, 31, 'Dadra And Nagar Haveli', 'dadra-and-nagar-haveli', 'Nestled in the Western Ghats foothills between Gujarat and Maharashtra along the Daman Ganga River, centered on the capital town of Silvassa. Celebrated for its rich tribal heritage of the Warli and Kokna indigenous communities, Warli folk paintings, the Roman Catholic Church of Our Lady of Piety, Madhuban Dam reservoir, Vasona Lion Safari, and eco-tourism resorts surrounded by teak forests.', 'Traditional tribal and Gujarati rural meals: wholesome nagli (ragi) rotla with spicy country chicken curry, wild forest greens (ubadiyu), roasted corn, fresh river fish, and sweet handvo.', 'https://dnhddtourism.in/'),
        # Delhi (region 32)
        (60, 32, 'Central Delhi', 'central-delhi', 'The historic Mughal citadel and living heart of Old Delhi (Shahjahanabad). Dominated by the monumental red sandstone battlements of the Red Fort (Lal Qila, UNESCO World Heritage Site), the soaring minarets of Jama Masjid (one of India\'s largest mosques), and the labyrinthine 350-year-old market of Chandni Chowk bustling with spice merchants, jewelers, and heritage havelis.', 'Legendary Purani Dilli street food: crisp stuffed parathas at Paranthe Wali Gali, slow-cooked Nihari with khameeri roti, Karim’s mutton burra and korma, Daulat ki Chaat in winter, Natraj dahi bhalla, and jaleba soaked in saffron syrup.', 'https://delhitourism.gov.in/'),
        (61, 32, 'North Delhi', 'north-delhi', 'Rich in colonial and academic heritage, North Delhi encompasses the historic Civil Lines, the British-era Mutiny Memorial on the Northern Ridge, St. James\' Church (Delhi’s oldest church, 1836), the historic gardens of Roshanara Bagh, and Delhi University’s vibrant North Campus alongside the lively Tibetan riverside settlement of Majnu ka Tilla.', 'Student budget bites and authentic Tibetan feasts in Majnu ka Tilla: steamed tingmo with shapta (spicy sliced beef/chicken), laphing (cold mung-bean jelly noodles), spicy thenthuk, momos, and Chache Di Hatti chole bhature in Kamla Nagar.', 'https://delhitourism.gov.in/'),
        (62, 32, 'South Delhi', 'south-delhi', 'A dynamic blend of ancient Delhi sultanate ruins and modern cosmopolitan lifestyle. Home to the monumental 72.5-metre Qutb Minar complex (UNESCO World Heritage Site), the 14th-century lake and madrasa ruins of Hauz Khas Village, the white marble Lotus Temple (Bahá\'í House of Worship), and elite markets like Greater Kailash and South Extension.', 'Trendy global cafes and classic street treats: Tibetan momos and thukpa in Hauz Khas, artisan sourdough bakeries, authentic Italian and Mediterranean bistros, kathi rolls, and classic chole kulche.', 'https://delhitourism.gov.in/'),
        (63, 32, 'East Delhi', 'east-delhi', 'Overlooking the Yamuna River, East Delhi is crowned by the monumental Swaminarayan Akshardham Temple complex, displaying thousands of hand-carved stone pillars and spiritual exhibitions. The district also features the expansive Sanjay Lake with boating facilities, and thriving residential neighborhoods like Mayur Vihar and Preet Vihar.', 'Street food hotspots: crispy golgappas (pani puri), papdi chaat, pav bhaji, momos from street vendors in Mayur Vihar, and authentic South Indian breakfast joints.', 'https://delhitourism.gov.in/'),
        (64, 32, 'West Delhi', 'west-delhi', 'The cultural heartland of Delhi’s post-partition Punjabi community, spanning vibrant commercial districts like Rajouri Garden, Punjabi Bagh, Tilak Nagar, and Janakpuri. Celebrated for high-energy wedding shopping markets, opulent banquet halls, and some of the finest tandoori and Mughlai dining in the capital.', 'Quintessential Delhi-Punjabi food heaven: tandoori chicken, afghani chaap, butter chicken, malai paneer tikka, chur-chur naan thalis, and rabri jalebi.', 'https://delhitourism.gov.in/'),
        (65, 32, 'North East Delhi', 'north-east-delhi', 'Situated on the eastern banks of the Yamuna River, North East Delhi is an energetic, densely populated district of bustling traditional bazaars, artisan workshops, and river floodplain communities. Markets in Seelampur and Yamuna Vihar are famous for affordable textiles, brassware, and handcrafted goods.', 'Vibrant street eats: spicy bedmi poori with aloo methi sabzi, crisp kachoris with tangy saunth chutney, hot gulab jamuns, roasted corn, and freshly fried paneer pakoras.', 'https://delhitourism.gov.in/'),
        (66, 32, 'North West Delhi', 'north-west-delhi', 'A major residential and commercial hub spanning Pitampura, Rohini, and rural-urban agricultural plains. Features the prominent TV Tower in Pitampura, Dilli Haat Pitampura showcasing pan-Indian regional crafts and cuisines, the Adventure Island theme park in Rohini, and extensive public parks.', 'Hearty Punjabi and North Indian street fare: stuffed Amritsari kulchas with spicy chole, butter paneer tikka, tandoori soya chaap, rajma chawal, kulfi falooda, and fresh sugarcane juice.', 'https://delhitourism.gov.in/'),
        (67, 32, 'South East Delhi', 'south-east-delhi', 'Bounded by the Yamuna River, this district centers on the sacred Sufi shrine of Hazrat Nizamuddin Auliya where evening qawwalis have echoed for 700 years. It also encompasses the lush landscaped gardens of Sunder Nursery, the grand Lotus Temple precinct, Jamia Millia Islamia, and the natural wetlands of Okhla Bird Sanctuary.', 'Renowned Nizamuddin Sufi cuisine: aromatic mutton biryani, seekh kebabs roasted over open coals, roomali roti, shahi tukda, phirni in clay pots, and Mughlai halwa paratha.', 'https://delhitourism.gov.in/'),
        (68, 32, 'South West Delhi', 'south-west-delhi', 'Spanning from the modern planned sub-city of Dwarka to the embassies and leafy avenues of Chanakyapuri and Delhi Cantonment. Home to Indira Gandhi International Airport (Terminal 3), the National Rail Museum with its heritage steam locomotives, the Air Force Museum, and the peaceful Japanese Park in Dwarka.', 'Multi-state regional and airport-hub dining: authentic state cuisine at railway and airport lounges, South Indian dosas and vadas in Dwarka Sector 12 markets, and tandoori rolls.', 'https://delhitourism.gov.in/'),
        # Jammu and Kashmir (region 33)
        (70, 33, 'Baramulla', 'baramulla', 'The northwestern gateway to the Kashmir Valley along the Jhelum River. Home to world-renowned Gulmarg ("Meadow of Flowers"), Asia\'s premier winter skiing destination featuring the Gulmarg Gondola (one of the world\'s highest cable cars rising to 4,000 m on Mount Apharwat), rolling alpine golf courses, Tangmarg pine forests, and historic Buddhist stupa ruins at Ushkar.', 'Mountain winter food: hot lamb harissa (slow-cooked meat and rice porridge eaten with fresh tandoori roti in early morning), trout fry from mountain streams, Kashmiri saag, and hot saffron kahwa.', 'https://jandktourism.jk.gov.in/'),
        (71, 33, 'Anantnag', 'anantnag', 'The commercial and spiritual hub of South Kashmir, meaning "Countless Springs". Renowned as the gateway to the world-famous hill resort of Pahalgam ("Valley of the Shepherds") along the Lidder River and the holy Amarnath Cave pilgrimage. Home to the monumental 8th-century stone ruins of the Martand Sun Temple built by Lalitaditya Muktapida, the alpine meadows of Aru and Betaab valleys, and natural gushing springs at Verinag and Achabal.', 'Pahalgam river trout cooked in mustard oil, Rogan Josh, Kashmiri Nadru Yakhni (lotus stems in aromatic yogurt gravy), and fresh walnuts and saffron from regional orchards.', 'https://jandktourism.jk.gov.in/'),
        (72, 33, 'Ganderbal', 'ganderbal', 'Spanning the scenic Sindh River valley northeast of Srinagar, Ganderbal is home to Sonamarg ("Meadow of Gold"), flanked by towering glaciated peaks leading to the Thajiwas Glacier and the Great Lakes Trek (Vishansar, Gadsar). It is also home to the sacred Ragnya Devi temple at Tulmulla (Kheer Bhawani), situated over a sacred natural spring that changes color.', 'Fresh cold-water Sindh trout, aromatic Rogan Josh, Modur Pulao (sweet saffron rice with nuts), traditional Kheer offered at Tulmulla, and hot noon chai with lavasa bread.', 'https://jandktourism.jk.gov.in/'),
        (73, 33, 'Budgam', 'budgam', 'A scenic central district stretching from the Pir Panjal mountains to Srinagar airport. Famous for Doodhpathri ("Valley of Milk") with its bubbling mountain streams and lush green grazing meadows, Yusmarg pine-clad slopes, the sacred wooden shrine of Sheikh Noor-ud-Din Wali at Charar-i-Sharief, and Kanihama village, the world-famous center of exquisite hand-woven Kani Pashmina shawls.', 'Traditional Kashmiri bread varieties from village kandurs: czot, girda, and sheermal; slow-simmered Dum Aloo with Kashmiri red chillies, and Haakh saag with steamed rice.', 'https://jandktourism.jk.gov.in/'),
        (74, 33, 'Bandipora', 'bandipora', 'Nestled on the banks of Wular Lake (one of Asia\'s largest freshwater lakes and Ramsar wetland), Bandipora is famous as the land of "Alim, Adab, and Aab" (Knowledge, Culture, and Water). It is the gateway to the breathtaking, secluded Gurez Valley along the Kishanganga River, framed by the pyramid-shaped Habba Khatoon peak.', 'Fresh lake fish (Wular carp and trout), dried fish (Hogada) curry in winter, walnut-based chutneys, and hearty mountain potato curries in Gurez.', 'https://jandktourism.jk.gov.in/'),
        (75, 33, 'Kulgam', 'kulgam', 'Known as the "Rice Bowl of South Kashmir" along the Veshaw River, Kulgam is famous for the thunderous Aharbal Waterfall (often called the "Niagara of Kashmir") where the river plunges 25 metres through a narrow granite gorge. It is also the base for high-altitude treks to the high-mountain oligotrophic lake of Kousar Nag at 3,960 m in the Pir Panjal.', 'Aharbal river fish fry, hearty Kashmiri mutton kofta, Haakh greens stewed in mustard oil, and crisp Kashmiri apples straight from village orchards.', 'https://jandktourism.jk.gov.in/'),
        (76, 33, 'Kupwara', 'kupwara', 'A border district of breathtaking natural beauty in North Kashmir, boasting the picturesque Lolab Valley with its fruit orchards and wooden hamlets, the vast untouched alpine meadows of Bangus Valley, dense deodar and pine forests, and historic shrines like the Ziyarat of Hazrat Baba Abdullah Larvi.', 'Fresh organic hill walnuts and honey, slow-cooked mutton stew with turnip (Gogji Syun), steamed local red rice, and warming salted tea.', 'https://jandktourism.jk.gov.in/'),
        (77, 33, 'Pulwama', 'pulwama', 'Celebrated globally as the "Saffron Capital of India", Pulwama\'s high karewa plateaus in Pampore bloom with violet saffron blossoms every autumn. The district is also renowned as the epicenter of Kashmir\'s cricket bat manufacturing industry (using fine English and Kashmir willow along the highway) and the historic 9th-century Avantiswami Temple ruins built by King Avantivarman.', 'Pure saffron-infused Kahwa tea, Saffron Phirni, Rogan Josh, walnut and apple chutneys, and crisp roadside Kashmiri bakery goods.', 'https://jandktourism.jk.gov.in/'),
        (78, 33, 'Shopian', 'shopian', 'Renowned as the "Apple Town of Kashmir", Shopian produces some of the finest crisp apples in the country. Situated at the foothills of the Pir Panjal along the historic Mughal Road, it leads to the scenic high-altitude pass of Peer Ki Gali (3,485 m) with its ancient stone caravanserai (Aliabad Sarai) that once sheltered Mughal emperors traveling from Lahore to Srinagar.', 'Fresh crisp red apples, apple halwa, traditional Wazwan dishes cooked with indigenous mountain spices, and hot sweet Kashmiri chai.', 'https://jandktourism.jk.gov.in/'),
        (79, 33, 'Reasi', 'reasi', 'A sacred and engineering landmark district in the Jammu division. Home to the revered holy cave shrine of Shri Mata Vaishno Devi atop the Trikuta Mountains at Katra (drawing millions of pilgrims annually), the natural stalactite cave shrine of Shivkhori, and the Chenab Rail Bridge—the world\'s highest railway arch bridge standing 359 m above the riverbed.', 'Auspicious vegetarian pilgrim cuisine in Katra: pure desi ghee Puri Chhole with halwa, Dogra Rajma with basmati rice, Kaladi cheese kulchas, and dry fruit prasad laddoos.', 'https://jandktourism.jk.gov.in/'),
        (80, 33, 'Udhampur', 'udhampur', 'A verdant district in the Shivalik foothills, home to the popular hill resort of Patnitop perched amidst dense deodar cedar forests at 2,024 m, the 8th-century stone temple complex of Krimchi ("Pandava Temples"), and the starting point of the 9.2 km Dr. Syama Prasad Mookerjee Tunnel (Chenani-Nashri).', 'Patnitop roadside snacks: warm Kaladi cheese toast, roasted mountain corn, Dogra-style rajma with mountain basmati rice, and sweet sund panjeeri.', 'https://jandktourism.jk.gov.in/'),
        (81, 33, 'Kathua', 'kathua', 'Known as the "Gateway to Jammu and Kashmir", bordered by Punjab and Himachal Pradesh along the Ravi River. Famed for the vast Ranjit Sagar Dam / Thein Dam reservoir, the historic hilltop town of Basohli—birthplace of the vibrant 17th-century Basohli school of Pahari miniature painting—and the ancient Mahabilva temple.', 'Dogra-Pahari food: Maah di dal with desi ghee, crisp Babru kachori, spicy mango chutney, and Basohli-style khoya sweets.', 'https://jandktourism.jk.gov.in/'),
        (82, 33, 'Poonch', 'poonch', 'A rugged border district nestled between the Pir Panjal range and the Line of Control. Rich in history, it features the grand 18th-century Poonch Fort, the revered Ziyarat of Sain Miran Sahib, the scenic waterfall of Noori Chamb (named after Mughal Empress Nur Jahan who bathed there), and pristine alpine lakes like Tatakooti.', 'Mountain Pahari cuisine: wholesome maize rotis (Makki ki roti) with wild greens, slow-cooked mutton curry, and locally churned butter.', 'https://jandktourism.jk.gov.in/'),
        (83, 33, 'Rajouri', 'rajouri', 'Situated in the foothills of the Pir Panjal along the historic Mughal imperial route, Rajouri features ancient forts, the scenic seven glacial lakes of the Pir Panjal (including Sukh Sar and Neel Sar), the revered shrine of Shahdara Sharief, and picturesque pine-covered valleys.', 'Traditional Rajouri milk sweets, spicy mutton curry, Makki di roti with Sarson saag, and red kidney bean curries.', 'https://jandktourism.jk.gov.in/'),
        (84, 33, 'Doda', 'doda', 'A spectacular mountainous district carved by the Chenab River, featuring the idyllic Bhaderwah Valley—often called "Chhota Kashmir" for its lush green meadows, deodar forests, and snow-capped peaks. Famous for the ancient Vasuki Nag temple, Kailash Kund glacial lake trek, and skiing slopes at Jai Valley.', 'Famous Bhaderwahi Rajma (smaller, sweeter, and intensely creamy) served with pure ghee over steamed local rice, and traditional spicy Dogra chutneys.', 'https://jandktourism.jk.gov.in/'),
        (85, 33, 'Kishtwar', 'kishtwar', 'The "Land of Sapphire and Saffron" in the upper Chenab valley, surrounded by towering peaks and dramatic gorges. Famous for Kishtwar National Park (sheltering the endangered Himalayan snow leopard and musk deer), the sacred annual pilgrimage to Machail Mata shrine in Paddar valley, and world-renowned blue sapphire deposits.', 'Paddar valley red rice, saffron-infused kheer, wild morel mushroom (gucchi) curry, and local honey.', 'https://jandktourism.jk.gov.in/'),
        (86, 33, 'Ramban', 'ramban', 'A dramatic gorge district situated along the Chenab River and the Jammu-Srinagar national highway. Home to the emerald alpine meadow and lake of Sanasar (famed for paragliding and golf), the Baglihar Hydroelectric Dam, and the historic Banihal railway pass linking the plains to the Kashmir Valley.', 'Roadside dhaba favorites: fresh tandoori rotis with slow-cooked dal, spicy chicken curry, and hot sweet tea.', 'https://jandktourism.jk.gov.in/'),
        (87, 33, 'Samba', 'samba', 'Situated on the plains below the Shivalik hills, Samba is known as the "City of Sheet" for its centuries-old traditional calico block-printing and handloom fabric heritage. It also features the 17th-century Samba Fort and the sacred, forest-fringed Mansar Lake, revered as an auspicious pilgrimage and wildlife sanctuary.', 'Traditional Dogra snacks: spiced kachoris, kaladi kulcha, crispy jalebis, and dal-roti from old town sweet shops.', 'https://jandktourism.jk.gov.in/'),
        # Ladakh (region 34)
        (88, 34, 'Kargil', 'kargil', 'The historic crossroads between the Kashmir Valley, Ladakh, and Baltistan, situated along the Suru River at 2,676 metres. Home to the sacred Dras War Memorial, Dras town ("Second Coldest Inhabited Place on Earth"), the lush alpine Suru Valley framed by the twin summits of Nun and Kun (7,135 m), and ancient rock-cut Maitreya Buddha statues in Mulbekh.', 'Traditional Balti and Purig cuisine: Prapu (steamed walnut flour pasta with almond sauce), Marzan, salty butter tea, local flatbreads (khambir), and sweet Kargil apricots.', 'https://tourism.ladakh.gov.in/'),
        (89, 34, 'Nubra', 'nubra', 'The "Valley of Flowers" in northern Ladakh, where the Shyok and Nubra rivers meet at 3,048 m. Famous for the white cold-desert sand dunes of Hunder where shaggy double-humped Bactrian camels roam (legacy of the ancient Silk Route), the magnificent 14th-century Diskit Monastery crowned by a 32-metre statue of Maitreya Buddha, and the hot sulphur springs of Panamik.', 'Fresh local sea-buckthorn juice, steamed momos, vegetable thenthuk, Tibetan butter tea, and locally harvested buckwheat pancakes.', 'https://tourism.ladakh.gov.in/'),
        (90, 34, 'Zanskar', 'zanskar', 'One of the most remote, pristine trans-Himalayan valleys on Earth, cradled between the Great Himalayan and Zanskar ranges at 3,600 m. Celebrated for the legendary Chadar Trek across the frozen Zanskar River in winter, cliff-hanging gompas like the 11th-century Phuktal Monastery (built directly into a massive limestone cave mouth), Karsha Monastery, and majestic vistas of Mount Gumbok Rangan.', 'High-altitude nomadic fare: Tsampa porridge, dried yak cheese cubes (chhurpi), hot butter tea, potato momos, and hearty vegetable stews.', 'https://tourism.ladakh.gov.in/'),
        # Lakshadweep (region 35)
        (91, 35, 'Lakshadweep District', 'lakshadweep-district', 'An idyllic tropical union territory in the Arabian Sea consisting of 36 coral atolls, emerald lagoons, and white-sand beaches. Spans the administrative capital Kavaratti with its Marine Aquarium and ornate Ujra Mosque, the picture-perfect teardrop atoll of Bangaram, Agatti Island with its airstrip extending directly into the lagoon, and Kadmat Island\'s world-class scuba diving reef.', 'Coastal island culinary heritage with Maldivian and Kerala influences: fresh tuna curry cooked in rich coconut milk and curry leaves, spicy octopus fry, fried fish with grated coconut, crispy appams, tender coconut water, and sweet coconut jaggery halwa.', 'https://lakshadweep.gov.in/tourism'),
        # Puducherry (region 36)
        (92, 36, 'Karaikal', 'karaikal', 'A historic port enclave on the Coromandel Coast surrounded by Tamil Nadu\'s Nagapattinam district. Famed for the revered 6th-century Karaikal Ammaiyar Temple (dedicated to one of the 63 Nayanmar Shaivite saints), the sacred Saneeswara temple at Thirunallar, sandy beaches along the Arasalar River estuary, and vibrant fishing harbors.', 'Traditional coastal Tamil Chettinad and Chola seafood: fiery crab pepper fry, nethili meen varuval (crispy anchovies), prawn thokku, and soft parottas with spicy salna.', 'https://tourism.py.gov.in/'),
        (93, 36, 'Mahe', 'mahe', 'A charming coastal enclave of just 9 square kilometers situated on the Malabar Coast of the Arabian Sea, surrounded on three sides by Kerala\'s Kannur district. Bisected by the scenic Mahe River (Mayyazhi), it features French-era riverside walkways, the historic St. Teresa’s Church (renowned for the annual Mahe Feast), and tranquil coastal viewpoints.', 'Distinctive Malabar-French coastal dishes: Thalassery-style chicken biryani, spicy mussel fry (kallummakkaya), fish pollichathu wrapped in banana leaves, flaky Malabar parottas, and sweet banana unnakai.', 'https://tourism.py.gov.in/'),
        (94, 36, 'Yanam', 'yanam', 'A scenic coastal enclave situated on the Godavari River delta along the Coromandel Coast, surrounded by Andhra Pradesh\'s East Godavari district. Preserves French colonial administrative buildings, the riverside promenade with life-sized statues along the Gautami Godavari River, and the historic Grand Mosque.', 'Fiery Andhra-French coastal fusion: spicy Royyala Iguru (Godavari prawn curry), Chepala Pulusu (tangy fish curry in tamarind gravy), crab curry, and steamed rice with spicy gongura pickle.', 'https://tourism.py.gov.in/'),
    ]
    db.executemany('''INSERT OR IGNORE INTO districts
        (id,region_id,name,slug,description,food_notes,source_url) VALUES (?,?,?,?,?,?,?)''', districts)

    # Normalize legacy Odisha district rows (old phonetic transliterations) to
    # official standard English names/slugs. Keyed by legacy slug so it is
    # idempotent and immune to dynamic district-id renumbering.
    odisha_district_renames = [
        ('anugola', 'Angul', 'angul'),
        ('baleshwar', 'Balasore', 'balasore'),
        ('baragada', 'Bargarh', 'bargarh'),
        ('debagada', 'Deogarh', 'deogarh'),
        ('jagatsinghapur', 'Jagatsinghpur', 'jagatsinghpur'),
        ('kandhamala', 'Kandhamal', 'kandhamal'),
        ('kataka', 'Cuttack', 'cuttack'),
        ('kendrapada', 'Kendrapara', 'kendrapara'),
        ('nayagada', 'Nayagarh', 'nayagarh'),
        ('sundaragada', 'Sundargarh', 'sundargarh'),
    ]
    for legacy_slug, dist_name, dist_slug in odisha_district_renames:
        db.execute(
            '''UPDATE districts SET name=?, slug=?,
               description=? || ' district directory entry. Destination coverage is being expanded and reviewed.'
               WHERE slug=?''',
            (dist_name, dist_slug, dist_name, legacy_slug)
        )

    source_file = Path(__file__).with_name('data') / 'india-states-districts.json'
    if source_file.exists():
        existing_slugs = {row[0] for row in db.execute('SELECT slug FROM districts')}
        existing_names = {(row[0], row[1].lower()) for row in db.execute('SELECT region_id, name FROM districts')}
        next_id = db.execute('SELECT COALESCE(MAX(id), 0) + 1 FROM districts').fetchone()[0]
        region_sources = {row[0]: row[1] for row in db.execute('SELECT id, source_url FROM regions')}
        official_directory = json.loads(source_file.read_text(encoding='utf-8'))
        region_ids = {row[0].lower(): row[1] for row in db.execute('SELECT name, id FROM regions')}
        region_slugs = {row[0]: row[1] for row in db.execute('SELECT id, slug FROM regions')}
        for entry in official_directory:
            region_id = region_ids.get(entry.get('state', '').lower())
            if not region_id:
                continue
            for name in entry.get('districts', []):
                slug = name.lower().replace(' & ', '-').replace('&', '-').replace(' ', '-').replace("'", '')
                if (region_id, name.lower()) in existing_names:
                    continue
                if slug in existing_slugs:
                    slug = f'{region_slugs[region_id]}-{slug}'
                db.execute('''INSERT INTO districts
                    (id, region_id, name, slug, description, food_notes, source_url)
                    VALUES (?,?,?,?,?,?,?)''', (next_id, region_id, name, slug,
                    f'{name} district directory entry. Destination coverage is being expanded and reviewed.',
                    'Local food notes will be added with verified editorial sources.', region_sources[region_id]))
                existing_slugs.add(slug)
                existing_names.add((region_id, name.lower()))
                next_id += 1


    heritage = [
        (1, 'Hill Forts of Rajasthan', 'https://whc.unesco.org/en/list/247/', 'component_site'),
        (2, 'The Jantar Mantar, Jaipur', 'https://whc.unesco.org/en/list/1338/', 'world_heritage_site'),
        (3, 'Churches and Convents of Goa', 'https://whc.unesco.org/en/list/234/', 'component_site'),
        (4, 'Sun Temple, Konârak', 'https://whc.unesco.org/en/list/246/', 'world_heritage_site'),
        (5, 'Khangchendzonga National Park', 'https://whc.unesco.org/en/list/1513/', 'world_heritage_site'),
        (6, 'Taj Mahal', 'https://whc.unesco.org/en/list/252/', 'world_heritage_site'),
        (7, 'Qutb Minar and its Monuments, Delhi', 'https://whc.unesco.org/en/list/233/', 'world_heritage_site'),
        (8, 'Humayun’s Tomb, Delhi', 'https://whc.unesco.org/en/list/232/', 'world_heritage_site'),
        (9, 'Unakoti Rock-Cut Reliefs', 'https://whc.unesco.org/en/tentativelists/6628/', 'tentative_list'),
        (10, 'Tabo Monastery Enclave', 'https://whc.unesco.org/en/tentativelists/6075/', 'tentative_list'),
        (11, 'Red Fort Complex', 'https://whc.unesco.org/en/list/1054/', 'world_heritage_site'),
        (12, 'Mughal Gardens of Kashmir', 'https://whc.unesco.org/en/tentativelists/5574/', 'tentative_list'),
        (13, 'The Architectural Work of Le Corbusier, an Outstanding Contribution to the Modern Movement', 'https://whc.unesco.org/en/list/1321/', 'component_site'),
        (14, 'Bhitarkanika Conservation Area', 'https://whc.unesco.org/en/tentativelists/6020/', 'tentative_list'),
        (15, 'Edicts of Ashoka at Dhauli', 'https://whc.unesco.org/en/tentativelists/6630/', 'tentative_list'),
        (16, 'Apatani Cultural Landscape', 'https://whc.unesco.org/en/tentativelists/5893/', 'tentative_list'),
        (17, 'Namdapha National Park', 'https://whc.unesco.org/en/tentativelists/2097/', 'tentative_list'),
        (18, 'Group of Monuments at Hampi', 'https://whc.unesco.org/en/list/241/', 'world_heritage_site'),
        (19, 'Sacred Ensembles of the Hoysalas', 'https://whc.unesco.org/en/list/1670/', 'component_site'),
        (20, 'Group of Monuments at Pattadakal', 'https://whc.unesco.org/en/list/239/', 'world_heritage_site'),
    ]
    db.executemany('INSERT OR IGNORE INTO heritage_sites (id, name, unesco_url, designation) VALUES (?,?,?,?)', heritage)

    places = [
        (1, 1, 'fort-kochi', 'Fort Kochi', 'Walk through a coastal neighbourhood shaped by maritime trade, historic streets and public waterfront spaces.', 'culture', 9.9658, 76.2421, 'Reach Kochi by rail or air, then continue by local bus, taxi or ferry where available.', 'This is a neighbourhood, not a single ticketed attraction. Check individual venues separately.', None, 'https://www.keralatourism.org/', place_image('fort-kochi')),
        (2, 1, 'mattancherry-palace', 'Mattancherry Palace', 'Discover Kerala murals and the history of Kochi’s royal household.', 'heritage', 9.9583, 76.2594, 'Continue from central Kochi to Mattancherry by local transport.', 'Museum opening days and ticket rates should be checked before visiting.', None, 'https://www.keralatourism.org/', place_image('mattancherry-palace')),
        (3, 2, 'alappuzha-backwaters', 'Alappuzha Backwaters', 'Explore the canals and waterways around Alappuzha with a locally operated boat trip.', 'nature', 9.5010, 76.3500, 'Alappuzha railway station connects to the town; boat departure points vary by operator.', 'Coordinate is an approximate town-area starting point. Agree on route and price before booking.', None, 'https://www.keralatourism.org/', place_image('alappuzha-backwaters')),
        (4, 2, 'alappuzha-beach', 'Alappuzha Beach', 'Spend an evening on the coast near Alappuzha town.', 'beach', 9.4929, 76.3177, 'Take local transport from Alappuzha town or railway station.', 'Follow local swimming restrictions and sea-condition advice.', None, 'https://www.keralatourism.org/', place_image('alappuzha-beach')),
        (5, 3, 'amber-fort', 'Amber Fort', 'Explore courtyards, gateways and hilltop architecture at a component of the Hill Forts of Rajasthan World Heritage property.', 'heritage', 26.9855, 75.8513, 'Travel 11 km from Jaipur to Amer by bus, auto-rickshaw or taxi.', 'Open daily 8:00 AM to 5:30 PM as published by the Rajasthan Tourism department; ticket counters typically close by 5:00 PM. The evening light & sound show at the fort runs on seasonal evening slots (from around 6:30 PM in winter) — confirm show timings on the day, as they vary by season and language. Tickets: ₹100 for Indian nationals, ₹500 for foreign visitors (composite tickets available). Licensed guides available at Suraj Pol gate. Confirm current animal-ride arrangements directly with the responsible authority before visiting. Last verified: November 2026.', 1, 'https://www.tourism.rajasthan.gov.in/jaipur.html', place_image('amber-fort')),
        (6, 3, 'jantar-mantar', 'Jantar Mantar, Jaipur', 'Explore monumental astronomical instruments at this UNESCO World Heritage Site.', 'heritage', 26.9248, 75.8246, 'Located in Jaipur’s old city adjacent to City Palace.', 'Open daily 9:00 AM to 5:00 PM. Tickets: ₹50 for Indian nationals, ₹200 for foreign visitors. Audio guides and authorized local guides explain the functioning of the Samrat Yantra and zodiac dials. Best visited in midday for clear solar shadow readings. Last verified: October 2026.', 2, 'https://whc.unesco.org/en/list/1338/', place_image('jantar-mantar')),
        (7, 4, 'jaisalmer-fort', 'Jaisalmer Fort', 'Walk through a living sandstone fort that forms part of the Hill Forts of Rajasthan World Heritage property.', 'heritage', 26.9124, 70.9120, 'Reach Jaisalmer by rail or road, then continue on foot or auto-rickshaw to the fort gates.', 'Open daily 6:00 AM to 5:00 PM. Palace museum entry: ₹100 for Indians, ₹250 for foreign visitors. Respect the 3,000 residents living inside the fort precinct. Narrow cobblestone alleys best explored on foot. Last verified: October 2026.', 1, 'https://www.tourism.rajasthan.gov.in/jaisalmer.html', place_image('jaisalmer-fort')),
        (8, 4, 'gadisar-lake', 'Gadisar Lake', 'Visit a historic water body framed by gateways and small shrines near Jaisalmer.', 'nature', 26.9083, 70.9232, 'A short local journey from Jaisalmer’s old town.', 'Visit early or late in the day; boat services depend on local conditions.', None, 'https://www.tourism.rajasthan.gov.in/jaisalmer.html', place_image('gadisar-lake')),
        (9, 5, 'basilica-bom-jesus', 'Basilica of Bom Jesus', 'Visit the historic basilica in Old Goa, part of the Churches and Convents of Goa World Heritage property.', 'heritage', 15.5009, 73.9116, 'Reach Old Goa from Panaji by bus, taxi or other local transport.', 'Respect the active religious setting and check visitor arrangements.', 3, 'https://www.goa-tourism.com/', place_image('basilica-bom-jesus')),
        (10, 5, 'fontainhas', 'Fontainhas', 'Walk through Panaji’s Latin Quarter, known for colourful façades and old streets.', 'culture', 15.4958, 73.8278, 'Located in central Panaji and accessible by local transport.', 'Use a quiet walking route and respect residential streets.', None, 'https://www.goa-tourism.com/', place_image('fontainhas')),
        (11, 6, 'palolem-beach', 'Palolem Beach', 'A curved South Goa beach with a relaxed coastal atmosphere and seasonal activities.', 'beach', 15.0100, 74.0232, 'Reach Canacona by rail or road, then continue locally to the beach.', 'Beach conditions and seasonal businesses change; follow local safety advice.', None, 'https://www.goa-tourism.com/', place_image('palolem-beach')),
        (12, 6, 'dudhsagar-falls', 'Dudhsagar Falls', 'A dramatic waterfall landscape in the Western Ghats, best planned with current access information.', 'nature', 15.3144, 74.3144, 'Access rules and permitted routes vary; check the official forest/tourism guidance first.', 'Do not enter restricted areas. Monsoon access and water conditions can change quickly.', None, 'https://www.goa-tourism.com/', place_image('dudhsagar-falls')),
        (13, 7, 'shimla-ridge', 'The Ridge, Shimla', 'A broad hilltop promenade with mountain views and a close connection to Shimla’s public life.', 'culture', 31.1048, 77.1734, 'Shimla is connected by road; the historic Kalka-Shimla mountain railway route reaches nearby areas.', 'Open 24 hours. Free public pedestrian access; motor vehicles strictly prohibited. Walking in the hill town involves slopes and steps. Connects directly to Mall Road, Lakkar Bazaar, and Christ Church (1857). Last verified: October 2026.', None, 'https://himachaltourism.gov.in/destination/shimla/', place_image('shimla-ridge')),
        (14, 7, 'jakhu-temple', 'Jakhu Temple', 'A hilltop temple reached through Shimla’s wooded slopes, with broad views over the town.', 'spiritual', 31.1046, 77.1820, 'Continue from Shimla by local taxi or on foot where appropriate.', 'Follow temple customs and take care around steep paths and local wildlife.', None, 'https://himachaltourism.gov.in/destination/shimla/', place_image('jakhu-temple')),
        (16, 8, 'masroor-temple', 'Masroor Rock-Cut Temples', 'Explore a remarkable group of temples carved from rock in the Kangra landscape.', 'heritage', 32.0108, 76.0907, 'Plan a road journey from Kangra or Dharamshala and check local access.', 'Treat this as a heritage site; avoid climbing or touching carved surfaces.', None, 'https://himachaltourism.gov.in/', place_image('masroor-temple')),
        (17, 9, 'marina-beach', 'Marina Beach', 'See Chennai’s long urban shoreline and the city’s evening public life.', 'beach', 13.0500, 80.2824, 'Accessible from central Chennai by local bus, rail or taxi.', 'The sea can be dangerous; follow local warnings and do not assume swimming is safe.', None, 'https://www.tamilnadutourism.com/', place_image('marina-beach')),
        (18, 9, 'kapaleeshwarar-temple', 'Kapaleeshwarar Temple', 'Visit a major Chennai temple surrounded by the streets and food culture of Mylapore.', 'spiritual', 13.0338, 80.2697, 'Reach Mylapore by local bus, rail or taxi.', 'Check temple visitor customs and opening hours before visiting.', None, 'https://www.tamilnadutourism.com/', place_image('kapaleeshwarar-temple')),
        (19, 10, 'meenakshi-temple', 'Meenakshi Amman Temple', 'Explore the temple complex and living streets of Madurai’s historic centre.', 'spiritual', 9.9195, 78.1193, 'Madurai is connected by air, rail and road; the temple is in the city centre.', 'Follow photography and dress guidance issued at the temple.', None, 'https://www.tamilnadutourism.com/', place_image('meenakshi-temple')),
        (20, 10, 'thirumalai-nayak-palace', 'Thirumalai Nayak Palace', 'See the monumental court architecture of a seventeenth-century palace in Madurai.', 'heritage', 9.9145, 78.1193, 'A short local journey from Meenakshi Temple and central Madurai.', 'Check current light-and-sound schedules separately from daytime access.', None, 'https://www.tamilnadutourism.com/', place_image('thirumalai-nayak-palace')),
        (25, 5, 'aguada-fort', 'Fort Aguada & Lighthouse', 'A monumental 17th-century Portuguese fortress and four-tiered lighthouse overlooking the Arabian Sea and the mouth of the Mandovi River. Built in 1612 with a massive 79-gun battery and a 2.3-million-gallon freshwater cistern that once replenished passing merchant ships.', 'heritage', 15.4925, 73.7736, 'Located in Sinquerim, Candolim; approximately 15 km from Panaji. Easily accessible by taxi, auto-rickshaw, or rented two-wheeler along the coastal road.', 'Open daily 9:30 AM to 6:00 PM. Ticketed entry through ASI. Carry water and sun protection when walking along the upper battlements. Stunning sunset views over the Arabian Sea.', None, 'https://www.goa-tourism.com/', place_image('aguada-fort')),
        (26, 5, 'se-cathedral', 'Se Cathedral, Old Goa', 'One of the largest churches in Asia and part of the UNESCO World Heritage Churches and Convents of Goa. Dedicated to St. Catherine of Alexandria, it features magnificent Tuscan-Manueline architecture, gilded Corinthian altars, and the famous Golden Bell known for its rich acoustic resonance.', 'heritage', 15.5039, 73.9122, 'Located in Old Goa (Velha Goa), 10 km east of Panaji. Reachable via NH-748 by local bus, taxi or rental vehicle.', 'Open daily 7:30 AM to 6:00 PM. Free entry. Modest attire covering shoulders and knees is strictly required for entry. Photography is restricted inside the active prayer sanctuary.', 3, 'https://whc.unesco.org/en/list/234/', place_image('se-cathedral')),
        (27, 5, 'anjuna-beach', 'Anjuna Beach', 'A legendary coastline framed by volcanic red laterite cliffs, swaying coconut groves, and sea-facing rocky headlands. Known globally for its counter-culture history, the bustling Wednesday Flea Market, sunset drum circles, and open-air beachfront cafes.', 'beach', 15.5733, 73.7410, 'Situated in Bardez taluka, about 18 km from Panaji and 8 km from Mapusa. Best explored on a rented scooter or via coastal taxis.', 'Swimming requires caution due to underwater laterite rock formations; swim only in designated lifeguard-patrolled zones. The Wednesday flea market operates from morning till sunset.', None, 'https://www.goa-tourism.com/', place_image('anjuna-beach')),
        (28, 6, 'mangueshi-temple', 'Shree Manguesh Temple, Priol', 'A 450-year-old architectural gem nestled among lush forested hills in Ponda. Dedicated to Lord Manguesh (an incarnation of Shiva), the temple features a distinctive seven-story octagonal deepstambha (lamp tower), sparkling Sabha Griha chandeliers, and a sacred water tank.', 'spiritual', 15.4419, 73.9686, 'Located in Priol, Ponda taluka, along the Panaji–Ponda highway (21 km from Panaji, 26 km from Margao). Readily connected by state buses and taxis.', 'Open daily 6:00 AM to 9:00 PM. Dress code is strictly traditional/modest. Leather items and footwear must be deposited at the outer gate before entering the courtyard.', None, 'https://www.goa-tourism.com/', place_image('mangueshi-temple')),
        (29, 6, 'cabo-de-rama-fort', 'Cabo de Rama Fort', 'A wild, evocative coastal clifftop fortress standing high above the Arabian Sea at the southern promontory of Canacona. Rich in legend as the sanctuary where Lord Rama and Sita stayed during their fourteen-year exile, with ancient stone ramparts, historic cannons, and the charming whitewashed Church of St. Antonio.', 'heritage', 15.0898, 73.9219, 'Located 30 km south of Margao and 18 km north of Palolem. Accessible via winding scenic rural roads by car, taxi or rented scooter.', 'Open daily 9:00 AM to 5:30 PM. Free entry. The clifftop drops sheer to the sea below—exercise care near the cliff edges. Unmatched 360-degree panoramic ocean views at sunset.', None, 'https://www.goa-tourism.com/', place_image('cabo-de-rama-fort')),
        (30, 6, 'shanta-durga-temple', 'Shanta Durga Temple, Kavlem', 'One of Goa’s largest and most revered Hindu pilgrimage shrines, dedicated to Goddess Shanta Durga, the peaceful mediator between Lord Shiva and Lord Vishnu. Set in a verdant valley in Ponda with a striking five-tiered deepstambha, a golden palanquin, and terracotta tile roofs blending Konkani and Portuguese design elements.', 'spiritual', 15.3942, 73.9856, 'Located at the foothills of Kavlem in Ponda taluka, 28 km from Panaji and 18 km from Margao. Direct road access via Ponda city.', 'Open daily 6:00 AM to 8:30 PM. Follow temple dress etiquette. The annual Jatra festival in Magha (January/February) features elaborate temple chariot processions.', None, 'https://www.goa-tourism.com/', place_image('shanta-durga-temple')),
        (31, 6, 'agonda-beach', 'Agonda Beach', 'A serene and uncommercialised 3-kilometre expanse of pristine golden sand fringed by palm groves and gentle surf. Designated as a protected eco-sensitive nesting site for Olive Ridley sea turtles, ideal for quiet coastal walks, yoga retreats, and dolphin watching in calm morning waters.', 'beach', 15.0442, 73.9878, 'Located in Canacona taluka, 70 km south of Dabolim airport and 10 km north of Palolem Beach. Connected by rural bus and local taxi services.', 'Strict silent-beach regulations are enforced at night to protect nesting turtles. Boat trips for dolphin spotting can be arranged from local fishers in the morning.', None, 'https://www.goa-tourism.com/', place_image('agonda-beach')),
        (32, 29, 'tsomgo-lake', 'Tsomgo Lake (Changu Lake)', 'A sacred glacial alpine lake sitting at 3,753 metres (12,313 ft) in the East Himalayas, framed by rugged snow-dusted peaks. Revered by local Buddhist monks for centuries, the lake remains frozen in winter and is surrounded by blooming alpine rhododendrons and primulas in spring and summer.', 'nature', 27.3742, 88.7619, 'Located 40 km northeast of Gangtok along Jawaharlal Nehru Road toward Nathu La. Reachable by shared or private four-wheel-drive taxis from Gangtok.', 'A Protected Area Permit (PAP) is mandatory for all visitors, obtainable through registered Sikkim travel agents in Gangtok. Acclimatise properly due to the high altitude.', None, 'https://www.sikkimtourism.gov.in/', place_image('tsomgo-lake')),
        (33, 33, 'rumtek-monastery', 'Rumtek Monastery', 'The premier seat-in-exile of the Gyalwang Karmapa, head of the Karma Kagyu lineage of Tibetan Buddhism. Rebuilt in the 1960s as a replica of Tsurphu Monastery in Tibet, the grand complex features magnificent Tibetan religious murals, golden stupas holding sacred relics, intricate thangkas, and a monastic college.', 'spiritual', 27.3039, 88.5475, 'Situated 24 km southwest of Gangtok on the opposite hillside; easily accessible by taxi or local bus via the Ranipool-Rumtek road.', 'Open daily 6:00 AM to 6:00 PM. Visitors must present photo ID at the entrance gate. Photography is restricted inside the main prayer hall. The early morning chanting ceremony is deeply meditative.', None, 'https://www.sikkimtourism.gov.in/', place_image('rumtek-monastery')),
        (34, 31, 'gurudongmar-lake', 'Gurudongmar Lake', 'One of the highest lakes in the world, sitting at a staggering elevation of 5,430 metres (17,800 ft) amidst the barren, windswept Tibetan plateau. Blessed by Guru Padmasambhava and Guru Nanak, a portion of the crystal-clear azure waters remains miraculously unfrozen even during harsh sub-zero Himalayan winters.', 'nature', 28.0258, 88.7089, 'Located in North Sikkim, 175 km from Gangtok via Mangan, Chungthang, and Lachen. Requires a two-day journey with an overnight halt at Lachen village.', 'Special Protected Area Permit (PAP) required. Open only to Indian nationals due to proximity to the international border. Extremely low oxygen levels—consult a physician before visiting and leave early morning before high winds start.', None, 'https://www.sikkimtourism.gov.in/', place_image('gurudongmar-lake')),
        (35, 31, 'yumthang-valley', 'Yumthang Valley of Flowers', 'A spectacular alpine grazing meadow at 3,564 metres (11,693 ft), surrounded by the snow-capped Himalayan peaks of the Shingba Rhododendron Sanctuary. In spring, the valley carpet erupts in a riot of colours with over 24 species of wild rhododendrons, primulas, and irises, accompanied by natural sulfur hot springs and grazing yaks.', 'nature', 27.8286, 88.6947, 'Located 140 km from Gangtok via Lachung village. Typically visited on a 2-day/1-night trip with base camp at Lachung.', 'Best visited from April to June for wildflowers, or December to February for thick snow. Permits are required and issued in Gangtok.', None, 'https://www.sikkimtourism.gov.in/', place_image('yumthang-valley')),
        (36, 30, 'pemayangtse-monastery', 'Pemayangtse Monastery', 'Founded in 1705 by Lama Lhatsun Chempo, Pemayangtse is one of Sikkim’s oldest, most prestigious Nyingma Buddhist monasteries. Perched at 2,085 metres, it commands panoramic views of Mount Kangchenjunga and houses the legendary seven-tiered wooden masterpiece depicting Guru Padmasambhava’s celestial palace, Sangthokpalri.', 'spiritual', 27.3047, 88.2528, 'Located 2 km from Pelling and 110 km from Gangtok via Ravangla. Well connected by shared and private taxis from Pelling town.', 'Open daily 9:00 AM to 6:00 PM. Modest dress required. The ancient Rabdentse Palace ruins are located within a scenic 15-minute forested walk from the monastery gate.', None, 'https://www.sikkimtourism.gov.in/', place_image('pemayangtse-monastery')),
        (37, 32, 'solophok-char-dham', 'Siddhesvara Dhaam (Char Dham), Namchi', 'A grand pilgrimage and cultural complex atop Solophok Hill in southern Sikkim, featuring a colossal 108-foot statue of Lord Shiva seated above a temple with twelve Jyotirlinga shrines. The complex also features authentic scaled replicas of India’s four sacred Char Dham temples set against breathtaking Himalayan vistas.', 'heritage', 27.1642, 88.3375, 'Located 5 km from Namchi town and 78 km from Gangtok. Accessible by taxi or bus via the Namchi-Melli highway.', 'Open daily 6:30 AM to 8:30 PM. Wheelchair accessible with paved walkways, vegetarian dining facilities, musical fountain evening shows, and extensive parking.', None, 'https://www.sikkimtourism.gov.in/', place_image('solophok-char-dham')),
        (38, 31, 'khangchendzonga-national-park', 'Khangchendzonga National Park', 'India’s only Mixed UNESCO World Heritage Site, covering an extraordinary altitudinal range from subtropical valleys to the snow-capped summit of Mount Kangchenjunga (8,586 m, the world’s third-highest peak). Revered in Sikkimese culture as a sacred Beyul (hidden holy land), it shelters rare Himalayan wildlife including the snow leopard and red panda.', 'heritage', 27.7000, 88.1500, 'Trekking entry points begin at Yuksom in Gyalshing district or Lachen in Mangan district. Reached by road from Gangtok to Yuksom (125 km).', 'UNESCO World Heritage inscribed property. Trekking requires prior forest department permits, certified local guides, and proper mountaineering gear. Best trekking seasons are March-May and October-November.', 5, 'https://whc.unesco.org/en/list/1513/', place_image('khangchendzonga-national-park')),
        (39, 35, 'ujjayanta-palace', 'Ujjayanta Palace & State Museum', 'The magnificent neoclassical royal palace of the Manikya dynasty, built in 1901 by Maharaja Radha Kishore Manikya and named by Nobel laureate Rabindranath Tagore. Set amidst 28 hectares of Mughal-inspired gardens and twin artificial lakes, the palace now houses the largest museum in Northeast India showcasing Tripura’s royal artifacts, tribal crafts, and archaeological treasures.', 'heritage', 23.8344, 91.2825, 'Located in the heart of Agartala. Easily accessible by auto-rickshaw, cycle rickshaw, or taxi from anywhere in the city. Agartala Airport is 10 km away.', 'Open Tuesday to Sunday 10:00 AM to 5:00 PM (closed on Mondays). Ticketed entry. Evening musical fountain shows operate on weekends.', None, 'https://tripuratourism.gov.in/', place_image('ujjayanta-palace')),
        (40, 37, 'neermahal-water-palace', 'Neermahal (Water Palace), Melaghar', 'The only lake palace in Eastern India, built in 1930 by Maharaja Bir Bikram Kishore Manikya as his summer residence in the middle of the vast Rudrasagar Lake (a Ramsar wetland). Featuring a harmonious blend of Hindu and Mughal architectural domes, towers, and pavilions, the palace is reached via scenic motorboat across the sparkling lake waters.', 'heritage', 23.4939, 91.3197, 'Located in Melaghar, 53 km south of Agartala. Connected by regular state buses and private taxis from Agartala.', 'Open daily 9:00 AM to 5:00 PM. Reached by government and private motorboats from the Rajghat boat jetty. The annual Neermahal Water Festival in August/September features exciting boat race competitions.', None, 'https://tripuratourism.gov.in/', place_image('neermahal-water-palace')),
        (41, 38, 'unakoti-rock-carvings', 'Unakoti Rock-Cut Heritage Site', 'An awe-inspiring Shaivite pilgrimage sanctuary dating to the 7th–9th centuries, set amidst a deep forested gorge. Literally meaning \'one less than a crore\' (99,99,999), the site features colossal rock-cut bas-relief carvings including the 30-foot central head of Lord Shiva (Unakotiswara Kal Bhairava), monumental Ganesha figures, and cascading jungle waterfalls on UNESCO\'s tentative World Heritage list.', 'heritage', 24.3167, 92.0667, 'Located 8 km from Kailashahar town and 178 km from Agartala. Nearest railway station is Kumarghat (20 km away).', 'ASI protected heritage monument. Open sunrise to sunset. Wear comfortable walking shoes as the site involves climbing stone steps down into the gorge. The grand Ashokastami Mela is celebrated here in April.', 9, 'https://whc.unesco.org/en/tentativelists/6628/', place_image('unakoti-rock-carvings')),
        (42, 36, 'tripura-sundari-temple', 'Tripura Sundari Temple (Matabari), Udaipur', 'One of the 51 holy Shakti Peethas, where the right foot of Goddess Sati is believed to have fallen. Built in 1501 AD by Maharaja Dhanya Manikya, the square sanctum is designed in the distinctive Bengali Kurma (tortoise-shaped) Chala style. The sacred Kalyan Sagar lake behind the temple shelters endangered Bostami softshell giant freshwater turtles.', 'spiritual', 23.5117, 91.4994, 'Located in Udaipur, 55 km from Agartala. Frequent trains and buses connect Agartala with Udaipur railway station (3 km from the temple).', 'Open daily 5:00 AM to 9:00 PM. Footwear must be deposited at the outer entrance. Peda sweets offered as prasad are famous. The annual Diwali Mela draws over two hundred thousand devotees.', None, 'https://tripuratourism.gov.in/', place_image('tripura-sundari-temple')),
        (43, 36, 'chabimura-rock-carvings', 'Chabimura Rock Carvings, Amarpur', 'Famous as the \'Amazon of Tripura\', Chabimura features colossal 15th-century rock-cut carvings of Goddess Mahishasuramardini (Durga) and Lord Shiva sculpted directly onto the towering vertical sandstone cliffs along the banks of the Gomati River, surrounded by dense virgin subtropical rainforest.', 'nature', 23.5350, 91.6850, 'Located near Amarpur in Gomati district, about 82 km from Agartala. Accessible by boat ride up the Gomati river from the Amarpur boat jetty.', 'Reached via guided motorboat safari through the river gorge. Best visited between October and April when water levels are calm and clear. Carry sun protection and insect repellent.', None, 'https://tripuratourism.gov.in/', place_image('chabimura-rock-carvings')),
        (44, 39, 'jampui-hills', 'Jampui Hills (Land of Eternal Spring)', 'The highest mountain range in Tripura (rising to 3,200 ft at Betlingchhip peak), bordering Mizoram. Famed as the \'Land of Eternal Spring\' for its cool year-round climate, fragrant orange and betel nut orchards, tranquil Mizo tribal villages (Vanghmun), and panoramic vantage points offering sunrise views across the Chittagong Hill Tracts.', 'nature', 23.9500, 92.2833, 'Located 200 km from Agartala via Dharmanagar (65 km from Dharmanagar). Well connected by road; state transport buses and private shared jeeps operate from Dharmanagar.', 'Tourism department tourist lodges are available at Vanghmun. The annual Orange & Tourism Festival in November/December is the prime cultural celebration.', None, 'https://tripuratourism.gov.in/', place_image('jampui-hills')),
        (45, 40, 'pilak-archaeological-site', 'Pilak Archaeological Site, Jolaibari', 'A fascinating historical crossroads dating from the 8th to 12th centuries, showcasing the peaceful coexistence of Buddhist and Hindu traditions. Excavated stupas, terracotta plaques, and colossal sandstone statues of Avalokiteshvara, Buddha, Surya, and Mahishasuramardini reflect a remarkable fusion of Pala and indigenous Arakanese art.', 'heritage', 23.1833, 91.5667, 'Located in Jolaibari, 100 km south of Agartala and 30 km from Belonia. Accessible by road via NH-8.', 'Maintained by the Archaeological Survey of India (ASI). Open daily sunrise to sunset. An annual archaeological and cultural festival is organised here every winter.', None, 'https://tripuratourism.gov.in/', place_image('pilak-archaeological-site')),
        (46, 41, 'dumboor-lake', 'Dumboor Lake, Gandacherra', 'A breathtaking water body spanning 41 square kilometres at the confluence of the Raima and Sarma rivers, forming the source of the Gomati River. Shaped like Lord Shiva’s small drum (Dambur), the lake is dotted with 48 emerald-green hillock islands, vibrant winter migratory waterbirds, and scenic boat safaris.', 'nature', 23.4500, 91.8000, 'Located in Dhalai district near Amarpur/Gandacherra, 120 km from Agartala. Reachable by road via Amarpur or Ambassa.', 'Motorboats and paddle boats are available for island exploration. Water sports facilities and eco-cottages operate on Narkel Kunja island. The sacred Tirthamukh pilgrimage site is adjacent.', None, 'https://tripuratourism.gov.in/', place_image('dumboor-lake')),
        (47, 43, 'hidimba-devi-temple', 'Hidimba Devi Temple, Manali', 'An extraordinary 1553 AD pagoda-style wooden temple dedicated to Hidimba Devi, wife of Bhima from the Mahabharata. Nestled inside a dense sanctuary of towering deodar cedar trees (Dhungari Van Vihar), the temple features three tiered wooden roofs crowned with a brass cone, intricate wooden carvings of animals and deities, and wooden door lintels.', 'spiritual', 32.2483, 77.1811, 'Located 2.5 km from Manali town center (Mall Road). Easily accessible on foot or by auto-rickshaw/taxi through Dhungari.', 'Open daily 8:00 AM to 6:00 PM. Free entry. Footwear must be removed at the wooden threshold. Beautiful walking trails lead through the surrounding deodar forest. Last verified: October 2026.', None, 'https://himachaltourism.gov.in/', place_image('hidimba-devi-temple')),
        (48, 43, 'rohtang-pass', 'Rohtang Pass & Solang Valley', 'A legendary high-altitude mountain pass at 3,978 metres (13,058 ft) on the Pir Panjal range, connecting the lush Kullu Valley with the arid high-altitude Lahaul and Spiti valleys. Offering breathtaking 360-degree panoramas of snow-capped peaks, glaciers, and cascading waterfalls.', 'nature', 32.3716, 77.2466, 'Located 51 km north of Manali along the Leh-Manali Highway. Solang Valley is 14 km from Manali. Accessible by licensed tourist taxis from Manali.', 'Seasonally open from late May/June to mid-November (strictly closed by heavy snow rest of year). Mandatory online NGT vehicle permit required. Closed on Tuesdays for maintenance. High-altitude mountain weather changes rapidly. Last verified: October 2026.', None, 'https://himachaltourism.gov.in/', place_image('rohtang-pass')),
        (49, 44, 'key-monastery', 'Key Monastery (Kye Gompa), Spiti', 'A dramatic 1,000-year-old Tibetan Buddhist monastery perched fort-like atop a conical hill at 4,166 metres (13,668 ft) overlooking the Spiti River. The largest monastery in Spiti and a prime training center for lamas of the Gelugpa sect, featuring ancient prayer halls, sacred thangkas, manuscripts, and monks\' quarters.', 'spiritual', 32.2981, 78.0125, 'Located 14 km north of Kaza in Spiti Valley. Reachable by taxi or local bus from Kaza town.', 'Open daily 6:00 AM to 6:00 PM. Free entry. High altitude (4,166 m)—take time ascending stone stairways. Respect prayer halls and silence during morning puja. Photography prohibited in inner sanctum. Last verified: October 2026.', None, 'https://himachaltourism.gov.in/', place_image('key-monastery')),
        (50, 44, 'chandratal-lake', 'Chandratal Lake (Lake of the Moon)', 'A crescent-shaped high-altitude glacial lake at 4,250 metres (13,940 ft) in the Spiti Valley near Kunzum Pass. Revered in Hindu mythology as the spot from where Yudhishthira ascended to heaven in his chariot, the crystal-clear waters change colors from turquoise green to sapphire blue throughout the day, framed by the Chandra Bhaga mountain range.', 'nature', 32.4824, 77.6167, 'Located 115 km from Kaza and 140 km from Manali via the Rohtang/Atal Tunnel and Batal. Reached by road up to the parking point followed by a scenic 1.5 km flat trek to the lake shores.', 'Strictly accessible from late June/July to mid-September only (snowbound and road-closed for 9 months). High-altitude pass access requires 4x4 and acclimatization. Camping directly at the lake shore is prohibited (eco-camps operate 3 km before). Last verified: October 2026.', None, 'https://himachaltourism.gov.in/', place_image('chandratal-lake')),
        (51, 44, 'tabo-monastery', 'Tabo Monastery (Ajanta of the Himalayas)', 'Founded in 996 AD by the Buddhist king and scholar Yeshe-Ö, Tabo is the oldest continuously operating Buddhist enclave in India and the Himalayas. Nestled in Spiti at 3,280 m, its nine mud-brick temples house extraordinary 10th-century stucco statues, clay sculptures of the Vairochana cycle, and exquisite wall frescoes on UNESCO\'s tentative World Heritage list.', 'heritage', 32.0928, 78.3844, 'Located in Tabo village, 48 km east of Kaza along the Kaza-Sumdo-Shimla road. Regular bus and taxi services operate from Kaza and Reckong Peo.', 'Open daily 6:00 AM to 5:00 PM (except during monks\' afternoon meditation). Free entry. No flash photography inside mud-brick shrines to preserve ancient murals. On UNESCO tentative list. Last verified: October 2026.', 10, 'https://whc.unesco.org/en/tentativelists/6075/', place_image('tabo-monastery')),
        (52, 46, 'khajjiar-lake', 'Khajjiar (Mini Switzerland of India)', 'A picturesque saucer-shaped alpine meadow at 1,920 metres, cradled by dense deodar cedar forests and overlooked by snow-clad Himalayan ranges. At its center lies Khajjiar Lake with a floating weed island, alongside the 12th-century wooden temple of Khajji Nag adorned with intricate wood carvings depicting the Pandavas.', 'nature', 32.5558, 76.0656, 'Located 24 km from Dalhousie and 22 km from Chamba. Readily accessible by road via taxi or scenic local bus from Dalhousie.', 'Open year-round; meadows are green and blooming from April to October and snow-covered from December to February. Horse riding, nature walks, and Zorbing are available. Last verified: October 2026.', None, 'https://himachaltourism.gov.in/', place_image('khajjiar-lake')),
        (53, 48, 'prashar-lake', 'Prashar Lake & Temple, Mandi', 'A mystical high-altitude lake at 2,730 metres (8,956 ft) surrounded by the Dhauladhar mountain range, featuring a unique circular floating reed island that slowly changes its position throughout the year. On the lake bank stands a three-tiered pagoda-style wooden temple built in the 14th century by Raja Bansen of Mandi, dedicated to Sage Prashar.', 'nature', 31.7547, 77.1008, 'Located 49 km north of Mandi town. Accessible by road via Bagi or Kataula; local taxis and a daily bus service connect Mandi to the lake.', 'The depth of the lake remains unmeasured to this day. Simple temple guesthouse and forest rest house accommodation is available nearby. Beautiful views of the snow-clad Pir Panjal and Dhauladhar ranges. Last verified: October 2026.', None, 'https://himachaltourism.gov.in/', place_image('prashar-lake')),
        (54, 15, 'taj-mahal', 'Taj Mahal, Agra', 'The sublime white marble mausoleum built between 1631 and 1648 by Mughal Emperor Shah Jahan in memory of his favourite wife Mumtaz Mahal. Standing on the southern bank of the Yamuna River, it is an internationally revered masterpiece of symmetry, inlaid semi-precious stones (pietra dura), and Islamic architecture, inscribed as a UNESCO World Heritage Site.', 'heritage', 27.1751, 78.0421, 'Located 200 km from Delhi. High-speed Gatimaan Express and Vande Bharat trains reach Agra Cantt in 100 minutes; the Yamuna Expressway offers a 3-hour drive.', 'Open sunrise to sunset (strictly closed on Fridays). Mandatory pre-booking online via the ASI portal (tickets include shoe covers and water). Large bags, tripods, food, smoking, and drone cameras are prohibited. Sunrise offers the quietest, coolest visiting experience. Last verified: October 2026.', 6, 'https://whc.unesco.org/en/list/252/', place_image('taj-mahal')),
        (55, 21, 'qutub-minar', 'Qutb Minar Complex, Delhi', 'A monumental 72.5-metre-high fluted red and buff sandstone victory tower begun in 1192 by Qutb-ud-din Aibak, marking the start of Muslim rule in Delhi. Surrounded by ancient funerary structures, the Alai Darwaza gateway, Quwwat-ul-Islam mosque, and the legendary 4th-century rust-resistant Gupta iron pillar.', 'heritage', 28.5245, 77.1855, 'Located in Mehrauli, South Delhi. Accessible via Qutab Minar Metro Station on the Yellow Line, followed by a 5-minute auto-rickshaw or 10-minute walk.', 'Open daily sunrise to sunset. Ticketed entry via ASI online portal or QR code at entrance (₹50 Indians, ₹550 foreign visitors). Paved stone walkways with illumination in the evening. Last verified: October 2026.', 7, 'https://whc.unesco.org/en/list/233/', place_image('qutub-minar')),
        (56, 21, 'humayuns-tomb', 'Humayun’s Tomb, Delhi', 'Commissioned in 1558 by Emperor Humayun’s chief consort Empress Bega Begum and designed by Persian architect Mirak Mirza Ghiyas, this majestic red sandstone and white marble garden-tomb was the first grand dynastic mausoleum of the Mughal Empire and the direct architectural precursor to the Taj Mahal.', 'heritage', 28.5933, 77.2507, 'Located in Nizamuddin East, New Delhi. Accessible via JLN Stadium Metro Station (Violet Line) or Hazrat Nizamuddin Railway Station.', 'Open daily sunrise to sunset. Book online on the ASI portal for faster entry. Allow 2 hours to explore the central tomb, Isa Khan’s octagonal tomb, and the renovated Sunder Nursery adjacent. Last verified: October 2026.', 8, 'https://whc.unesco.org/en/list/232/', place_image('humayuns-tomb')),
        (57, 54, 'cellular-jail', 'Cellular Jail National Memorial, Port Blair', 'The infamous colonial prison known as Kālā Pānī, built by the British between 1896 and 1906 to exile Indian freedom fighters and political dissidents. Designed on a panopticon radiating model with seven wings from a central watchtower, it now stands as a sacred national memorial to India\'s freedom struggle.', 'heritage', 11.6738, 92.7478, 'Located at Atlanta Point in Port Blair, 4 km from Veer Savarkar International Airport. Accessible by taxi, auto-rickshaw, or city bus.', 'Open Tuesday to Sunday 9:00 AM to 5:00 PM (closed on Mondays and national holidays). Ticketed entry. The moving sound and light show operates in Hindi and English every evening. Last verified: October 2026.', None, 'https://tourism.andamannicobar.gov.in/', place_image('cellular-jail')),
        (58, 54, 'radhanagar-beach', 'Radhanagar Beach (Beach No. 7), Havelock', 'Crowned repeatedly as one of Asia\'s most spectacular beaches, Radhanagar stretches for over two kilometers on the western coast of Swaraj Dweep (Havelock Island). Famed for powdery white sands, crystal-clear turquoise waters with gentle surf, and an unbroken backdrop of ancient tropical mahua and padauk rainforest trees.', 'beach', 11.9842, 92.9558, 'Reached via government ferry or private catamarans from Port Blair to Havelock (90 mins), then a 20-minute taxi or rented scooter ride across the island.', 'Open sunrise to sunset; swimming is allowed until 5:00 PM under lifeguard supervision. Free entry. Changing rooms, shower facilities, and eco-cafes available. Outstanding sunset viewpoint over the Bay of Bengal. Last verified: October 2026.', None, 'https://tourism.andamannicobar.gov.in/', place_image('radhanagar-beach')),
        (59, 26, 'rock-garden-chandigarh', 'Nek Chand’s Rock Garden, Chandigarh', 'A world-famous 40-acre visionary folk-art sculpture park created secretly over eighteen years by road inspector Nek Chand. Built entirely from industrial and urban domestic waste—broken glass bangles, ceramic tiles, toilet fixtures, discarded electrical plugs, and river stones—arranged into courtyards, narrow gorges, waterfalls, and whimsical armies of dancing figures.', 'culture', 30.7525, 76.8064, 'Located in Sector 1 between Sukhna Lake and the Capitol Complex. Easily reached by auto-rickshaw, cab, or city bus from anywhere in Chandigarh.', 'Open daily 9:00 AM to 7:00 PM (April to September) and 9:00 AM to 6:00 PM (October to March). Tickets: ₹30 for adults, ₹10 for children. Walking involves low doorways, stone steps, and maze-like open-air courtyards. Last verified: October 2026.', None, 'https://chandigarhtourism.gov.in/', place_image('rock-garden-chandigarh')),
        (62, 60, 'red-fort-delhi', 'Red Fort (Lal Qila), Delhi', 'The colossal octagonal citadel constructed in red sandstone between 1638 and 1648 by Mughal Emperor Shah Jahan as the seat of the Mughal Empire. Inscribed as a UNESCO World Heritage Site, it features the monumental Lahori Gate, Chhatta Chowk bazaar, Diwan-i-Aam (Hall of Public Audience), the exquisite marble Diwan-i-Khas, and the Stream of Paradise (Nahr-i-Bihisht).', 'heritage', 28.6562, 77.2410, 'Located in Old Delhi facing Chandni Chowk. Direct access via Lal Quila Metro Station on the Violet Line or Chandni Chowk on the Yellow Line.', 'Open Tuesday to Sunday sunrise to sunset (closed on Mondays). Pre-booking online via the ASI portal is required (₹50 Indians, ₹550 foreign visitors). High-security screening at Lahori Gate entrance. Allow 2.5–3 hours for exploration. Last verified: October 2026.', 11, 'https://delhitourism.gov.in/', place_image('red-fort-delhi')),
        (63, 21, 'india-gate', 'India Gate & Kartavya Path', 'The monumental 42-metre-high triumphal arch designed by Sir Edwin Lutyens, commemorating 84,000 soldiers of the British Indian Army who died in the First World War. Standing at the eastern terminus of the revitalized Kartavya Path, it features the eternal flame of the National War Memorial, reflecting pools, and illuminated public lawns that form the center of evening public life in the capital.', 'culture', 28.6129, 77.2295, 'Located in Central New Delhi. Reachable via Central Secretariat or Barakhamba Road Metro stations, followed by an auto-rickshaw or short walk.', 'Open 24 hours daily. Free public access. Beautifully illuminated every evening from 7:00 PM to 9:30 PM. Pedestrian underpasses and wide lawns make it ideal for family evening walks. Last verified: October 2026.', None, 'https://delhitourism.gov.in/', place_image('india-gate')),
        (64, 22, 'dal-lake', 'Dal Lake & Mughal Terraces, Srinagar', 'The jewel of Kashmir spanning 18 square kilometers, framed by the soaring Zabarwan and Pir Panjal mountain ranges. Famed for its handcrafted cedarwood houseboats, colourful floating vegetable markets at dawn, gliding shikara gondolas, and the terraced cascades, fountains, and chinars of the historic Mughal Gardens (Shalimar, Nishat, Chashme Shahi) on UNESCO\'s tentative World Heritage list.', 'nature', 34.0837, 74.8732, 'Situated in central Srinagar, 15 km from Sheikh ul-Alam International Airport. Boulevard Road skirts the entire western and northern shorelines.', 'Open year-round. Shikara rides operate from multiple ghats along Boulevard Road (standard government rates apply). The floating vegetable market operates between 5:00 AM and 7:00 AM near Mir Behri. Mughal gardens have a nominal entry fee. Last verified: October 2026.', 12, 'https://jandktourism.jk.gov.in/', place_image('dal-lake')),
        (65, 70, 'gulmarg-gondola', 'Gulmarg Meadow & Mount Apharwat Gondola', 'Known as the "Meadow of Flowers", Gulmarg sits at 2,650 metres in the Pir Panjal range, transforming from an alpine summer wildflower haven into Asia\'s premier deep-powder skiing resort in winter. Home to the Gulmarg Gondola—one of the world\'s highest operating cable cars—transporting visitors in two stages up to 4,000 metres on the snowy shoulder of Mount Apharwat.', 'nature', 34.0484, 74.3805, 'Located 51 km west of Srinagar (approx. 1.5–2 hour drive). Taxis operate from Srinagar to Tangmarg, with snow-chain jeeps required up to Gulmarg during winter months.', 'Gondola operates daily 9:00 AM to 5:00 PM (weather permitting). Phase 1 reaches Kongdori (3,050 m); Phase 2 reaches Apharwat Peak (4,000 m). Gondola tickets must be booked strictly online in advance via the official J&K Cable Car Corporation portal. Warm alpine gear mandatory in winter. Last verified: October 2026.', None, 'https://jandktourism.jk.gov.in/', place_image('gulmarg-gondola')),
        (66, 79, 'vaishno-devi', 'Shri Mata Vaishno Devi Shrine, Katra', 'One of India\'s most revered Hindu pilgrimage sanctuaries, situated in a holy natural cave at an elevation of 1,585 metres in the folds of the sacred Trikuta Mountains. Millions of devotees undertake the 13 km trek from the base camp of Katra to seek the divine blessings of the three natural rock formations (Pindies) representing Mahakali, Mahalakshmi, and Mahasaraswati.', 'spiritual', 33.0308, 74.9490, 'Katra base town has its own major railway station (Shri Mata Vaishno Devi Katra) directly connected to Delhi and major cities. Helicopter services and battery cars operate from Katra to Sanjichhat.', 'Open 24 hours year-round. Yatra registration slip/RFID card is mandatory before commencing the trek (obtainable free online or at Katra counters). The 13 km paved path features illumination, drinking water, medical kiosks, and pony/palki options. Last verified: October 2026.', None, 'https://jandktourism.jk.gov.in/', place_image('vaishno-devi')),
        (67, 71, 'martand-sun-temple', 'Martand Sun Temple, Anantnag', 'The monumental 8th-century stone temple commissioned by the warrior emperor Lalitaditya Muktapida of the Karkota dynasty, dedicated to Surya (the Sun God). Perched atop a high plateau overlooking the entire Kashmir Valley, its majestic colonnaded courtyard, Roman-influenced fluted pillars, and Greek-Gandharan arches stand as an extraordinary pinnacle of classical Kashmiri temple architecture.', 'heritage', 33.7461, 75.2206, 'Located near Mattan, 9 km from Anantnag town and 64 km south of Srinagar along the road toward Pahalgam. Readily accessible by taxi or local bus.', 'ASI protected monument. Open daily sunrise to sunset. Free entry. The plateau offers panoramic views of the Pir Panjal mountains and surrounding apple orchards. Beautiful late-afternoon golden hour light. Last verified: October 2026.', None, 'https://jandktourism.jk.gov.in/', place_image('martand-sun-temple')),
        (68, 24, 'thiksey-monastery', 'Thiksey Monastery (Mini Potala of Ladakh)', 'A spectacular twelve-story Tibetan Buddhist monastery of the Gelugpa (Yellow Hat) order, cascading down a picturesque hill at 3,600 metres overlooking the Indus River valley. Resembling the Potala Palace of Lhasa, it houses ten temples, monks\' quarters, assembly halls, and a famous two-story-high (15-metre) serene statue of Maitreya Buddha installed to commemorate the 1970 visit of the 14th Dalai Lama.', 'spiritual', 34.0577, 77.6669, 'Located 19 km southeast of Leh along the Manali-Leh Highway. Reachable in 30 minutes by taxi or local bus from Leh.', 'Open daily 6:00 AM to 6:00 PM. Modest entry fee (₹50). Visitors are welcomed to witness the atmospheric 7:00 AM morning prayer assembly with deep chanting, conch horns, and cymbals. Modest attire covering shoulders and knees is strictly required. Last verified: October 2026.', None, 'https://ladakh.gov.in/tourism/', place_image('thiksey-monastery')),
        (69, 24, 'pangong-tso', 'Pangong Tso (High Altitude Glacial Lake)', 'An endorheic, high-altitude saline lake sitting at a breathtaking 4,350 metres (14,270 ft) in the Himalayas, spanning 134 km across the Indo-Tibetan border. Famed worldwide for its ever-shifting colours—transitioning from deep emerald green to sparkling azure and cobalt blue against bare terracotta-hued mountain massifs.', 'nature', 33.7595, 78.6674, 'Located 160 km from Leh via the high mountain pass of Chang La (5,360 m). Typically visited as an overnight trip in a private 4x4 taxi from Leh.', 'Inner Line Permit (ILP) is mandatory for domestic travelers; Protected Area Permit (PAP) for foreign nationals, arranged in Leh. Seasonally accessible from May to October (freezes completely solid in winter with sub-zero temperatures down to -30°C). Eco-camps operate at Spangmik village. Last verified: October 2026.', None, 'https://ladakh.gov.in/tourism/', place_image('pangong-tso')),
        (70, 89, 'diskit-monastery', 'Diskit Monastery & Hunder Sand Dunes', 'The oldest and largest Buddhist monastery in the Nubra Valley, founded in the 14th century by Changzem Tserab Zangpo. Perched on a craggy cliff above the floodplains of the Shyok River, it is dominated by an awe-inspiring 32-metre gilded statue of Jampa (Maitreya) Buddha. Nearby at Hunder lie silver cold-desert sand dunes where shaggy double-humped Bactrian camels roam.', 'spiritual', 34.5436, 77.5606, 'Located 120 km north of Leh via the legendary Khardung La pass (5,359 m). Requires a 4x4 or high-clearance vehicle journey of 4–5 hours.', 'Inner Line Permit (ILP) required. Open daily 7:00 AM to 6:00 PM. Double-humped camel safari rides at Hunder dunes operate in morning and late afternoon. Respect monastery dress code. Last verified: October 2026.', None, 'https://ladakh.gov.in/tourism/', place_image('diskit-monastery')),
        (71, 91, 'bangaram-atoll', 'Bangaram Atoll & Coral Reef Lagoon', 'A tear-shaped, uninhabited tropical coral island surrounded by a shallow lagoon of glowing turquoise and aquamarine waters, enclosed by a living coral reef in the Arabian Sea. Renowned internationally for pristine white-sand shores, phosphorescent plankton glowing at night, sea turtles, stingrays, and world-class scuba diving over untouched coral gardens.', 'beach', 10.9419, 72.2894, 'Flights operate from Kochi to Agatti Island airport, followed by a scenic 45-minute speedboat ride across the open lagoon to Bangaram.', 'Entry permit from the Lakshadweep Administration is mandatory for all visitors, arranged through verified tourism operators or resort bookings. Scuba diving, kayaking, and reef snorkelling operate with certified PADI divemasters. Best visited October to May. Last verified: October 2026.', None, 'https://lakshadweep.gov.in/tourism/', place_image('bangaram-atoll')),
        (81, 26, 'sukhna-lake', 'Sukhna Lake & Shivalik Promenade', 'A picturesque 3-square-kilometer rain-fed reservoir created in 1958 at the foothills of the Shivaliks, conceived by Le Corbusier as an uncommercialized sanctuary for quiet contemplation. Features a scenic 2-mile walking promenade, swan paddleboats and shikaras, open-air cafes, and a winter haven for Siberian migratory ducks and cranes.', 'nature', 30.7422, 76.8183, 'Located in Sector 1, accessible by taxi, auto-rickshaw, or city bus, 5 km from Chandigarh railway station.', 'Open 24 hours daily; boating operates 9:30 AM to 6:00 PM. Boating tickets: ₹100–₹400 depending on boat type. Motorized watercraft are strictly prohibited to preserve water quality and birdlife. Sunrise and sunset are the most popular hours. Last verified: October 2026.', None, 'https://chandigarhtourism.gov.in/', place_image('sukhna-lake')),
        (82, 26, 'rose-garden-chandigarh', 'Zakir Hussain Rose Garden, Chandigarh', 'Asia’s largest rose garden, spanning 30 landscaped acres in Sector 16. Named after India\'s former president Dr. Zakir Hussain, the garden showcases over 50,000 rose bushes across 825 distinct varieties, alongside carved lawns, fountains, and trees of medicinal importance. The annual three-day Rose Festival in February is the city’s premier cultural fair.', 'nature', 30.7472, 76.7844, 'Located in Sector 16 along Jan Marg, easily reached from Sector 17 city center on foot or by auto-rickshaw.', 'Open daily 6:00 AM to 8:00 PM. Free entry. Peak blooming season is from December to March. The garden has paved walking paths and illuminated fountains in the evening. Last verified: October 2026.', None, 'https://chandigarhtourism.gov.in/', place_image('rose-garden-chandigarh')),
        (83, 26, 'capitol-complex-open-hand', 'Le Corbusier Capitol Complex & Open Hand', 'The monumental administrative core of Chandigarh, inscribed as a UNESCO World Heritage Site in 2016. Spanning 100 acres against the Shivalik hills, the complex showcases Le Corbusier\'s architectural masterpieces: the High Court, the Secretariat, the Legislative Assembly, and the iconic 26-metre-tall rotating Open Hand Monument, symbolizing peace and reconciliation.', 'heritage', 30.7583, 76.8042, 'Located in Sector 1, northern end of Jan Marg. Guided tours depart from the Tourist Facilitation Center in Sector 1.', 'UNESCO World Heritage component site. Guided walking tours operate three times daily (10:00 AM, 12:00 PM, 3:00 PM). Prior registration with valid photo ID at the Tourist Facilitation Center is required for security clearance. Last verified: October 2026.', 13, 'https://whc.unesco.org/en/list/1321/', place_image('capitol-complex-open-hand')),
        (87, 63, 'akshardham-temple-delhi', 'Swaminarayan Akshardham, Delhi', 'A monumental modern Hindu temple complex inaugurated in 2005 on the banks of the Yamuna River. Built according to ancient Vastu Shastra principles from Rajasthani pink sandstone and Italian Carrara marble without steel or concrete support, it features 234 intricately carved pillars, 148 life-sized stone elephants, the Sahaj Anand water laser fountain show, and an indoor cultural boat ride.', 'spiritual', 28.6127, 77.2773, 'Located on NH-24 in East Delhi. Direct access via Akshardham Metro Station on the Blue Line, with a dedicated pedestrian entry.', 'Open Tuesday to Sunday 9:30 AM to 8:00 PM (closed Mondays). Temple entry is free; exhibition and musical fountain tickets: ₹250 for adults. Electronic items, bags, mobile phones, and cameras are strictly prohibited inside the complex (free secure cloakroom available). Last verified: October 2026.', None, 'https://delhitourism.gov.in/', place_image('akshardham-temple-delhi')),
        (88, 62, 'lotus-temple-delhi', 'Lotus Temple (Bahá’í House of Worship)', 'An architectural wonder designed by Iranian-Canadian architect Fariborz Sahba in the shape of a blooming white lotus flower, open to people of all religious faiths. Completed in 1986, the structure features 27 free-standing marble petals arranged in clusters of three to form nine doors opening onto a central hall capable of holding 2,500 people, surrounded by nine serene blue ponds.', 'spiritual', 28.5535, 77.2588, 'Located in Kalkaji, South Delhi. Accessible via Kalkaji Mandir Metro Station (Violet and Magenta lines), a 5-minute walk away.', 'Open Tuesday to Sunday 9:00 AM to 5:30 PM (closed Mondays). Free entry. Absolute silence is maintained inside the central prayer hall; no religious sermons or musical instruments are permitted. Footwear must be deposited in designated bags at the gate. Last verified: October 2026.', None, 'https://delhitourism.gov.in/', place_image('lotus-temple-delhi')),
        (89, 60, 'jama-masjid-delhi', 'Jama Masjid, Old Delhi', 'India’s largest historic congregational mosque, commissioned by Mughal Emperor Shah Jahan in 1650 and completed in 1656 by 5,000 artisans. Built of red sandstone and white marble with three grand domes, two 40-metre-high minarets, and an expansive courtyard holding 25,000 worshippers, overlooking the vibrant historic lanes of Chandni Chowk.', 'heritage', 28.6507, 77.2334, 'Located in Old Delhi, 500 m west of the Red Fort. Direct access via Jama Masjid Metro Station on the Heritage (Violet) Line.', 'Open daily 7:00 AM to 12:00 PM and 1:30 PM to 6:30 PM (tourists not permitted during prayer times). Free entry; nominal camera fee of ₹300. Modest dress covering shoulders and legs required (robes provided at gate). Climbing the southern minaret offers panoramic views over Old Delhi. Last verified: October 2026.', None, 'https://delhitourism.gov.in/', place_image('jama-masjid-delhi')),
        (90, 21, 'bangla-sahib-delhi', 'Gurudwara Bangla Sahib, New Delhi', 'One of the most prominent historic Sikh shrines in India, originally the 17th-century bungalow (haveli) of Raja Jai Singh of Amber, associated with the eighth Sikh Guru, Guru Har Krishan. Renowned for its dazzling golden dome, serene sacred water pool (Sarovar) believed to have healing properties, and a 24/7 community mega-kitchen (Langar) that serves free wholesome hot meals to over 30,000 visitors every day regardless of religion or background.', 'spiritual', 28.6263, 77.2090, 'Located on Ashoka Road near Connaught Place. Accessible via Patel Chowk or Shivaji Stadium metro stations (a 5-minute walk).', 'Open 24 hours daily. Free entry and free community dining (Langar). Head coverings and modest attire are mandatory for all visitors (scarves provided free at entrance). Footwear must be deposited at the shoe counter. Last verified: October 2026.', None, 'https://delhitourism.gov.in/', place_image('bangla-sahib-delhi')),
        (91, 71, 'pahalgam-betaab-valley', 'Pahalgam & Betaab Valley, Lidder River', 'The world-famous "Valley of the Shepherds" at 2,130 m along the crystalline glacial Lidder River in South Kashmir. Named after the hit Bollywood movie Betaab shot there, the valley is framed by dense deodar and pine forests, rushing mountain torrents, horse riding trails to Baisaran ("Mini Switzerland"), and serves as the primary base for the sacred annual Amarnath Cave Yatra.', 'nature', 34.0150, 75.3150, 'Located 95 km southeast of Srinagar (approx. 2.5-hour drive via Anantnag and the apple valley highway). Accessible by private taxi or shared cab.', 'Open year-round; summer offers pleasant green meadows, winter brings thick snow. Local pony rides and union taxis operate for sightseeing to Aru Valley, Betaab Valley, and Chandanwari. Trout fishing permits can be obtained from the Fisheries Department. Last verified: October 2026.', None, 'https://jandktourism.jk.gov.in/', place_image('pahalgam-betaab-valley')),
        (92, 22, 'shankaracharya-temple', 'Shankaracharya Temple, Srinagar', 'An ancient stone temple perched atop the forested Shankaracharya Hill (Takht-e-Suleiman) at an elevation of 1,100 feet above the valley floor. Dedicated to Lord Shiva and associated with the visit of the philosopher Adi Shankara in the 8th century, the octagonal stone sanctum commands magnificent 360-degree panoramic views of Srinagar city, Dal Lake, and the Pir Panjal mountains.', 'spiritual', 34.0858, 74.8475, 'Located in southeast Srinagar. Reached by road up to the base parking, followed by a climb of 243 stone steps to the summit shrine.', 'Open daily 6:00 AM to 8:00 PM. High-security checkpoint at entrance; cameras, mobile phones, and electronic devices are strictly prohibited and must be left in vehicles. Wear comfortable walking shoes for the 243 stone steps. Breathtaking morning vistas of Dal Lake. Last verified: October 2026.', None, 'https://jandktourism.jk.gov.in/', place_image('shankaracharya-temple')),
        (94, 22, 'nishat-shalimar-gardens', 'Shalimar & Nishat Mughal Gardens', 'The twin crowns of Mughal garden architecture on the eastern shores of Dal Lake, created in 1619 by Emperor Jahangir (Shalimar Bagh, "Abode of Love") and in 1633 by Asif Khan (Nishat Bagh, "Garden of Bliss"). Designed as terraced Persian Charbaghs, they feature stone water channels, cascading fountains, marble pavilions, and avenues of majestic Chinar trees overlooking the lake.', 'heritage', 34.1350, 74.8722, 'Located along Boulevard / Foreshore Road in northeast Srinagar, 12 km from city center. Readily accessible by taxi, auto-rickshaw, or shikara boat.', 'UNESCO Tentative List site. Open daily 9:00 AM to 7:00 PM. Nominal entry fee (₹24 per person). Peak beauty in spring (April–May) with blooming flowers and autumn (October–November) when Chinar leaves turn glowing amber and crimson. Last verified: October 2026.', 12, 'https://whc.unesco.org/en/tentativelists/5574/', place_image('nishat-shalimar-gardens')),
        (97, 24, 'khardung-la-pass', 'Khardung La Pass (5,359 m)', 'A legendary mountain pass on the Ladakh Range at an altitude of 5,359 metres (17,582 ft), celebrated globally as one of the highest motorable roads on Earth. Serving as the historic caravan gateway from the Indus Valley into the Nubra Valley and on to the ancient Silk Route, the summit provides sweeping vistas of the snow-clad Karakoram Range.', 'nature', 34.2789, 77.6044, 'Located 39 km north of Leh along the road to Nubra. Reachable by private 4x4 taxi, high-clearance SUV, or rented adventure motorcycle.', 'Inner Line Permit (ILP) required. Due to extremely thin air and low oxygen levels, visitors are strongly advised not to stay at the summit for more than 15–20 minutes. The Army medical center and cafe operate at the pass. Heavy snow can occur unexpectedly even in summer. Last verified: October 2026.', None, 'https://ladakh.gov.in/tourism/', place_image('khardung-la-pass')),
        (98, 24, 'hemis-monastery', 'Hemis Monastery (Changchubling)', 'The largest, richest and most revered Buddhist monastery in Ladakh, belonging to the Drukpa Kagyu lineage. Hidden inside a dramatic gorge 45 km south of Leh, the 17th-century complex contains a sacred golden stupa encrusted with turquoise and pearls, historic thangkas (including the world’s largest silk thangka unfurled once every 12 years), an extensive museum of Buddhist relics, and the venue of the world-famous annual Hemis Tsechu festival.', 'spiritual', 33.9125, 77.7081, 'Located 45 km southeast of Leh along the Indus River valley. Easily accessible by private taxi or local bus via Karu.', 'Open daily 8:00 AM to 6:00 PM. Museum entry fee: ₹50. The monastery courtyard hosts the vibrant 2-day Hemis Festival in June/July featuring sacred Cham masked dances and traditional long-horn trumpets. Last verified: October 2026.', None, 'https://ladakh.gov.in/tourism/', place_image('hemis-monastery')),
        (99, 91, 'agatti-island-lagoon', 'Agatti Island Lagoon & Coral Atoll', 'The primary aviation gateway to Lakshadweep, featuring a 6-km-long coral island with an airstrip extending directly between translucent turquoise lagoons. Renowned for multi-colored coral reefs, shallow calm waters ideal for glass-bottom boat rides, snorkeling with sea turtles, and kayaking in calm inland lagoons.', 'beach', 10.8533, 72.1931, 'Direct daily flights operate from Kochi to Agatti Airport (AGX). Speedboats transfer passengers to other islands like Bangaram and Kadmat from the Agatti jetty.', 'Entry permit from the Lakshadweep Administration is mandatory. Water sports centers provide certified snorkeling gear, scuba diving, and deep-sea fishing charters. Best visited from October to May. Last verified: October 2026.', None, 'https://lakshadweep.gov.in/tourism/', place_image('agatti-island-lagoon')),
        (100, 91, 'kavaratti-island', 'Kavaratti Island & Marine Aquarium', 'The administrative capital of Lakshadweep, famous for its calm lagoons, swaying coconut groves, and rich Islamic heritage with 52 mosques. Features the exquisite 17th-century Ujra Mosque with ceiling carvings from single blocks of driftwood, the Kavaratti Marine Aquarium showcasing endangered live corals, sea anemones, and sharks, and water sports at the Dolphin Dive Center.', 'beach', 10.5667, 72.6333, 'Reached via passenger ship or inter-island helicopter/ferry service from Agatti Island.', 'Permit required. Marine Aquarium open daily 9:00 AM to 5:00 PM. Scuba diving, windsurfing, and glass-bottom boating operate at the lagoon. Last verified: October 2026.', None, 'https://lakshadweep.gov.in/tourism/', place_image('kavaratti-island')),
        (101, 91, 'kadmat-island-diving', 'Kadmat Island & Scuba Diving Reef', 'A slender, teardrop coral island stretching 8 km in length but only 550 m wide, bordered on both east and west by immense shallow lagoons of dazzling turquoise water. Blessed with a massive living coral reef ecosystem, Kadmat is home to India’s premier government-operated water sports and PADI scuba diving center, offering sightings of manta rays, moray eels, and green sea turtles.', 'nature', 11.2333, 72.7833, 'Accessible via speedboat or passenger ferry from Agatti Island (approx. 2.5-hour sea journey across the open lagoon).', 'Entry permit required. The resort operates dive courses and excursions from October to May. Alcohol is strictly prohibited on the island. Pristine beaches with very low tourist density. Last verified: October 2026.', None, 'https://lakshadweep.gov.in/tourism/', place_image('kadmat-island-diving')),
        (102, 26, 'leisure-valley-chandigarh', 'Leisure Valley & Linear Park', 'The emerald lung of Chandigarh, conceived by Le Corbusier as an unbroken 8-kilometre linear green corridor extending from Sector 1 in the north down to the southern sectors along a natural seasonal stream valley. Features walking trails, cycling tracks, indigenous flora, and connects the city\'s premier gardens.', 'nature', 30.75289, 76.79234, 'Stretches across Sectors 1, 3, 10, 16, 23, 36 and 42. Easily accessible from multiple sector entrance points.', 'Open 24 hours daily. Free entry. Popular for morning yoga, walking, and jogging. Beautiful during blooming seasons. Last verified: October 2026.', None, 'https://chandigarhtourism.gov.in/', place_image('leisure-valley-chandigarh')),
        (103, 26, 'garden-of-fragrance', 'Garden of Fragrance', 'A specialized botanical fragrance haven in Sector 36, celebrated for its aromatic flowering plants, shrubs, and fragrant trees. Planted with damask roses, night-blooming jasmine (raat ki rani), motia, champa, haar-shringar, and mehendi, filling the evening air with natural perfume.', 'nature', 30.73267, 76.75721, 'Located in Sector 36-B, accessible via Dakshin Marg and Himalaya Marg.', 'Open daily 5:00 AM to 8:00 PM. Free entry. Early morning and twilight are the best hours to experience the full floral fragrance. Last verified: October 2026.', None, 'https://chandigarhtourism.gov.in/', place_image('garden-of-fragrance')),
        (104, 26, 'hibiscus-garden', 'Hibiscus Garden', 'A 8-acre botanical park in Sector 36 dedicated entirely to the hibiscus family, showcasing over 40 distinct varieties of colorful hybrid hibiscus shrubs that bloom throughout the year alongside towering date palms and weeping willows.', 'nature', 30.73564, 76.75925, 'Located in Sector 36-A, adjacent to the post office and Dakshin Marg.', 'Open daily 6:00 AM to 8:00 PM. Free entry. Quiet paved walking trails, manicured grass lawns, and wooden benches. Last verified: October 2026.', None, 'https://chandigarhtourism.gov.in/', place_image('hibiscus-garden')),
        (105, 26, 'garden-of-palms', 'Garden of Palms', 'A scenic 19.5-acre thematic park in Sector 42 dedicated to the palm family, featuring over 21 species of exotic and indigenous palm trees, meandering cycling tracks, wooden bridges across water bodies, a solar-illuminated plaza, and an adventure play area.', 'nature', 30.72561, 76.73706, 'Located in Sector 42 near the lake, accessible via Shanti Path.', 'Open daily 6:00 AM to 8:00 PM. Free entry. Has extensive parking and dedicated cycling paths. Last verified: October 2026.', None, 'https://chandigarhtourism.gov.in/', place_image('garden-of-palms')),
        (106, 26, 'topiary-park', 'Topiary Park', 'An imaginative landscape park in Sector 35 created in 1987, featuring ornamental bushes and creepers meticulously sculpted into whimsical shapes of animals including elephants, bears, deer, and geometric arches for children and families.', 'nature', 30.72686, 76.76125, 'Located in Sector 35-A, accessible via Jan Marg.', 'Open daily 6:00 AM to 8:00 PM. Free entry. Features open play areas and ornamental shrubs. Last verified: October 2026.', None, 'https://chandigarhtourism.gov.in/', place_image('topiary-park')),
        (107, 26, 'terrace-garden-chandigarh', 'Terraced Garden & Musical Fountain', 'A beloved 10-acre multi-tiered terraced garden in Sector 33 established in 1979. Famed for its colorful floral terraces, seasonal chrysanthemum shows, and an illuminated evening musical fountain that dances to Indian classical and folk melodies.', 'nature', 30.71442, 76.77164, 'Located in Sector 33-B, near Shanti Path and Subhash Chander Bose Marg.', 'Open daily 5:30 AM to 9:00 PM. Free entry. The musical fountain operates in the evening (7:00 PM to 8:30 PM). The annual Chrysanthemum Show in December is a major event. Last verified: October 2026.', None, 'https://chandigarhtourism.gov.in/', place_image('terrace-garden-chandigarh')),
        (108, 26, 'shanti-kunj', 'Shanti Kunj Garden', 'A peaceful noise-free garden sanctuary situated in Sector 16 between the Rose Garden and Cricket Stadium. Divided into five tranquil zones by a natural stream, planted with medicinal herbs, weeping willows, and flowering trees offering quiet shade.', 'nature', 30.7490, 76.7865, 'Located in Sector 16, within walking distance from Zakir Hussain Rose Garden.', 'Open daily 5:00 AM to 8:00 PM. Free entry. Strictly maintained as a quiet contemplation zone. Last verified: October 2026.', None, 'https://chandigarhtourism.gov.in/', place_image('shanti-kunj')),
        (109, 26, 'bougainvillea-garden', 'Bougainvillea Garden', 'A sprawling 20-acre garden established in 1976 in Sector 3, showcasing over 65 vibrant varieties of bougainvillea trained over arches, pavilions, and bowers, interspersed with flowering gulmohar, jacaranda, and amaltas trees.', 'nature', 30.7580, 76.7910, 'Located in Sector 3 along Uttar Marg, near the War Memorial.', 'Open daily 6:00 AM to 8:00 PM. Free entry. Peak blooming occurs in spring and autumn when the arches are smothered in magenta, crimson, white, and orange flowers. Last verified: October 2026.', None, 'https://chandigarhtourism.gov.in/', place_image('bougainvillea-garden')),
        (110, 26, 'war-memorial-chandigarh', 'Chandigarh War Memorial', 'The largest post-independence war memorial in India, inaugurated in 2006 by former President Dr. A.P.J. Abdul Kalam. Located inside Bougainvillea Garden, the circular pink sandstone monument is inscribed with the names of over 8,450 martyrs of the Indian Army, Navy, and Air Force since 1947.', 'heritage', 30.7585, 76.7905, 'Located within Bougainvillea Garden in Sector 3, accessible via Uttar Marg.', 'Open daily 6:00 AM to 8:00 PM. Free entry. Solemn national monument with eternal flame and ceremonial wreaths. Last verified: October 2026.', None, 'https://chandigarhtourism.gov.in/', place_image('war-memorial-chandigarh')),
        (111, 26, 'sector-17-plaza', 'Sector 17 City Centre & Plaza', 'The bustling pedestrian heart of Chandigarh, planned as the city’s civic and commercial center. Free of motorized vehicles, the plaza features broad paved avenues, modernist concrete colonnades, open-air amphitheaters, an illuminated musical fountain, brand boutiques, and traditional street cafes.', 'culture', 30.74105, 76.77902, 'Located in Sector 17, easily reachable by cab, auto-rickshaw, or city bus from anywhere in the city.', 'Open daily 10:30 AM to 9:30 PM. Pedestrian-only zone. Famous for street performers, musical fountain shows in the evening, and North Indian food. Last verified: October 2026.', None, 'https://chandigarhtourism.gov.in/', place_image('sector-17-plaza')),
        (112, 26, 'government-museum-art-gallery', 'Government Museum and Art Gallery', 'Designed by Le Corbusier and opened in 1968, this premier museum houses one of India’s finest collections of ancient Gandharan stone sculptures, Pahari and Mughal miniature paintings, medieval Indian bronzes, and modern Indian art.', 'heritage', 30.7486, 76.7905, 'Located in Sector 10-C, near the Rose Garden and Matka Chowk.', 'Open Tuesday to Sunday 10:00 AM to 4:30 PM (closed Mondays and official holidays). Ticket: ₹30 per adult. Guided tours and museum reference library available. Last verified: October 2026.', None, 'https://chandigarhtourism.gov.in/', place_image('government-museum-art-gallery')),
        (113, 26, 'natural-history-museum-chandigarh', 'Natural History Museum, Chandigarh', 'A fascinating evolutionary science museum in Sector 10 featuring life-sized dinosaur models, fossilized remains from the Shivalik hills, geological displays, the story of human origin, and exhibitions on prehistoric life and human evolution.', 'heritage', 30.7480, 76.7915, 'Located in the Cultural Complex of Sector 10, adjacent to the Government Museum and Art Gallery.', 'Open Tuesday to Sunday 10:00 AM to 4:30 PM (closed Mondays). Ticket: ₹30 per adult. Excellent for families, students, and natural history enthusiasts. Last verified: October 2026.', None, 'https://chandigarhtourism.gov.in/', place_image('natural-history-museum-chandigarh')),
        (114, 26, 'chandigarh-architecture-museum', 'Chandigarh Architecture Museum', 'Housed in a Corbusian modular concrete building in Sector 10, this museum documents the unique founding and planning of Chandigarh through rare original sketches, blueprints, letters between Nehru and Le Corbusier, vintage photographs, and architectural models.', 'heritage', 30.7495, 76.7900, 'Located in the Sector 10 Cultural Complex, within walking distance of the Art Gallery.', 'Open Tuesday to Sunday 10:00 AM to 4:30 PM (closed Mondays). Ticket: ₹10 per person. An indispensable visit for architecture and modern heritage lovers. Last verified: October 2026.', None, 'https://chandigarhtourism.gov.in/', place_image('chandigarh-architecture-museum')),
        (115, 26, 'iaf-heritage-centre-chandigarh', 'Indian Air Force Heritage Centre', 'Inaugurated in 2023 in Sector 18, this state-of-the-art military aviation museum honors the valour and technological history of the Indian Air Force. Displays decommissioned fighter aircraft including the MiG-21, surface-to-air missile systems, flight simulators, and war memorial exhibits.', 'heritage', 30.73919, 76.79096, 'Located in the Government Press Building, Sector 18 along Madhya Marg.', 'Open Tuesday to Sunday 10:00 AM to 6:00 PM (closed Mondays). Entry ticket: ₹50. Cockpit flight simulators available with advance booking at the counter. Last verified: October 2026.', None, 'https://chandigarhtourism.gov.in/', place_image('iaf-heritage-centre-chandigarh')),
        (116, 26, 'le-corbusier-centre-chandigarh', 'Le Corbusier Centre', 'The historic Sector 19 heritage building that served as Le Corbusier’s active architecture and town-planning studio during the creation of Chandigarh. Now a museum preserving his drafting tables, personal notes, original sketches, correspondence, and modernist furniture designed with Pierre Jeanneret.', 'heritage', 30.72982, 76.79954, 'Located in Sector 19-B along Old Architect Building road.', 'Open Tuesday to Sunday 10:00 AM to 5:00 PM (closed Mondays). Entry ticket: ₹20. Essential pilgrimage site for modernist architecture admirers. Last verified: October 2026.', None, 'https://chandigarhtourism.gov.in/', place_image('le-corbusier-centre-chandigarh')),
        (117, 26, 'maison-jeanneret', 'Pierre Jeanneret Museum (Maison Jeanneret)', 'The lovingly restored modernist residence of Swiss architect Pierre Jeanneret (Le Corbusier’s cousin and Chief Architect of Chandigarh), where he lived from 1954 to 1965. Showcases authentic mid-century Chandigarh furniture, teak and cane chairs, working drawings, and personal memorabilia.', 'heritage', 30.7510, 76.8010, 'Located at House No. 57, Sector 5, near the Sukhna Lake green belt.', 'Open Tuesday to Sunday 10:00 AM to 5:00 PM (closed Mondays). Entry ticket: ₹10. Offers intimate glimpses into mid-century design and domestic living in early Chandigarh. Last verified: October 2026.', None, 'https://chandigarhtourism.gov.in/', place_image('maison-jeanneret')),
        (118, 26, 'garden-of-silence', 'Garden of Silence', 'A serene meditative park situated at the tranquil eastern terminus of Sukhna Lake. Features a majestic seated white marble statue of Gautama Buddha surrounded by circular concentric stone terraces, paved meditation walkways, and lush deodars against the Shivalik hills.', 'spiritual', 30.7380, 76.8280, 'Located at the Regulator end (eastern bank) of Sukhna Lake, accessible via Kishangarh Road or the lake promenade.', 'Open daily 6:00 AM to 8:00 PM. Free entry. A favorite retreat for silent morning meditation, yoga, and reflective sunset contemplation away from city bustle. Last verified: October 2026.', None, 'https://chandigarhtourism.gov.in/', place_image('garden-of-silence')),
        (119, 26, 'japanese-garden-chandigarh', 'Japanese Garden, Chandigarh', 'A beautifully designed 13-acre themed park in Sector 31 inaugurated in 2014, reflecting Japanese Zen aesthetics. Features pagoda towers, traditional red Torii gates, cascading waterfalls, Zen meditation rocks, a golden Buddha statue, and underground pedestrian tunnel galleries with Japanese murals.', 'nature', 30.7040, 76.7760, 'Located in Sector 31 along Dakshin Marg, easily reachable from Chandigarh airport or railway station.', 'Open daily 5:00 AM to 10:00 PM. Free entry. The park is illuminated with Japanese lanterns in the evening and features arched bridges across water bodies. Last verified: October 2026.', None, 'https://chandigarhtourism.gov.in/', place_image('japanese-garden-chandigarh')),
        (120, 26, 'butterfly-park-chandigarh', 'Butterfly Park, Chandigarh', 'A 7-acre dedicated ecological sanctuary in Sector 26 created to conserve and nurture native butterfly species. Planted with host and nectar plants like marigolds, citrus, and lantana, the park hosts over 35 species of colorful butterflies including swallowtails, monarchs, and blue pansies.', 'nature', 30.7310, 76.8080, 'Located in Sector 26 opposite the Chandigarh College of Engineering and Technology.', 'Open daily 9:00 AM to 5:00 PM. Free entry. Best visited during sunny morning hours from March to May and September to November when butterflies are most active. Last verified: October 2026.', None, 'https://chandigarhtourism.gov.in/', place_image('butterfly-park-chandigarh')),
        (297, 6, 'colva-beach', 'Colva Beach', 'South Goa’s longest and most celebrated swimmable beach — a four-kilometre crescent of pale sand beneath swaying palms in the heart of Salcete. Sheltered by a low laterite headland at its northern end, Colva pairs gentle, lifeguard-patrolled swimming with a lively seafront of heritage beach shacks serving Goan fish thalis, a vibrant evening flea market, and the white steeple of Our Lady of Grace Church rising over the fishing village behind the shore.', 'beach', 15.2922, 73.9830, 'About 38 km south of Panaji and 12 km from Margao junction via local buses, taxis and the South Goa Circle Route; Dabolim (Mopa-served) airport and the Konkan Railway’s Madgaon station are both close by.', 'Free public access; lifeguards on station during season. November to February offers calm, clear water; monsoon seas are dangerous for swimming. Evening beach market runs daily; keep valuables with your shack table and respect flagged zones. Last verified: November 2026.', None, 'https://www.goa-tourism.com/', place_image('colva-beach')),
        (298, 6, 'cotigao-wildlife-sanctuary', 'Cotigao Wildlife Sanctuary', 'Goa’s second-largest sanctuary protects a swathe of dense, old-growth Southern Monsoon forest in the Canacona hills, where giant trees rise 100–150 feet and light filters onto a carpet of lianas and orchids. Home to the endangered black-naped hare, four-horned antelope, spotted deer, slender loris, flying squirrels and the Malabar pied hornbill, it is crossed by the Mumbai–Kanyakumari highway for nearly 30 km and holds a nature interpretation centre with a canopy walk platform.', 'wildlife', 15.0000, 74.2000, 'Straddles NH-66 (Mumbai–Kanyakumari) in Canacona, about 28 km south of Chaudi and 100 km from Panaji; the nearest rail halt is Canacona (Kudlem) on the Konkan Railway.', 'Open 9:00 AM to 5:30 PM, closed Mondays. Entry: nominal forest-department fees (around ₹20–₹60 for Indian visitors); camera and vehicle charges extra. Carry water, wear leech protection in the monsoon, and keep noise low near the canopy walk. Last verified: November 2026.', None, 'https://www.goa-tourism.com/', place_image('cotigao-wildlife-sanctuary')),

        (495, 401, 'solomon-temple-aizawl', 'Solomon Temple', 'A magnificent white marble temple built by Kohhran Thianghlim (The Holy Church) featuring a striking central dome and four corner towers. One of the largest churches in Mizoram, it can accommodate over 2,000 worshippers and offers panoramic views of Aizawl city.', 'spiritual', 23.7271, 92.7176, 'Located in Chawlhhmun, about 4 km from Aizawl city center. Accessible by taxi or local bus from Aizawl.', 'Open daily 6:00 AM to 8:00 PM. Photography allowed inside. Remove shoes before entering. Sunday services attract large crowds. Dress modestly.', None, 'https://mizoramtourism.com/', place_image('solomon-temple-aizawl')),
        (496, 402, 'dzukou-valley', 'Dzukou Valley', 'A stunning high-altitude valley straddling the Mizoram-Nagaland border at 2,452 meters. Famous for its seasonal carpets of dwarf bamboo and endemic Dzukou lily. The valley offers panoramic views of rolling hills and is a popular trekking destination.', 'nature', 24.3722, 93.8567, 'From Champhai town (65 km from Aizawl), hire a taxi to the trek base at Zokhawthar. The valley is reached via a moderate 5-6 hour trek from the border town.', 'Best visited March-June for flowers, October-March for clear views. Carry warm clothing, rain gear, and camping gear for overnight stays. No accommodation in the valley. Hire local guide. Permit required from Champhai DC office.', None, 'https://mizoramtourism.com/', place_image('dzukou-valley')),
        (497, 402, 'rih-dil-lake', 'Rih Dil Lake', 'A heart-shaped natural lake near the Indo-Myanmar border, considered sacred in Mizo folklore. The crystal-clear waters reflect the surrounding hills and is believed to be the passage for departed souls. One of Mizoram\'s most picturesque natural landmarks.', 'nature', 23.3667, 93.3167, 'About 60 km from Champhai town. Accessible by road via Tiau River bridge. Hire a taxi or SUV from Champhai (2-3 hour drive on rough roads).', 'Best visited October-March. Inner Line Permit required for non-Mizoram residents. Carry food and water as no facilities nearby. Respect local beliefs - no swimming or littering. Mobile connectivity limited.', None, 'https://mizoramtourism.com/', place_image('rih-dil-lake')),
        (498, 402, 'murlen-national-park', 'Murlen National Park', 'A 200 sq km national park near the Myanmar border, home to clouded leopards, hoolock gibbons, Himalayan black bears, and over 150 bird species. Features steep cliffs, dense tropical forests, and the famous Murlen cliff formations.', 'wildlife', 23.75, 93.25, 'About 245 km from Aizawl via Champhai. Hire SUV from Champhai (60 km, 3 hours on rough roads). Park entry from Rabung village.', 'Best visited November-March. Entry permit from Wildlife Warden, Aizawl required. Hire local guide. Basic forest rest house available (book in advance). No mobile connectivity. Carry supplies.', None, 'https://mizoramtourism.com/', place_image('murlen-national-park')),
        (499, 402, 'vaphai-waterfall', 'Vaphai Waterfall', 'A picturesque waterfall near Vaphai village cascading down steep cliffs into a natural pool. Surrounded by lush greenery and offers a refreshing stop during Champhai exploration.', 'nature', 23.7167, 93.3833, 'About 35 km from Champhai town. Accessible by road to Vaphai village, then short walk.', 'Best during monsoon (June-September) for full flow. Carry rain gear. Swimming possible in pool but exercise caution. No facilities nearby.', None, 'https://mizoramtourism.com/', place_image('vaphai-waterfall')),
        (500, 403, 'hmunhmung-heritage-village', 'Hmunhmung Heritage Village', 'A traditional Mizo village preserving authentic architecture with thatched houses, zawlbuk (bachelor dormitory), and traditional granaries. Offers insight into pre-colonial Mizo lifestyle and customs.', 'culture', 22.9667, 92.95, 'About 160 km from Aizawl via Hnahthial town. Hire taxi from Hnahthial (30 km, 1.5 hours).', 'Open daily 9:00 AM to 5:00 PM. Local guide recommended for cultural context. Respect village customs. Photography allowed with permission. Small entry fee supports village maintenance.', None, 'https://mizoramtourism.com/', place_image('hmunhmung-heritage-village')),
        (501, 403, 'kawlbem-waterfall', 'Kawlbem Waterfall', 'A multi-tiered waterfall cascading through dense forest, creating natural pools at each level. A hidden gem in Hnahthial district surrounded by pristine forest.', 'nature', 23.05, 92.9, 'About 40 km from Hnahthial town. Requires 4WD vehicle and short trek from nearest road point.', 'Best June-October. Moderate trek required. Carry water and snacks. No facilities. Hire local guide recommended.', None, 'https://mizoramtourism.com/', place_image('kawlbem-waterfall')),
        (502, 404, 'khawzawl-park', 'Khawzawl Park & Viewpoint', 'A well-maintained park offering panoramic views of the surrounding hills and valleys. Features walking trails, a children\'s play area, and a viewpoint overlooking the Tuirial river valley.', 'nature', 23.55, 93.1167, 'Located in Khawzawl town, about 152 km from Aizawl. Accessible by road from Aizawl (4-5 hours).', 'Open daily 6:00 AM to 7:00 PM. Best at sunrise/sunset for views. Free entry. Good for family outings. Basic facilities available.', None, 'https://mizoramtourism.com/', place_image('khawzawl-park')),
        (503, 404, 'tiau-river', 'Tiau River (Border River)', 'The natural border river between India and Myanmar, flowing through dramatic gorges. Offers stunning views of the international border and opportunities for riverside picnics and photography.', 'nature', 23.45, 93.2, 'Accessible from Khawzawl town via road to various border points (Zokhawthar, etc.).', 'Inner Line Permit required. Best November-March. Do not cross border. Photography of border posts restricted. Carry ID documents.', None, 'https://mizoramtourism.com/', place_image('tiau-river')),
        (504, 405, 'khanmun-waterfall', 'Khanmun Waterfall', 'A scenic waterfall near Kolasib town surrounded by bamboo groves. Popular local picnic spot with easy access and natural swimming pools.', 'nature', 24.2167, 92.6833, 'About 15 km from Kolasib town on Kolasib-Bairabi road. Accessible by taxi or local bus.', 'Best July-October. Easy access, good for families. Carry extra clothes for swimming. Small eateries nearby. Weekend crowds.', None, 'https://mizoramtourism.com/', place_image('khanmun-waterfall')),
        (505, 405, 'tamdil-lake', 'Tamdil Lake', 'A natural lake surrounded by hills and forests, known for boating and fishing. Name means \'Lake of Mustard\' in Mizo. Surrounded by legend and surrounded by lush greenery.', 'nature', 23.9167, 92.6833, 'About 85 km from Aizawl, 10 km from Kolasib town. Well-connected by road.', 'Open daily 6:00 AM to 6:00 PM. Boating available (nominal fee). Fishing with permit. Lakeside restaurant available. Good for day trips from Aizawl.', None, 'https://mizoramtourism.com/', place_image('tamdil-lake')),
        (506, 406, 'ngengpui-wildlife-sanctuary', 'Ngengpui Wildlife Sanctuary', 'A 110 sq km sanctuary in southern Mizoram protecting tropical evergreen forests. Home to elephants, tigers, hoolock gibbons, capped langurs, and diverse birdlife including hornbills.', 'wildlife', 22.5, 92.8, 'About 295 km from Aizawl via Lunglei. Requires full day journey. Hire SUV from Lawngtlai (60 km from sanctuary entrance).', 'Entry permit from Wildlife Warden required. Best November-March. Very remote - carry all supplies. Forest rest house at Ngengpui (book early). Hire local guide mandatory. No connectivity.', None, 'https://mizoramtourism.com/', place_image('ngengpui-wildlife-sanctuary')),
        (507, 406, 'saikao-village', 'Saikao Village', 'A historic Mara tribal village known for its unique architecture and the historic Saikao Church built in 1924. Offers authentic Mara cultural experience and traditional hospitality.', 'culture', 22.6, 92.75, 'About 30 km from Lawngtlai town. Accessible by road.', 'Respect local customs and church timings. Homestays available (book in advance). Try traditional Mara cuisine. Buy local handicrafts.', None, 'https://mizoramtourism.com/', place_image('saikao-village')),
        (508, 407, 'lunglei-town-viewpoint', 'Lunglei Town Viewpoint (Saikuti Hall)', 'Panoramic viewpoint offering sweeping views of Lunglei town spread across hills, the Mat river valley, and distant mountain ranges. Popular for sunset watching.', 'nature', 22.8833, 92.7333, 'Located in Lunglei town (165 km from Aizawl). Accessible by road (5-6 hours from Aizawl).', 'Best at sunset. Free access. Good photography spot. Combine with visit to Saikuti Hall cultural center.', None, 'https://mizoramtourism.com/', place_image('lunglei-town-viewpoint')),
        (509, 407, 'thorangtlang-wildlife-sanctuary', 'Thorangtlang Wildlife Sanctuary', 'A 50 sq km sanctuary protecting bamboo forests and grasslands. Important corridor for elephants moving between India and Bangladesh. Home to barking deer, wild boar, and diverse avifauna.', 'wildlife', 22.95, 92.55, 'About 70 km from Lunglei town. Requires 4WD and local guide. Access via Thenzawl road.', 'Entry permit from Wildlife Warden, Lunglei. Best November-March. Very basic facilities. Hire local guide. No accommodation inside.', None, 'https://mizoramtourism.com/', place_image('thorangtlang-wildlife-sanctuary')),
        (510, 407, 'pallel-heritage-site', 'Pallel Heritage Site', 'Historic site with ancient monoliths and memorial stones commemorating Mizo chiefs and warriors. Provides insight into pre-Christian Mizo society and traditional leadership.', 'culture', 22.85, 92.6833, 'About 20 km from Lunglei town on Lunglei-Thenzawl road.', 'Open daily. Local guide recommended for historical context. Respect the memorial stones. Photography allowed.', None, 'https://mizoramtourism.com/', place_image('pallel-heritage-site')),
        (511, 408, 'dampa-tiger-reserve', 'Dampa Tiger Reserve', 'Mizoram\'s largest protected area (500 sq km) and a Project Tiger reserve on the Bangladesh border. Protects tropical evergreen forests housing tigers, clouded leopards, elephants, hoolock gibbons, and over 250 bird species including the great hornbill.', 'wildlife', 23.7, 92.4, 'About 110 km from Aizawl via Mamit. Hire SUV from Mamit (25 km to park entrance at Phuldungsei).', 'Entry permit from Field Director, Dampa Tiger Reserve required. Best November-April. Forest rest houses at Teirei and Damparengpui (book well in advance). Hire authorized guide mandatory. No mobile connectivity inside.', None, 'https://mizoramtourism.com/', place_image('dampa-tiger-reserve')),
        (512, 408, 'rwmzawm-tourist-spot', 'Rwmzawm Tourist Spot', 'A scenic hilltop destination offering panoramic views of the surrounding valleys and the Dampa forest. Features a watchtower, walking trails, and picnic facilities.', 'nature', 23.85, 92.45, 'About 30 km from Mamit town. Accessible by road.', 'Best at sunrise. Watchtower climb involves stairs. Carry water and snacks. No facilities at top. Good for day trips from Aizawl.', None, 'https://mizoramtourism.com/', place_image('rwmzawm-tourist-spot')),
        (513, 409, 'saitual-senate-viewpoint', 'Saitual Senate Viewpoint', 'Elevated viewpoint offering panoramic views of Saitual town, the Tuirial river valley, and surrounding hills. Popular for sunrise and sunset photography.', 'nature', 23.6833, 92.85, 'Located in Saitual town, about 85 km from Aizawl. Well-connected by road.', 'Best at sunrise/sunset. Free access. Good for photography. Combine with Tamdil Lake visit.', None, 'https://mizoramtourism.com/', place_image('saitual-senate-viewpoint')),
        (514, 410, 'serchhip-lake', 'Serchhip Lake (Vantawng Lake)', 'A serene artificial lake created by the Serchhip hydroelectric project. Surrounded by hills and forests, offers boating and peaceful lakeside walks.', 'nature', 23.3, 92.8333, 'Located near Serchhip town, about 112 km from Aizawl. Well-connected by road.', 'Open daily 6:00 AM to 6:00 PM. Boating available. Lakeside walking path. Small cafe nearby. Good for family outings.', None, 'https://mizoramtourism.com/', place_image('serchhip-lake')),
        (515, 410, 'vantawng-waterfall', 'Vantawng Waterfall', 'Mizoram\'s highest waterfall at 229 meters, cascading in multiple tiers through dense forest. The 13th highest waterfall in India, surrounded by bamboo groves and creating a spectacular mist.', 'nature', 23.2833, 92.85, 'About 135 km from Aizawl, 5 km from Thenzawl town. Well-marked road from Serchhip.', 'Best July-October for full flow. Viewing platform available. Monsoon can be slippery. No swimming. Small entry fee. Photography allowed.', None, 'https://mizoramtourism.com/', place_image('vantawng-waterfall')),
        (516, 411, 'siaha-town-palak-lake', 'Palak Lake (Pala Tipo)', 'Mizoram\'s largest natural lake (30 sq km) nestled in the hills near the Myanmar border. Rich in fish and birdlife, surrounded by pristine forest. Sacred in Mara folklore with legends of a submerged village.', 'nature', 22.4833, 92.9667, 'About 370 km from Aizawl via Lunglei. Full day journey. Hire SUV from Siaha (30 km from lake).', 'Best November-March. Inner Line Permit required. Boating with local fishermen. Lakeside camping possible (permission needed). Very remote - carry supplies. Homestays in nearby villages.', None, 'https://mizoramtourism.com/', place_image('siaha-town-palak-lake')),
        (517, 411, 'siaha-town', 'Siaha Town & Mara Culture', 'The headquarters of Mara Autonomous District Council, showcasing unique Mara tribal culture. Visit the Mara traditional house, local market, and historic churches. Gateway to Palak Lake.', 'culture', 22.4833, 92.9667, 'About 370 km from Aizawl. Daily bus service from Aizawl (10-12 hours).', 'Inner Line Permit required for non-residents. Try Mara cuisine (bamboo shoot dishes). Visit local market for handicrafts. Basic hotels available. Respect local customs.', None, 'https://mizoramtourism.com/', place_image('siaha-town'))
]
    # Mizoram is maintained exclusively through its official state dataset.
    # Retire the former 23-record placeholder batch before importing it.
    places = [place for place in places if not 495 <= place[0] <= 517]
    canonical_extra = []
    for dataset in load_all_state_datasets():
        state_slug = dataset.get('slug') or ''
        for item in dataset.get('places', []):
            op = normalize_place(item)
            op['state_slug'] = state_slug
            canonical_extra.append(op)

    # Resolve districts by (state, district name) so newly inserted administrative
    # districts never silently mis-parent places that store positional ids.
    def district_slugify(name):
        return name.lower().replace(' & ', '-').replace('&', '-').replace(' ', '-').replace("'", '')

    district_ids_by_region_slug = {}
    district_ids_by_slug = {}
    for region_slug, did, dslug in db.execute(
        'SELECT r.slug, d.id, d.slug FROM districts d JOIN regions r ON r.id = d.region_id'):
        district_ids_by_region_slug[(region_slug, dslug)] = did
        district_ids_by_slug.setdefault(dslug, did)

    # Legacy positional district ids on hardcoded Odisha tuples; re-resolve by slug.
    place_district_slugs = {
        'bhitarkanika-national-park': 'kendrapara',
        'similipal-national-park': 'mayurbhanj',
        'barabati-fort': 'cuttack',
        'ratnagiri-monastery': 'jajpur',
        'deomali-hills': 'koraput',
        'duduma-waterfall': 'koraput',
        'gupteswar-cave': 'koraput',
        'padma-sambhava-maha-vihara': 'gajapati',
        'daringbadi-hill-station': 'kandhamal',
        'gopalpur-sea-beach': 'ganjam',
        'tara-tarini-temple': 'ganjam',
        'hirakud-dam': 'sambalpur',
        'maa-samaleswari-temple': 'sambalpur',
        'chandipur-beach': 'balasore',
        'satkosia-gorge': 'nayagarh',
        'diskit-monastery': 'leh',
    }
    places = [
        (p[0], district_ids_by_slug.get(place_district_slugs.get(p[2], ''), p[1]), *p[2:])
        for p in places
    ]
    if canonical_extra:
        canonical_slugs_by_state = {}
        for op in canonical_extra:
            canonical_slugs_by_state.setdefault(op['state_slug'], set()).add(op['slug'])
        for state_slug, slugs in canonical_slugs_by_state.items():
            # Mizoram, Himachal Pradesh, Tripura, Delhi, Jammu and Kashmir,
            # Ladakh, the Andaman and Nicobar Islands, Dadra and Nagar Haveli
            # and Daman and Diu, Puducherry, Odisha and Lakshadweep are
            # maintained exclusively by their canonical datasets, so retire
            # legacy records outside those lists.
            if state_slug not in {
                'mizoram', 'himachal-pradesh', 'tripura', 'delhi',
                'jammu-and-kashmir', 'ladakh', 'andaman-and-nicobar-islands',
                'dadra-and-nagar-haveli-and-daman-and-diu', 'puducherry',
                'odisha', 'lakshadweep',
            }:
                continue
            placeholders = ','.join('?' for _ in slugs)
            db.execute(
                f'''DELETE FROM places WHERE district_id IN (
                    SELECT d.id FROM districts d JOIN regions r ON r.id = d.region_id
                    WHERE r.slug = ?
                ) AND slug NOT IN ({placeholders})''',
                (state_slug, *slugs),
            )
        existing_place_ids = {place[0] for place in places}
        existing_place_slugs = {place[2] for place in places}
        existing_places_by_slug = {
            row['slug']: row['id']
            for row in db.execute('SELECT id, slug FROM places')
        }
        existing_place_ids.update(existing_places_by_slug.values())
        next_place_id = max(existing_place_ids | set(existing_places_by_slug.values()), default=0) + 1
        for op in canonical_extra:
            if op.get('district_name'):
                op['district_id'] = district_ids_by_region_slug.get(
                    (op.get('state_slug', ''), district_slugify(op['district_name'])),
                    op['district_id'],
                ) or op['district_id']
            if op['slug'] in existing_places_by_slug:
                op['id'] = existing_places_by_slug[op['slug']]
            elif op['id'] in existing_place_ids:
                while next_place_id in existing_place_ids:
                    next_place_id += 1
                op['id'] = next_place_id
                existing_place_ids.add(next_place_id)
                next_place_id += 1
                continue
            existing_place_ids.add(op['id'])
        for op in canonical_extra:
            if op['slug'] in existing_place_slugs:
                continue
            places.append((
                op['id'], op['district_id'], op['slug'], op['name'], op['description'],
                op['category'], op['latitude'], op['longitude'], op['how_to_reach'],
                op['practical_notes'], op.get('heritage_id'), op['source_url'],
                op['image_url']
            ))
    db.executemany('''INSERT OR IGNORE INTO places
        (id,district_id,slug,name,description,category,latitude,longitude,how_to_reach,practical_notes,heritage_id,source_url,image_url)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)''', places)
    db.executemany('UPDATE places SET image_url=? WHERE id=?', [(p[12], p[0]) for p in places])
    # State records sourced from maintained datasets. Update existing
    # rows too so corrections are applied to databases created by earlier releases.
    if canonical_extra:
        db.executemany('''UPDATE places SET
                district_id=?, name=?, description=?, category=?, latitude=?, longitude=?,
                how_to_reach=?, practical_notes=?, heritage_id=?, source_url=?, image_url=?
            WHERE slug=?''', [
                (
                    op['district_id'], op['name'], op['description'], op['category'],
                    op['latitude'], op['longitude'], op['how_to_reach'],
                    op['practical_notes'], op.get('heritage_id'), op['source_url'],
                    op['image_url'], op['slug'],
                )
                for op in canonical_extra
            ])
        # Carry editorial verification state from maintained datasets into the
        # database so source-checked places no longer appear as unreviewed.
        db.executemany('''UPDATE places SET verification_status=?, last_verified_at=?
            WHERE slug=?''', [
                (
                    op.get('verification_status', 'needs_review'),
                    op.get('last_verified_at'),
                    op['slug'],
                )
                for op in canonical_extra
            ])

    # Exact-provenance reviews are recorded in one overlay so they survive a
    # database rebuild even for places that still come from the legacy tuples.
    verified_overlay_path = ROOT / 'data' / 'verified-places.json'
    if verified_overlay_path.exists():
        verified_overlay = json.loads(verified_overlay_path.read_text(encoding='utf-8'))
        for slug, meta in verified_overlay.items():
            if meta.get('verification_status') != 'verified' or not meta.get('last_verified_at'):
                continue
            if meta.get('source_url'):
                db.execute(
                    '''UPDATE places SET verification_status='verified',
                        last_verified_at=?, source_url=? WHERE slug=?''',
                    (meta['last_verified_at'], meta['source_url'], slug),
                )
            else:
                db.execute(
                    '''UPDATE places SET verification_status='verified',
                        last_verified_at=? WHERE slug=?''',
                    (meta['last_verified_at'], slug),
                )

    # Source-checked stay options. Only entries with an exact source page and
    # verification date are surfaced; everything else stays blank on purpose.
    accommodation_path = ROOT / 'data' / 'accommodation.json'
    if accommodation_path.exists():
        accommodation = json.loads(accommodation_path.read_text(encoding='utf-8'))
        for slug, meta in accommodation.items():
            notes = (meta.get('notes') or '').strip()
            source_url = (meta.get('source_url') or '').strip()
            verified_at = (meta.get('verified_at') or '').strip()
            if not notes or not source_url.startswith('https://') or not verified_at:
                continue
            db.execute(
                '''UPDATE places SET accommodation_notes=?, accommodation_source_url=?,
                    accommodation_verified_at=? WHERE slug=?''',
                (notes, source_url, verified_at, slug),
            )

    # Ramanagara district was officially renamed Bengaluru South on 23 May 2025
    # (headquarters remain at Ramanagara town). Remove any transient duplicate
    # "Ramanagara" district row so the snapshot holds the 31 current districts.
    karnataka_id = db.execute("SELECT id FROM regions WHERE slug='karnataka'").fetchone()
    stray = db.execute(
        "SELECT id FROM districts WHERE slug='ramanagara' AND region_id=?",
        (karnataka_id[0],),
    ).fetchone() if karnataka_id else None
    south = db.execute(
        "SELECT id FROM districts WHERE slug='bengaluru-south' AND region_id=?",
        (karnataka_id[0],),
    ).fetchone() if karnataka_id else None
    if stray and south:
        db.execute('UPDATE places SET district_id=? WHERE district_id=?', (south[0], stray[0]))
        db.execute('DELETE FROM festival_districts WHERE district_id=?', (stray[0],))
        db.execute('DELETE FROM districts WHERE id=?', (stray[0],))

    place_extra_data = {
        'rock-garden-chandigarh': ('₹30 Adults, ₹10 Children', 'Sector 1, Chandigarh'),
        'sukhna-lake': ('Free entry (Boating: ₹100–₹400)', 'Sector 1, Chandigarh'),
        'capitol-complex-open-hand': ('Free (Visitor pass with ID)', 'Sector 1, Chandigarh'),
        'rose-garden-chandigarh': ('Free', 'Sector 16, Chandigarh'),
        'leisure-valley-chandigarh': ('Free', 'Sector 10 to 16, Chandigarh'),
        'garden-of-fragrance': ('Free', 'Sector 36, Chandigarh'),
        'hibiscus-garden': ('Free', 'Sector 36, Chandigarh'),
        'garden-of-palms': ('Free', 'Sector 42, Chandigarh'),
        'topiary-park': ('Free', 'Sector 35, Chandigarh'),
        'terrace-garden-chandigarh': ('Free', 'Sector 33, Chandigarh'),
        'shanti-kunj': ('Free', 'Sector 16, Chandigarh'),
        'bougainvillea-garden': ('Free', 'Sector 3, Chandigarh'),
        'war-memorial-chandigarh': ('Free', 'Bougainvillea Garden, Sector 3, Chandigarh'),
        'sector-17-plaza': ('Free', 'Sector 17, Chandigarh'),
        'government-museum-art-gallery': ('₹30', 'Sector 10, Chandigarh'),
        'natural-history-museum-chandigarh': ('₹30', 'Sector 10, Chandigarh'),
        'chandigarh-architecture-museum': ('₹10', 'Sector 10, Chandigarh'),
        'iaf-heritage-centre-chandigarh': ('₹50', 'Sector 18, Chandigarh'),
        'le-corbusier-centre-chandigarh': ('₹20', 'Sector 19, Chandigarh'),
        'maison-jeanneret': ('₹10', 'Sector 5, Chandigarh'),
        'garden-of-silence': ('Free', 'Sukhna Lake East End, Sector 1, Chandigarh'),
        'japanese-garden-chandigarh': ('Free', 'Sector 31, Chandigarh'),
        'butterfly-park-chandigarh': ('Free', 'Sector 26, Chandigarh'),
        'taj-mahal': ('₹50 Indians, ₹1100 Foreigners', 'Dharmapuri, Tajganj, Agra'),
        'amber-fort': ('₹100 Indians, ₹500 Foreigners', 'Devisinghpura, Amer, Jaipur'),
        'jantar-mantar': ('₹50 Indians, ₹200 Foreigners', 'Gangori Bazaar, Pink City, Jaipur'),
        'qutub-minar': ('₹50 Indians, ₹550 Foreigners', 'Mehrauli, South Delhi'),
        'humayuns-tomb': ('₹40 Indians, ₹600 Foreigners', 'Mathura Road, Nizamuddin East, New Delhi'),
        'red-fort-delhi': ('₹50 Indians, ₹550 Foreigners', 'Netaji Subhash Marg, Chandni Chowk, Delhi'),
        'konark-sun-temple': ('₹40 Indians, ₹600 Foreigners', 'Konark, Puri District, Odisha'),
        'puri-jagannath-temple': ('Free (Inner sanctum)', 'Bada Danda, Puri, Odisha'),
        'lingaraj-temple': ('Free', 'Old Town, Bhubaneswar, Odisha'),
        'basilica-bom-jesus': ('Free', 'Old Goa Road, Bainguinim, Goa'),
        'aguada-fort': ('₹25 Indians, ₹300 Foreigners', 'Aguada Fort Rd, Candolim, Goa'),
        'dhauli-shanti-stupa': ('Free (Sound & light show ₹25)', 'Dhauli Hills, Bhubaneswar, Khordha'),
        'udayagiri-khandagiri-caves': ('₹25 Indians, ₹300 Foreigners', 'Khandagiri, Bhubaneswar, Khordha'),
        'mukteswara-temple': ('Free', 'Old Town, Bhubaneswar, Khordha'),
        'rajarani-temple': ('₹25 Indians, ₹300 Foreigners', 'Tankapani Road, Old Town, Bhubaneswar, Khordha'),
        'nandankanan-zoological-park': ('₹50 Adults, ₹10 Children', 'Nandankanan, Bhubaneswar, Khordha'),
        'raghurajpur-craft-village': ('Free', 'Raghurajpur Heritage Village, Puri District'),
        'pipili': ('Free', 'Pipili Bazaar, NH-316, Puri District'),
        'puri-golden-beach': ('₹20–₹50 (Blue Flag zone facilities)', 'Marine Drive Road, Puri'),
        'chandrabhaga-beach': ('Free', 'Konark Marine Drive, Puri District'),
        'bhitarkanika-national-park': ('₹40 Indians, ₹500 Foreigners', 'Rajnagar / Dangmal, Kendrapara District'),
        'similipal-national-park': ('₹100 Indians, ₹1000 Foreigners', 'Baripada / Jashipur, Mayurbhanj District'),
        'barabati-fort': ('Free', 'Bidanasi, Cuttack'),
        'ratnagiri-monastery': ('₹25 Indians, ₹300 Foreigners', 'Ratnagiri, Jajpur District'),
        'deomali-hills': ('Free', 'Doliamba, Koraput District'),
        'duduma-waterfall': ('Free', 'Machkund, Koraput District'),
        'gupteswar-cave': ('Free', 'Ramagiri Forest, Koraput District'),
        'padma-sambhava-maha-vihara': ('Free', 'Chandragiri, Gajapati District'),
        'daringbadi-hill-station': ('Free', 'Daringbadi, Kandhamal District'),
        'gopalpur-sea-beach': ('Free (Lighthouse ₹10)', 'Gopalpur-on-Sea, Ganjam District'),
        'tara-tarini-temple': ('Free (Ropeway ₹70)', 'Purushottampur, Ganjam District'),
        'hirakud-dam': ('₹10–₹20 for observation towers', 'Hirakud, Sambalpur District'),
        'maa-samaleswari-temple': ('Free', 'Raypada, Sambalpur'),
        'chandipur-beach': ('Free', 'Chandipur, Balasore District'),
        'satkosia-gorge': ('₹40 per person', 'Tikarpada / Badmul, Nayagarh & Angul Districts'),
        'colva-beach': ('Free', 'Colva, Salcete, South Goa'),
        'cotigao-wildlife-sanctuary': ('~₹20–₹60 forest entry', 'NH-66, Canacona, Kushavati District'),
    }
    if canonical_extra:
        for op in canonical_extra:
            place_extra_data[op['slug']] = (op.get('entry_fee', ''), op.get('address', ''))
    for slug, (fee, addr) in place_extra_data.items():
        db.execute('UPDATE places SET entry_fee=?, address=? WHERE slug=?', (fee, addr, slug))
    # Goa notified its third district, Kushavati (headquarters: Quepem), on 31 December 2025,
    # carved from the Canacona, Quepem, Sanguem and Dharbandora talukas of South Goa.
    # Re-home sights inside the new district and correct the Ponda shrines, which are in
    # North Goa, so mappings stay accurate on databases seeded before the notification.
    kushavati = db.execute("SELECT id FROM districts WHERE slug='kushavati'").fetchone()
    if kushavati:
        db.execute(
            '''UPDATE districts SET description=?, food_notes=?, source_url=? WHERE slug='kushavati' ''',
            (
                'Goa’s newest district, notified on 31 December 2025 with its headquarters at Quepem, '
                'stretches across the forested and coastal south — the four talukas of Canacona, Quepem, '
                'Sanguem and Dharbandora — carved from erstwhile South Goa. It holds the state’s most '
                'famed hidden beaches (Palolem, Agonda, Butterfly and Betul), the towering four-tier '
                'Dudhsagar Falls on the Bhagwan Mahaveer Sanctuary edge, the old-growth forests of '
                'Cotigao, and the Quepem house-museum heritage of the erstwhile Sawant families. Roughly '
                'a quarter of its residents belong to recognised tribal communities, and its hinterland '
                'temples and shrines anchor Konkani folk ritual.',
                'Taste the deep-south coast: Canacona crab xec-xec and recheado-style kingfish, bamboo-steam-cooked '
                'sanna with chicken cafreal, Quepem’s river prawns, kokum-laced sol kadhi, wild-jaggery (gud) '
                'sweets and the region’s jackfruit and mango harvests.',
                'https://www.goa.gov.in/know-goa/districts-of-goa/',
            ),
        )
        db.execute(
            '''UPDATE places SET district_id=? WHERE slug IN
               ('palolem-beach', 'agonda-beach', 'dudhsagar-falls', 'cabo-de-rama-fort', 'cotigao-wildlife-sanctuary')''',
            (kushavati[0],),
        )
    north_goa = db.execute("SELECT id FROM districts WHERE slug='north-goa'").fetchone()
    if north_goa:
        db.execute(
            "UPDATE places SET district_id=? WHERE slug IN ('mangueshi-temple', 'shanta-durga-temple')",
            (north_goa[0],),
        )
    db.execute("UPDATE places SET name='Barabati Fort & Cuttack Silver Filigree' WHERE slug='barabati-fort'")
    cuttack = db.execute("SELECT id FROM districts WHERE slug='cuttack'").fetchone()
    if cuttack:
        db.execute(
            "UPDATE districts SET food_notes=? WHERE id=?",
            (
                'Renowned for authentic Cuttack Dahibara Aloo Dum (steamed lentil dumplings served in spiced yogurt broth with ghughuni and aloo dum), crispy Thunka Puri, Barabati Chaat, and traditional sweet Chenna Gaja.',
                cuttack[0],
            ),
        )
    for op in canonical_extra:
        for image in op.get('gallery_images', []):
            db.execute(
                '''INSERT OR IGNORE INTO place_images
                    (place_id, image_url, alt_text, source_page, sort_order)
                    VALUES (?, ?, ?, ?, ?)''',
                (
                    op['id'], image['image_url'], image['alt_text'],
                    image['source_page'], image.get('sort_order', 1),
                ),
            )

    custom_months = {
        50: [7, 8, 9],  # Chandratal Lake: strictly late June/July to mid-September
        48: [6, 7, 8, 9, 10],  # Rohtang Pass: June to October
        34: [4, 5, 10, 11],  # Gurudongmar Lake: April, May, October, November
        35: [4, 5, 6, 10, 11],  # Yumthang Valley: spring blooms and autumn
        38: [4, 5, 10, 11],  # Khangchendzonga NP: trekking windows
        12: [10, 11, 12, 1, 2, 3, 4, 5],  # Dudhsagar: dry/jeep safari season
        69: [5, 6, 7, 8, 9, 10],  # Pangong Tso: summer/autumn
        68: [4, 5, 6, 7, 8, 9, 10],  # Thiksey Monastery
        70: [5, 6, 7, 8, 9, 10],  # Diskit Monastery
        65: [12, 1, 2, 3, 4, 5, 6],  # Gulmarg Gondola: snow + meadow
        64: [4, 5, 6, 7, 8, 9, 10],  # Dal Lake
        67: [4, 5, 6, 9, 10],  # Martand Sun Temple
        58: [10, 11, 12, 1, 2, 3, 4],  # Radhanagar Beach
        57: [10, 11, 12, 1, 2, 3, 4],  # Cellular Jail
        71: [10, 11, 12, 1, 2, 3, 4, 5],  # Bangaram Atoll
        66: [3, 4, 5, 9, 10, 11],  # Vaishno Devi
        91: [4, 5, 6, 7, 8, 9, 10],  # Pahalgam
        92: [4, 5, 6, 7, 8, 9, 10],  # Shankaracharya Temple
        93: [5, 6, 7, 8, 9, 10],  # Sonamarg
        94: [4, 5, 6, 7, 8, 9, 10, 11],  # Nishat & Shalimar Gardens
        95: [4, 5, 6, 7, 8, 9, 10],  # Leh Palace & Shanti Stupa
        96: [4, 5, 6, 7, 8, 9, 10],  # Sangam Confluence
        97: [5, 6, 7, 8, 9, 10],  # Khardung La Pass
        98: [5, 6, 7, 8, 9, 10],  # Hemis Monastery
        78: [10, 11, 12, 1, 2, 3, 4],  # Ross Island
        79: [10, 11, 12, 1, 2, 3, 4],  # Elephant Beach
        80: [10, 11, 12, 1, 2, 3, 4],  # Baratang Caves
        82: [12, 1, 2, 3],  # Rose Garden Chandigarh blooming season
        99: [10, 11, 12, 1, 2, 3, 4, 5],  # Agatti
        100: [10, 11, 12, 1, 2, 3, 4, 5],  # Kavaratti
        101: [10, 11, 12, 1, 2, 3, 4, 5],  # Kadmat
        # Slug keys survive district and place-ID renumbering. Numeric IDs above
        # are retained only for historical reference and are no longer applied.
        'chandratal-lake': [7, 8, 9],
        'rohtang-pass': [6, 7, 8, 9, 10],
        'gurudongmar-lake': [4, 5, 10, 11],
        'yumthang-valley': [4, 5, 6, 10, 11],
        'khangchendzonga-national-park': [4, 5, 10, 11],
        'dudhsagar-falls': [10, 11, 12, 1, 2, 3, 4, 5],
        'pangong-tso': [5, 6, 7, 8, 9, 10],
        'thiksey-monastery': [4, 5, 6, 7, 8, 9, 10],
        'diskit-monastery': [5, 6, 7, 8, 9, 10],
        'gulmarg-gondola': [12, 1, 2, 3, 4, 5, 6],
        'dal-lake': [4, 5, 6, 7, 8, 9, 10],
        'martand-sun-temple': [4, 5, 6, 9, 10],
        'radhanagar-beach': [10, 11, 12, 1, 2, 3, 4],
        'cellular-jail': [10, 11, 12, 1, 2, 3, 4],
        'bangaram-atoll': [10, 11, 12, 1, 2, 3, 4, 5],
        'vaishno-devi': [3, 4, 5, 9, 10, 11],
        'pahalgam-betaab-valley': [4, 5, 6, 7, 8, 9, 10],
        'shankaracharya-temple': [4, 5, 6, 7, 8, 9, 10],
        'nishat-shalimar-gardens': [4, 5, 6, 7, 8, 9, 10, 11],
        'leh-palace': [4, 5, 6, 7, 8, 9, 10],
        'shanti-stupa': [4, 5, 6, 7, 8, 9, 10],
        'khardung-la-pass': [5, 6, 7, 8, 9, 10],
        'hemis-monastery': [5, 6, 7, 8, 9, 10],
        'ross-and-smith-islands': [10, 11, 12, 1, 2, 3, 4],
        'elephant-beach': [10, 11, 12, 1, 2, 3, 4],
        'baratang-island': [10, 11, 12, 1, 2, 3, 4],
        'rose-garden-chandigarh': [12, 1, 2, 3],
        'agatti-island-lagoon': [10, 11, 12, 1, 2, 3, 4, 5],
        'kavaratti-island': [10, 11, 12, 1, 2, 3, 4, 5],
        'kadmat-island-diving': [10, 11, 12, 1, 2, 3, 4, 5],
        130: [10, 11, 12, 1, 2, 3, 4],  # Bhitarkanika (closed May 1 to July 31 for crocodile breeding season)
        131: [11, 12, 1, 2, 3, 4, 5, 6],  # Similipal (closed monsoon)
        134: [10, 11, 12, 1, 2, 3],  # Deomali (cool winter and spring)
        135: [9, 10, 11, 12, 1, 2],  # Duduma Waterfall (post-monsoon & winter flow)
        138: [10, 11, 12, 1, 2, 3],  # Daringbadi winter frost & pine season
        144: [10, 11, 12, 1, 2, 3, 4, 5],  # Satkosia Gorge (safaris suspended during peak monsoon)
        # Odisha's seasonal rows are canonical now; retain their windows by slug
        # after the legacy numeric IDs are retired.
        'bhitarkanika-national-park': [10, 11, 12, 1, 2, 3, 4],
        'similipal-national-park': [11, 12, 1, 2, 3, 4, 5, 6],
        'deomali-hills': [10, 11, 12, 1, 2, 3],
        'duduma-waterfall': [9, 10, 11, 12, 1, 2],
        'daringbadi-hill-station': [10, 11, 12, 1, 2, 3],
        'satkosia-gorge': [10, 11, 12, 1, 2, 3, 4, 5],
    }

    # A district-level or catch-all winter window is not evidence about an
    # individual waterfall, beach or high-altitude route. Clear rows inherited
    # from earlier releases so unknown seasons display as not documented.
    db.execute('DELETE FROM place_months')
    for slug, months in custom_months.items():
        if isinstance(slug, int):
            continue
        persisted = db.execute('SELECT id FROM places WHERE slug=?', (slug,)).fetchone()
        if not persisted:
            continue
        db.executemany(
            'INSERT OR IGNORE INTO place_months VALUES (?,?)',
            [(persisted[0], month) for month in months],
        )
    tags = ['heritage', 'culture', 'nature', 'beach', 'spiritual']
    db.executemany('INSERT OR IGNORE INTO tags(id,name) VALUES (?,?)', [(i, tag) for i, tag in enumerate(tags, 1)])
    db.executemany('INSERT OR IGNORE INTO place_tags SELECT id, ? FROM places WHERE category = ?', [(i, tag) for i, tag in enumerate(tags, 1)])

    # Research-backed festival links. Values are (replacement URL or None,
    # source_kind). A None URL keeps the state tourism portal and labels it as
    # such; exact dates are never inferred from these links.
    FESTIVAL_SOURCE_OVERRIDES = {
        1: ('https://www.keralatourism.org/onam-festival', 'official_festival'),
        2: ('https://alappuzha.nic.in/en/nehru-trophy-boat-race/', 'official_festival'),
        3: ('https://www.incredibleindia.gov.in/en/festivals-and-events/rajasthan/jaipur-teej-festival-2026', 'official_festival'),
        4: ('https://jaisalmerdesertfestival.rajasthan.gov.in/', 'official_festival'),
        5: ('https://goa-tourism.com/festival/goa-carnaval-2023/', 'official_festival'),
        6: ('https://goa-tourism.com/festival/shigmo/', 'official_festival'),
        8: ('https://www.tamilnadutourism.tn.gov.in/events/pongal-festival', 'official_festival'),
        9: ('https://www.tamilnadutourism.tn.gov.in/events/chithirai', 'official_festival'),
        10: ('https://odishatourism.gov.in/en/ratha-jatra-2026', 'official_festival'),
        11: ('https://odishatourism.gov.in/en/konark-festival', 'official_festival'),
        12: ('https://odishatourism.gov.in/en/bali-jatra', 'official_festival'),
        13: (None, 'state_tourism'),
        14: ('https://ikf.gujarattourism.com/about.html', 'official_festival'),
        15: ('https://uptourism.gov.in/en/article/mahashivratri-mahotsav-varanasi-2021', 'official_festival'),
        16: ('https://www.incredibleindia.gov.in/en/festivals-and-events/uttar-pradesh/rangotsav-2027', 'official_festival'),
        17: ('https://punjabtourism.punjab.gov.in/en/up-coming-events/vaisakhi-mela/', 'official_festival'),
        18: ('https://www.incredibleindia.gov.in/en/festivals-and-events/bihar/buddha-purnima', 'official_festival'),
        20: ('https://maharashtratourism.gov.in/festivals/ganesh-chaturthi/', 'official_festival'),
        22: ('https://www.incredibleindia.gov.in/en/festivals-and-events/uttar-pradesh/illuminating-the-eternal-spirit-of-kashi', 'official_festival'),
        23: ('https://www.tourism.rajasthan.gov.in/content/rajasthan-tourism/en/tourist-destinations/pushkar-mela.html', 'official_festival'),
        24: ('https://www.utsav.gov.in/public/view-event/hornbill-festival', 'official_festival'),
        26: ('https://goa-tourism.com/festival/sao-joao/', 'official_festival'),
        27: ('https://goa-tourism.com/event/feast-of-st-francis-xavier/', 'official_festival'),
        28: (None, 'state_tourism'),
        29: ('https://rajbhavansikkim.gov.in/11-06-2025-message-from-the-honble-governor-of-sikkim-shri-om-prakash-mathur-on-the-auspicious-occasion-of-saga-dawa/', 'official_announcement'),
        30: ('https://utsav.gov.in/view-event/pang-lhabsol-2', 'official_festival'),
        31: ('https://utsav.gov.in/view-event/namsoong-festival', 'official_festival'),
        40: ('https://utsav.gov.in/view-event/island-tourism-festival-1', 'official_festival'),
        41: ('https://utsav.gov.in/view-event/chandigarh-rose-festival-2026-2', 'official_festival'),
        42: (None, 'state_tourism'),
        50: ('https://news.tirumala.org/srivari-annual-brahmotsavams-from-september-15-to-23-_-%E0%B0%B8%E0%B1%86%E0%B0%AA%E0%B1%8D%E0%B0%9F%E0%B1%86%E0%B0%82%E0%B0%AC%E0%B0%B0%E0%B1%8D-15-%E0%B0%A8%E0%B1%81%E0%B0%82%E0%B0%A1%E0%B0%BF-23/', 'official_announcement'),
        51: ('https://utsav.gov.in/view-event/flemingo-festival-2', 'official_festival'),
        52: ('https://utsav.gov.in/view-event/visakha-utsav', 'official_festival'),
        54: ('https://utsav.gov.in/view-event/torgya-festival-1', 'official_festival'),
        55: ('https://utsav.gov.in/view-event/ziro-festival', 'official_festival'),
        64: ('https://mizoramtourism.com/festivals/1', 'official_festival'),
        65: ('https://mizoramtourism.com/festivals/11', 'official_festival'),
        66: ('https://mizoramtourism.com/festivals/6', 'official_festival'),
        67: (None, 'state_tourism'),
        92: (None, 'state_tourism'),
        93: ('https://utsav.gov.in/view-event/mango-mela', 'official_festival'),
        94: ('https://kurukshetra.gov.in/jyotisarevents/', 'official_festival'),
        95: (None, 'state_tourism'),
        96: (None, 'state_tourism'),
        97: (None, 'state_tourism'),
        98: (None, 'state_tourism'),
        99: ('https://kurukshetra.gov.in/jyotisarevents/', 'official_festival'),
        100: (None, 'state_tourism'),
        101: (None, 'state_tourism'),
        102: (None, 'state_tourism'),
        103: ('https://prms.prharyana.gov.in/press-release/7166', 'official_announcement'),
        104: ('https://www.incredibleindia.gov.in/en/punjab/amritsar/celebrating-lohri-the-punjabi-way', 'official_festival'),
        105: ('https://www.incredibleindia.gov.in/en/festivals-and-events/madhya-pradesh/makar-sankranti-fair', 'official_festival'),
        106: ('https://utsav.gov.in/view-event/basant-panchami', 'official_festival'),
        107: ('https://www.incredibleindia.gov.in/en/festivals-and-events/karva-chauth', 'official_festival'),
        108: ('https://www.incredibleindia.gov.in/en/festivals-and-events/dussehra', 'official_festival'),
        109: ('https://www.incredibleindia.gov.in/en/festivals-and-events/diwali', 'official_festival'),
        110: ('https://www.incredibleindia.gov.in/en/festivals-and-events/chhath-puja', 'official_festival'),
        111: ('https://www.incredibleindia.gov.in/en/festivals-and-events/rakshabandhan', 'official_festival'),
        112: (None, 'state_tourism'),
        113: ('https://www.keralatourism.org/vishu/', 'official_festival'),
        114: ('https://www.keralatourism.org/event/thirssur-pooram/7/', 'official_festival'),
        115: ('https://www.keralatourism.org/event/attukal-pongala-festival/30/', 'official_festival'),
        116: ('https://www.keralatourism.org/theyyamcalendar/', 'official_festival'),
        117: ('https://www.keralatourism.org/sabarimala/makaravilakku-festival', 'official_festival'),
        118: ('https://www.keralatourism.org/champions-boat-league/boat-races/aranmula-boat-race', 'official_festival'),
        119: ('https://www.keralatourism.org/onam/boat-races/chambakkulam-boatrace', 'official_festival'),
        120: ('https://www.keralatourism.org/event/navarathri-festival/80/', 'official_festival'),
        121: (None, 'state_tourism'),
        122: (None, 'state_tourism'),
        123: ('https://maharashtratourism.gov.in/festivals/ganesh-chaturthi/', 'official_festival'),
        124: ('https://maharashtratourism.gov.in/festivals/gudi-padwa/', 'official_festival'),
        125: ('https://maharashtratourism.gov.in/festivals/dahi-handi/', 'official_festival'),
        126: ('https://utsav.gov.in/view-event/pandharpur-wari-1', 'official_festival'),
        127: (None, 'state_tourism'),
        128: ('https://maharashtratourism.gov.in/festivals/maharashtra-din/', 'official_festival'),
        129: ('https://maharashtratourism.gov.in/festivals/nagpanchami/', 'official_festival'),
        130: ('https://maharashtratourism.gov.in/festivals/bail-pola/', 'official_festival'),
        131: ('https://maharashtratourism.gov.in/festivals/khandoba-jatra/', 'official_festival'),
        132: ('https://maharashtratourism.gov.in/festivals/makar-sankranti/', 'official_festival'),
        133: ('https://assamtourism.gov.in/bihu-festival.php', 'official_festival'),
        134: ('https://assamtourism.gov.in/bihu-festival.php', 'official_festival'),
        135: ('https://assamtourism.gov.in/bihu-festival.php', 'official_festival'),
        136: ('https://assamtourism.gov.in/bihu-festival.php', 'official_festival'),
        137: (None, 'state_tourism'),
        138: (None, 'state_tourism'),
        139: (None, 'state_tourism'),
        140: (None, 'state_tourism'),
        141: ('https://assamtourism.gov.in/bihu-festival.php', 'official_festival'),
        142: (None, 'state_tourism'),
        143: ('https://www.incredibleindia.gov.in/en/festivals-and-events/chhath-puja', 'official_festival'),
        144: ('https://www.incredibleindia.gov.in/en/festivals-and-events/sonepur-cattle-fair', 'official_festival'),
        145: ('https://www.incredibleindia.gov.in/en/festivals-and-events/bihar/buddha-purnima', 'official_festival'),
        146: (None, 'state_tourism'),
        147: ('https://www.incredibleindia.gov.in/en/festivals-and-events/jharkhand/shravani-mela-deogarh', 'official_festival'),
        148: ('https://www.incredibleindia.gov.in/en/festivals-and-events/bihar/rajgir-mahotsav', 'official_festival'),
        149: (None, 'state_tourism'),
        150: (None, 'state_tourism'),
        151: (None, 'state_tourism'),
        153: ('https://www.incredibleindia.gov.in/en/festivals-and-events/diwali', 'official_festival'),
        154: ('https://www.incredibleindia.gov.in/en/festivals-and-events/navratri', 'official_festival'),
        155: ('https://utsav.gov.in/public/view-event/hampi-utsava-1', 'official_festival'),
        159: ('https://raigarh.gov.in/en/tourism/culture-heritage/chakradhar-samaroh/', 'official_announcement'),
        160: (None, 'state_tourism'),
        161: ('https://kawardha.gov.in/en/event/bhoramdev-mahotsav-2023/', 'official_announcement'),
        172: (None, 'state_tourism'),
        179: (None, 'state_tourism'),
        180: (None, 'state_tourism'),
        181: (None, 'state_tourism'),
        182: (None, 'state_tourism'),
        196: ('https://www.incredibleindia.gov.in/en/festivals-and-events/uttarakhand/butter-festival', 'official_festival'),
        197: ('https://www.incredibleindia.gov.in/en/festivals-and-events/maharashtra/vat-pournima', 'official_festival'),
        198: (None, 'state_tourism'),
        199: (None, 'state_tourism'),
        200: (None, 'state_tourism'),
        201: (None, 'state_tourism'),
        202: (None, 'state_tourism'),
        203: (None, 'state_tourism'),
        204: (None, 'state_tourism'),
        205: (None, 'state_tourism'),
        206: (None, 'state_tourism'),
        207: ('https://www.incredibleindia.gov.in/en/festivals-and-events/uttarakhand/kandali-weeding-celebrating-uttarakhand-traditional-heritage', 'official_festival'),
        208: (None, 'state_tourism'),
        209: ('https://www.incredibleindia.gov.in/en/festivals-and-events/uttarakhand/kartik-swami-108-valampuri-shankh-pooja', 'official_festival'),
        210: (None, 'state_tourism'),
        211: (None, 'state_tourism'),
        212: (None, 'state_tourism'),
        213: (None, 'state_tourism'),
        214: (None, 'state_tourism'),
        215: (None, 'state_tourism'),
        216: (None, 'state_tourism'),
        217: (None, 'state_tourism'),
        218: (None, 'state_tourism'),
        219: (None, 'state_tourism'),
        220: (None, 'state_tourism'),
        221: (None, 'state_tourism'),
        228: (None, 'state_tourism'),
        229: ('https://www.mptourism.com/mandu-festival.htm', 'official_festival'),
        230: ('https://utsav.gov.in/public/view-event/pachmarhi-utsav', 'official_festival'),
        238: ('https://www.incredibleindia.gov.in/en/festivals-and-events/chhath-puja', 'official_festival'),
        239: ('https://www.incredibleindia.gov.in/en/festivals-and-events/tawang-festival', 'official_festival'),
        240: (None, 'state_tourism'),
        241: (None, 'state_tourism'),
        242: (None, 'state_tourism'),
        248: (None, 'state_tourism'),
        293: (None, 'state_tourism'),
        294: (None, 'state_tourism'),
        295: (None, 'state_tourism'),
    }

    festivals_data = [
        (1, 'Onam', 'Kerala’s harvest festival celebrated with grand pookkalam floral designs, boat races, Onasadya feasts and Kathakali dances.', 'lunar', 'https://www.keralatourism.org/', [('kerala', 'ernakulam'), ('kerala', 'alappuzha')], [8, 9]),
        (2, 'Nehru Trophy Boat Race', 'The world-famous snake boat spectacle on Punnamada Lake where majestic chundan vallams race to rhythmic vanchipattu songs.', 'varies_annually', 'https://www.keralatourism.org/', [('kerala', 'alappuzha')], [8]),
        (3, 'Teej Festival', 'Monsoon festival welcoming the rains, celebrated with vibrant processions of Goddess Parvati, swings and traditional song in the Pink City.', 'lunar', 'https://www.tourism.rajasthan.gov.in/', [('rajasthan', 'jaipur')], [7, 8]),
        (4, 'Jaisalmer Desert Festival', 'A vibrant cultural spectacle in the Thar Desert showcasing Rajasthani folk music, Kalbelia dance, camel polo and turban tying competitions.', 'varies_annually', 'https://www.tourism.rajasthan.gov.in/', [('rajasthan', 'jaisalmer')], [2]),
        (5, 'Goa Carnival', 'A colourful four-day celebration with King Momo, street parades, music, dance and floats through old Panaji streets before Lent.', 'varies_annually', 'https://www.goa-tourism.com/', [('goa', 'north-goa'), ('goa', 'south-goa')], [2]),
        (6, 'Shigmo', 'Goa’s grand spring festival celebrated with traditional folk dances, drumbeats, vibrant mythological pageants and coloured powders.', 'lunar', 'https://www.goa-tourism.com/', [('goa', 'north-goa')], [3]),
        (7, 'Shimla Summer Festival', 'Shimla’s annual summer festival, held in May/June, with dance, music, flower shows, painting and photography exhibitions, book festivals and cultural evenings.', 'varies_annually', 'https://himachaltourism.gov.in/destination/shimla/', [('himachal-pradesh', 'shimla')], [5, 6]),
        (8, 'Pongal', 'Tamil Nadu’s joyous four-day harvest festival giving thanks to nature and the Sun God, celebrated with clay pots of freshly boiled sweet rice.', 'fixed', 'https://www.tamilnadutourism.com/', [('tamil-nadu', 'chennai'), ('tamil-nadu', 'madurai')], [1]),
        (9, 'Chithirai Festival', 'A spectacular month-long temple festival commemorating the celestial wedding of Goddess Meenakshi and Lord Sundareswarar.', 'lunar', 'https://www.tamilnadutourism.com/', [('tamil-nadu', 'madurai')], [4]),
        (10, 'Rath Yatra of Puri', 'The legendary Festival of Chariots where Lord Jagannath, Balabhadra and Subhadra journey on colossal wooden chariots pulled by millions of devotees along the Grand Road.', 'lunar', 'https://odishatourism.gov.in/', [('odisha', 'puri')], [6, 7]),
        (11, 'Konark Dance & Sand Art Festival', 'An open-air classical dance festival set against the illuminated backdrop of the Sun Temple, accompanied by master sand sculptures on Chandrabhaga beach.', 'fixed', 'https://odishatourism.gov.in/', [('odisha', 'puri')], [12]),
        (12, 'Bali Yatra', 'Asia’s largest open-air trade and cultural fair on the banks of the Mahanadi in Cuttack, commemorating ancient Kalinga mariners who sailed to Bali, Java and Sumatra.', 'lunar', 'https://odishatourism.gov.in/', [('odisha', 'cuttack')], [11]),
        (13, 'Nuakhai', 'Western Odisha’s premier agricultural festival welcoming the new rice harvest with family reunions, offerings to Maa Samaleswari and community folk dances.', 'lunar', 'https://odishatourism.gov.in/', [('odisha', 'sambalpur')], [9]),
        (14, 'Makar Sankranti & International Kite Festival', 'The winter solstice festival marked by flying colourful kites across clear blue skies, sacred river baths and til-gul sweets.', 'fixed', 'https://www.gujarattourism.com/', [('gujarat', 'ahmedabad')], [1]),
        (15, 'Maha Shivratri', 'The Great Night of Shiva celebrated with midnight prayers, spiritual chants and riverbank rituals along the holy ghats.', 'lunar', 'https://www.uptourism.gov.in/', [('uttar-pradesh', 'varanasi')], [2, 3]),
        (16, 'Holi & Lathmar Holi', 'The euphoric festival of colours celebrating the arrival of spring and divine love, famous for unique folk traditions in the Braj region.', 'lunar', 'https://www.uptourism.gov.in/', [('uttar-pradesh', 'mathura')], [3]),
        (17, 'Baisakhi', 'Punjab’s joyous harvest festival and the founding day of the Khalsa, celebrated with energetic Bhangra, Nagar Kirtan processions and feasts.', 'fixed', 'https://punjabtourism.punjab.gov.in/', [('punjab', 'amritsar')], [4]),
        (18, 'Buddha Purnima', 'Commemorating the birth, enlightenment and Mahaparinirvana of Gautama Buddha with prayer ceremonies, butter lamps and meditation under the Bodhi Tree.', 'lunar', 'https://tourism.bihar.gov.in/', [('bihar', 'gaya')], [5]),
        (20, 'Ganesh Chaturthi', 'Maharashtra’s most beloved celebration welcoming Lord Ganesha with home shrines, giant public pandals, dhol-tasha drumbeats and grand visarjan immersions.', 'lunar', 'https://aai-portal.maharashtratourism.gov.in/', [('maharashtra', 'mumbai'), ('maharashtra', 'pune')], [8, 9]),
        (21, 'Durga Puja', 'UNESCO Intangible Cultural Heritage celebration honouring Goddess Durga, transforming the city with awe-inspiring artistic pandals, dhak drums and dhunuchi dance.', 'lunar', 'https://www.wbtourism.gov.in/festival-durga-puja', [('west-bengal', 'kolkata')], [10]),
        (22, 'Dev Deepawali', 'The Festival of Gods in Varanasi where all 84 ghats along the sacred Ganges are illuminated with over a million earthen oil lamps (diyas).', 'lunar', 'https://www.uptourism.gov.in/', [('uttar-pradesh', 'varanasi')], [11]),
        (23, 'Pushkar Camel Fair', 'One of the world’s largest livestock fairs, bringing thousands of decked camels, desert nomads, cultural competitions and holy dips in Pushkar Lake.', 'lunar', 'https://www.tourism.rajasthan.gov.in/', [('rajasthan', 'ajmer')], [11]),
        (24, 'Hornbill Festival', 'The Festival of Festivals held in Kisama Heritage Village, uniting all 16 Naga tribes to showcase traditional dance, warrior songs, indigenous crafts and music.', 'fixed', 'https://tourism.nagaland.gov.in/', [('nagaland', 'kohima')], [12]),
        (25, 'Mysuru Dasara', 'Karnataka’s state festival of processions, cultural performances and palace illuminations, centred on Mysuru during the Navaratri season.', 'lunar', 'https://karnatakatourism.org/en/blogs/mysuru-dasara/', [('karnataka', 'mysuru')], [9, 10]),
        (26, 'Sao Joao Festival', 'Goa’s joyous monsoon water festival celebrated on the Feast of St. John the Baptist. Revellers wearing vibrant kopel floral crowns dance to traditional songs and jump into village wells, ponds and streams to celebrate new beginnings.', 'fixed', 'https://www.goa-tourism.com/', [('goa', 'north-goa')], [6]),
        (27, 'Feast of St. Francis Xavier', 'The grand annual feast celebrated at the Basilica of Bom Jesus in Old Goa, drawing tens of thousands of pilgrims worldwide for solemn open-air masses, fairgrounds and cultural processions honouring the Patron Saint of Goa.', 'fixed', 'https://www.goa-tourism.com/', [('goa', 'north-goa'), ('goa', 'south-goa')], [12]),
        (28, 'Losar (Tibetan New Year)', 'The Tibetan Buddhist New Year celebrated with traditional Cham mask dances at Rumtek and Enchey monasteries, lighting of butter lamps, family feasts of gutuk dumplings and ceremonial prayer flags hoisted atop hills.', 'lunar', 'https://www.sikkimtourism.gov.in/', [('sikkim', 'gangtok'), ('sikkim', 'pakyong')], [2, 3]),
        (29, 'Saga Dawa', 'The most sacred Buddhist festival commemorating the birth, enlightenment and parinirvana of Gautama Buddha. Monks lead grand processions carrying the holy Kangyur scriptures through Gangtok accompanied by conch shells and Tibetan horns.', 'lunar', 'https://www.sikkimtourism.gov.in/', [('sikkim', 'gangtok')], [5, 6]),
        (30, 'Pang Lhabsol', 'A festival unique to Sikkim, honouring Mount Kangchenjunga as the guardian deity of the kingdom. Spectacular warrior dances (Chaam) are performed at Pemayangtse and Tsuklakhang palaces to invoke divine protection and commemorate the historical blood brotherhood treaty between the Lepchas and Bhutias.', 'lunar', 'https://www.sikkimtourism.gov.in/', [('sikkim', 'gyalshing'), ('sikkim', 'gangtok')], [8, 9]),
        (31, 'Losoong / Namsoong', 'The Sikkimese harvest festival and the New Year for the Bhutia and Lepcha communities. Monasteries across Sikkim erupt in sacred black-hat and animal-mask Cham dances, archery competitions, vibrant family feasts, and traditional folk sports.', 'lunar', 'https://www.sikkimtourism.gov.in/', [('sikkim', 'gangtok'), ('sikkim', 'gyalshing')], [12]),
        (32, 'Kharchi Festival', "Kharchi is one of Tripura's most popular festivals, held at Khayerpur in Old Agartala. The festival honours fourteen indigenous deities with rituals by a chief priest and a colourful fair that continues for seven days.", 'varies_annually', 'https://tripuratourism.gov.in/tour/27?type=festivals', [('tripura', 'west-tripura')], [6, 7]),
        (33, 'Garia Puja', 'A bamboo pole representing Garia, the deity of livestock and wealth, is worshipped with flowers, cotton thread, rice, rice beer and eggs. Tripura Tourism lists the observance on the seventh day of Baisakh (April) for seven days.', 'varies_annually', 'https://tripuratourism.gov.in/tour/45?type=destinations', [('tripura', 'west-tripura'), ('tripura', 'gomati'), ('tripura', 'sepahijala'), ('tripura', 'unakoti'), ('tripura', 'north-tripura'), ('tripura', 'south-tripura'), ('tripura', 'dhalai'), ('tripura', 'khowai')], [4]),
        (34, 'Diwali Festival', 'Diwali is observed at Tripura Sundari Temple in Matabari, Udaipur, and across the state. Devotees bathe in the temple lake and pay homage at the Shakti shrine, where a two-day fair is held.', 'varies_annually', 'https://tripuratourism.gov.in/tour/4?type=festivals', [('tripura', 'gomati')], [10, 11]),
        (35, 'Neermahal Festival', 'Held at Rajghat and Rudrasagar Lake near the Water Palace, this three-day festival features evening cultural programmes, a boat race and swimming events. Tripura Tourism also lists a second December edition.', 'varies_annually', 'https://tripuratourism.gov.in/tour/48?type=festivals', [('tripura', 'sepahijala')], [8, 12]),
        (36, 'Pous Sankranti Fair', 'Devotees gather at Tirthamukh, where the Gomati River rises, for a holy dip marking Uttarayan Sankranti. A two-day fair accompanies the observance in the middle of January.', 'varies_annually', 'https://tripuratourism.gov.in/tour/49?type=festivals', [('tripura', 'south-tripura')], [1]),
        (260, 'Promo Fest', 'The Unity Promo Fest is a month-long cultural, musical and tourism festival organised annually by the Tripura Tourism Development Corporation, blending entertainment with indigenous heritage.', 'varies_annually', 'https://tripuratourism.gov.in/tour/82?type=festivals', [('tripura', 'west-tripura')], []),
        (261, 'Pilak Festival', 'A three-day archaeological and tourism festival at Pilak, where excavations have revealed Hindu and Buddhist sculptures and terracotta plaques. Villagers of Jolaibari observe it in February/March with cultural programmes.', 'varies_annually', 'https://tripuratourism.gov.in/tour/47?type=festivals', [('tripura', 'south-tripura')], [2, 3]),
        (262, 'Durga Puja at Durga Bari', "Durga Puja at Durga Bari in Agartala honours the goddess's victory over Mahishasura. The royal-family-supported celebration draws devotees from Tripura and neighbouring Bangladesh.", 'varies_annually', 'https://tripuratourism.gov.in/tour/29?type=festivals', [('tripura', 'west-tripura')], []),
        (37, 'Kullu Dussehra', 'A week-long international fair held every October at Dhalpur ground in Kullu. Lord Raghunath is drawn on a wooden chariot into the ground, where over 200 village deities arrive in palanquins, pay reverence and join the festivities, with stalls and evening cultural performances.', 'varies_annually', 'https://himachaltourism.gov.in/destination/kullu-2/', [('himachal-pradesh', 'kullu')], [10]),
        (38, 'Mandi International Shivratri Fair', 'A weeklong Shivratri fair held every year in February-March in Mandi, the "Varanasi of the Hills". Over 200 village deities arrive in decorated palanquins, with stalls, exhibitions, sporting events and evening cultural programmes.', 'varies_annually', 'https://himachaltourism.gov.in/destination/mandi/', [('himachal-pradesh', 'mandi')], [2, 3]),
        (39, 'Minjar Fair, Chamba', 'Chamba’s main festival, held for a week at the Chaugan ground in July/August when maize silk (‘Minjar’) sprouts. The farming community offers the first Minjar to the River Ravi, with stalls of local crafts and produce and evening cultural performances.', 'seasonal', 'https://himachaltourism.gov.in/destination/chamba/', [('himachal-pradesh', 'chamba')], [7, 8]),
        (40, 'Island Tourism Festival', 'The Andaman and Nicobar Administration hosts this annual festival across the islands. The official tourism site describes dance and drama performances, exhibitions, art displays, aqua sports and parasailing, while Incredible India lists it in January.', 'varies_annually', 'https://tourism.andamannicobar.gov.in/', [('andaman-and-nicobar-islands', 'south-andamans'), ('andaman-and-nicobar-islands', 'north-and-middle-andaman'), ('andaman-and-nicobar-islands', 'nicobars')], [1]),
        (41, 'Rose Festival, Chandigarh', 'Asia\'s premier floral spectacle held at the Zakir Hussain Rose Garden in Sector 16, showcasing over 825 varieties of roses alongside musical concerts, helicopter rides, and folk competitions.', 'fixed', 'https://chandigarhtourism.gov.in/', [('chandigarh', 'chandigarh-district')], [2]),
        (42, 'Festa De Diu', 'Asia’s longest beach festival, running along the shores of Diu. Celebrated with seaside luxury glamping, music concerts, hot air ballooning, and Portuguese heritage walks.', 'varies_annually', 'https://dnhddtourism.in/', [('dadra-and-nagar-haveli-and-daman-and-diu', 'diu')], [12, 1, 2]),
        (43, 'Indira Gandhi Memorial Tulip Festival', 'Incredible India describes the Indira Gandhi Memorial Tulip Garden at the base of the Zabarwan range as Asia’s largest tulip garden, with seven terraces, 48 tulip varieties and spring blooms beside a channel running through the garden.', 'seasonal', 'https://www.incredibleindia.gov.in/en/jammu-and-kashmir/patnitop/tulip-garden', [('jammu-and-kashmir', 'srinagar')], [3, 4]),
        (45, 'Bastille Day at the French War Memorial', 'Pondicherry Tourism says the French War Memorial on Goubert Avenue is illuminated every year on 14 July, Bastille Day, when visitors pay homage to the soldiers who died in the First World War.', 'fixed', 'https://pondicherrytourism.co.in/places-to-visit-in-pondicherry', [('puducherry', 'puducherry-district')], [7]),
        (46, 'Mukteswar Dance Festival', 'A prestigious state cultural festival held in January at the courtyard of the 10th-century Mukteswara Temple in Bhubaneswar, showcasing acclaimed classical Odissi dancers against the illuminated carved stone torana.', 'fixed', 'https://odishatourism.gov.in/en/events', [('odisha', 'khordha')], [1]),
        (47, 'Rajarani Music Festival', 'An extraordinary three-day festival of classical Hindustani and Carnatic music held in January amidst the lush emerald lawns of the 11th-century Rajarani Temple in Bhubaneswar.', 'fixed', 'https://odishatourism.gov.in/en/events', [('odisha', 'khordha')], [1]),
        (48, 'Dhauli-Kalinga Mahotsav', 'A national celebration of Indian classical and martial dance traditions held at the foothills of the historic Dhauli Shanti Stupa, commemorating peace, harmony, and non-violence.', 'fixed', 'https://odishatourism.gov.in/en/events', [('odisha', 'khordha')], [2]),
        (49, 'Magha Saptami & Chandrabhaga Mela', 'Hundreds of thousands of pilgrims congregate on the shores of Chandrabhaga Beach near Konark at dawn on Magha Saptami to take a holy dip in the sea and offer prayers to Surya at sunrise.', 'lunar', 'https://odishatourism.gov.in/en/events', [('odisha', 'puri')], [2]),
        (50, 'Tirumala Srivari Brahmotsavam', 'The majestic nine-day celestial celebration of Lord Venkateswara at Tirumala during Navratri, featuring grand daily vahanam processions including Garuda Seva and Rathotsavam.', 'lunar', 'https://tourism.ap.gov.in/', [('andhra-pradesh', 'tirupati')], [9, 10]),
        (51, 'Flamingo Festival', 'A premier annual eco-tourism and birdwatching festival held at Pulicat Lake and Nelapattu Bird Sanctuary, celebrating the arrival of thousands of migratory flamingos and pelicans.', 'fixed', 'https://tourism.ap.gov.in/', [('andhra-pradesh', 'sri-potti-sriramulu-nellore')], [1]),
        (52, 'Visakha Utsav', 'A grand coastal cultural festival celebrated along Rama Krishna Beach in Visakhapatnam, featuring traditional Andhra music, classical Kuchipudi dance recitals, folk arts, and food festivals.', 'fixed', 'https://tourism.ap.gov.in/', [('andhra-pradesh', 'visakhapatnam')], [12, 1]),
        (53, 'National Chilika Bird Festival', 'An eco-tourism celebration at Mangalajodi and Satapada along Chilika Lake, bringing international birdwatchers, photographers, and boat safaris to celebrate over a million migratory birds.', 'fixed', 'https://odishatourism.gov.in/en/national-chilika-bird-festival', [('odisha', 'puri'), ('odisha', 'khordha')], [1]),
        (54, 'Torgya Festival', 'A recurring monastic festival at Tawang Monastery featuring sacred masked dances, prayer ceremonies and community observances in the Himalayan winter.', 'lunar', 'https://arunachaltourism.com/', [('arunachal-pradesh', 'tawang')], [1]),
        (55, 'Ziro Music Festival', 'An annual outdoor music and cultural gathering in Ziro Valley. Dates, venues and access arrangements vary annually and must be confirmed with organisers and local authorities.', 'varies_annually', 'https://arunachaltourism.com/', [('arunachal-pradesh', 'lower-subansiri')], [9]),
        (239, 'Tawang Festival', 'A celebration of Monpa culture in Tawang with traditional music, dance, monastic arts and local food. The official tourism calendar sets the programme each year.', 'varies_annually', 'https://arunachaltourism.com/festivals/', [('arunachal-pradesh', 'tawang')], [10]),
        (240, 'Dambuk Orange Festival', 'A harvest celebration in the orange-growing hills around Dambuk, with local produce, cultural performances and community stalls. Dates are announced locally each season.', 'varies_annually', 'https://arunachaltourism.com/festivals/', [('arunachal-pradesh', 'lower-dibang-valley')], [10]),
        (241, 'Siang Rush', 'A river-focused adventure gathering on the Siang with rafting and cultural programmes. Schedules and river conditions are confirmed locally before travel.', 'varies_annually', 'https://arunachaltourism.com/festivals/', [('arunachal-pradesh', 'east-siang'), ('arunachal-pradesh', 'siang')], [11]),
        (242, 'Nyokum', 'The principal Nyishi festival marking a new agricultural cycle, observed with family rituals, community feasts, traditional dress and dances across Nyishi settlements.', 'lunar', 'https://arunachaltourism.com/festivals/', [('arunachal-pradesh', 'itanagar'), ('arunachal-pradesh', 'papum-pare'), ('arunachal-pradesh', 'lower-subansiri')], [2]),
        (243, 'Losar', 'The Tibetan New Year is observed in Monpa and Tibetan Buddhist communities with prayer ceremonies, household preparations, traditional food and masked dances at monasteries.', 'lunar', 'https://arunachaltourism.com/tawang-2/', [('arunachal-pradesh', 'tawang'), ('arunachal-pradesh', 'west-kameng')], [2]),
        (244, 'Sangken', 'A Buddhist New Year festival marked by ritual bathing of images, water offerings, prayer gatherings and community meals in the eastern districts of Arunachal Pradesh.', 'lunar', 'https://arunachaltourism.com/spiritual-2/', [('arunachal-pradesh', 'namsai'), ('arunachal-pradesh', 'lohit')], [4]),
        (245, 'Solung', 'The major Adi festival celebrating the harvest and the agricultural cycle, with community feasts, traditional songs, dances and rituals held in Adi villages.', 'varies_annually', 'https://arunachaltourism.com/roing-mayudia-anini/', [('arunachal-pradesh', 'lower-dibang-valley'), ('arunachal-pradesh', 'east-siang')], [9]),
        (246, 'Dree', 'An Apatani agricultural festival in the Ziro hills that marks the end of sowing, observed with traditional dress, community rituals, feasting and local music.', 'varies_annually', 'https://arunachaltourism.com/ziro-3/', [('arunachal-pradesh', 'lower-subansiri')], [7]),
        (247, 'Oriah', 'A Nocte festival welcoming the new year and seeking community well-being, observed with rituals, traditional dress, songs and shared meals in Tirap and Longding.', 'varies_annually', 'https://arunachaltourism.com/dibrugarh-deomali-hakanjuri-khonsa/', [('arunachal-pradesh', 'tirap'), ('arunachal-pradesh', 'longding')], [1]),
        (248, 'Myoko', 'A major harvest festival of the Nocte and related communities, marked by feasts of merit, traditional ornaments, dancing and visits between neighbouring villages.', 'varies_annually', 'https://arunachaltourism.com/festivals/', [('arunachal-pradesh', 'changlang'), ('arunachal-pradesh', 'tirap')], [3]),
        (57, 'Hassanamba Festival', 'An annual temple festival in Hassan, known for the limited opening of the Hassanamba shrine and major local gatherings.', 'varies_annually', 'https://karnatakatourism.org/en/', [('karnataka', 'hassan')], [10, 11]),
        (58, 'Kambala', 'A traditional coastal buffalo-race season held at venues across Dakshina Kannada and Udupi, with schedules set locally each year.', 'varies_annually', 'https://karnatakatourism.org/en/', [('karnataka', 'dakshina-kannada'), ('karnataka', 'udupi')], [11, 12, 1, 2]),
        (59, 'Karaga', 'An auspicious religious festival in Dakshina Kannada celebrating goddess Padmavati, featuring ceremonial lamp processions through villages.', 'varies_annually', 'https://karnatakatourism.org/en/', [('karnataka', 'dakshina-kannada')], [3]),
        (61, 'Kite Festival', 'Annual sky celebrations in Mysuru with traditional kite designs including classical patterns and monsoon themes.', 'fixed', 'https://karnatakatourism.org/en/', [('karnataka', 'mysuru')], [1]),
        (62, 'Bengaluru Ganesh Chaturthi', 'The beloved festival welcoming Lord Ganesha with home shrines and ornate public pandals across Bengaluru.', 'fixed', 'https://karnatakatourism.org/en/', [('karnataka', 'bengaluru-urban')], [3, 4]),
        (63, 'Yakshaagana', 'Traditional theatre performances featuring mythological tales through vibrant costumes and dramatic storytelling, mainly in Udupi.', 'varies_annually', 'https://karnatakatourism.org/en/', [('karnataka', 'udupi')], [5, 6]),
        (64, 'Chapchar Kut', 'Mizoram spring festival celebrating new crops and prosperity, with traditional dances and feasting in Aizawl.', 'fixed', 'https://mizoramtourism.com/', [('mizoram', 'aizawl')], [4]),
        (65, 'Mim Kut', 'Harvest festival honoring ancestors in Mizoram, with feasting, dancing and traditional drum performances in Aizawl and Lunglei.', 'varies_annually', 'https://mizoramtourism.com/', [('mizoram', 'aizawl'), ('mizoram', 'lunglei')], [8, 9]),
        (66, 'Pawl Kut', 'Mizoram winter harvest festival celebrating seasonal changes, featuring traditional sports and community feasting.', 'varies_annually', 'https://mizoramtourism.com/', [('mizoram', 'aizawl')], [11]),
        (67, 'Tiharam', 'Mizoram New Year festival welcoming the new lunar year with traditional dance and festive celebrations in Aizawl.', 'fixed', 'https://mizoramtourism.com/', [('mizoram', 'aizawl')], [2]),
        (68, 'Wangala', 'Meghalaya autumn harvest festival celebrating the god of harvest, featuring dancing with large drums through West Garo Hills villages.', 'varies_annually', 'https://www.meghalayatourism.in/explore/destinations/', [('meghalaya', 'west-garo-hills')], [10]),
        (69, 'Shad Nongkrem', 'Khasi spring festival honoring the deity of fertility, with ceremonial sacrifices and traditional dances in East Khasi Hills.', 'fixed', 'https://www.meghalayatourism.in/explore/destinations/', [('meghalaya', 'east-khasi-hills')], [1]),
        (70, 'Nongkrem Dance', 'Traditional dance festival in Meghalaya celebrating agricultural abundance, held in East Khasi Hills ceremonial grounds.', 'fixed', 'https://www.meghalayatourism.in/explore/destinations/', [('meghalaya', 'east-khasi-hills')], [2]),
        (71, 'Sekrenyi', 'Angami festival marking the lunar new year, a time of purification, feasting and Thekra Hie singing gatherings, observed on 25 February.', 'fixed', 'https://tourism.nagaland.gov.in/events/sekrenyi-festival/', [('nagaland', 'kohima')], [2]),
        (72, 'Moatsü', 'Ao Naga festival in the first week of May marking the end of sowing, with communal feasts, traditional sports and bonfires in Mokokchung.', 'varies_annually', 'https://tourism.nagaland.gov.in/tribes/', [('nagaland', 'mokokchung')], [5]),
        (73, 'Tsükhenyie', 'Chakhesang new-year festival held over four days in late April, with purification rituals and the sanctification of boys and girls in Phek district.', 'fixed', 'https://tourism.nagaland.gov.in/events/tsukhenyie/', [('nagaland', 'phek')], [4]),
        (74, 'Naknyulüm', 'Chang festival honouring the victory of light over darkness, observed when the moon is concealed, with three days of rituals and games in Tuensang.', 'varies_annually', 'https://tourism.nagaland.gov.in/tribes/', [('nagaland', 'tuensang')], [7]),
        (75, 'Wangala (Nagaland)', 'Garo post-harvest festival thanking Misi Saljong, celebrated on 21 November with long-drum dancing and indigenous games around Dimapur.', 'fixed', 'https://tourism.nagaland.gov.in/tribes/', [('nagaland', 'dimapur')], [11]),
        (76, 'Bishu Dima', 'Dimasa Kachari post-harvest festival celebrated on 27 January in Dimapur with traditional dance, flute music and games.', 'fixed', 'https://tourism.nagaland.gov.in/tribes/', [('nagaland', 'dimapur')], [1]),
        (77, 'Tsokum', 'Khiamniungan eight-day harvest festival on 5 October in Noklak, with field rituals, feasts of merit and community meals.', 'fixed', 'https://tourism.nagaland.gov.in/tribes/', [('nagaland', 'noklak')], [10]),
        (78, 'Aoleang', 'Konyak spring festival in April marking the end of the old year, with six days of sacrifice, feasting and dancing in Mon district.', 'varies_annually', 'https://tourism.nagaland.gov.in/tribes/', [('nagaland', 'mon')], [4]),
        (79, 'Mim Kut (Nagaland)', 'Kuki post-harvest festival on 17 January in Peren district, giving thanks for the millet harvest with rituals and feasting.', 'fixed', 'https://tourism.nagaland.gov.in/tribes/', [('nagaland', 'peren')], [1]),
        (80, 'Chavang Kut', 'Kuki harvest festival on 1 November marking the end of the harvesting season, with rice beer, bamboo dance and traditional sports in Peren and Chümoukedima.', 'fixed', 'https://tourism.nagaland.gov.in/tribes/', [('nagaland', 'peren'), ('nagaland', 'chumoukedima')], [11]),
        (81, 'Tokhü Emong', 'Lotha post-harvest festival of thanksgiving and reconciliation in November, when Wokha villages pause outdoor work and feast together.', 'varies_annually', 'https://tourism.nagaland.gov.in/tribes/', [('nagaland', 'wokha')], [11]),
        (82, 'Monyu', 'Phom spring festival held from 1 to 6 April in Longleng, invoking blessings for a bountiful harvest after the paddy sowing.', 'fixed', 'https://tourism.nagaland.gov.in/tribes/', [('nagaland', 'longleng')], [4]),
        (83, 'Yemshe', 'Pochury new-harvest festival on 5 October in Meluri, centred on a sanctification feast hosted for the whole village.', 'fixed', 'https://tourism.nagaland.gov.in/tribes/', [('nagaland', 'meluri')], [10]),
        (84, 'Ngada', 'Rengma thanksgiving festival on 27-28 November in Tseminyü, celebrating the harvested grain with feasting and folk dance.', 'fixed', 'https://tourism.nagaland.gov.in/tribes/', [('nagaland', 'tseminyu')], [11]),
        (85, 'Mungmung', 'Sangtam pre-harvest festival from 1 to 6 September, meaning togetherness forever, with six days of rituals and feasting in Tuensang and Kiphire.', 'fixed', 'https://tourism.nagaland.gov.in/events/mungmung-festival/', [('nagaland', 'tuensang'), ('nagaland', 'kiphire')], [9]),
        (86, 'Tuluni', 'Sumi festival of abundance on 8 July, marked by feasts, gift exchange between betrothed families and peace-making in Zünheboto.', 'fixed', 'https://tourism.nagaland.gov.in/events/tuluni-festival/', [('nagaland', 'zunheboto')], [7]),
        (87, 'Tsonglaknyi', 'Tikhir festival of the sanctification of shields from 9 to 12 October, once a warrior rite and now a community harvest celebration in Shamator and Kiphire.', 'fixed', 'https://tourism.nagaland.gov.in/tribes/', [('nagaland', 'shamator'), ('nagaland', 'kiphire')], [10]),
        (88, 'Tsüngkamnyo', 'Yimkhiung post-harvest festival from 15 to 17 January, celebrated in Shamator, Kiphire and Niuland with folk songs and dances.', 'fixed', 'https://tourism.nagaland.gov.in/tribes/', [('nagaland', 'shamator'), ('nagaland', 'kiphire'), ('nagaland', 'niuland')], [1]),
        (89, 'Metümnyo', 'Yimkhiung festival from 6 to 8 August reflecting on mortality and renewal, with farewell and welcome rites in Shamator, Kiphire and Niuland.', 'fixed', 'https://tourism.nagaland.gov.in/tribes/', [('nagaland', 'shamator'), ('nagaland', 'kiphire'), ('nagaland', 'niuland')], [8]),
        (90, 'Chaga Gadi / Lamsimngyi', 'Zeliang festival on 30-31 October in Peren, rekindling ties between families with shared feasts and traditional athletic contests.', 'fixed', 'https://tourism.nagaland.gov.in/tribes/', [('nagaland', 'peren')], [10]),
        (91, 'Peoples Festival Khezhakeno', 'Ten-day cultural festival from 1 to 10 December in Khezhakeno, Phek district, coinciding with the Hornbill Festival and featuring indigenous games and ethnic food.', 'fixed', 'https://tourism.nagaland.gov.in/events/peoples-festival-khezhakeno/', [('nagaland', 'phek')], [12]),
        (92, 'Surajkund International Crafts Mela', 'Annual fortnight-long crafts fair at Surajkund in Faridabad, showcasing handlooms, handicrafts and folk performances from across India and partner nations.', 'varies_annually', 'https://haryanatourism.gov.in/', [('haryana', 'faridabad')], [2]),
        (93, 'Mango Mela', 'Summer mango festival held at Pinjore Gardens, Panchkula, with mango displays, competitions and family activities.', 'varies_annually', 'https://haryanatourism.gov.in/', [('haryana', 'panchkula')], [7]),
        (94, 'Kurukshetra Mahotsav and Gita Jayanti', 'Annual celebration in Kurukshetra marking the Bhagavad Gita, with cultural programmes, Deep Daan and Aarti at Brahma Sarovar.', 'varies_annually', 'https://haryanatourism.gov.in/', [('haryana', 'kurukshetra')], [11, 12]),
        (95, 'Teej (Haryana)', 'Monsoon festival celebrated with swings, folk songs and mehndi, widely observed across Haryana villages and towns.', 'varies_annually', 'https://haryanatourism.gov.in/', [('haryana', 'rohtak'), ('haryana', 'gurugram')], [7, 8]),
        (96, 'Haryana Day', 'Statehood day on 1 November, marked by cultural programmes and official events across Haryana.', 'fixed', 'https://haryanatourism.gov.in/', [('haryana', 'panchkula')], [11]),
        (97, 'Baisakhi (Haryana)', 'Spring harvest festival celebrated with fairs, folk dance and community gatherings across Haryana.', 'fixed', 'https://haryanatourism.gov.in/', [('haryana', 'karnal'), ('haryana', 'ambala')], [4]),
        (98, 'Holi (Haryana)', 'Festival of colours celebrated with folk traditions and community gatherings across Haryana.', 'varies_annually', 'https://haryanatourism.gov.in/', [('haryana', 'rohtak')], [3]),
        (99, 'Janmashtami (Haryana)', 'Birth of Lord Krishna celebrated with special fervour in Kurukshetra and across Haryana.', 'varies_annually', 'https://haryanatourism.gov.in/', [('haryana', 'kurukshetra')], [8, 9]),
        (100, 'Navratri (Haryana)', 'Nine-night festival of Goddess Durga with fasting, garba and community celebrations across Haryana.', 'varies_annually', 'https://haryanatourism.gov.in/', [('haryana', 'gurugram'), ('haryana', 'faridabad')], [9, 10]),
        (101, 'Gugga Naumi', 'Folk festival honouring Gugga Pir, observed with processions and fairs in many Haryana districts.', 'varies_annually', 'https://haryanatourism.gov.in/', [('haryana', 'hisar'), ('haryana', 'sirsa')], [8, 9]),
        (102, 'Pinjore Heritage Festival', 'Cultural festival at Pinjore Gardens, Panchkula, showcasing Haryana heritage, crafts and performances.', 'varies_annually', 'https://haryanatourism.gov.in/', [('haryana', 'panchkula')], [10]),
        (103, 'International Gita Mahotsav', 'Annual celebration in Kurukshetra honouring the Bhagavad Gita, with discourse, cultural programmes, Deep Daan and Aarti at Brahma Sarovar.', 'varies_annually', 'https://haryanatourism.gov.in/', [('haryana', 'kurukshetra')], [11, 12]),
        (104, 'Lohri (Haryana)', 'Winter harvest festival on 13 January marked by bonfires, folk songs and community gatherings across Haryana.', 'fixed', 'https://haryanatourism.gov.in/', [('haryana', 'rohtak'), ('haryana', 'sirsa')], [1]),
        (105, 'Makar Sankranti (Haryana)', 'Winter solstice festival with kite flying, sacred baths and til-gur sweets, observed across Haryana.', 'fixed', 'https://haryanatourism.gov.in/', [('haryana', 'karnal'), ('haryana', 'ambala')], [1]),
        (106, 'Basant Panchami (Haryana)', 'Spring festival honouring Goddess Saraswati with yellow attire, kite flying and temple visits across Haryana.', 'varies_annually', 'https://haryanatourism.gov.in/', [('haryana', 'rohtak')], [1, 2]),
        (107, 'Karva Chauth (Haryana)', 'Married women observe a day-long fast for their husbands, broken after moonrise, widely celebrated across Haryana.', 'varies_annually', 'https://haryanatourism.gov.in/', [('haryana', 'gurugram'), ('haryana', 'faridabad')], [10]),
        (108, 'Dussehra (Haryana)', 'Victory of good over evil celebrated with Ramlila performances and effigy burning across Haryana.', 'varies_annually', 'https://haryanatourism.gov.in/', [('haryana', 'panipat'), ('haryana', 'hisar')], [9, 10]),
        (109, 'Diwali (Haryana)', 'Festival of lights with lamps, sweets and family gatherings celebrated across Haryana.', 'varies_annually', 'https://haryanatourism.gov.in/', [('haryana', 'gurugram'), ('haryana', 'faridabad')], [10, 11]),
        (110, 'Chhath Puja (Haryana)', 'Sun worship festival with riverbank offerings, observed in several Haryana districts.', 'varies_annually', 'https://haryanatourism.gov.in/', [('haryana', 'faridabad'), ('haryana', 'yamuna_nagar')], [10, 11]),
        (111, 'Raksha Bandhan (Haryana)', 'Brother-sister festival of protection celebrated across Haryana with rakhis and family feasts.', 'varies_annually', 'https://haryanatourism.gov.in/', [('haryana', 'rohtak')], [8]),
        (112, 'Haryana Tourism and Heritage Festival', 'State tourism showcase of Haryana crafts, cuisine and folk performances, held at various venues.', 'varies_annually', 'https://haryanatourism.gov.in/', [('haryana', 'panchkula')], [10]),
        (113, 'Vishu', 'Kerala New Year and harvest festival, marked by the Vishukkani (auspicious first sight), feasts and fireworks.', 'fixed', 'https://www.keralatourism.org/', [('kerala', 'thrissur'), ('kerala', 'ernakulam')], [4]),
        (114, 'Thrissur Pooram', 'Spectacular temple festival in Thrissur with decorated elephants, percussion ensembles and fireworks.', 'varies_annually', 'https://www.keralatourism.org/', [('kerala', 'thrissur')], [4, 5]),
        (115, 'Attukal Pongala', 'World\'s largest gathering of women, offering pongala (sweet rice) to Goddess Attukalamma in Thiruvananthapuram.', 'varies_annually', 'https://www.keralatourism.org/', [('kerala', 'thiruvananthapuram')], [2, 3]),
        (116, 'Theyyam Season', 'Ritualistic dance-drama performed in temples of North Kerala, with elaborate costumes and face painting.', 'varies_annually', 'https://www.keralatourism.org/', [('kerala', 'kannur'), ('kerala', 'kasaragod')], [10, 11, 12, 1, 2, 3, 4, 5]),
        (117, 'Sabarimala Makaravilakku', 'Pilgrimage season at Sabarimala culminating in the Makaravilakku light on Makar Sankranti.', 'fixed', 'https://www.keralatourism.org/', [('kerala', 'pathanamthitta')], [1]),
        (118, 'Aranmula Boat Race', 'Annual snake-boat race on the Pamba River at Aranmula, part of the Onam celebrations.', 'varies_annually', 'https://www.keralatourism.org/', [('kerala', 'pathanamthitta'), ('kerala', 'alappuzha')], [8, 9]),
        (119, 'Champakulam Moolam Boat Race', 'One of the oldest snake-boat races, held on the Pamba River during the monsoon.', 'varies_annually', 'https://www.keralatourism.org/', [('kerala', 'alappuzha')], [6, 7]),
        (120, 'Navaratri (Kerala)', 'Nine-night festival of Goddess Durga with Saraswati Puja and Vidyarambham ceremonies.', 'varies_annually', 'https://www.keralatourism.org/', [('kerala', 'thiruvananthapuram'), ('kerala', 'ernakulam')], [9, 10]),
        (121, 'Deepavali (Kerala)', 'Festival of lights celebrated with lamps, sweets and family gatherings across Kerala.', 'varies_annually', 'https://www.keralatourism.org/', [('kerala', 'thrissur')], [10, 11]),
        (122, 'Karkidaka Vavu', 'Ancestral offerings (bali) performed on the new moon of Karkidakam, especially at Thiruvallam and Aluva.', 'varies_annually', 'https://www.keralatourism.org/', [('kerala', 'thiruvananthapuram'), ('kerala', 'ernakulam')], [7, 8]),
        (123, 'Ganesh Chaturthi (Maharashtra)', 'Maharashtra\'s biggest festival, with home and public Ganpati installations, processions and visarjan immersions.', 'varies_annually', 'https://maharashtratourism.gov.in/', [('maharashtra', 'mumbai'), ('maharashtra', 'pune')], [8, 9]),
        (124, 'Gudi Padwa', 'Marathi New Year celebrated with gudi (flag) hoisting, rangoli and festive meals across Maharashtra.', 'fixed', 'https://maharashtratourism.gov.in/', [('maharashtra', 'mumbai'), ('maharashtra', 'pune')], [3, 4]),
        (125, 'Dahi Handi', 'Janmashtami celebration where human pyramids break a suspended pot of curd, famous in Mumbai and Thane.', 'varies_annually', 'https://maharashtratourism.gov.in/', [('maharashtra', 'mumbai'), ('maharashtra', 'thane')], [8]),
        (126, 'Pandharpur Wari', 'Annual pilgrimage to Pandharpur for Ashadhi Ekadashi, with palanquins of saints and lakhs of warkaris.', 'varies_annually', 'https://maharashtratourism.gov.in/', [('maharashtra', 'solapur')], [6, 7]),
        (127, 'Ellora Festival', 'Cultural festival at the Ellora caves with classical music and dance performances.', 'varies_annually', 'https://maharashtratourism.gov.in/', [('maharashtra', 'chhatrapati-sambhajinagar')], [10, 11]),
        (128, 'Maharashtra Day', 'Statehood day on 1 May, marked by parades and cultural programmes across Maharashtra.', 'fixed', 'https://maharashtratourism.gov.in/', [('maharashtra', 'mumbai')], [5]),
        (129, 'Nagpanchami (Maharashtra)', 'Snake worship festival observed across Maharashtra with milk offerings and folk traditions.', 'varies_annually', 'https://maharashtratourism.gov.in/', [('maharashtra', 'kolhapur'), ('maharashtra', 'pune')], [7, 8]),
        (130, 'Bail Pola', 'Festival honouring bullocks with decorated cattle, observed in rural Maharashtra.', 'varies_annually', 'https://maharashtratourism.gov.in/', [('maharashtra', 'nagpur'), ('maharashtra', 'amravati')], [8, 9]),
        (131, 'Khandoba Jatra', 'Annual fair at Jejuri, Pune, honouring Khandoba with turmeric processions.', 'varies_annually', 'https://maharashtratourism.gov.in/', [('maharashtra', 'pune')], [12, 1]),
        (132, 'Makar Sankranti (Maharashtra)', 'Kite festival and til-gur sweets, marking the harvest season across Maharashtra.', 'fixed', 'https://maharashtratourism.gov.in/', [('maharashtra', 'pune'), ('maharashtra', 'nashik')], [1]),
        (133, 'Rongali Bihu', 'Assamese New Year and spring harvest festival with Bihu dance, feasts and community celebrations.', 'fixed', 'https://assamtourism.gov.in/', [('assam', 'kamrup-metro'), ('assam', 'jorhat')], [4]),
        (134, 'Magh Bihu (Bhogali Bihu)', 'Winter harvest festival marked by community feasts (bhog), bonfires (meji) and traditional games.', 'fixed', 'https://assamtourism.gov.in/', [('assam', 'dibrugarh'), ('assam', 'jorhat')], [1]),
        (135, 'Kati Bihu (Kongali Bihu)', 'Autumn festival of lights with earthen lamps in paddy fields, praying for a good harvest.', 'fixed', 'https://assamtourism.gov.in/', [('assam', 'nagaon'), ('assam', 'sonitpur')], [10, 11]),
        (136, 'Ambubachi Mela', 'Annual tantric festival at Kamakhya Temple, Guwahati, celebrating the menstruation of Goddess Kamakhya.', 'varies_annually', 'https://assamtourism.gov.in/', [('assam', 'kamrup-metro')], [6]),
        (137, 'Majuli Festival', 'Cultural festival on Majuli island showcasing Assamese art, dance and satra traditions.', 'varies_annually', 'https://assamtourism.gov.in/', [('assam', 'majuli')], [11]),
        (138, 'Kaziranga Festival', 'Wildlife and cultural festival near Kaziranga National Park with folk performances and adventure.', 'varies_annually', 'https://assamtourism.gov.in/', [('assam', 'golaghat')], [2]),
        (139, 'Dehing Patkai Festival', 'Festival celebrating the rainforest culture of upper Assam with tribal dance and crafts.', 'varies_annually', 'https://assamtourism.gov.in/', [('assam', 'tinsukia'), ('assam', 'dibrugarh')], [1]),
        (140, 'Brahmaputra Beach Festival', 'Riverfront festival in Tezpur with adventure sports, cultural programmes and food.', 'varies_annually', 'https://assamtourism.gov.in/', [('assam', 'sonitpur')], [1]),
        (141, 'Jonbeel Mela', 'Ancient barter fair near Morigaon where communities trade goods without money.', 'varies_annually', 'https://assamtourism.gov.in/', [('assam', 'marigaon')], [1]),
        (142, 'Tea Festival Assam', 'Celebration of Assam tea with estate tours, tasting sessions and cultural events in Jorhat.', 'varies_annually', 'https://assamtourism.gov.in/', [('assam', 'jorhat'), ('assam', 'dibrugarh')], [11, 12]),
        (143, 'Chhath Puja (Bihar)', 'Major festival dedicated to the Sun God, with fasting, riverbank offerings and folk songs across Bihar.', 'varies_annually', 'https://tourism.bihar.gov.in/', [('bihar', 'patna'), ('bihar', 'gaya')], [10, 11]),
        (144, 'Sonepur Mela', 'Asia\'s largest cattle fair held on the Ganges at Sonepur, Saran, with folk performances and trade.', 'varies_annually', 'https://tourism.bihar.gov.in/', [('bihar', 'saran')], [11, 12]),
        (145, 'Buddha Purnima (Bihar)', 'Celebration of Buddha\'s birth, enlightenment and nirvana, especially at Bodh Gaya and Nalanda.', 'varies_annually', 'https://tourism.bihar.gov.in/', [('bihar', 'gaya'), ('bihar', 'nalanda')], [4, 5]),
        (146, 'Mahavir Jayanti (Bihar)', 'Jain festival celebrating the birth of Lord Mahavira, with processions and prayers at Vaishali and Pawapuri.', 'varies_annually', 'https://tourism.bihar.gov.in/', [('bihar', 'vaishali'), ('bihar', 'nalanda')], [3, 4]),
        (147, 'Shravani Mela', 'Month-long pilgrimage to Deoghar (Baidyanath Dham) with kanwariyas carrying Ganga water.', 'varies_annually', 'https://tourism.bihar.gov.in/', [('bihar', 'bhagalpur')], [7, 8]),
        (148, 'Rajgir Mahotsav', 'Cultural festival in Rajgir with music, dance and heritage events.', 'varies_annually', 'https://tourism.bihar.gov.in/', [('bihar', 'nalanda')], [10]),
        (149, 'Pitru Paksha Mela', 'Ancestral offerings (pind daan) performed at Gaya during Pitru Paksha.', 'varies_annually', 'https://tourism.bihar.gov.in/', [('bihar', 'gaya')], [9, 10]),
        (150, 'Bihar Diwas', 'Statehood day on 22 March, marked by cultural programmes across Bihar.', 'fixed', 'https://tourism.bihar.gov.in/', [('bihar', 'patna')], [3]),
        (151, 'Madhushravani', 'Mithila festival in the Shravan month with rituals, fasting and folk traditions.', 'varies_annually', 'https://tourism.bihar.gov.in/', [('bihar', 'madhubani'), ('bihar', 'darbhanga')], [7, 8]),
        (153, 'Diwali (National)', 'Festival of Lights celebrated across India with lamps, sweets and fireworks.', 'varies_annually', 'https://www.incredibleindia.org/', [('maharashtra', 'mumbai'), ('uttar-pradesh', 'varanasi')], [10, 11]),
        (154, 'Navratri & Garba', 'Nine nights of Goddess Durga with garba and dandiya dances, especially in Gujarat and Maharashtra.', 'varies_annually', 'https://www.gujarattourism.com/', [('gujarat', 'ahmedabad'), ('maharashtra', 'mumbai')], [9, 10]),
        (155, 'Hampi Utsav', 'Cultural festival at the UNESCO World Heritage Site of Hampi, with music, dance and heritage events.', 'varies_annually', 'https://karnatakatourism.org/', [('karnataka', 'vijayanagara')], [11]),
        (156, 'Bastar Dussehra', 'A 75-day tribal observance in and around Jagdalpur honouring Goddess Danteshwari and local deities, with rituals such as Pat Jatra, chariot processions and Muria Darbar rather than the burning of Ravana effigies.', 'lunar', 'https://bastar.gov.in/en/tourism/culture-heritage/', [('chhattisgarh', 'bastar')], [7, 8, 9, 10]),
        (157, 'Bastar Goncha Festival', 'Jagdalpur\'s chariot (rath) festival aligned with Rath Yatra, featuring a bamboo mock-gun (tupki) tradition and processions near the Bastar Palace, and marking preparations for Bastar Dussehra.', 'lunar', 'https://www.incredibleindia.gov.in/en/festivals-and-events/chhattisgarh/bastar-goncha-festival-2026', [('chhattisgarh', 'bastar')], [7]),
        (158, 'Rajim Kumbh Kalp', 'A major river-confluence gathering at Rajim where devotees take holy dips at the Triveni Sangam of the Mahanadi, Pairi and Sondur rivers, with rituals and cultural programmes around Magh Purnima to Mahashivratri.', 'lunar', 'https://dprcg.gov.in/post/1769672580/Rajim-Kumbh-Kalpa-2026-Tourism-and-Culture-Minister-Shri-Rajesh-Agarwal-invited-Chief-Minister-Shri-Vishnudev-Sai', [('chhattisgarh', 'gariyaband')], [2, 3]),
        (159, 'Chakradhar Samaroh', 'An annual classical music and dance festival in Raigarh held in memory of Maharaja Chakradhar Singh, typically starting around Ganesh Chaturthi and drawing performers of Indian classical traditions.', 'lunar', 'https://tourism.cgstate.gov.in/', [('chhattisgarh', 'raigarh')], [9]),
        (160, 'Sirpur National Mahotsav', 'A cultural festival at the Sirpur heritage complex on the Mahanadi, showcasing classical and folk performances against the backdrop of Sirpur\'s Buddhist, Hindu and Jain monuments.', 'lunar', 'https://tourism.cgstate.gov.in/', [('chhattisgarh', 'mahasamund')], [1, 2]),
        (161, 'Bhoramdeo Mahotsav', 'A cultural festival held at the Bhoramdeo temple complex in Kabirdham district, featuring folk and classical performances in the temple setting.', 'varies_annually', 'https://tourism.cgstate.gov.in/', [('chhattisgarh', 'kabeerdham')], [3, 4]),
        (162, 'Rann Utsav', 'A winter cultural festival at Dhordo in the Great Rann of Kutch featuring Kutchi folk music and dance, crafts, local cuisine and tented accommodation experiences amid the white salt desert landscape.', 'varies_annually', 'https://www.gujarattourism.com/fair-and-festival/rann-utsav.html', [('gujarat', 'kachchh')], [11, 12, 1, 2, 3]),
        (163, 'Somnath Mahashivratri Parv', 'Mahashivratri observances and cultural programmes at Somnath in Prabhas Patan, marking the festival at the Somnath Jyotirlinga temple on the Arabian Sea coast.', 'lunar', 'https://www.gujarattourism.com/fair-and-festival/somnath-mahashivratri-parv.html', [('gujarat', 'gir-somnath')], [2]),
        (164, 'Saputara Monsoon Festival', 'An annual monsoon-season festival in Saputara (Dang district) with cultural programmes, local crafts, food and activities set amid the Western Ghats hill landscape.', 'varies_annually', 'https://www.gujarattourism.com/fair-and-festival/saputara-monsson-festival.html', [('gujarat', 'dangs')], [8]),
        (165, 'Mandvi Beach Festival', 'A beachside cultural festival at Mandvi in Kutch featuring local performances, crafts and coastal experiences near the historic Mandvi waterfront.', 'varies_annually', 'https://www.gujarattourism.com/fair-and-festival/mandvi-beach-festival.html', [('gujarat', 'kachchh')], [12]),
        (166, 'Mahashivratri Mela (Bhavnath)', 'An annual Maha Shivratri fair at the Bhavnath Mahadev Temple at the foothills of Mount Girnar near Junagadh, drawing pilgrims for rituals and celebrations over several days.', 'lunar', 'https://www.gujarattourism.com/fair-and-festival/mahashivratri-mela.html', [('gujarat', 'junagadh')], [2, 3]),
        (167, 'Kavant Fair', 'A tribal fair at Kavant in Chhotaudepur district associated with the Rathva community, featuring traditional music, dance and social gatherings, held annually after Holi.', 'lunar', 'https://www.gujarattourism.com/fair-and-festival/kavant-fair.html', [('gujarat', 'chhotaudepur')], [3]),
        (168, 'Madhavpur Fair', 'A cultural fair at Madhavpur in Porbandar district commemorating the marriage of Lord Krishna and Rukmini, with cultural programmes and regional traditions.', 'varies_annually', 'https://www.gujarattourism.com/fair-and-festival/-madhavpur-fair.html', [('gujarat', 'porbandar')], [3, 4]),
        (169, 'Dang Darbar', 'A traditional darbar gathering in Ahwa (Dang district) that continues the historic assembly of local rulers and village heads, accompanied by tribal cultural performances.', 'varies_annually', 'https://www.gujarattourism.com/fair-and-festival/dang-darbar.html', [('gujarat', 'dangs')], [3, 4]),
        (170, 'Tarnetar Fair', 'An annual fair near the Trinetreshwar Temple at Tarnetar in Surendranagar district, known for folk music, dance, traditional attire and community gatherings linked to local legends.', 'varies_annually', 'https://www.gujarattourism.com/fair-and-festival/tarnetar-fair.html', [('gujarat', 'surendranagar')], [8, 9]),
        (171, 'Ambaji Bhadarvi Poonam Fair', 'A major pilgrimage fair at Ambaji Temple in Banaskantha district held around Bhadarvi Poonam, drawing devotees to the Shakti Peetha shrine.', 'lunar', 'https://www.gujarattourism.com/fair-and-festival/ambaji-bhadarvi-poonam-fair.html', [('gujarat', 'banas-kantha')], [8, 9]),
        (172, 'Sarhul', 'The main spring festival of Jharkhand\'s tribal communities, when the sal tree is worshipped as the abode of Goddess Sarna. Homes are decorated, festive food is prepared, women wear white saris with red borders and Sarhul dances mark the new year.', 'lunar', 'https://tourism.jharkhand.gov.in/festivals', [('jharkhand', 'ranchi'), ('jharkhand', 'khunti'), ('jharkhand', 'gumla')], [3, 4]),
        (173, 'Karma', 'A harvest festival honouring Karam Devta, the god of power, youth and youthfulness, held on the eleventh day of the bright half of Bhadra. Villagers collect branches of the karam tree, plant them in the village ground and dance the Karma Naach through the night.', 'lunar', 'https://jharkhand.gov.in/home/AboutFestivals', [('jharkhand', 'ranchi'), ('jharkhand', 'gumla'), ('jharkhand', 'latehar')], [8, 9]),
        (174, 'Sohrai', 'The festival of cattle and domestic animals, celebrated immediately after Diwali on the new moon day. Earthen lamps are lit, cattle are washed, garlanded and marked with vermilion and oil, and the festivities include games and bull fights.', 'lunar', 'https://jharkhand.gov.in/home/AboutFestivals', [('jharkhand', 'dumka'), ('jharkhand', 'hazaribagh'), ('jharkhand', 'ranchi')], [10, 11]),
        (175, 'Tusu Parab', 'A winter harvest festival of the Bundu, Tamar and Raidih belt, observed on the last day of Poush. Unmarried girls decorate bamboo and wooden frames with coloured paper and offer them to a nearby hill stream, singing Tusu songs.', 'fixed', 'https://jharkhand.gov.in/home/AboutFestivals', [('jharkhand', 'ranchi'), ('jharkhand', 'khunti')], [1]),
        (176, 'Rohini', 'Considered the first festival of the Jharkhand calendar, Rohini marks the start of sowing. Farmers begin sowing on this day with simple rituals rather than song and dance, and Rajsawala Ambavati and Chitgomha are observed alongside it.', 'varies_annually', 'https://jharkhand.gov.in/home/AboutFestivals', [('jharkhand', 'ranchi'), ('jharkhand', 'khunti')], [12, 1]),
        (177, 'Bandna', 'A festival for farm animals celebrated during the dark fortnight of Kartik. Cows and bulls are washed, painted, decorated and fed well, and ornaments are placed on them in recognition of their place in tribal life.', 'lunar', 'https://traveljharkhand.com/jharkhand-tourism/jharkhand-overview/jharkhand-festivals.html', [('jharkhand', 'dumka'), ('jharkhand', 'ranchi')], [10, 11]),
        (178, 'Hal Punhya', 'Observed on the first day of Magh and also called Akhain Jatra, Hal Punhya marks the beginning of ploughing. Farmers plough two and a half circles in their fields to symbolise an auspicious start to the agricultural year.', 'lunar', 'https://traveljharkhand.com/jharkhand-tourism/jharkhand-overview/jharkhand-festivals.html', [('jharkhand', 'ranchi'), ('jharkhand', 'hazaribagh'), ('jharkhand', 'chatra')], [1]),
        (179, 'Baha', 'The Santhal flower festival, celebrated over three days in Falgun when mahua, palash, simul, mango and sal flowers bloom. The first day is for the priest\'s rituals, the second for flower worship with song and dance, and the third for community feasting.', 'lunar', 'https://tourism.jharkhand.gov.in/festivals', [('jharkhand', 'dumka'), ('jharkhand', 'sahebganj'), ('jharkhand', 'godda')], [2, 3]),
        (180, 'Kolhaiya Mela', 'A cattle fair held in Chatra district in Magh, especially on Basant Panchami. People trade and buy cattle, and the fair combines religious observance with food stalls, jewellery sellers and festive crowds.', 'lunar', 'https://tourism.jharkhand.gov.in/festivals', [('jharkhand', 'chatra')], [1, 2]),
        (181, 'Lawalong Mela', 'The largest cattle fair in Jharkhand, held in Chatra district on Aghan Purnima in November or December. Villagers from far away come to buy and sell animals, and the fair is accompanied by tribal dance and cultural performances.', 'lunar', 'https://tourism.jharkhand.gov.in/festivals', [('jharkhand', 'chatra')], [11, 12]),
        (182, 'Bhadli Mela', 'A fair held at Itkhori in Chatra district on Makar Sankranti, centred on the ancient Kali and Shiva temple. Tribals worship at the shrine, which is more than 1,200 years old, and the fair includes festive food and dance performances.', 'fixed', 'https://tourism.jharkhand.gov.in/festivals', [('jharkhand', 'chatra')], [1]),
        (183, 'Gang-Ngai', 'Celebrated for five days in December/January, Gang-Ngai is an important festival of the Kabui Nagas. It opens with an omen-taking ceremony on the first day, followed by common feasts and dances of old men and women and of boys and girls, and the presentation of farewell gifts.', 'varies_annually', 'https://manipurtourism.gov.in/festivals-in-manipur', [('manipur', 'tamenglong')], [12, 1]),
        (184, 'Lui-Ngai-Ni', 'A collective festival of the Nagas observed on 15 February every year. It is a seed-sowing festival after which the Naga tribes begin their cultivation, marked by social gatherings, songs, dances and rejoicing that strengthen Naga solidarity.', 'fixed', 'https://manipurtourism.gov.in/festivals-in-manipur', [('manipur', 'ukhrul'), ('manipur', 'senapati'), ('manipur', 'tamenglong')], [2]),
        (185, 'Yaosang', 'The premier festival of Manipur, celebrated for five days from the full moon day of Phalguna (February/March). The Thabal Chongba, a Manipuri folk dance in which boys and girls hold hands and dance in a circle, is especially associated with it, along with house-to-house collections for parties and feasts.', 'lunar', 'https://manipurtourism.gov.in/festivals-in-manipur', [('manipur', 'imphal-west'), ('manipur', 'imphal-east')], [2, 3]),
        (186, 'Cheiraoba', 'The Manipuri New Year, celebrated in April. Houses are cleaned and decorated and special festive dishes are prepared and first offered to the deities; part of the ritual is climbing the nearest hilltop in the belief that it enables people to rise to greater heights in worldly life.', 'lunar', 'https://manipurtourism.gov.in/festivals-in-manipur', [('manipur', 'imphal-west')], [4]),
        (187, 'Kang', 'The Ratha Yatra of Manipur and one of the greatest festivals of the state\'s Hindus, celebrated for ten days in July. Lord Jagannath leaves his temple in a car known as Kang, pulled by devotees who vie with one another for the honour.', 'varies_annually', 'https://manipurtourism.gov.in/festivals-in-manipur', [('manipur', 'imphal-west')], [7]),
        (188, 'Heikru Hitongba', 'A boat race celebrated in September using long narrow boats that accommodate a large number of rowers. An idol of Lord Vishnu is installed before the commencement of the race.', 'varies_annually', 'https://manipurtourism.gov.in/festivals-in-manipur', [('manipur', 'bishnupur')], [9]),
        (189, 'Ningol Chak-kouba', 'A social festival of the Meiteis in which married daughters return to their parental homes with their children for a sumptuous feast, a form of family reunion. It is celebrated on the second day of the new moon in the month of Hiyangei (November) in the Manipuri calendar.', 'lunar', 'https://manipurtourism.gov.in/festivals-in-manipur', [('manipur', 'imphal-west')], [11]),
        (190, 'Kut', 'An autumn festival of the Kuki-Chin-Mizo tribes of Manipur, described among different communities as Chavang Kut or Khodou. It is a happy occasion for villagers whose food stock is bountiful after a year of hard labour, and is observed on 1 November every year.', 'fixed', 'https://manipurtourism.gov.in/festivals-in-manipur', [('manipur', 'churachandpur'), ('manipur', 'chandel'), ('manipur', 'tengnoupal')], [11]),
        (191, 'Ramjan ID', 'The most popular festival of the Manipuri Muslims (Meitei Pangal), observed in the usual spirit of joy and festivity associated with the occasion in the Muslim world.', 'varies_annually', 'https://manipurtourism.gov.in/festivals-in-manipur', [('manipur', 'imphal-west')], []),
        (192, 'Chumpha', 'A seven-day festival of the Tangkhul Nagas held after the harvest in December. The last three days are devoted to social gatherings and rejoicing.', 'varies_annually', 'https://manipurtourism.gov.in/festivals-in-manipur', [('manipur', 'ukhrul')], [12]),
        (193, 'Christmas', 'The greatest festival of Manipur\'s Christians, observed for two days on 24 and 25 December with merriment, joy and piety.', 'fixed', 'https://manipurtourism.gov.in/festivals-in-manipur', [('manipur', 'imphal-west'), ('manipur', 'churachandpur')], [12]),
        (194, 'Manipur Sangai Festival', 'Manipur\'s flagship annual tourism festival, named after the state animal, the brow-antlered Sangai deer found only in Manipur. Begun in 2010, it showcases the state\'s arts and culture, handloom, handicrafts, indigenous sports, cuisine, music and adventure sports, including Ras Leela dance performances. The official tourism department celebrates it from 21st to 30th November.', 'fixed', 'https://manipurtourism.gov.in/sangai-festival/', [('manipur', 'imphal-west'), ('manipur', 'bishnupur')], [11]),
        (195, 'Shirui Lily Festival', 'An annual May festival celebrating the iconic Shirui Lily, Lilium mackliniae, the endangered state flower found only in Manipur\'s Shirui Hills. The festival promotes sustainable tourism in Ukhrul district, raises awareness about conserving the flower, and brings communities together through culture and trekking to the Shirui hilltop.', 'fixed', 'https://manipurtourism.gov.in/shirui-lily-festival/', [('manipur', 'ukhrul')], [5]),
        (196, 'Anduri Utsav', 'Also called the butter festival, Anduri Utsav is held at Raithal in Uttarkashi district to thank Lord Krishna for protecting cattle grazing on Dayara Bugyal. Villagers smear one another with butter, milk and buttermilk.', 'varies_annually', 'https://www.uttarakhandtourism.gov.in/festivals', [('uttarakhand', 'uttarkashi')], [8, 9]),
        (197, 'Bat Savitri', "Married women fast and pray to Savitri and the banyan (vat) tree for their husbands' well-being, a practice observed across Uttarakhand.", 'lunar', 'https://www.uttarakhandtourism.gov.in/festivals', [('uttarakhand', 'dehradun'), ('uttarakhand', 'haridwar'), ('uttarakhand', 'almora')], [5, 6]),
        (198, 'Bhitauli', 'Married women are visited by brothers, parents or relatives bearing sweets, fruit and new clothes. A first Bhitauli after marriage is marked in Baisakh, while the annual observance is in Chaitra.', 'lunar', 'https://www.uttarakhandtourism.gov.in/festivals', [('uttarakhand', 'dehradun'), ('uttarakhand', 'nainital'), ('uttarakhand', 'almora')], [3, 4]),
        (199, 'Chhipla Jaat', 'Held once in three years in August at Chhipla Kote in Pithoragarh district, when villagers walk to the Chhipla Kedar temple near Najurikote in the Panchchuli mountains.', 'varies_annually', 'https://www.uttarakhandtourism.gov.in/festivals', [('uttarakhand', 'pithoragarh')], [8]),
        (200, 'Egaas', "Known locally as Igas or Igas Diwali, this celebration falls eleven days after Diwali and recalls the legend that the news of Rama's return reached the hills late.", 'varies_annually', 'https://www.uttarakhandtourism.gov.in/festivals', [('uttarakhand', 'dehradun'), ('uttarakhand', 'haridwar'), ('uttarakhand', 'almora'), ('uttarakhand', 'nainital')], [10, 11]),
        (201, 'Ghee Sankranti', 'Village farmers mark the harvest season in August with dishes made with ghee, giving thanks to nature and the gods for a good crop and prosperity.', 'varies_annually', 'https://www.uttarakhandtourism.gov.in/festivals', [('uttarakhand', 'dehradun'), ('uttarakhand', 'tehri-garhwal'), ('uttarakhand', 'almora')], [8]),
        (202, 'Ghughutia', 'On the eve of Makar Sankranti in Kumaon, families prepare fried wheat-flour and jaggery sweets called ghughute, string them into garlands and mark the custom known as kale kauwa.', 'fixed', 'https://www.uttarakhandtourism.gov.in/festivals', [('uttarakhand', 'nainital'), ('uttarakhand', 'almora'), ('uttarakhand', 'pithoragarh'), ('uttarakhand', 'bageshwar'), ('uttarakhand', 'champawat')], [1]),
        (203, 'Harela', 'An agricultural festival observed three times - in Chaitra Navratri, Sharad Navratri and the rainy-season Shravan Harela - with clay images of Shiva and Parvati and seed sowing for a good harvest.', 'lunar', 'https://www.uttarakhandtourism.gov.in/festivals', [('uttarakhand', 'dehradun'), ('uttarakhand', 'nainital'), ('uttarakhand', 'almora'), ('uttarakhand', 'tehri-garhwal')], [3, 4, 7, 9]),
        (204, 'Hilljatra', 'Pithoragarh farmers mark paddy transplantation in the rainy season with masked dancers representing agricultural work and folk legends of deities overcoming demons.', 'varies_annually', 'https://www.uttarakhandtourism.gov.in/festivals', [('uttarakhand', 'pithoragarh')], [7, 8, 9]),
        (205, 'Jagda Festival', 'Held in August in honour of Mahasu Devta in the Jaunsar-Bawar region, with the largest gathering at the Mahasu Devta temple at Hanol near Chakrata.', 'varies_annually', 'https://www.uttarakhandtourism.gov.in/festivals', [('uttarakhand', 'dehradun')], [8]),
        (206, 'Janopunya', 'Kumaoni communities change the janeu (sacred thread) on Raksha Bandhan day; the Bagwal fair in Champawat is a prominent associated gathering.', 'lunar', 'https://www.uttarakhandtourism.gov.in/festivals', [('uttarakhand', 'champawat'), ('uttarakhand', 'almora'), ('uttarakhand', 'nainital')], [8]),
        (207, 'Kandali', 'A Pithoragarh festival timed to the rare blooming of the kandali flower, held between August and October and marked by a folk legend in which women symbolically destroy the plant.', 'varies_annually', 'https://www.uttarakhandtourism.gov.in/festivals', [('uttarakhand', 'pithoragarh')], [8, 9, 10]),
        (208, 'Kanwar Yatra', "Kanwariyas, mostly walking barefoot, collect Ganga water at Haridwar, Gaumukh or Gangotri and carry it home to offer to Shiva, re-enacting the legend of the river flowing from Shiva's locks.", 'varies_annually', 'https://www.uttarakhandtourism.gov.in/festivals', [('uttarakhand', 'haridwar'), ('uttarakhand', 'uttarkashi'), ('uttarakhand', 'dehradun')], [7, 8]),
        (209, 'Kartik Swami Mahayagna', 'An eleven-day yagna at the Kartik Swami shrine in Rudraprayag where prayers are offered to Kartikeya and food is served to devotees.', 'varies_annually', 'https://www.uttarakhandtourism.gov.in/festivals', [('uttarakhand', 'rudraprayag')], [10, 11]),
        (210, 'Baman/Vaman Dwadashi Mela', "An annual fair marking the legend of Shiva and Parvati's marriage, with Brahma as priest and Vishnu performing the rituals as Parvati's brother; devotees pray for a good life partner.", 'lunar', 'https://www.uttarakhandtourism.gov.in/festivals', [('uttarakhand', 'bageshwar'), ('uttarakhand', 'pauri-garhwal')], [8, 9]),
        (211, 'Khatarua', 'A pastoral and agricultural festival of Kumaon in mid-September, when stacked firewood and dry grass are lit at crossroads and open grounds to mark the onset of autumn and winter.', 'varies_annually', 'https://www.uttarakhandtourism.gov.in/festivals', [('uttarakhand', 'almora'), ('uttarakhand', 'nainital'), ('uttarakhand', 'bageshwar')], [9]),
        (212, 'Phool Dei', 'A spring harvest festival in mid-March when young girls gather flowers to decorate homes and a traditional sweet of flour, curd and jaggery is offered to visitors.', 'varies_annually', 'https://www.uttarakhandtourism.gov.in/festivals', [('uttarakhand', 'almora'), ('uttarakhand', 'nainital'), ('uttarakhand', 'pithoragarh'), ('uttarakhand', 'bageshwar'), ('uttarakhand', 'champawat')], [3]),
        (213, 'Bissu mela', 'A week-long fair at the Santoora Devi temple near Kempty, close to Mussoorie, held during the bright half of Chaitra according to the Hindu calendar.', 'lunar', 'https://www.uttarakhandtourism.gov.in/festivals', [('uttarakhand', 'dehradun')], [3, 4]),
        (214, 'Devariyatal Mela', 'A one-day Janmashtami fair at Devariyatal in Rudraprayag, where tableaux from the Omkareshwar, Bhootnath and Nagraja temples circle the lake amid local music and dancing.', 'lunar', 'https://www.uttarakhandtourism.gov.in/festivals', [('uttarakhand', 'rudraprayag')], [8, 9]),
        (215, 'Devidhura Mela', 'Held at the Devidhura temple in Champawat around Raksha Bandhan, when devotees gather for the fair; after a 2013 High Court direction, flowers and fruits are used instead of stone pelting.', 'varies_annually', 'https://www.uttarakhandtourism.gov.in/festivals', [('uttarakhand', 'champawat')], [8]),
        (216, 'Jhanda Mela', "Marks Guru Ram Rai's arrival in Dehradun and the flag he unfurled in 1699; the fair is held on the sixth day after Holi, with the flag also hoisted at Jhanda Chowk.", 'varies_annually', 'https://www.uttarakhandtourism.gov.in/festivals', [('uttarakhand', 'dehradun')], [3]),
        (217, 'Kumbh Mela at Haridwar', 'The great bathing fair on the Ganga at Haridwar, one of the largest Hindu pilgrimage gatherings, draws devotees, ascetics, artists and visitors from across India.', 'varies_annually', 'https://www.uttarakhandtourism.gov.in/festivals', [('uttarakhand', 'haridwar')], [4, 5]),
        (218, 'Madhmaheshwar Mela', 'An annual fair at the Madhmaheshwar temple marking the closing of its doors, where devotees offer prayers and liquor to seek the Shiva shrine\'s blessings.', 'lunar', 'https://www.uttarakhandtourism.gov.in/festivals', [('uttarakhand', 'rudraprayag')], [10, 11]),
        (219, 'Nanda Devi Mahotsav', 'A cultural and religious fair, generally held in September, celebrating the prosperity of the Kumaon region with music, dance and community festivities.', 'varies_annually', 'https://www.uttarakhandtourism.gov.in/festivals', [('uttarakhand', 'almora'), ('uttarakhand', 'nainital'), ('uttarakhand', 'chamoli')], [9]),
        (220, 'Syalde Bikhauti Mela', 'Held at Dwarahat in Almora on Vishuwat Sankranti, this fair commemorates an ancient victory with songs, music and dances.', 'fixed', 'https://www.uttarakhandtourism.gov.in/festivals', [('uttarakhand', 'almora')], [4]),
        (221, 'Uttarayani Mela', 'Held on Makara Sankranti in January, the Uttarayani fair brings large crowds for folk performances of Jhoras, Chancharis and Bairas, especially in Kumaon.', 'fixed', 'https://www.uttarakhandtourism.gov.in/festivals', [('uttarakhand', 'bageshwar'), ('uttarakhand', 'almora'), ('uttarakhand', 'nainital')], [1]),
        (222, 'Bathukamma', 'Telangana’s colourful and vibrant floral festival, celebrated by women with flowers that grow exclusively in each region. It begins a week before Saddula Bathukamma, the grand finale, which falls two days before Dussehra.', 'seasonal', 'https://tourism.telangana.gov.in/page/festivals-and-fairs', [('telangana', 'hyderabad'), ('telangana', 'warangal')], []),
        (223, 'Bonalu', 'An annual Hindu festival in Telangana worshipping Goddess Mahakali, especially in Hyderabad and Secunderabad. It is observed during Ashada Masam, which falls in July/August, with special poojas and rice (bonam) offered to the goddess.', 'lunar', 'https://tourism.telangana.gov.in/page/festivals-and-fairs', [('telangana', 'hyderabad')], [7, 8]),
        (224, 'Sammakka Saralamma Jatara', 'The world-renowned tribal festival celebrated annually at Medaram in Jayashankar Bhupalapally district, honouring the tribal women Sammakka and Saralamma. The deities are brought from the forest for 10-12 days while devotees offer bangaram (jaggery).', 'varies_annually', 'https://tourism.telangana.gov.in/page/festivals-and-fairs', [('telangana', 'jayashankar-bhupalapally')], []),
        (225, 'Khajuraho Dance Festival', "An annual week-long classical dance festival held against the illuminated backdrop of Khajuraho's temple complex, showcasing leading Indian classical dance forms and artists.", 'varies_annually', 'https://www.mptourism.com/khajuraho-dance-festival.htm', [('madhya-pradesh', 'chhatarpur')], [2]),
        (226, 'Tansen Samaroh', 'A renowned annual music festival in Gwalior celebrating Indian classical music in the memory of Mian Tansen, with performances by vocalists and instrumentalists.', 'varies_annually', 'https://www.mptourism.com/Tansen-Samaroh-Gwalior-Madhya-Pradesh.htm', [('madhya-pradesh', 'gwalior')], [12]),
        (227, 'Lokrang Festival', "A cultural festival in Bhopal celebrating India's tribal and folk traditions through performances, crafts, and exhibitions.", 'varies_annually', 'https://www.mptourism.com/Lokrang-Festival.htm', [('madhya-pradesh', 'bhopal')], [1]),
        (228, 'Bhagoria Festival', 'A vibrant tribal festival celebrated by Bhil and Bhilala communities in western Madhya Pradesh with traditional haat fairs, music, dance, and cultural gatherings.', 'varies_annually', 'https://www.mptourism.com/', [('madhya-pradesh', 'jhabua'), ('madhya-pradesh', 'alirajpur'), ('madhya-pradesh', 'barwani'), ('madhya-pradesh', 'khargone'), ('madhya-pradesh', 'dhar')], [3]),
        (229, 'Mandu Festival', 'A cultural festival in Mandu celebrating heritage, music, adventure, and local experiences amid the historic monuments of Dhar district.', 'varies_annually', 'https://www.mptourism.com/', [('madhya-pradesh', 'dhar')], [1]),
        (230, 'Pachmarhi Utsav', 'A cultural festival in Pachmarhi featuring performances, local crafts, and tourism activities in the Satpura hill station.', 'varies_annually', 'https://www.mptourism.com/', [('madhya-pradesh', 'narmadapuram')], [12]),
        (231, 'Ujjain Simhastha Kumbh Mela', 'A major Hindu pilgrimage gathering held periodically in Ujjain on the banks of the Shipra River; dates and scale vary by the traditional Simhastha cycle.', 'varies_annually', 'https://ujjain.nic.in/en/festival/simhastha-2016/', [('madhya-pradesh', 'ujjain')], [4, 5]),
        (232, 'Taj Mahotsav', 'A ten-day cultural festival in Agra celebrating the legacy of the Taj Mahal with classical music, dance, crafts, cuisine and a colourful bazaar.', 'varies_annually', 'https://www.uptourism.gov.in/en/page/taj-mahotsav', [('uttar-pradesh', 'agra')], [2]),
        (233, 'Ramotsav', 'The grand annual celebration of Lord Ram in Ayodhya featuring religious processions, cultural programmes and devotional gatherings across the city.', 'varies_annually', 'https://www.uptourism.gov.in/en/page/ramotsav', [('uttar-pradesh', 'ayodhya')], [3, 4]),
        (234, 'Deepotsav', 'The spectacular festival of lamps in Ayodhya where millions of earthen diyas illuminate the ghats of the Sarayu, celebrating the return of Lord Ram.', 'lunar', 'https://www.uptourism.gov.in/en/page/deepotsav', [('uttar-pradesh', 'ayodhya')], [11]),
        (235, 'Rangotsav', 'A vibrant celebration of colours in Mathura-Vrindavan with traditional Holi rituals, music, dance and processions through the Braj region.', 'lunar', 'https://www.uptourism.gov.in/en/page/rangotsav', [('uttar-pradesh', 'mathura')], [3]),
        (236, 'Ganga Mahotsav', 'A cultural festival on the ghats of Varanasi featuring classical music, dance, processions and illuminated riverfront celebrations.', 'varies_annually', 'https://www.uptourism.gov.in/en/page/ganga-mahotsav', [('uttar-pradesh', 'varanasi')], [11]),
        (237, 'Kumbh Mela, Prayagraj', 'One of the largest Hindu pilgrimage gatherings, held at the confluence of the Ganga, Yamuna and mythical Saraswati in Prayagraj, with ritual bathing and ascetic processions.', 'varies_annually', 'https://www.uptourism.gov.in/en/page/prayagraj-chitrakoot', [('uttar-pradesh', 'prayagraj')], [1, 2]),
        (238, 'Chhath Puja (Uttar Pradesh)', 'Ancient Sun-worship festival observed on the banks of rivers and ponds in eastern Uttar Pradesh, with devotees offering arghya to the setting and rising sun.', 'lunar', 'https://www.uptourism.gov.in/', [('uttar-pradesh', 'varanasi'), ('uttar-pradesh', 'chandauli'), ('uttar-pradesh', 'ballia'), ('uttar-pradesh', 'deoria'), ('uttar-pradesh', 'gorakhpur')], [10, 11]),
        (263, 'Christmas in Delhi', 'Delhi Tourism describes Christmas as the annual commemoration of the birth of Jesus Christ, with church services, decorated public spaces and festive menus across the capital.', 'fixed', 'https://delhitourism.gov.in/dt/festivals/christmas.html', [('delhi', 'new-delhi')], [12]),
        (264, 'Diwali in Delhi', 'Delhi Tourism describes Diwali as the festival of lights marking the victory of good over evil and the return of Lord Ram. Lamps, fairs and a bazaar at Dilli Haat, INA are part of the city’s observance.', 'lunar', 'https://delhitourism.gov.in/dt/festivals/diwali.html', [('delhi', 'new-delhi'), ('delhi', 'south-delhi')], [10, 11]),
        (265, 'Durga Puja in Delhi', 'Delhi Tourism describes Durga Puja as a Bengali festival celebrating Goddess Durga’s victory over Mahishasura, observed by Bengali communities in localities such as Chittaranjan Park, Minto Road, Kashmere Gate and Civil Lines.', 'lunar', 'https://delhitourism.gov.in/dt/festivals/durga_puja.html', [('delhi', 'south-delhi'), ('delhi', 'north-delhi')], [9, 10]),
        (266, 'Dussehra in Delhi', 'Delhi Tourism describes Dussehra as the victory of Lord Ram over Ravan, marked in the capital by Ram Lila performances, Ramlila Maidan gatherings and the burning of Ravan effigies.', 'lunar', 'https://delhitourism.gov.in/dt/festivals/dussehra.html', [('delhi', 'central-delhi')], [9, 10]),
        (267, 'Eid-ul-Fitr in Delhi', 'Delhi Tourism describes Eid-ul-Fitr as the festival ending Ramadan fasting, with morning prayers, city fairs and large gatherings at Jama Masjid and its surrounding food shops.', 'varies_annually', 'https://delhitourism.gov.in/dt/festivals/eid-ul-fitr.html', [('delhi', 'old-delhi')], []),
        (268, 'Guru Nanak Jayanti in Delhi', 'Delhi Tourism describes Gurpurab as the birth anniversary of Guru Nanak Dev, observed by Sikh communities with nagar kirtan processions and hymns at the capital’s gurudwaras.', 'lunar', 'https://delhitourism.gov.in/dt/festivals/guru_nanak_jayanti.html', [('delhi', 'new-delhi')], [11]),
        (269, 'Holi in Delhi', 'Delhi Tourism describes Holi as a spring festival symbolising the triumph of good over evil, with neighbourhood celebrations, colour and community gatherings across the city.', 'lunar', 'https://delhitourism.gov.in/dt/festivals/holi.html', [('delhi', 'new-delhi')], [3]),
        (270, 'Independence Day in Delhi', 'Delhi Tourism describes the annual flag-hoisting ceremony at Red Fort as the centrepiece of Independence Day, commemorating the transfer of sovereignty in 1947.', 'fixed', 'https://delhitourism.gov.in/dt/festivals/independence_day.html', [('delhi', 'central-delhi')], [8]),
        (271, 'Lohri in Delhi', 'Delhi Tourism describes Lohri as a Punjabi winter folk festival marking longer days after the solstice and the Rabi harvest, celebrated with bonfires and neighbourhood gatherings.', 'fixed', 'https://delhitourism.gov.in/dt/festivals/lohri.html', [('delhi', 'new-delhi')], [1]),
        (272, 'New Year in Delhi', 'Delhi Tourism describes the first day of the Gregorian year as a citywide celebration with decorations, music, concerts, parties and festive events.', 'fixed', 'https://delhitourism.gov.in/dt/festivals/new_year.html', [('delhi', 'new-delhi')], [1]),
        (273, 'Republic Day in Delhi', 'Delhi Tourism describes Republic Day as the commemoration of the Constitution taking effect in 1950, marked by the President’s flag-hoisting, gallantry awards and state tableaux along Kartavya Path.', 'fixed', 'https://delhitourism.gov.in/dt/festivals/republic_day.html', [('delhi', 'new-delhi')], [1]),
        (274, 'Sufi Festival', 'Jammu and Kashmir Tourism records a Sufi Festival with an inaugural discourse on Sufism at SKICC in Srinagar, a Sufi cultural and musical evening, an open-air art gallery of Sufi art and calligraphy at Zabarwan Park, and a separate celebration in Jammu.', 'varies_annually', 'https://jandktourism.jk.gov.in/PromotionalEvents.html', [('jammu-and-kashmir', 'srinagar'), ('jammu-and-kashmir', 'jammu')], []),
        (275, 'Houseboat Festival', 'Jammu and Kashmir Tourism lists the Houseboat Festival among the week-long Iconic Festivals held under the title “Spirit of J&K”, with national artists performing during the celebrations.', 'varies_annually', 'https://jandktourism.jk.gov.in/PromotionalEvents.html', [('jammu-and-kashmir', 'srinagar')], []),
        (276, 'Gulmarg Literary Festival', 'Jammu and Kashmir Tourism records a Literary Festival at Gulmarg as part of the week-long Iconic Festivals held across Jammu and Kashmir.', 'varies_annually', 'https://jandktourism.jk.gov.in/PromotionalEvents.html', [('jammu-and-kashmir', 'baramulla')], []),
        (277, 'Shivratri Festival in Jammu', 'Jammu and Kashmir Tourism records a Shivratri festival celebrated in Jammu, including an official observance in March 2021.', 'varies_annually', 'https://jandktourism.jk.gov.in/PromotionalEvents.html', [('jammu-and-kashmir', 'jammu')], []),
        (278, 'Wazwan Festival', 'Jammu and Kashmir Tourism records a Wazwan festival held alongside the Tulip festival at Srinagar’s famous Tulip Garden.', 'varies_annually', 'https://jandktourism.jk.gov.in/PromotionalEvents.html', [('jammu-and-kashmir', 'srinagar')], []),
        (279, 'Manasbal Festival', 'Jammu and Kashmir Tourism records a Manasbal Festival held at Manasbal, alongside the inauguration of homestay clusters there.', 'varies_annually', 'https://jandktourism.jk.gov.in/PromotionalEvents.html', [('jammu-and-kashmir', 'ganderbal')], []),
        (280, 'Aharbal Festival', 'Jammu and Kashmir Tourism records publicity for the Aharbal Festival and lists Aharbal among the off-beat destinations where the department organised festivals.', 'varies_annually', 'https://jandktourism.jk.gov.in/PromotionalEvents.html', [('jammu-and-kashmir', 'kulgam')], []),
        (281, 'Wullar Festival', 'Jammu and Kashmir Tourism records the Wullar Festival, held in coordination with the Bandipora district administration.', 'varies_annually', 'https://jandktourism.jk.gov.in/PromotionalEvents.html', [('jammu-and-kashmir', 'bandipora')], []),
        (282, 'Lolab Bangus Festival', 'Jammu and Kashmir Tourism lists the Lolab Bangus festival among the events organised at the department’s off-beat destinations in Kashmir.', 'varies_annually', 'https://jandktourism.jk.gov.in/PromotionalEvents.html', [('jammu-and-kashmir', 'kupwara')], []),
        (283, 'Verinag Festival', 'Jammu and Kashmir Tourism lists the Verinag Festival among the events organised at its off-beat destinations in Kashmir.', 'varies_annually', 'https://jandktourism.jk.gov.in/PromotionalEvents.html', [('jammu-and-kashmir', 'anantnag')], []),
        (284, 'Monastic Festivals of Ladakh', 'Ladakh Tourism describes the Monastic Festivals of Ladakh, popularly called Cham festivals, as sacred annual Buddhist celebrations held in monasteries across Ladakh. Monks perform masked dances such as the Black Hat Sacred Dance and Sacred Skeleton Dance (Atsarak) with gyaling, dungchen and cymbals.', 'seasonal', 'https://tourism.ladakh.gov.in/events', [('ladakh', 'leh'), ('ladakh', 'kargil'), ('ladakh', 'nubra'), ('ladakh', 'zanskar'), ('ladakh', 'changthang'), ('ladakh', 'sham'), ('ladakh', 'drass')], [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12]),
        (285, 'Apricot Blossom Festival', 'Ladakh Tourism lists the Apricot Blossom Festival (Chuli Mentok Stanmo) for April 8–16, 2026, across apricot clusters, celebrating blooming orchards, local culture and village life.', 'varies_annually', 'https://tourism.ladakh.gov.in/events', [('ladakh', 'leh'), ('ladakh', 'sham'), ('ladakh', 'kargil'), ('ladakh', 'nubra')], [4]),
        (286, 'Ladakh Astro Week', 'Ladakh Tourism lists Ladakh Astro Week for May 20–26, bringing together stargazers, scientists and photographers under Ladakh’s dark skies.', 'varies_annually', 'https://tourism.ladakh.gov.in/events', [('ladakh', 'leh'), ('ladakh', 'kargil'), ('ladakh', 'nubra'), ('ladakh', 'zanskar'), ('ladakh', 'changthang'), ('ladakh', 'sham'), ('ladakh', 'drass')], [5]),
        (287, 'Changthang Nomadic Festival', 'Ladakh Tourism lists the Changthang Nomadic Festival for August 9–10, showcasing Changpa nomadic life, Rebo tent houses, livestock heritage and pashmina crafts.', 'varies_annually', 'https://tourism.ladakh.gov.in/events', [('ladakh', 'changthang')], [8]),
        (288, 'Suru Summer Festival', 'Ladakh Tourism lists the Suru Summer Festival for August 26–27 in Suru Valley, with sports, cultural programmes, handicrafts and traditional cuisine.', 'varies_annually', 'https://tourism.ladakh.gov.in/events', [('ladakh', 'kargil')], [8]),
        (289, 'Zanskar Festival', 'Ladakh Tourism lists the Zanskar Festival for September 15–16 at Sani in Zanskar, presenting traditional music, dances, handicrafts and monastic heritage.', 'varies_annually', 'https://tourism.ladakh.gov.in/events', [('ladakh', 'zanskar')], [9]),
        (290, 'Ladakh Festival', 'Ladakh Tourism lists the Ladakh Festival for September 26–28 in Leh, bringing together processions, archery, mask dances and polo matches.', 'varies_annually', 'https://tourism.ladakh.gov.in/events', [('ladakh', 'leh')], [9]),
        (291, 'Himalayan Film Festival', 'Ladakh Tourism lists the Himalayan Film Festival for September 29–October 1, presenting Himalayan stories through cinema, conversation and community screenings.', 'varies_annually', 'https://tourism.ladakh.gov.in/events', [('ladakh', 'leh'), ('ladakh', 'kargil'), ('ladakh', 'nubra'), ('ladakh', 'zanskar'), ('ladakh', 'changthang'), ('ladakh', 'sham'), ('ladakh', 'drass')], [9, 10]),
        (292, 'Ladakh Bike Week', 'Ladakh Tourism lists Ladakh Bike Week for September 1–7, celebrating high-altitude biking with live music, local cuisine and motorcycle showcases.', 'varies_annually', 'https://tourism.ladakh.gov.in/events', [('ladakh', 'leh'), ('ladakh', 'kargil'), ('ladakh', 'nubra'), ('ladakh', 'zanskar'), ('ladakh', 'changthang'), ('ladakh', 'sham'), ('ladakh', 'drass')], [9]),
        (293, 'Block Mela', 'Andaman Tourism describes Block Mela as a chance to see rural life and its progress across Diglipur during January and February, with local residents contributing to the islands’ development.', 'varies_annually', 'https://tourism.andamannicobar.gov.in/', [('andaman-and-nicobar-islands', 'north-and-middle-andaman')], [1, 2]),
        (294, 'Vivekananda Mela', 'The official tourism site lists Vivekananda Mela among the annual January events held on the birth anniversary of Swami Vivekananda, reflecting the islands’ cultural and historical heritage.', 'varies_annually', 'https://tourism.andamannicobar.gov.in/', [('andaman-and-nicobar-islands', 'south-andamans')], [1]),
        (295, 'Subhash Mela', 'Andaman Tourism lists Subhash Mela among annual January events marking the birth anniversary of Subhash Chandra Bose, and Incredible India notes that it is organised on that anniversary.', 'varies_annually', 'https://tourism.andamannicobar.gov.in/', [('andaman-and-nicobar-islands', 'south-andamans')], [1]),
        (296, 'World Tourism Day', 'Incredible India marks September 27 with workshops, informative sessions and festivities celebrating tourism across the islands.', 'fixed', 'https://www.incredibleindia.gov.in/en/andaman-and-nicobar-islands', [('andaman-and-nicobar-islands', 'south-andamans'), ('andaman-and-nicobar-islands', 'north-and-middle-andaman'), ('andaman-and-nicobar-islands', 'nicobars')], [9]),
        (297, 'Nariyal Poornima', 'Incredible India describes Nariyal Poornima as an August celebration with colourful water sports in the creek between Moti and Nani Daman and a coconut food festival.', 'varies_annually', 'https://www.incredibleindia.gov.in/en/dadra-and-nagar-haveli-and-daman-and-diu', [('dadra-and-nagar-haveli-and-daman-and-diu', 'daman'), ('dadra-and-nagar-haveli-and-daman-and-diu', 'dadra-and-nagar-haveli')], [8]),
        (298, 'Christmas in Daman', 'Incredible India notes that Daman’s Christmas season brings visitors to witness preserved Portuguese dances, with brightly decorated homes and illuminated streets.', 'fixed', 'https://www.incredibleindia.gov.in/en/dadra-and-nagar-haveli-and-daman-and-diu', [('dadra-and-nagar-haveli-and-daman-and-diu', 'daman')], [12]),
        (299, 'Makar Sankranti Kite Festival, Silvassa', 'Incredible India says January marks the Kite Festival or Makar Sankranti in Silvassa, when participants fill the sky with kites and join friendly flying competitions.', 'fixed', 'https://www.incredibleindia.gov.in/en/dadra-and-nagar-haveli-and-daman-and-diu/silvassa/immerse-yourself-in-the-vibrant-arts-and-handicrafts-of-silvassa', [('dadra-and-nagar-haveli-and-daman-and-diu', 'dadra-and-nagar-haveli')], [1]),
        (300, 'Tarpa Dance Festival', 'Incredible India describes this Silvassa tribal gathering as dancers circling a wind-instrument player called a Tarpakar under moonlit skies, with swimming, rangoli, tattoo-making and boat races.', 'varies_annually', 'https://www.incredibleindia.gov.in/en/dadra-and-nagar-haveli-and-daman-and-diu/silvassa/immerse-yourself-in-the-vibrant-arts-and-handicrafts-of-silvassa', [('dadra-and-nagar-haveli-and-daman-and-diu', 'dadra-and-nagar-haveli')], []),
        (301, 'DNH & DD Monsoon Festival', 'The official DNH & DD tourism site lists the 2025 Monsoon Festival from 29 August to 5 September with live music, cultural and dance performances, fireworks, a handicrafts mela, food festival and toy train across the union territory.', 'varies_annually', 'https://dnhddtourism.in/monsoon-event-index-2025', [('dadra-and-nagar-haveli-and-daman-and-diu', 'diu'), ('dadra-and-nagar-haveli-and-daman-and-diu', 'daman'), ('dadra-and-nagar-haveli-and-daman-and-diu', 'dadra-and-nagar-haveli')], [8, 9]),
        (302, 'National Tribal Art & Food Festival', 'Incredible India lists this Silvassa festival each May 1–7, bringing tribal artists from across the nation together with traditional food and craft displays.', 'fixed', 'https://www.incredibleindia.gov.in/en/dadra-and-nagar-haveli-and-daman-and-diu/silvassa/immerse-yourself-in-the-vibrant-arts-and-handicrafts-of-silvassa', [('dadra-and-nagar-haveli-and-daman-and-diu', 'dadra-and-nagar-haveli')], [5]),
        (303, 'Flower Festival at the Botanical Garden', 'Pondicherry Tourism describes an annual Flower Festival at the Botanical Garden, where the flower beds and landscaped grounds attract visitors from across the country.', 'varies_annually', 'https://pondicherrytourism.co.in/places-to-visit-in-pondicherry', [('puducherry', 'puducherry-district')], []),
        (304, 'Immaculate Conception Church Feast', 'Pondicherry Tourism records 8 December as the annual feast of the Immaculate Conception Cathedral, the 300-year-old Puducherry church also known as Samba Kovil.', 'fixed', 'https://pondicherrytourism.co.in/places-to-visit-in-pondicherry', [('puducherry', 'puducherry-district')], [12]),
        (305, 'Christmas at the Basilica of the Sacred Heart', 'Pondicherry Tourism says grand celebrations are organised each year at the Basilica of the Sacred Heart of Jesus on Christmas, alongside New Year and Easter.', 'fixed', 'https://pondicherrytourism.co.in/places-to-visit-in-pondicherry', [('puducherry', 'puducherry-district')], [12]),
        (306, 'Easter at the Basilica of the Sacred Heart', 'Pondicherry Tourism says the Basilica of the Sacred Heart of Jesus holds grand celebrations each year on Easter, alongside New Year and Christmas.', 'varies_annually', 'https://pondicherrytourism.co.in/places-to-visit-in-pondicherry', [('puducherry', 'puducherry-district')], [3, 4]),
        (307, 'New Year at the Basilica of the Sacred Heart', 'Pondicherry Tourism says the Basilica of the Sacred Heart of Jesus holds grand celebrations each year on New Year, alongside Christmas and Easter.', 'fixed', 'https://pondicherrytourism.co.in/places-to-visit-in-pondicherry', [('puducherry', 'puducherry-district')], [1]),
        (308, 'Vijayadashami Chariot Procession', 'Pondicherry Tourism says that each year during Vijayadashami the idol at Sri Manakula Vinayagar Temple is taken around the city in a golden chariot. The celebration is known as Manakula Vinayagar Koil and draws thousands of devotees.', 'varies_annually', 'https://pondicherrytourism.co.in/places-to-visit-in-pondicherry', [('puducherry', 'puducherry-district')], []),
        (309, 'Brahmotsavam Temple Car Festival', 'Pondicherry Tourism describes the annual Brahmotsavam at Sri Gokilambal Thirukameswarar Temple in May and June, when devotees pull a 50-foot chariot of the deity through the streets of Villianur.', 'varies_annually', 'https://pondicherrytourism.co.in/places-to-visit-in-pondicherry', [('puducherry', 'puducherry-district')], [5, 6]),
        (310, 'Veerampattinam Temple Car Festival', 'Pondicherry Tourism notes that Veerampattinam Beach holds a popular temple car festival each year and highlights August as the time to see it.', 'varies_annually', 'https://pondicherrytourism.co.in/places-to-visit-in-pondicherry', [('puducherry', 'puducherry-district')], [8]),
        (311, 'Ram Navami at Varadharaja Perumal Temple', 'The official temple page says Varadharaja Perumal Temple organises a grand Ram Navami celebration in April, alongside Pavithra, Vaikunta Ekadasi, Kodandaramar, Panguni and Purattasi observances.', 'varies_annually', 'https://pondicherrytourism.co.in/varadharaja-perumal-temple-puducherry', [('puducherry', 'puducherry-district')], [4]),
    ]

    def resolve_district_id(region_slug, district_slug):
        # Prefer exact matches so a generic district such as "Siang" is not
        # swallowed by "East Siang", and "West Garo Hills" does not resolve to
        # "South West Garo Hills". Underscore aliases come from older imports.
        aliases = {
            ('haryana', 'yamuna_nagar'): 'yamunanagar',
        }
        target = aliases.get((region_slug, district_slug), district_slug)
        base = '''SELECT d.id FROM districts d
            JOIN regions r ON r.id=d.region_id
            WHERE r.slug=?'''
        for candidate in (target, target.replace('_', '-')):
            row = db.execute(base + ' AND d.slug=?', (region_slug, candidate)).fetchone()
            if row:
                return row[0]
        row = db.execute(base + ' AND lower(d.name)=lower(?)',
                         (region_slug, target.replace('-', ' '))).fetchone()
        if row:
            return row[0]
        row = db.execute(base + ''' AND (d.slug LIKE ? OR d.name LIKE ?)
            ORDER BY length(d.slug), d.slug''',
            (region_slug, f'%{target}%', f'%{target}%')).fetchone()
        return row[0] if row else None

    db.executemany('INSERT OR IGNORE INTO festivals (id,name,description,date_type,source_url) VALUES (?,?,?,?,?)',
                   [(f[0], f[1], f[2], f[3], f[4]) for f in festivals_data])
    db.executemany('''UPDATE festivals SET name=?, description=?, date_type=?, source_url=?
                      WHERE id=?''',
                   [(f[1], f[2], f[3], f[4], f[0]) for f in festivals_data])
    for festival_id, (source_url, source_kind) in FESTIVAL_SOURCE_OVERRIDES.items():
        if source_url and not source_url.startswith(('http://', 'https://')):
            raise ValueError(f'Invalid festival source URL for id {festival_id}: {source_url}')
        if source_url:
            db.execute('UPDATE festivals SET source_url=?, source_kind=? WHERE id=?',
                       (source_url, source_kind, festival_id))
        else:
            db.execute('UPDATE festivals SET source_kind=? WHERE id=?', (source_kind, festival_id))
    # Remove superseded records from earlier imports: a duplicate Mysuru Dasara,
    # a mis-sourced Karnataka "Kumbh Mela" entry, and a misspelled Chhath Puja.
    for retired_id in (56, 60, 152):
        db.execute("DELETE FROM festival_districts WHERE festival_id=?", (retired_id,))
        db.execute("DELETE FROM festival_months WHERE festival_id=?", (retired_id,))
        db.execute("DELETE FROM festival_occurrences WHERE festival_id=?", (retired_id,))
        db.execute("DELETE FROM festivals WHERE id=?", (retired_id,))

    # Month and district tables are rebuilt from the authoritative tuples so
    # revised festival windows and locations also apply to existing databases.
    for f in festivals_data:
        db.execute('DELETE FROM festival_districts WHERE festival_id=?', (f[0],))
        db.execute('DELETE FROM festival_months WHERE festival_id=?', (f[0],))

    fest_dist_rows = []
    for f in festivals_data:
        fid = f[0]
        for rslug, dslug in f[5]:
            did = resolve_district_id(rslug, dslug)
            if did:
                fest_dist_rows.append((fid, did))
    db.executemany('INSERT OR IGNORE INTO festival_districts (festival_id, district_id) VALUES (?,?)', fest_dist_rows)
    # Bali Yatra belongs in Cuttack; refresh older databases that used the retired Kataka slug.
    bali_yatra = db.execute("SELECT id FROM festivals WHERE name='Bali Yatra'").fetchone()
    cuttack = db.execute("SELECT id FROM districts WHERE slug='cuttack'").fetchone()
    if bali_yatra and cuttack:
        db.execute('DELETE FROM festival_districts WHERE festival_id=?', (bali_yatra[0],))
        db.execute('INSERT OR IGNORE INTO festival_districts (festival_id, district_id) VALUES (?,?)', (bali_yatra[0], cuttack[0]))

    fest_month_rows = []
    for f in festivals_data:
        fid = f[0]
        for m in f[6]:
            fest_month_rows.append((fid, m))
    db.executemany('INSERT OR IGNORE INTO festival_months (festival_id, month) VALUES (?,?)', fest_month_rows)

    # Confirmed 2026 dates for major festivals (real, verified against official sources).
    festival_occurrences_data = [
        (24, '2026-12-01', '2026-12-10', 'https://tourism.nagaland.gov.in/events/hornbill-festival/'),
        (92, '2026-02-01', '2026-02-15', 'https://haryanatourism.gov.in/'),
        (1, '2026-08-26', '2026-08-26', 'https://www.keralatourism.org/'),
        (2, '2026-08-08', '2026-08-08', 'https://www.keralatourism.org/'),
        (114, '2026-04-26', '2026-04-26', 'https://www.keralatourism.org/'),
        (153, '2026-11-08', '2026-11-08', 'https://www.incredibleindia.org/'),
        (154, '2026-09-21', '2026-09-29', 'https://www.gujarattourism.com/'),
        (16, '2026-03-03', '2026-03-03', 'https://www.incredibleindia.org/'),
        (8, '2026-01-14', '2026-01-17', 'https://www.tamilnadutourism.tn.gov.in/'),
        (123, '2026-09-14', '2026-09-14', 'https://maharashtratourism.gov.in/'),
        (21, '2026-10-17', '2026-10-21', 'https://www.wbtourism.gov.in/'),
        (14, '2026-01-14', '2026-01-14', 'https://www.uptourism.gov.in/'),
        (155, '2026-11-01', '2026-11-03', 'https://karnatakatourism.org/'),
        (85, '2026-09-01', '2026-09-06', 'https://tourism.nagaland.gov.in/'),
        (86, '2026-07-08', '2026-07-08', 'https://tourism.nagaland.gov.in/'),
        (71, '2026-02-25', '2026-02-25', 'https://tourism.nagaland.gov.in/'),
        (157, '2026-07-16', '2026-07-19', 'https://www.incredibleindia.gov.in/en/festivals-and-events/chhattisgarh/bastar-goncha-festival-2026'),
        (158, '2026-02-01', '2026-02-15', 'https://dprcg.gov.in/post/1769672580/Rajim-Kumbh-Kalpa-2026-Tourism-and-Culture-Minister-Shri-Rajesh-Agarwal-invited-Chief-Minister-Shri-Vishnudev-Sai'),
        (162, '2026-11-01', '2027-03-07', 'https://www.gujarattourism.com/fair-and-festival/rann-utsav.html'),
        (163, '2026-02-14', '2026-02-15', 'https://www.gujarattourism.com/fair-and-festival/somnath-mahashivratri-parv.html'),
        (164, '2026-08-08', '2026-08-29', 'https://www.gujarattourism.com/fair-and-festival/saputara-monsson-festival.html'),
        (166, '2026-02-11', '2026-02-15', 'https://www.gujarattourism.com/fair-and-festival/mahashivratri-mela.html'),
        (168, '2026-03-26', '2026-03-26', 'https://www.gujarattourism.com/fair-and-festival/-madhavpur-fair.html'),
    ]
    # Rebuild this small curated table so repeated seeds never duplicate occurrences.
    db.execute('DELETE FROM festival_occurrences')
    db.executemany(
        'INSERT OR IGNORE INTO festival_occurrences (festival_id, starts_on, ends_on, source_url, verified_at) VALUES (?,?,?,?,?)',
        [(fid, s, e, url, '2026-01-01') for fid, s, e, url in festival_occurrences_data],
    )

    circuits_data = [
        (1, 'golden-triangle', 'The Golden Triangle & Mughal Capitals', 'Delhi, Agra & Jaipur: Emperors, Forts and Palaces',
         'India’s celebrated classic cultural circuit linking the national capital, the eternal white marble of the Taj Mahal in Agra, and the royal pink sandstone citadels of Jaipur. Smoothly connected by expressways and high-speed Vande Bharat rail.',
         '5–6 Days', 'October to March', '/assets/places/taj-mahal.jpg',
         [('qutub-minar', 1, 'Delhi: 12th-century victory tower and Iron Pillar complex (Metro Yellow Line)'),
          ('humayuns-tomb', 2, 'Delhi: Grand Persian-style garden-tomb precursor to the Taj Mahal'),
          ('red-fort-delhi', 3, 'Delhi: Mughal imperial palace citadel facing Chandni Chowk'),
          ('taj-mahal', 4, 'Agra: Shah Jahan’s marble masterpiece on the Yamuna (100 mins via Gatimaan Express from Delhi)'),
          ('amber-fort', 5, 'Jaipur: Rajput hilltop fortress overlooking Maota Lake (4.5 hrs via Vande Bharat from Agra/Delhi)'),
          ('jantar-mantar', 6, 'Jaipur: UNESCO astronomical stone observatory in the Pink City')]),
        (2, 'rajasthan-desert-trail', 'Rajasthan Desert Citadels & Oases', 'Jaipur to the Living Sands of Jaisalmer',
         'From the royal palace streets of Jaipur across the Aravalli hills deep into the Thar Desert, exploring living sandstone fortresses and desert lakes.',
         '5–6 Days', 'October to March', '/assets/places/jaisalmer-fort.jpg',
         [('amber-fort', 1, 'Jaipur: Monumental hilltop fortress and Sheesh Mahal mirror palace'),
          ('jantar-mantar', 2, 'Jaipur: Massive 18th-century stone sundials and instruments'),
          ('jaisalmer-fort', 3, 'Jaisalmer: Golden living fort with 3,000 residents in the Thar Desert (Overnight train or 9-hr drive from Jaipur)'),
          ('gadisar-lake', 4, 'Jaisalmer: Historic rainwater lake framed by sculpted sandstone shrines')]),
        (3, 'kalinga-coastal-odisha', 'Kalinga Sacred Trail & Coastal Odyssey', 'Bhubaneswar, Konark, Puri & Chilika Lagoon',
         'Follow ancient pilgrimage routes and coastal waterways across Odisha: 11th-century Kalinga temples, the colossal sun chariot at Konark, sacred Char Dham traditions in Puri, and tranquil dolphin cruises on Chilika lagoon.',
         '4–5 Days', 'October to March', '/assets/places/konark-sun-temple.jpg',
         [('dhauli-shanti-stupa', 1, 'Bhubaneswar: Ashokan Peace Pagoda where Emperor Ashoka embraced non-violence'),
          ('lingaraj-temple', 2, 'Bhubaneswar: 11th-century crowning gem of Kalinga temple architecture'),
          ('raghurajpur-craft-village', 3, 'Puri: Heritage crafts village of master Pattachitra painters and Gotipua dancers'),
          ('puri-jagannath-temple', 4, 'Puri: Holy Char Dham shrine and vibrant Ananda Bazar on the Grand Road'),
          ('puri-golden-beach', 5, 'Puri: Blue Flag certified pristine beach with evening sand sculptures'),
          ('konark-sun-temple', 6, 'Konark: 13th-century monumental sun chariot on the coast (UNESCO World Heritage Site)'),
          ('chandrabhaga-beach', 7, 'Konark: Sacred dawn sunrise beach and International Sand Art Festival venue'),
          ('chilika-lake', 8, 'Satapada: Lagoon boat cruise to spot Irrawaddy dolphins and migratory birds')]),
        (4, 'sikkim-himalayan-ascent', 'Sacred Lakes & Monasteries of Sikkim', 'Gangtok, Rumtek, Pelling, Yumthang & Gurudongmar',
         'Ascend from sub-tropical river valleys to high Himalayan glacial waters under Kangchenjunga: centuries-old Buddhist gompas, sacred alpine lakes, and blooming rhododendron forests.',
         '6–7 Days', 'March to May & October to December', '/assets/places/gurudongmar-lake.jpg',
         [('tsomgo-lake', 1, 'Sacred alpine glacial lake at 3,753 metres (Protected Area Permit required from Gangtok)'),
          ('rumtek-monastery', 2, 'Seat of the Gyalwang Karmapa and monastic college (24 km from Gangtok)'),
          ('pemayangtse-monastery', 3, 'Ancient Nyingma gompa with Kangchenjunga panoramas in West Sikkim'),
          ('solophok-char-dham', 4, 'Colossal Shiva statue and Char Dham replicas on Solophok hill in Namchi'),
          ('yumthang-valley', 5, 'Subalpine meadow of wild rhododendrons and hot springs in North Sikkim (overnight at Lachung)'),
          ('gurudongmar-lake', 6, 'Pristine glacial lake at 5,430 metres near the Tibetan border (overnight at Lachen, Indian nationals only)')]),
        (5, 'tripura-royal-rock-art', 'Royal Palaces & Mystical Rock Art of Tripura', 'Agartala, Neermahal, Udaipur, Chabimura & Unakoti',
         'Uncover Northeast India’s best-kept secrets: the neoclassical white palace of the Manikya kings, Eastern India’s sole lake palace, river canyon bas-reliefs, and the Shaivite rock sculptures of Unakoti.',
         '4–5 Days', 'October to March', '/assets/places/neermahal-water-palace.jpg',
         [('ujjayanta-palace', 1, 'Neoclassical royal palace and state museum in central Agartala'),
          ('neermahal-water-palace', 2, 'Summer water palace in the middle of Rudrasagar Lake (53 km south of Agartala)'),
          ('tripura-sundari-temple', 3, '500-year-old sacred Shakti Peetha at Matabari in Udaipur'),
          ('chabimura-rock-carvings', 4, 'Colossal 15th-century cliffside rock carvings along the Gomati river gorge (boat safari)'),
          ('unakoti-rock-carvings', 5, 'Mystical 7th-century rock-cut Shaivite sanctuary in the rainforest (178 km north of Agartala)')]),
        (6, 'goa-colonial-coastal', 'Portuguese Heritage & Coastal Goa Trail', 'Old Goa, Fontainhas, Clifftop Forts & Quiet Southern Coves',
         'Experience 450 years of Indo-Portuguese cultural fusion: Latin Quarter streetscapes, UNESCO Renaissance cathedrals, 17th-century fortress ramparts, and tranquil palm-fringed sands.',
         '4–5 Days', 'November to March', '/assets/places/aguada-fort.jpg',
         [('fontainhas', 1, 'Latin Quarter walking trail with colourful Portuguese homes in Panaji'),
          ('basilica-bom-jesus', 2, 'UNESCO World Heritage Jesuit basilica in Old Goa holding sacred relics'),
          ('se-cathedral', 3, 'Magnificent Manueline cathedral with the historic Golden Bell'),
          ('aguada-fort', 4, '1612 sea fortress with freshwater cistern and lighthouse in Candolim'),
          ('mangueshi-temple', 5, '450-year-old Shiva shrine with 7-story lamp tower in Ponda valley'),
          ('cabo-de-rama-fort', 6, 'Clifftop battlements with panoramic Arabian Sea sunsets in Canacona'),
          ('palolem-beach', 7, 'Crescent bay with calm waters, dolphin trips and palm groves')]),
        (7, 'kerala-backwaters-and-coast', 'Malabar Coast & Serene Backwaters', 'Fort Kochi to the Canals and Lagoons of Alappuzha',
         'Slow down along the historic Malabar coast: centuries of spice trade in colonial Fort Kochi, cantilevered Chinese fishing nets, and tranquil houseboat voyages through the palm-fringed backwater canals.',
         '3–4 Days', 'September to March', '/assets/places/alappuzha-backwaters.jpg',
         [('fort-kochi', 1, 'Historic harbour neighbourhood with iconic Chinese fishing nets'),
          ('mattancherry-palace', 2, 'Dutch Palace featuring historic Kerala murals and royal exhibits'),
          ('alappuzha-backwaters', 3, 'Canal cruise through village waterways and rice paddies (1.5 hrs from Kochi)'),
          ('alappuzha-beach', 4, 'Evening sunset walk along the historic Arabian Sea pier')]),
        (8, 'spiti-valley-expedition', 'Spiti Valley High Himalayan Expedition', 'Shimla to Manali via Tabo, Key Gompa & Chandratal',
         'A breathtaking high-altitude trans-Himalayan overland circuit through Himachal Pradesh: ascend through the Kinnaur gorge to 1,000-year-old Spitian monasteries, sapphire glacial waters at Chandratal, and over Rohtang Pass into the lush Kullu Valley.',
         '6–7 Days', 'July to mid-September (High passes snow-blocked rest of year)', '/assets/places/key-monastery.jpg',
         [('shimla-ridge', 1, 'Shimla: Historic mountain ridge starting base at 2,200 m altitude'),
          ('tabo-monastery', 2, 'Spiti: 10th-century mud-brick UNESCO tentative monastery at 3,280 m (8 hrs via Reckong Peo)'),
          ('key-monastery', 3, 'Spiti: 1,000-year-old clifftop fortress gompa overlooking Spiti River at 4,166 m'),
          ('chandratal-lake', 4, 'Spiti: High-altitude crescent glacial lake at 4,250 m; strictly summer 4x4 access only'),
          ('rohtang-pass', 5, 'Pir Panjal: Cross the 3,978 m pass into Solang Valley (NGT vehicle permit required)'),
          ('hidimba-devi-temple', 6, 'Manali: 1553 AD pagoda-style wooden temple inside deodar cedar forests')]),
        (9, 'char-dham', 'Char Dham', 'Four Cardinal-Direction Shrines Across India — plan each region separately',
         'Established across India’s four cardinal directions and associated with Adi Shankaracharya, the Char Dham comprises Badrinath in the north (Lord Vishnu), Dwarka in the west (Lord Krishna), Puri in the east (Lord Jagannath, a form of Krishna) and Rameswaram in the south (Lord Shiva). This is a thematic collection, not one continuous itinerary; the shrines lie in four different states and require separate legs. It is distinct from the Chota Char Dham yatra in Uttarakhand, which follows Yamunotri → Gangotri → Kedarnath → Badrinath.',
         'Thematic collection — plan each shrine separately', 'May to October for Badrinath; the other three shrines are generally open year-round', '/assets/places/badrinath-temple.jpg',
         [('badrinath-temple', 1, 'North, Uttarakhand · Dedicated to Lord Vishnu; one of the four pan-Indian Char Dham shrines'),
          ('dwarkadhish-temple', 2, 'West, Gujarat · Dedicated to Lord Krishna'),
          ('puri-jagannath-temple', 3, 'East, Odisha · Dedicated to Lord Jagannath, a form of Krishna'),
          ('rameswaram', 4, 'South, Tamil Nadu · Dedicated to Lord Shiva; home to the Ramanathaswamy Temple')]),
        (10, 'paradise-kashmir-trail', 'Paradise Valley & Mountain Peaks of Kashmir', 'Srinagar to Gulmarg, Pahalgam & Katra',
         'Experience the eternal beauty of Jammu and Kashmir: houseboats and Mughal gardens on Dal Lake, alpine meadows and gondola ascents at Gulmarg, ancient Sun Temple ruins at Martand, and the sacred mountain shrine of Mata Vaishno Devi.',
         '6–7 Days', 'April to October & December to February for skiing', '/assets/places/dal-lake.jpg',
         [('dal-lake', 1, 'Srinagar: Shikara ride, houseboats and morning floating market on Dal Lake'),
          ('nishat-shalimar-gardens', 2, 'Srinagar: 17th-century terraced Mughal gardens with cascading fountains and Chinar avenues'),
          ('gulmarg-gondola', 3, 'Gulmarg: Alpine meadows and world\'s highest cable car to 4,000 m on Mount Apharwat (51 km from Srinagar)'),
          ('martand-sun-temple', 4, 'Anantnag: Colossal 8th-century stone Sun Temple overlooking Kashmir Valley (64 km south of Srinagar)'),
          ('pahalgam-betaab-valley', 5, 'Pahalgam: Picturesque Lidder river valley, pine forests and Baisaran meadow'),
          ('vaishno-devi', 6, 'Reasi: Sacred cave shrine of Mata Vaishno Devi in the Trikuta Mountains (accessed via Katra base)')]),
        (11, 'ladakh-high-passes-trail', 'High Passes & Glacial Lakes of Ladakh', 'Leh, Thiksey, Nubra Valley & Pangong Tso',
         'Journey through the roof of the world: cliffside monasteries of the Indus valley, crossing Khardung La (5,359 m) into the white sand dunes of Nubra with Bactrian camels, and the sapphire expanse of Pangong Tso.',
         '6–7 Days', 'May to October', '/assets/places/pangong-tso.jpg',
         [('leh-palace', 1, 'Leh: Royal palace overlooking the old town, paired with the Shanti Stupa viewpoint'),
          ('thiksey-monastery', 2, 'Leh: Monastery descending the hillside above the Indus valley'),
          ('hemis-monastery', 3, 'Leh: Monastery set in a gorge south of Leh'),
          ('gurudwara-pathar-sahib', 4, 'Nimmu: Gurdwara commemorating Guru Nanak’s visit to Ladakh'),
          ('khardung-la-pass', 5, 'Ladakh Range: High mountain pass on the route to Nubra'),
          ('diskit-monastery', 6, 'Nubra: Cliff-top monastery overlooking the Shyok valley'),
          ('pangong-tso', 7, 'Changthang: High-altitude saline lake reached via Chang La')]),
        (12, 'tropical-island-corals', 'Andaman Island Chain', 'Bay of Bengal islands — plan ferry and road legs locally',
         'Explore the Andaman archipelago: the freedom-struggle memorial of Cellular Jail, colonial ruins near Sri Vijaya Puram, the white sands of Radhanagar Beach, coral reef bays and the marine park at Wandoor. Lakshadweep is a separate Arabian Sea journey and is listed as its own trail.',
         '5–6 Days', 'October to May', '/assets/places/radhanagar-beach.jpg',
         [('cellular-jail', 1, 'Sri Vijaya Puram: National memorial commemorating India\'s freedom struggle'),
          ('netaji-subhas-chandra-bose-dweep', 2, 'Sri Vijaya Puram: Colonial-era ruins and coastal history'),
          ('radhanagar-beach', 3, 'Swaraj Dweep: White-sand beach and turquoise waters'),
          ('elephant-beach', 4, 'Swaraj Dweep: Coral reef bay for snorkelling and sea walking'),
          ('mahatma-gandhi-marine-national-park', 5, 'Wandoor: Marine national park with coral and island ecosystems')]),
        (13, 'french-coastal-puducherry', 'French Heritage & Coastal Enclaves of Puducherry', 'White Town Promenade to the Sands of Paradise Beach',
         'Follow the official tourism descriptions through Puducherry’s French Quarter and seafront, the Sri Aurobindo Ashram and Matrimandir, the Basilica of the Sacred Heart of Jesus, and Paradise Beach at Chunnambar.',
         '3–4 Days', 'October to March', '/assets/places/white-town-pondicherry.jpg',
         [('white-town-pondicherry', 1, 'Puducherry: Cobblestone streets, colonial architecture and cafe culture in the French Quarter'),
          ('aurobindo-ashram', 2, 'Puducherry: Serenity and heritage at Sri Aurobindo Ashram'),
          ('promenade-beach-pondicherry', 3, 'Puducherry: Seafront views and the shoreline at Promenade Beach'),
          ('sacred-heart-basilica-pondicherry', 4, 'Puducherry: Basilica of the Sacred Heart of Jesus on South Boulevard'),
          ('paradise-beach-pondicherry', 5, 'Puducherry: Paradise Beach and the Chunnambar boat-house area'),
          ('auroville-matrimandir', 6, 'Auroville: Matrimandir and the integral-yoga tradition')]),
        (14, 'chandigarh-modernist-trail', 'Le Corbusier Modernist & Garden Trail', 'Capitol Complex to Nek Chand’s Rock Garden and Sukhna Lake',
         'Experience the world-renowned planned city: UNESCO Capitol Complex, Nek Chand’s 40-acre visionary Rock Garden, Sukhna Lake promenade, Government Museum, and the vibrant gardens of Leisure Valley.',
         '2–3 Days', 'October to March', '/assets/places/capitol-complex-open-hand.jpg',
         [('capitol-complex-open-hand', 1, 'Sector 1: UNESCO World Heritage Capitol Complex & Open Hand Monument'),
          ('rock-garden-chandigarh', 2, 'Sector 1: Nek Chand’s 40-acre visionary folk art sculpture park'),
          ('sukhna-lake', 3, 'Sector 1: Scenic Shivalik-footprint rain-fed lake and promenade'),
          ('government-museum-art-gallery', 4, 'Sector 10: Le Corbusier museum building with Gandharan sculptures and miniature paintings'),
          ('rose-garden-chandigarh', 5, 'Sector 16: Asia\'s largest rose garden with 50,000 bushes across 825 varieties'),
          ('sector-17-plaza', 6, 'Sector 17: Historic pedestrian civic plaza, fountains and Punjabi dining')]),
        (15, 'tribal-odisha-waterfalls', 'Tribal Highlands & Waterfalls of Southern Odisha', 'Koraput, Deomali, Machkund, Jirang & Daringbadi',
         'Explore the untamed Eastern Ghats of Southern Odisha: Deomali Peak (Odisha’s highest summit at 1,672 m), Duduma waterfall gorge, sacred Gupteswar cave temple, the Tibetan monastic haven of Jirang, and the cool pine valley of Daringbadi ("Kashmir of Odisha").',
         '5–6 Days', 'October to March', '/assets/places/deomali-hills.jpg',
         [('deomali-hills', 1, 'Koraput: Sunrise over clouds at Odisha’s highest mountain summit (1,672 m)'),
          ('duduma-waterfall', 2, 'Machkund: 175-metre thunderous cascade down granite cliffs into river gorge'),
          ('gupteswar-cave', 3, 'Kolab Valley: Sacred limestone cave temple holding natural stalagmite shivling'),
          ('padma-sambhava-maha-vihara', 4, 'Chandragiri: Eastern India’s largest Buddhist monastery and Tibetan settlement'),
          ('daringbadi-hill-station', 5, 'Kandhamal: "Kashmir of Odisha" pine forests, coffee gardens and winter frost')]),
(16, 'buddhist-diamond-triangle-odisha', 'Buddhist Heritage & Diamond Triangle of Odisha', 'Dhauli Peace Pagoda, Ratnagiri & Cuttack Fortress',
          'Trace Emperor Ashoka’s historic conversion to peace and the golden era of Mahayana and Tantric Buddhism: 3rd-century BCE rock edicts at Dhauli, monolithic caves of Udayagiri, the ancient Silver City of Cuttack, and the green chlorite monastic portals of Ratnagiri.',
          '4–5 Days', 'October to March', '/assets/places/dhauli-shanti-stupa.jpg',
          [('dhauli-shanti-stupa', 1, 'Bhubaneswar: Ashokan Rock Edicts and Peace Pagoda on the Daya riverbank'),
           ('udayagiri-khandagiri-caves', 2, 'Bhubaneswar: 2nd-century BCE rock-cut Jain monastic caves of King Kharavela'),
           ('mukteswara-temple', 3, 'Bhubaneswar: 10th-century gem of Kalinga temple architecture with carved torana'),
           ('barabati-fort', 4, 'Cuttack: 14th-century Ganga dynasty moat fort and Silver City filigree artisanry'),
           ('ratnagiri-monastery', 5, 'Jajpur: Ancient Tantric Buddhist monastery with colossal sculpted chlorite portal')]),
         (17, 'karnataka-golden-circuit', 'Karnataka Heritage Circuit', 'Bengaluru, Mysuru, Hampi: Royal palaces, ancient temples and UNESCO ruins',
          'Explore Bengaluru\'s colonial and IT hub heritage: Vidhana Soudha, Lalbagh Botanical Garden and Bangalore Palace. Then journey to Hampi, the Vijayanagara Empire capital with Virupaksha Temple, Vittala Temple, Lotus Mahal and Elephant Stables. Smoothly connected by expressways and overnight trains.',
          '6–7 Days', 'October to March', '/assets/places/hampi-group-of-monuments.jpg',
          [('bangalore-palace', 1, 'Bengaluru: Colonial-era palace and iconic venue for events and exhibitions'),
           ('vidhana-soudha', 2, 'Bengaluru: Seat of the state legislature and magnificent stone structure'),
           ('lalbagh-botanical-garden', 3, 'Bengaluru: 240-acre botanical garden with glasshouse, 1,000+ species and seasonal flower shows'),
           ('chamundeshwari-temple', 4, 'Mysuru: Hilltop temple of the goddess overlooking the city, especially vibrant during Dasara'),
           ('mysuru-palace', 5, 'Mysuru: Opulent royal palace with stained glass, mosaic floors and durbar hall'),
           ('hampi-group-of-monuments', 6, 'Hampi: UNESCO World Heritage Site of Vijayanagara ruins, temples, palaces and market streets'),
           ('virupaksha-temple-hampi', 7, 'Hampi: Ancient Shiva temple still in active worship on the banks of the Tungabhadra'),
           ('vittala-temple-hampi', 8, 'Hampi: Iconic stone chariot and musical pillars temple on the Tungabhadra riverbank'),
           ('lotus-mahal-hampi', 9, 'Hampi: Unique Indo-Islamic palace and audience chamber for the queen'),
           ('elephant-stables-hampi', 10, 'Hampi: Grand stabling for war elephants adjacent to the royal enclosure'),
           ('queens-bath-hampi', 11, 'Hampi: Historic bathing complex with lotus pool and elephant passages')]),
         (18, 'mizoram-cultural-circuit', 'Mizoram Cultural Circuit', 'Aizawl, Champhai, Palak Lake: Tribal culture, vistas and border landscapes',
          'Experience Mizo tribal culture: start at the Mizoram State Museum in Aizawl, visit Solomon\'s Temple, explore Champhai\'s panoramic hill views and border heritage, and conclude at Palak Lake, Mizoram\'s largest natural lake near the Myanmar border with sacred folklore.',
          '5–6 Days', 'November to March', '/assets/places/mizoram-state-museum.jpg',
          [('mizoram-state-museum', 1, 'Aizawl: State museum showcasing Mizo heritage, traditional artifacts and tribal history'),
           ('solomon-temple-aizawl', 2, 'Aizawl: Magnificent white marble church by Kohhran Thianghlim with central dome and corner towers'),
           ('champhai', 3, 'Champhai: Town with panoramic hill views, Kawtchhuah Ropui entrance and border vistas toward Myanmar'),
           ('pala-tipo-palak-lake', 4, 'Siaha: Mizoram\'s largest natural lake (Pala Tipo) rich in fish, birdlife and sacred Mara folklore')]),
         (19, 'meghalaya-waterfalls-caves-circuit', 'Meghalaya Waterfalls & Caves Circuit', 'Shillong, Mawlynnong, Nongriat: Living root bridges, cascades and limestone grottos',
          'Discover Meghalaya\'s natural wonders: Shillong Peak and Elephant Falls near Shillong. Then visit Mawlynnong, Asia\'s cleanest village and living root bridges. Conclude at Nongriat Double Decker Living Root Bridge via a scenic trek from Tyrshang village, with intermediate stops at Nohkalikai Falls, the highest plunge waterfall in India, and Mawsmai Cave\'s illuminated limestone passages.',
          '5–6 Days', 'October to May', '/assets/places/elephant-falls.jpg',
          [('shillong', 1, 'Meghalaya capital with Shillong Peak, Elephant Falls and historic colonial churches'),
           ('elephant-falls', 2, 'East Khasi Hills: 12-metre three-tiered waterfall accessed via scenic trek from Tyrshang'),
           ('mawlynnong', 3, 'East Khasi Hills: Asia\'s cleanest village and living root bridges, 90 km from Shillong'),
           ('nongriat-double-decker-living-root-bridge', 4, 'East Jaintia Hills: Iconic double-decker living root bridge reached via 3,000-step trek from Tyrshang village'),
           ('nohkalikai-falls', 5, 'East Khasi Hills: India\'s highest plunge waterfall at 340 metres, 30 km from Mawlynnong'),
           ('mawsmai-cave', 6, 'East Khasi Hills: Open to visitors limestone cave with illuminated formations near Sohra')]),
        (20, 'bastar-waterfalls-and-heritage', 'Bastar Waterfalls & Living Heritage Trail', 'Jagdalpur, Kanger Valley & Chitrakote in Bastar',
         'A Bastar-focused trail linking Jagdalpur\'s palace and the Danteshwari temple at Sihawa with the caves and forests of Kanger Valley and the Chitrakote falls on the Indravati. Best planned at an easy pace, allowing time for local markets and seasonal conditions.',
         '4-6 Days', 'October to March', '/assets/places/chitrakote-waterfall.jpg',
         [('danteshwari-temple-jagdalpur', 1, 'Sihawa, Bastar district: Danteshwari temple, central to local worship and Bastar Dussehra traditions'),
          ('bastar-palace', 2, 'Jagdalpur: Historic palace complex in the heart of the town'),
          ('kanger-valley-national-park', 3, 'Bastar: Forested national park area known for caves, waterfalls and biodiversity (check entry timings/permits locally)'),
          ('kutumsar-caves', 4, 'Kanger Valley: Limestone cave system visited with guides when open; access can be seasonal'),
          ('tirathgarh-waterfall', 5, 'Bastar: Stepped waterfall in the Kanger landscape, best after the monsoon'),
          ('chitrakote-waterfall', 6, 'Bastar: Wide horseshoe falls on the Indravati, most voluminous after the monsoon; road access from Jagdalpur')]),
         (21, 'chota-char-dham-uttarakhand', 'Chota Char Dham, Uttarakhand', 'Yamunotri, Gangotri, Kedarnath & Badrinath — a seasonal Himalayan yatra',
          'A practical Uttarakhand yatra covering the four Himalayan Char Dham shrines in the traditional sequence. This is separate from the pan-Indian Char Dham collection; seasonal opening, road status and registration requirements must be confirmed locally.',
          'Seasonal yatra — confirm current route and opening locally', 'May to October for Badrinath; confirm each shrine’s opening locally', '/assets/places/badrinath-temple.jpg',
          [('yamunotri-temple', 1, 'Uttarkashi: Source shrine of the Yamuna; confirm seasonal opening and trek access locally'),
           ('gangotri-temple', 2, 'Uttarkashi: Source shrine of the Ganges; confirm road and temple access locally'),
           ('kedarnath-temple', 3, 'Rudraprayag: High-altitude Shiva shrine; confirm trek permits and helicopter rules locally'),
           ('badrinath-temple', 4, 'Chamoli: Vishnu shrine in the Alaknanda valley; generally open May to October')]),
         (22, 'lakshadweep-atolls', 'Lakshadweep Atolls', 'Agatti, Bangaram & Kadmat — a separate island journey',
          'A compact Arabian Sea island journey centred on Agatti, Bangaram and Kadmat. Reach Agatti by flight from Kochi, then continue by helicopter or vessel; there is no rail or road link to Lakshadweep.',
          '4–5 Days', 'October to May', '/assets/places/bangaram-atoll.jpg',
          [('agatti-island-lagoon', 1, 'Agatti: Coral lagoon and the main airport gateway; onward travel by helicopter or vessel'),
           ('bangaram-atoll', 2, 'Bangaram: Coral island and shallow turquoise lagoon'),
           ('kadmat-island-diving', 3, 'Kadmat: Scuba diving centre over marine coral gardens')]),
    ]

    # Rename the older long trail slug in place so existing links keep working.
    db.execute("UPDATE circuits SET slug='char-dham' WHERE slug='sacred-char-dham-shakti-peethas'")
    db.executemany('INSERT OR IGNORE INTO circuits (id,slug,name,tagline,description,duration,best_season,cover_image_url) VALUES (?,?,?,?,?,?,?,?)',
                   [(c[0], c[1], c[2], c[3], c[4], c[5], c[6], c[7]) for c in circuits_data])
    db.executemany('''UPDATE circuits SET slug=?, name=?, tagline=?, description=?,
                       duration=?, best_season=?, cover_image_url=? WHERE id=?''',
                   [(c[1], c[2], c[3], c[4], c[5], c[6], c[7], c[0]) for c in circuits_data])

    place_ids = {row[0]: row[1] for row in db.execute('SELECT slug, id FROM places')}
    # Rebuild stop links so corrected trail definitions replace older seed data.
    db.execute('DELETE FROM circuit_places')
    circuit_place_rows = []
    for c in circuits_data:
        cid = c[0]
        for pslug, order, notes in c[8]:
            pid = place_ids.get(pslug)
            if pid:
                circuit_place_rows.append((cid, pid, order, notes))
    db.executemany('INSERT OR IGNORE INTO circuit_places (circuit_id, place_id, stop_order, notes) VALUES (?,?,?,?)', circuit_place_rows)

    # Keep upgraded databases aligned with the canonical 802-district directory.
    # These legacy rows are retained until now so historical place, festival, and
    # circuit references can be safely reparented before removal.
    for region_slug, legacy_slug, replacement_slug in (
    ):
        legacy = db.execute('''SELECT d.id FROM districts d
            JOIN regions r ON r.id=d.region_id
            WHERE r.slug=? AND d.slug=?''', (region_slug, legacy_slug)).fetchone()
        replacement = db.execute('''SELECT d.id FROM districts d
            JOIN regions r ON r.id=d.region_id
            WHERE r.slug=? AND d.slug=?''', (region_slug, replacement_slug)).fetchone()
        if legacy and replacement:
            db.execute('UPDATE places SET district_id=? WHERE district_id=?', (replacement[0], legacy[0]))
            db.execute('''DELETE FROM festival_districts
                WHERE district_id=? AND festival_id IN (
                    SELECT festival_id FROM festival_districts WHERE district_id=?
                )''', (legacy[0], replacement[0]))
            db.execute('UPDATE festival_districts SET district_id=? WHERE district_id=?', (replacement[0], legacy[0]))
            db.execute('DELETE FROM districts WHERE id=?', (legacy[0],))
