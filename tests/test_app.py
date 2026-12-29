import io
import json
import sqlite3
import re
import urllib.parse
from datetime import date
from collections import Counter
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import app as app_module
from app import create_app, distance
from data_pipeline import (
    dataset_version_bytes,
    import_report,
    normalize_text,
    validate_all_state_data,
    validate_database,
)

ASSETS = Path(__file__).resolve().parents[1] / "public"
UNKNOWN_ENTRY_FEE = 'Not yet documented.'


def assert_asset_exists(image_url):
    """Every referenced place image must resolve to a real file on disk."""
    assert image_url.startswith("/assets/"), image_url
    path = image_url.split('?', 1)[0].lstrip('/')
    assert (ASSETS / path).exists(), f"missing asset file for {image_url}"


@pytest.fixture
def client(tmp_path):
    with TestClient(create_app(tmp_path / 'test.sqlite3')) as client:
        yield client


def test_full_destination_journey(client):
    states = client.get('/api/states').json()
    assert len(states) == 28
    assert {s['name'] for s in states} >= {'Kerala', 'Rajasthan', 'Goa', 'Himachal Pradesh', 'Tamil Nadu', 'Karnataka', 'Odisha'}
    covers = {s['slug']: s['cover_image_url'] for s in states}
    assert all(url.startswith('/assets/states/') for url in covers.values())
    assert covers['odisha'] == '/assets/states/odisha.jpg'
    assert covers['haryana'] == '/assets/states/haryana.jpg'
    assert covers['west-bengal'] == '/assets/states/west-bengal.jpg'
    assert covers['maharashtra'] == '/assets/states/maharashtra.jpg'
    assert covers['manipur'] == '/assets/states/manipur.jpg'
    assert covers['nagaland'] == '/assets/states/nagaland.jpg'
    assert covers['uttar-pradesh'] == '/assets/states/uttar-pradesh.jpg'
    territories = client.get('/api/union-territories').json()
    assert len(territories) == 8
    assert {t['name'] for t in territories} == {'Andaman and Nicobar Islands', 'Chandigarh', 'Dadra and Nagar Haveli and Daman and Diu', 'Delhi', 'Jammu and Kashmir', 'Ladakh', 'Lakshadweep', 'Puducherry'}
    assert client.get('/api/states/delhi').status_code == 200
    assert len(client.get('/api/districts?kind=ut').json()) >= 45
    assert len(client.get('/api/districts?region=karnataka').json()) >= 31
    assert {d['name'] for d in client.get('/api/districts?region=karnataka').json()} >= {'Bengaluru Urban', 'Mysuru', 'Kodagu', 'Vijayanagara', 'Dakshina Kannada', 'Udupi'}
    kerala = client.get('/api/states/kerala').json()
    assert len(kerala['districts']) == 14
    district = client.get('/api/districts/alappuzha').json()
    assert {f['name'] for f in district['festivals']} == {'Onam', 'Nehru Trophy Boat Race', 'Aranmula Boat Race', 'Champakulam Moolam Boat Race'}
    place = client.get('/api/places/alappuzha-beach').json()
    assert place['district'] == 'Alappuzha'
    assert place['nearby'][0]['slug'] == 'alappuzha-backwaters'
    assert place['verification_status'] == 'needs_review'
    assert place['last_verified_at'] is None
    assert place['image_url'] == '/assets/places/alappuzha-beach.jpg'
    all_places = client.get('/api/places').json()
    assert len(all_places) == 3568
    assert all(item['image_url'].startswith('/assets/places/') for item in all_places)
    place_images = [item['image_url'] for item in all_places]
    assert len(place_images) == len(set(place_images))
    assert {p['slug'] for p in client.get('/api/districts/bengaluru-urban').json()['places']} == {
        'vidhana-soudha', 'lalbagh-botanical-garden', 'cubbon-park', 'bangalore-palace',
        'bannerghatta-biological-park', 'iskcon-temple-bengaluru',
    }
    assert len(client.get('/api/districts/puri').json()['places']) == 17
    assert len(client.get('/api/districts/khordha').json()['places']) == 19
    odisha = client.get('/api/states/odisha').json()
    assert len(odisha['districts']) == 30
    assert len(odisha['places']) == 147
    ap = client.get('/api/states/andhra-pradesh').json()
    assert len(ap['districts']) == 28
    assert len(ap['places']) == 69
    arunachal = client.get('/api/states/arunachal-pradesh').json()
    assert len(arunachal['districts']) == 28
    assert len(arunachal['places']) == 97
    assert {place['district'] for place in arunachal['places']} == {
        district['name'] for district in arunachal['districts']
    }
    mizoram = client.get('/api/states/mizoram').json()
    assert len(mizoram['districts']) == 11
    assert len(mizoram['places']) == 110
    assert all(place['image_url'].startswith('/assets/places/') for place in mizoram['places'])
    assert all((ASSETS / place['image_url'].lstrip('/')).exists() for place in mizoram['places'])
    assert client.get('/api/places/solomon-temple-aizawl').json()['district'] == 'Aizawl'
    meghalaya = client.get('/api/states/meghalaya').json()
    assert len(meghalaya['districts']) == 12
    assert len(meghalaya['places']) == 131
    assert all((ASSETS / place['image_url'].lstrip('/')).exists() for place in meghalaya['places'])
    assert client.get('/api/places/nohkalikai-falls').json()['district'] == 'East Khasi Hills'
    tawang = client.get('/api/places/tawang-monastery').json()
    assert tawang['district'] == 'Tawang'
    assert tawang['image_url'] == '/assets/places/tawang-monastery.jpg'
    assert_asset_exists(tawang['image_url'])
    assert tawang['best_months'] == []
    nagaland = client.get('/api/states/nagaland').json()
    assert len(nagaland['districts']) == 17
    assert len(nagaland['places']) == 80
    assert all((ASSETS / place['image_url'].lstrip('/')).exists() for place in nagaland['places'])
    nagaland_districts = {place['district'] for place in nagaland['places']}
    assert nagaland_districts == {
        'Chumoukedima', 'Dimapur', 'Kiphire', 'Kohima', 'Longleng', 'Meluri',
        'Mokokchung', 'Mon', 'Niuland', 'Noklak', 'Peren', 'Phek', 'Shamator',
        'Tseminyu', 'Tuensang', 'Wokha', 'Zunheboto',
    }
    assert client.get('/api/places/dzukou-valley').json()['district'] == 'Kohima'
    assert client.get('/api/places/saramati-peak').json()['district'] == 'Kiphire'
    assert client.get('/api/places/longwa-village').json()['district'] == 'Mon'
    haryana = client.get('/api/states/haryana').json()
    assert len(haryana['districts']) == 23
    assert len(haryana['places']) == 201
    assert all((ASSETS / place['image_url'].lstrip('/')).exists() for place in haryana['places'])
    assert client.get('/api/places/brahma-sarovar').json()['district'] == 'Kurukshetra'
    kerala = client.get('/api/states/kerala').json()
    assert len(kerala['districts']) == 14
    assert len(kerala['places']) == 129  # 1 legacy duplicate alias hidden (Option A)
    assert all((ASSETS / place['image_url'].lstrip('/')).exists() for place in kerala['places'])
    assert client.get('/api/places/munnar').json()['district'] == 'Idukki'
    assert client.get('/api/places/fort-kochi').json()['district'] == 'Ernakulam'
    maharashtra = client.get('/api/states/maharashtra').json()
    assert len(maharashtra['districts']) == 36
    assert len(maharashtra['places']) == 125  # 1 legacy duplicate alias hidden (Option A)
    assert all((ASSETS / place['image_url'].lstrip('/')).exists() for place in maharashtra['places'])
    assert client.get('/api/places/gateway-of-india').json()['district'] == 'Mumbai'
    assert client.get('/api/places/ajanta-caves').json()['district'] == 'Chhatrapati Sambhajinagar'
    assam = client.get('/api/states/assam').json()
    assert len(assam['districts']) == 35
    assert len(assam['places']) == 129  # 1 legacy duplicate alias hidden (Option A)
    assert all((ASSETS / place['image_url'].lstrip('/')).exists() for place in assam['places'])
    assert client.get('/api/places/kamakhya-temple').json()['district'] == 'Kamrup Metro'
    assert client.get('/api/places/kaziranga-national-park').json()['district'] == 'Golaghat'
    bihar = client.get('/api/states/bihar').json()
    assert len(bihar['districts']) == 38
    assert len(bihar['places']) == 125  # 2 legacy duplicate aliases hidden (Option A)
    assert all((ASSETS / place['image_url'].lstrip('/')).exists() for place in bihar['places'])
    assert client.get('/api/places/mahabodhi-temple').json()['district'] == 'Gaya'
    assert client.get('/api/places/nalanda-mahavihara').json()['district'] == 'Nalanda'
    karnataka = client.get('/api/states/karnataka').json()
    assert len(karnataka['districts']) == 31
    assert len(karnataka['places']) == 171
    hampi = client.get('/api/places/hampi-group-of-monuments').json()
    assert hampi['district'] == 'Vijayanagara'
    assert hampi['heritage_designation'] == 'world_heritage_site'
    assert hampi['image_url'] == '/assets/places/hampi-group-of-monuments.jpg'
    assert_asset_exists(hampi['image_url'])
    tirumala = client.get('/api/places/tirumala-venkateswara-temple').json()
    assert len(tirumala['images']) == 3
    assert tirumala['images'][0]['image_url'] == tirumala['image_url']
    north_goa = client.get('/api/districts/north-goa').json()
    assert len(north_goa['places']) == 7
    assert {p['slug'] for p in north_goa['places']} >= {'basilica-bom-jesus', 'fontainhas', 'aguada-fort', 'se-cathedral', 'anjuna-beach', 'mangueshi-temple', 'shanta-durga-temple'}
    south_goa = client.get('/api/districts/south-goa').json()
    assert {p['slug'] for p in south_goa['places']} == {'colva-beach'}
    kushavati = client.get('/api/districts/kushavati').json()
    assert len(kushavati['places']) == 5
    assert {p['slug'] for p in kushavati['places']} == {'palolem-beach', 'agonda-beach', 'dudhsagar-falls', 'cabo-de-rama-fort', 'cotigao-wildlife-sanctuary'}
    assert len(client.get('/api/states/goa').json()['places']) == 13
    assert len(client.get('/api/states/goa').json()['districts']) == 3
    sikkim = client.get('/api/states/sikkim').json()
    assert len(sikkim['districts']) == 6
    assert len(sikkim['places']) == 60
    gangtok = client.get('/api/districts/gangtok').json()
    assert any(p['slug'] == 'tsomgo-lake' for p in gangtok['places'])
    mangan = client.get('/api/districts/mangan').json()
    assert {p['slug'] for p in mangan['places']} >= {'gurudongmar-lake', 'yumthang-valley', 'khangchendzonga-national-park'}
    uttarakhand = client.get('/api/states/uttarakhand').json()
    assert len(uttarakhand['districts']) == 13
    assert len(uttarakhand['places']) == 115
    assert all(place['source_url'].startswith('https://') for place in uttarakhand['places'])
    assert 'govind-ballabh-pant-sagar' not in {p['slug'] for p in uttarakhand['places']}
    dehradun = client.get('/api/districts/dehradun').json()
    assert {p['slug'] for p in dehradun['places']} >= {
        'sahastradhara', 'mussoorie', 'rishikesh', 'kempty-falls', 'tiger-falls'
    }
    uttarkashi_places = {p['slug'] for p in client.get('/api/districts/uttarkashi').json()['places']}
    assert 'kedarkantha' in uttarkashi_places
    kedarnath = client.get('/api/places/kedarnath-temple').json()
    assert kedarnath['district'] == 'Rudraprayag'
    assert kedarnath['entry_fee'] == UNKNOWN_ENTRY_FEE
    assert kedarnath['address'] == 'Kedarnath Temple, Rudraprayag, Uttarakhand'
    assert kedarnath['source_url'].startswith('https://www.uttarakhandtourism.gov.in/')
    assert_asset_exists(kedarnath['image_url'])
    sonbhadra = client.get('/api/districts/sonbhadra').json()
    assert {p['slug'] for p in sonbhadra['places']} == {
        'agori-fort',
        'mukkha-falls',
        'salkhan-fossils-park',
        'vijaygarh-fort',
    }
    mukkha = client.get('/api/places/mukkha-falls').json()
    assert mukkha['district'] == 'Sonbhadra'
    assert mukkha['address'] == 'Mukkha Falls, Sonbhadra, Uttar Pradesh'
    assert mukkha['entry_fee'] == UNKNOWN_ENTRY_FEE
    assert mukkha['source_url'].startswith('https://upecoboard.up.gov.in/')
    assert_asset_exists(mukkha['image_url'])
    up = client.get('/api/states/uttar-pradesh').json()
    assert len(up['districts']) == 75
    assert len(up['places']) == 162
    assert all((ASSETS / p['image_url'].lstrip('/')).exists() for p in up['places'])
    assert any(p['slug'] == 'mukkha-falls' for p in up['places'])
    assert any(p['slug'] == 'taj-mahal' for p in up['places'])
    assert any(p['slug'] == 'ram-mandir' for p in up['places'])
    tn = client.get('/api/states/tamil-nadu').json()
    assert len(tn['districts']) == 38
    assert len(tn['places']) == 120
    assert all((ASSETS / p['image_url'].lstrip('/')).exists() for p in tn['places'])
    assert all(p['entry_fee'] == UNKNOWN_ENTRY_FEE for p in tn['places'])
    assert {p['slug'] for p in tn['places']} >= {
        'kapaleeshwarar-temple', 'marina-beach', 'meenakshi-temple',
        'thirumalai-nayak-palace', 'ooty', 'kodaikanal', 'mahabalipuram'
    }
    tripura = client.get('/api/states/tripura').json()
    assert len(tripura['districts']) == 8
    assert len(tripura['places']) == 33
    assert all(p['entry_fee'] == UNKNOWN_ENTRY_FEE for p in tripura['places'])
    assert all('banswara' not in p['image_url'] for p in tripura['places'])
    assert {p['district_id'] for p in tripura['places']} == {35, 36, 37, 38, 39, 40, 41, 42}
    west_tripura = client.get('/api/districts/west-tripura').json()
    assert any(p['slug'] == 'ujjayanta-palace' for p in west_tripura['places'])
    gomati = client.get('/api/districts/gomati').json()
    assert {p['slug'] for p in gomati['places']} >= {'tripura-sundari-temple', 'chabimura-rock-carvings'}
    sepahijala = client.get('/api/districts/sepahijala').json()
    assert any(p['slug'] == 'neermahal-water-palace' for p in sepahijala['places'])
    unakoti = client.get('/api/districts/unakoti').json()
    assert any(p['slug'] == 'unakoti-rock-carvings' for p in unakoti['places'])
    hp = client.get('/api/states/himachal-pradesh').json()
    assert len(hp['districts']) == 12
    assert len(hp['places']) == 77
    assert {p['district'] for p in hp['places']} == {d['name'] for d in hp['districts']}
    assert all(p['entry_fee'] == UNKNOWN_ENTRY_FEE for p in hp['places'])
    assert all((ASSETS / p['image_url'].lstrip('/')).exists() for p in hp['places'])
    assert {p['slug'] for p in hp['places']} >= {
        'shimla-ridge', 'jakhu-temple', 'masroor-temple', 'hidimba-devi-temple',
        'rohtang-pass', 'chandratal-lake', 'key-monastery', 'tabo-monastery',
        'prashar-lake', 'khajjiar-lake', 'bhimakali-temple-sarahan',
        'trilokinath-temple', 'sankat-mochan-temple-shimla',
    }
    assert client.get('/api/places/trilokinath-temple').json()['district'] == 'Lahaul and Spiti'
    assert client.get('/api/places/baba-balak-nath-temple').json()['district'] == 'Hamirpur'
    assert client.get('/api/places/sankat-mochan-temple-shimla').json()['district'] == 'Shimla'
    assert client.get('/api/places/sankat-mochan-temple').json()['district'] == 'Varanasi'
    kullu = client.get('/api/districts/kullu').json()
    assert {p['slug'] for p in kullu['places']} >= {'hidimba-devi-temple', 'rohtang-pass'}
    lahaul = client.get('/api/districts/lahaul-and-spiti').json()
    assert {p['slug'] for p in lahaul['places']} >= {'key-monastery', 'chandratal-lake', 'tabo-monastery'}
    # Union Territories comprehensive verification
    andaman = client.get('/api/states/andaman-and-nicobar-islands').json()
    assert len(andaman['districts']) == 3
    assert len(andaman['places']) == 60
    andaman_slugs = {p['slug'] for p in andaman['places']}
    assert andaman_slugs >= {
        'cellular-jail', 'radhanagar-beach', 'sri-vijaya-puram',
        'netaji-subhas-chandra-bose-dweep', 'elephant-beach',
        'baratang-island', 'mahatma-gandhi-marine-national-park',
        'galathea-national-park', 'barren-island', 'avis-island',
    }
    assert {'ross-island-andaman', 'elephant-beach-havelock', 'baratang-island-caves'}.isdisjoint(andaman_slugs)
    andaman_festivals = [
        f['name'] for f in client.get('/api/festivals').json()
        if any(d['state_slug'] == 'andaman-and-nicobar-islands' for d in f['districts'])
    ]
    assert len(andaman_festivals) == 5
    assert {
        'Island Tourism Festival', 'Block Mela', 'Vivekananda Mela',
        'Subhash Mela', 'World Tourism Day',
    }.issubset(andaman_festivals)
    delhi = client.get('/api/states/delhi').json()
    assert len(delhi['districts']) == 13
    assert len(delhi['places']) == 60
    delhi_slugs = {p['slug'] for p in delhi['places']}
    assert delhi_slugs >= {'red-fort-delhi', 'qutub-minar', 'humayuns-tomb', 'india-gate', 'akshardham-temple-delhi', 'lotus-temple-delhi', 'jama-masjid-delhi', 'bangla-sahib-delhi'}
    assert delhi_slugs >= {
        'agrasen-ki-baoli-delhi', 'sunder-nursery-delhi', 'yamuna-biodiversity-park-delhi',
        'national-rail-museum-delhi', 'dilli-haat-ina-delhi', 'chandni-chowk-delhi',
    }
    delhi_festivals = [
        f['name'] for f in client.get('/api/festivals').json()
        if any(d['state_slug'] == 'delhi' for d in f['districts'])
    ]
    assert len(delhi_festivals) == 11
    assert 'Diwali in Delhi' in delhi_festivals
    jk = client.get('/api/states/jammu-and-kashmir').json()
    assert len(jk['districts']) == 20
    assert len(jk['places']) == 60
    assert {p['slug'] for p in jk['places']} >= {'dal-lake', 'gulmarg-gondola', 'vaishno-devi', 'martand-sun-temple', 'pahalgam-betaab-valley', 'shankaracharya-temple', 'aharbal-waterfall', 'nishat-shalimar-gardens'}
    jk_festivals = [
        f['name'] for f in client.get('/api/festivals').json()
        if any(d['state_slug'] == 'jammu-and-kashmir' for d in f['districts'])
    ]
    assert len(jk_festivals) == 11
    assert {'Indira Gandhi Memorial Tulip Festival', 'Sufi Festival', 'Houseboat Festival', 'Gulmarg Literary Festival', 'Wullar Festival'}.issubset(jk_festivals)
    ladakh = client.get('/api/states/ladakh').json()
    assert len(ladakh['districts']) == 7
    assert len(ladakh['places']) == 44
    ladakh_slugs = {p['slug'] for p in ladakh['places']}
    assert ladakh_slugs >= {
        'thiksey-monastery', 'pangong-tso', 'diskit-monastery', 'leh-palace',
        'shanti-stupa', 'khardung-la-pass', 'hemis-monastery', 'tso-moriri',
    }
    assert {'leh-palace-shanti-stupa', 'sangam-indus-zanskar'}.isdisjoint(ladakh_slugs)
    ladakh_festivals = [
        f['name'] for f in client.get('/api/festivals').json()
        if any(d['state_slug'] == 'ladakh' for d in f['districts'])
    ]
    assert len(ladakh_festivals) == 9
    assert {
        'Monastic Festivals of Ladakh', 'Apricot Blossom Festival',
        'Ladakh Astro Week', 'Changthang Nomadic Festival', 'Suru Summer Festival',
        'Zanskar Festival', 'Ladakh Festival', 'Himalayan Film Festival',
        'Ladakh Bike Week',
    }.issubset(ladakh_festivals)
    puducherry = client.get('/api/states/puducherry').json()
    assert len(puducherry['districts']) == 4
    assert len(puducherry['places']) == 44
    puducherry_slugs = {p['slug'] for p in puducherry['places']}
    assert {
        'aurobindo-ashram', 'promenade-beach-pondicherry', 'paradise-beach-pondicherry',
        'sacred-heart-basilica-pondicherry', 'auroville-matrimandir',
        'white-town-pondicherry', 'pondicherry-museum', 'arikamedu-puducherry',
    }.issubset(puducherry_slugs)
    assert {
        'sri-aurobindo-ashram-puducherry', 'basilica-of-the-sacred-heart-of-jesus-puducherry',
        'matrimandir-auroville-puducherry',
    }.isdisjoint(puducherry_slugs)
    assert Counter(p['district_slug'] for p in puducherry['places']) == {
        'puducherry': 41,
        'karaikal': 3,
    }
    puducherry_festivals = [
        f['name'] for f in client.get('/api/festivals').json()
        if any(d['state_slug'] == 'puducherry' for d in f['districts'])
    ]
    assert len(puducherry_festivals) == 10
    assert {
        'Bastille Day at the French War Memorial',
        'Flower Festival at the Botanical Garden',
        'Immaculate Conception Church Feast',
        'Christmas at the Basilica of the Sacred Heart',
        'Easter at the Basilica of the Sacred Heart',
        'New Year at the Basilica of the Sacred Heart',
        'Vijayadashami Chariot Procession',
        'Brahmotsavam Temple Car Festival',
        'Veerampattinam Temple Car Festival',
        'Ram Navami at Varadharaja Perumal Temple',
    }.issubset(puducherry_festivals)
    chandigarh = client.get('/api/states/chandigarh').json()
    assert len(chandigarh['places']) == 23
    assert {p['slug'] for p in chandigarh['places']} >= {'rock-garden-chandigarh', 'sukhna-lake', 'rose-garden-chandigarh', 'capitol-complex-open-hand', 'leisure-valley-chandigarh', 'garden-of-fragrance', 'japanese-garden-chandigarh', 'sector-17-plaza'}
    dnh = client.get('/api/states/dadra-and-nagar-haveli-and-daman-and-diu').json()
    assert len(dnh['districts']) == 3
    assert len(dnh['places']) == 46
    dnh_slugs = {p['slug'] for p in dnh['places']}
    assert {
        'diu-fort', 'nagoa-beach', 'moti-daman-fort', 'jampore-beach',
        'nakshatra-garden', 'om-temple', 'diu-museum',
    }.issubset(dnh_slugs)
    assert {'naida-caves-diu', 'nagoa-beach-diu', 'jampore-beach-daman'}.isdisjoint(dnh_slugs)
    lakshadweep = client.get('/api/states/lakshadweep').json()
    assert len(lakshadweep['places']) == 10
    assert {p['slug'] for p in lakshadweep['places']} >= {
        'bangaram-atoll', 'agatti-island-lagoon', 'kavaratti-island', 'kadmat-island-diving',
        'kalpeni-island', 'minicoy-island', 'kavaratti-lighthouse', 'ujra-mosque',
        'state-central-library', 'thinnakara-island',
    }
    # Explicit UNESCO distinction test:
    # 1. Standalone World Heritage Site
    konark = client.get('/api/places/konark-sun-temple').json()
    assert konark['heritage_designation'] == 'world_heritage_site'
    red_fort = client.get('/api/places/red-fort-delhi').json()
    assert red_fort['heritage_designation'] == 'world_heritage_site'
    # 2. Component of larger serial site
    amber = client.get('/api/places/amber-fort').json()
    assert amber['heritage_designation'] == 'component_site'
    capitol = client.get('/api/places/capitol-complex-open-hand').json()
    assert capitol['heritage_designation'] == 'component_site'
    # 3. Tentative list site
    tabo = client.get('/api/places/tabo-monastery').json()
    assert tabo['heritage_designation'] == 'tentative_list'
    dal = client.get('/api/places/dal-lake').json()
    assert dal['heritage_designation'] == 'tentative_list'
    # 4. Non-UNESCO landmark (Shimla Ridge is not UNESCO)
    ridge = client.get('/api/places/shimla-ridge').json()
    assert ridge['heritage_id'] is None
    assert ridge['heritage_designation'] is None


def test_filters_combine_and_heritage_links(client):
    result = client.get('/api/places', params={'state': 'rajasthan', 'month': 1, 'unesco': 'true'}).json()
    assert result == []
    assert client.get('/api/places?state=kerala&unesco=true').json() == []
    # Seasonal recommendations are only published with a field-level source.
    # No such source is attached to the datasets yet, so month filters stay empty
    # rather than surfacing editorial guesses.
    assert client.get('/api/places?month=7').json() == []
    assert client.get('/api/places?month=6').json() == []
    assert len(client.get('/api/places?q=Kochi').json()) == 7
    assert client.get('/api/places', params={'q': "' OR 1=1 --"}).json() == []
    percent = client.get('/api/places', params={'q': '%'}).json()
    assert percent and all('%' in (p['name'] + ' ' + p['description']) for p in percent)
    assert client.get('/api/places', params={'q': '_'}).json() == []
    assert len(client.get('/api/places?q=Kochi').json()) == 7
    assert client.get('/api/places', params={'q': "' OR 1=1 --"}).json() == []
    percent = client.get('/api/places', params={'q': '%'}).json()
    assert percent and all('%' in (p['name'] + ' ' + p['description']) for p in percent)
    assert client.get('/api/places', params={'q': '_'}).json() == []


def test_month_calendar_does_not_invent_annual_dates(client):
    result = client.get('/api/festivals?month=8&district=alappuzha').json()
    assert len(result) == 3
    assert all(isinstance(f['occurrences'], list) for f in result)
    assert all(f['occurrences'] == [] or all(o['starts_on'] <= o['ends_on'] for o in f['occurrences']) for f in result)
    dec_festivals = client.get('/api/festivals?month=12').json()
    assert len(dec_festivals) >= 2
    assert any(f['name'] == 'Hornbill Festival' for f in dec_festivals)
    assert any(f['name'] == 'Konark Dance & Sand Art Festival' for f in dec_festivals)
    bali_yatra = client.get('/api/festivals?district=cuttack').json()
    assert any(f['name'] == 'Bali Yatra' for f in bali_yatra)
    all_festivals = client.get('/api/festivals').json()
    bali = next(f for f in all_festivals if f['name'] == 'Bali Yatra')
    assert bali['districts'] == [{'name': 'Cuttack', 'slug': 'cuttack', 'state': 'Odisha', 'state_slug': 'odisha'}]


def test_festival_date_status_uses_each_occurrence_independently():
    today = date(2026, 11, 29)
    mixed = {
        'months': [],
        'occurrences': [
            {'starts_on': '2026-11-01', 'ends_on': '2026-11-10', 'source_url': 'https://example.test/past'},
            {'starts_on': '2026-12-01', 'ends_on': '2026-12-10', 'source_url': 'https://example.test/future'},
        ],
    }
    assert app_module.festival_date_status(mixed, today)['status'] == 'upcoming'
    assert app_module.festival_date_status(
        {**mixed, 'occurrences': mixed['occurrences'][:1]}, today
    )['status'] == 'past'


def test_festival_dates_are_labelled_by_status(client, monkeypatch):
    monkeypatch.setattr(app_module, 'india_today', lambda: date(2026, 11, 29))
    festivals = {f['name']: f for f in client.get('/api/festivals').json()}

    assert festivals['Rann Utsav']['date_status'] == 'ongoing'
    assert festivals['Rann Utsav']['date_label'].startswith('Ongoing:')
    assert festivals['Hornbill Festival']['date_status'] == 'upcoming'
    assert festivals['Hornbill Festival']['date_label'].startswith('Upcoming:')
    assert festivals['Pongal']['date_status'] == 'past'
    assert festivals['Pongal']['date_label'].startswith('Past confirmed date:')
    assert all(len(f['occurrences']) <= 1 for f in festivals.values())

    undated = next(f for f in festivals.values() if not f['months'] and not f['occurrences'])
    assert undated['date_status'] == 'undated'
    assert 'exact dates not announced' in undated['date_label']

    december = client.get('/festivals?month=12').text
    assert 'Upcoming:' in december
    assert 'Official tourism schedule' not in december
    # Every festival link now carries a specific provenance label; the generic
    # "Source" fallback should never render.
    assert 'Source ↗' not in december
    assert 'Date not yet recorded' in client.get('/festivals').text

    november = client.get('/festivals?month=11').text
    assert '"startDate": "2026-11-08"' not in november
    assert '"startDate": "2026-11-01"' in november


def test_festival_source_links_are_labelled_by_kind(client):
    festivals = client.get('/api/festivals').json()
    assert all(f['source_kind'] for f in festivals)
    assert all('source_label' in f and 'source_kind' in f for f in festivals)
    by_id = {f['id']: f for f in festivals}
    assert by_id[1]['source_kind'] == 'official_festival'
    assert by_id[1]['source_label'] == 'Official festival page ↗'
    assert by_id[1]['source_url'].endswith('/onam-festival')
    retained = [f for f in festivals if f['source_kind'] == 'state_tourism']
    assert retained
    assert all(f['source_label'] == 'State tourism site ↗' for f in retained)
    from seed import GENERIC_TOURISM_LISTING_PATHS
    assert all(
        urllib.parse.urlparse(f['source_url']).path.rstrip('/').lower() in GENERIC_TOURISM_LISTING_PATHS
        for f in retained
    )
    references = [f for f in festivals if f['source_kind'] == 'reference']
    assert references
    assert all(f['source_label'] == 'Reference ↗' for f in references)
    # The classifier separates portal indexes from event pages and general
    # destination pages so no link is overstated.
    from seed import festival_source_kind
    assert festival_source_kind('https://www.uttarakhandtourism.gov.in/festivals') == 'state_tourism'
    assert festival_source_kind('https://odishatourism.gov.in/en/events') == 'state_tourism'
    assert festival_source_kind('https://manipurtourism.gov.in/festivals-in-manipur') == 'state_tourism'
    assert festival_source_kind('https://www.keralatourism.org/theyyamcalendar/') == 'state_tourism'
    assert festival_source_kind('https://jaisalmerdesertfestival.rajasthan.gov.in/') == 'official_festival'
    assert festival_source_kind('https://tripuratourism.gov.in/tour/27?type=festivals') == 'official_festival'
    assert festival_source_kind('https://himachaltourism.gov.in/destination/shimla/') == 'reference'
    assert festival_source_kind('https://rajbhavansikkim.gov.in/press-release/x') == 'official_announcement'
    festivals_page = client.get('/festivals').text
    assert 'State tourism site ↗' in festivals_page
    assert 'general portal, not a festival-specific announcement' in festivals_page
    script = (ASSETS / 'app.js').read_text(encoding='utf-8')
    assert 'general portal, not a festival-specific announcement' in script
    assert "state_tourism: 'State tourism site ↗'" in script
    assert 'festivalSourceLabel(f)' in script


def test_footer_and_spotlight_counts_match_places(client):
    places = client.get('/healthz').json()['places']
    for path in ('/', '/explore', '/about'):
        html = client.get(path).text
        assert f'{places} detailed places' in html, path
        assert f'all {places} destinations' in html, path


@pytest.mark.parametrize('url', ['/api/places?month=13', '/api/festivals?month=0'])
def test_invalid_month(client, url):
    assert client.get(url).status_code == 422


@pytest.mark.parametrize('url', ['/api/states/missing', '/api/districts/missing', '/api/places/missing'])
def test_missing_destination(client, url):
    assert client.get(url).status_code == 404


def test_seed_is_persistent_and_idempotent(tmp_path):
    path = tmp_path / 'persistent.sqlite3'
    create_app(path)
    create_app(path)
    with sqlite3.connect(path) as db:
        assert db.execute('SELECT COUNT(*) FROM places').fetchone()[0] == 3568
        assert db.execute('PRAGMA foreign_key_check').fetchall() == []
        db.execute('PRAGMA foreign_keys=ON')
        with pytest.raises(sqlite3.IntegrityError):
            db.execute('INSERT INTO place_months VALUES (9999, 1)')
        with pytest.raises(sqlite3.IntegrityError):
            db.execute('INSERT INTO place_months VALUES (1, 13)')


def test_seed_refreshes_corrected_odisha_records(tmp_path):
    path = tmp_path / 'odisha-correction.sqlite3'
    create_app(path)
    with sqlite3.connect(path) as db:
        db.execute(
            "UPDATE places SET description=? WHERE slug='ananta-basudeva-temple'",
            ('T–h–i–s– –i–s– –c–o–r–r–u–p–t–e–d',),
        )
        db.commit()

    create_app(path)

    with sqlite3.connect(path) as db:
        description = db.execute(
            "SELECT description FROM places WHERE slug='ananta-basudeva-temple'"
        ).fetchone()[0]
    assert description.startswith('Located near the sacred Bindusagar tank')
    assert '–' not in description


def test_places_reparent_by_name_when_district_ids_shift(tmp_path):
    # Karnataka's Kanakapura/Ramanagara belt sits in Bengaluru South district
    # (renamed from Ramanagara on 23 May 2025). District membership must be
    # resolved by name, because inserting one district renumbers every later
    # dynamically allocated district id in a fresh database.
    path = tmp_path / 'district-shift.sqlite3'
    create_app(path)
    with sqlite3.connect(path) as db:
        def district_of(slug):
            row = db.execute(
                'SELECT d.slug, r.slug FROM places p'
                ' JOIN districts d ON d.id = p.district_id'
                ' JOIN regions r ON r.id = d.region_id'
                " WHERE p.slug = ?", (slug,),
            ).fetchone()
            return row

        assert district_of('mekedatu') == ('bengaluru-south', 'karnataka')
        assert district_of('savandurga') == ('bengaluru-south', 'karnataka')
        assert district_of('hampi-group-of-monuments') == ('vijayanagara', 'karnataka')
        assert district_of('gokarna-and-om-beach') == ('uttara-kannada', 'karnataka')
        assert district_of('barabati-fort') == ('cuttack', 'odisha')
        assert district_of('chandipur-beach') == ('balasore', 'odisha')
        assert district_of('satkosia-gorge') == ('nayagarh', 'odisha')
        assert district_of('tawang-monastery') == ('tawang', 'arunachal-pradesh')
        assert db.execute(
            'SELECT COUNT(*) FROM places p'
            ' JOIN districts d ON d.id = p.district_id'
            ' JOIN regions r ON r.id = d.region_id'
            " WHERE r.slug = 'karnataka'"
        ).fetchone()[0] == 171
        assert db.execute(
            'SELECT COUNT(*) FROM places p JOIN districts d ON d.id = p.district_id'
            " WHERE d.slug = 'bengaluru-south'"
        ).fetchone()[0] == 5


def test_reverified_karnataka_places_land_in_correct_districts(client):
    # Entries initially held back and re-verified against district-administration
    # and reference sources: Mudgal is Raichur district (Karnataka), not Andhra.
    expected = {
        'mudgal-fort': ('raichur', 'karnataka'),
        'jhari-falls': ('chikkamagaluru', 'karnataka'),
        'kumaraswamy-temple-kraunchagiri': ('ballari', 'karnataka'),
        'kanakagiri-fort': ('koppal', 'karnataka'),
        'pavagada-fort': ('tumakuru', 'karnataka'),
        'kunduvada-lake': ('davanagere', 'karnataka'),
    }
    for slug, (district, state) in expected.items():
        place = client.get(f'/api/places/{slug}').json()
        assert place['district'].lower().replace(' ', '-') == district, slug
        assert place['state_slug'] == state, slug
        assert place['image_url'] == f'/assets/places/{slug}.' + place['image_url'].rsplit('.', 1)[1], slug
        assert_asset_exists(place['image_url'])
    karnataka_photos = {p['slug']: p['image_url'] for p in client.get('/api/places?state=karnataka').json()}
    assert sum(1 for url in karnataka_photos.values() if url.endswith(('.jpg', '.png'))) >= 164
    mudgal = client.get('/api/places/mudgal-fort').json()
    assert mudgal['state'] == 'Karnataka'
    assert 'Raichur' in mudgal['district']

    # Basavana Bagewadi (Vijayapura) and the Kalaburagi city temple are different
    # places; one record used to conflate them.
    bagewadi = client.get('/api/places/basaveshwara-temple-basavana-bagewadi').json()
    assert bagewadi['district'] == 'Vijayapura'
    assert 'Basavana Bagewadi' in bagewadi['address']
    sharana = client.get('/api/places/sharana-basaveshwara-temple').json()
    assert sharana['district'] == 'Kalaburagi'
    assert sharana['image_url'] == '/assets/places/sharana-basaveshwara-temple.jpg'
    kalaburagi = {p['slug'] for p in client.get('/api/districts/kalaburagi').json()['places']}
    assert 'sharana-basaveshwara-temple' in kalaburagi
    assert 'basaveshwara-temple-basavana-bagewadi' not in kalaburagi


def test_vercel_database_path_is_versioned(monkeypatch):
    monkeypatch.setenv('VERCEL', '1')
    app = create_app()
    response = TestClient(app).get('/healthz')
    assert response.json() == {'status': 'ok', 'places': 3568}


def test_rendering_repairs_legacy_odisha_dash_corruption(tmp_path):
    path = tmp_path / 'legacy-odisha.sqlite3'
    app = create_app(path)
    with sqlite3.connect(path) as db:
        db.execute(
            "UPDATE places SET description=? WHERE slug='ananta-basudeva-temple'",
            ('L–o–c–a–t–e–d– –n–e–a–r– –B–h–u–b–a–n–e–s–w–a–r–',),
        )
        db.commit()

    client = TestClient(app)
    assert 'L–o–c–a–t–e–d' not in client.get('/state/odisha').text
    assert client.get('/api/places/ananta-basudeva-temple').json()['description'] == 'Located near Bhubaneswar'


def test_startup_repairs_all_legacy_odisha_text_fields(tmp_path):
    path = tmp_path / 'legacy-odisha-all-fields.sqlite3'
    create_app(path)
    dash = '\u2013'
    corrupt = lambda value: dash + dash.join(value) + dash
    with sqlite3.connect(path) as db:
        db.execute("UPDATE regions SET description=? WHERE slug='odisha'", (corrupt('Temple state'),))
        db.execute(
            "UPDATE districts SET name=?, description=?, food_notes=? WHERE slug='khordha'",
            (corrupt('Khordha'), corrupt('Temple district'), corrupt('Odia food'),),
        )
        db.execute(
            '''UPDATE places SET name=?, description=?, how_to_reach=?, practical_notes=?, entry_fee=?, address=?
               WHERE slug='ananta-basudeva-temple' ''',
            (
                corrupt('Ananta'), corrupt('Sacred temple'), corrupt('Bhubaneswar'),
                corrupt('Open daily'), corrupt('No entry fee'), corrupt('Bhubaneswar'),
            ),
        )
        db.commit()

    client = TestClient(create_app(path))
    odisha = client.get('/api/states/odisha').json()
    khordha = next(district for district in odisha['districts'] if district['slug'] == 'khordha')
    place = client.get('/api/places/ananta-basudeva-temple').json()

    assert odisha['description'] == 'Temple state'
    assert khordha['name'] == 'Khordha'
    assert khordha['description'] == 'Temple district'
    assert khordha['food_notes'] == 'Odia food'
    assert place['name'] == 'Ananta Basudeva Temple'
    assert place['entry_fee'] == UNKNOWN_ENTRY_FEE
    assert place['address'] == 'Bhubaneswar, Khordha'
    assert re.search(r'(?:\u2013.){3,}', client.get('/state/odisha').text) is None


def test_gujarat_import_truncations_are_trimmed():
    places = json.loads((Path(__file__).resolve().parents[1] / 'data' / 'gujarat-places.json').read_text(encoding='utf-8'))
    by_slug = {place['slug']: place for place in places}
    for slug in ('aalloa-hills-resort', 'champaner-pavagadh', 'lothal',
                 'palitana-shatrunjaya-hill', 'swaminarayan-temple'):
        assert by_slug[slug]['description'].endswith('.')
    for slug in ('dholavira', 'lothal', 'statue-of-unity'):
        assert by_slug[slug]['entry_fee'] == UNKNOWN_ENTRY_FEE
        assert 'ticket using' not in by_slug[slug]['practical_notes']
    assert by_slug['champaner-pavagadh']['entry_fee'] == UNKNOWN_ENTRY_FEE


def test_data_quality_report_builds_review_report():
    import importlib.util
    from pathlib import Path
    script = Path(__file__).resolve().parents[1] / 'scripts' / 'data_quality_report.py'
    spec = importlib.util.spec_from_file_location('data_quality_report', script)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    report = module.build_report()
    summary = report['summary']
    assert summary['canonical_places'] > 3000
    assert summary['unreviewed_duplicate_coordinate_groups'] == 0
    assert summary['reviewed_duplicate_coordinate_groups'] >= 1
    assert 'missing_field_clusters' in report
    assert isinstance(report['near_duplicate_names'], list)
    assert isinstance(report['category_inconsistencies'], list)


def test_model_evaluation_report_covers_all_phases(client):
    import importlib.util
    script = Path(__file__).resolve().parents[1] / 'scripts' / 'evaluate_models.py'
    spec = importlib.util.spec_from_file_location('evaluate_models', script)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    report = module.build_evaluation(client)
    assert report['catalog_places'] == 3562
    assert set(report['phases']) == {'phase_2', 'phase_3', 'phase_4', 'phase_5'}

    rec = report['phases']['phase_2']['metrics']
    assert 0 < rec['interest_precision_at_3'] <= 1
    assert 0 <= rec['held_out_saved_precision_at_6'] <= 1
    assert rec['diversity_cap_compliance'] == 1.0
    assert rec['grounded_reason_rate'] == 1.0
    assert rec['cold_start_source_and_image_rate'] == 1.0

    search = report['phases']['phase_3']['metrics']
    assert search['name_query_recall_at_3'] == 1.0
    assert search['citation_correctness'] == 1.0
    assert search['unsupported_query_refusal_rate'] == 1.0
    assert search['explicit_onam_poonam_guardrail'] is True
    assert search['latency_p95_ms'] > 0

    itinerary = report['phases']['phase_4']['metrics']
    assert itinerary['mean_straight_line_distance_reduction'] > 0
    assert itinerary['invalid_plan_rate'] == 0.0
    assert itinerary['straight_line_caveat_rate'] == 1.0
    assert itinerary['user_edits_before_after'] == 'not_measurable'

    quality = report['phases']['phase_5']['metrics']
    assert quality['reviewed_coordinate_duplicate_recall'] == 1.0
    assert quality['coordinate_duplicate_false_positive_rate'] == 0.0
    assert quality['unreviewed_duplicate_coordinate_groups'] == 0
    assert quality['records_improved'] == 'not_measurable'


def test_itinerary_optimizer_api_builds_grounded_day_plan(client):
    response = client.get('/api/itinerary/optimize?slugs=amber-fort,jantar-mantar,taj-mahal,hawa-mahal&days=2')
    assert response.status_code == 200
    data = response.json()
    assert data['day_count'] == 2
    assert data['stop_count'] == 4
    assert data['total_distance_km'] >= 0
    assert data['method'].startswith('Balanced geographic clustering')
    assert 'straight-line' in data['warnings'][-1].lower()
    slugs = [stop['slug'] for day in data['days'] for stop in day['stops']]
    assert sorted(slugs) == ['amber-fort', 'hawa-mahal', 'jantar-mantar', 'taj-mahal']
    assert all(day['distance_km'] >= 0 for day in data['days'])
    assert all(isinstance(day['categories'], list) for day in data['days'])


def test_itinerary_optimizer_api_rejects_small_input(client):
    response = client.get('/api/itinerary/optimize?slugs=amber-fort&days=1')
    assert response.status_code == 200
    assert 'error' in response.json()


def test_canonical_data_and_seeded_catalogue_validate(tmp_path):
    errors, warnings = validate_all_state_data()
    assert errors == []
    assert not [warning for warning in warnings if 'duplicated coordinates' in warning]
    assert not [warning for warning in warnings if 'missing place address' in warning]
    path = tmp_path / 'quality.sqlite3'
    create_app(path)
    with sqlite3.connect(path) as db:
        db.row_factory = sqlite3.Row
        errors, warnings = validate_database(db)
    assert errors == []
    assert not [warning for warning in warnings if 'duplicated coordinates' in warning]
    assert not [warning for warning in warnings if 'missing place address' in warning]
    report = import_report()
    assert report['errors'] == []
    state_slugs = {s['slug']: s for s in report['states']}
    assert 'odisha' in state_slugs
    assert state_slugs['odisha']['place_count'] == 147
    assert 'andhra-pradesh' in state_slugs
    assert state_slugs['andhra-pradesh']['place_count'] == 69


def test_every_state_and_union_territory_route_is_clean(client):
    for region in client.get('/api/states').json() + client.get('/api/union-territories').json():
        response = client.get(f"/api/states/{region['slug']}")
        assert response.status_code == 200
        data = response.json()
        assert data['name'] and data['description']
        assert data['districts']
        assert re.search(r'(?:\u2013.){3,}', response.text) is None
        assert all(district['name'] and district['description'] for district in data['districts'])
        assert all(
            place['name'] and place['description'] and place['source_url'].startswith('https://')
            and place['image_url'].startswith('/assets/places/')
            for place in data['places']
        )


def test_website_and_health(client):
    homepage = client.get('/').text
    assert 'india' in homepage
    assert '<title>India Explorer — Discover somewhere new</title>' in homepage
    assert '28' in homepage and '792' in homepage
    assert 'Featured destinations' in homepage
    assert 'href="/explore"' in homepage
    assert 'href="/state/' in homepage
    assert 'Find your region.' in homepage
    assert client.get('/app.js').status_code == 200
    assert client.get('/style.css').status_code == 200
    assert client.get('/assets/state-cover.svg').status_code == 200
    assert client.get('/assets/states/odisha.jpg').status_code == 200
    assert client.get('/assets/states/haryana.jpg').status_code == 200
    assert client.get('/assets/states/uttar-pradesh.jpg').status_code == 200
    assert client.get('/healthz').json() == {'status': 'ok', 'places': 3568}
    assert distance({'latitude': 0, 'longitude': 0}, {'latitude': 0, 'longitude': 0}) == 0


def test_server_rendered_routes_are_crawlable(client):
    explore = client.get('/explore').text
    assert 'Find your next destination.' in explore
    assert 'class="art"' in explore
    assert 'explore-load-more' in explore
    assert 'Alappuzha Backwaters' in client.get('/explore?q=Alappuzha').text
    kerala_page = client.get('/state/kerala').text
    assert 'Kerala' in kerala_page
    assert 'state-marquee-wrap' in kerala_page
    assert 'state-marquee-item' in kerala_page
    assert 'aria-hidden="true" tabindex="-1"' in kerala_page
    assert 'back-to-top' in explore
    assert 'footer-links' in explore
    assert 'brand-emblem' in explore
    assert 'Alappuzha' in client.get('/district/alappuzha').text
    assert 'Alappuzha Beach' in client.get('/place/alappuzha-beach').text
    tirumala_page = client.get('/place/tirumala-venkateswara-temple').text
    assert 'place-gallery' in tirumala_page
    assert 'Photo 1 of 3' in tirumala_page
    assert 'Festival calendar' in client.get('/month/8').text
    assert 'Festivals in August' in client.get('/month/8').text
    assert 'Typically in August' in client.get('/district/alappuzha').text
    assert 'Not yet documented' in client.get('/place/alappuzha-beach').text
    assert 'Saved places' in client.get('/saved').text
    area = client.get('/area').text
    assert 'Choose a state' in area
    assert 'Kerala' in area and 'Puducherry' in area
    assert '<link rel="canonical" href="https://traveling-ketch.vercel.app/explore">' in explore
    sitemap = client.get('/sitemap.xml')
    assert sitemap.status_code == 200
    assert '/state/kerala' in sitemap.text
    assert '/circuits' in sitemap.text
    assert 'Sitemap:' in client.get('/robots.txt').text
    assert 'data-server-rendered="true"' in explore
    festivals_page = client.get('/festivals').text
    assert 'Celebrations across India' in festivals_page
    assert 'month-selector-tabs' in festivals_page
    circuits_page = client.get('/circuits').text
    assert 'Curated travel trails' in circuits_page
    assert 'The Golden Triangle' in circuits_page
    assert 'data-picture-slideshow="true"' in circuits_page
    assert 'data-href="/place/qutub-minar"' in circuits_page
    assert 'data-href="/place/taj-mahal"' in circuits_page
    gt_page = client.get('/circuit/golden-triangle').text
    assert 'Stop 1' in gt_page
    assert 'Qutb Minar' in gt_page
    assert 'Taj Mahal' in gt_page
    assert 'Amber Fort' in gt_page
    assert gt_page.count('data-picture-slide="true"') == 6
    assert gt_page.count('data-picture-slide-dot="true"') == 36
    for stop_slug in ('qutub-minar', 'humayuns-tomb', 'red-fort-delhi',
                      'taj-mahal', 'amber-fort', 'jantar-mantar'):
        assert f'data-href="/place/{stop_slug}"' in gt_page
    kashmir_page = client.get('/circuit/paradise-kashmir-trail').text
    assert 'Dal Lake' in kashmir_page
    assert 'Gulmarg' in kashmir_page
    island_page = client.get('/circuit/tropical-island-corals').text
    assert 'Cellular Jail' in island_page
    assert 'Radhanagar Beach' in island_page
    puducherry_page = client.get('/circuit/french-coastal-puducherry').text
    assert 'White Town' in puducherry_page
    assert 'Paradise Beach' in puducherry_page
    chd_page = client.get('/circuit/chandigarh-modernist-trail').text
    assert 'Le Corbusier' in chd_page
    assert 'Nek Chand' in chd_page
    odisha_trail = client.get('/circuit/tribal-odisha-waterfalls').text
    assert 'Deomali' in odisha_trail
    assert 'Duduma' in odisha_trail


def test_trail_slideshows_are_wired_for_client_routes():
    app_js = (ASSETS / 'app.js').read_text(encoding='utf-8')
    assert 'function circuitSlides(c)' in app_js
    assert 'function initPictureSlideshows' in app_js
    assert 'stopPictureSlideshows(root)' in app_js
    assert 'initPictureSlideshows(root)' in app_js
    assert 'function charDhamShrinesHtml(c)' in app_js
    assert 'f.date_label' in app_js
    assert 'Official tourism reference' not in app_js
    assert 'Getting there:' in app_js
    assert 'Different region — verify this leg' in app_js
    assert 'Times exclude travel; distances are straight-line estimates' in app_js
    assert "(ordered[i].state || '') === state" in app_js
    css = (ASSETS / 'style.css').read_text(encoding='utf-8')
    assert '.circuit-art .hero-art-place-link' in css
    assert '.circuit-visual .hero-art-place-link' in css
    assert 'touch-action: manipulation' in css
    assert '.char-dham-list' in css


def test_traveler_profile_shell_is_present_on_every_page(client):
    for path in ('/', '/explore', '/saved', '/festivals', '/no-such-page'):
        html = client.get(path).text
        assert 'id="profile-toggle"' in html, path
        assert 'aria-controls="profile-drawer"' in html, path
        assert 'id="profile-drawer"' in html, path
        assert 'id="profile-form"' in html, path
        assert 'Saved on this device' in html, path
    home = client.get('/').text
    assert 'No account needed' in home
    assert 'aria-expanded="false"' in home


def test_profile_upgrades_have_shells_and_accessible_drawer(client):
    home = client.get('/').text
    # Personalised row the client fills from /api/places once interests exist.
    assert 'id="personalised-section"' in home
    assert 'id="personalised-cards"' in home
    assert 'id="personalised-heading"' in home
    # Avatar picker: presets plus an upload that is downscaled in the browser.
    assert 'id="profile-avatar-options"' in home
    assert 'id="profile-avatar-upload"' in home
    assert 'accept="image/*"' in home
    # Collections with a create form and list.
    assert 'id="collection-form"' in home
    assert 'id="collection-name"' in home
    assert 'id="profile-collection-list"' in home
    # Drawer behaves like a modal dialog and can receive focus itself.
    assert 'role="dialog" aria-modal="true"' in home
    assert 'id="profile-drawer"' in home and 'tabindex="-1"' in home


def test_hidden_interactive_containers_are_inert(client):
    home = client.get('/').text
    assert re.search(r'<div class="hero-slide[^"]*"[^>]*aria-hidden="true"[^>]*\binert\b', home)
    assert re.search(r'id="profile-drawer"[^>]*aria-hidden="true"[^>]*\binert\b', home)
    assert re.search(r'id="spotlight-overlay"[^>]*aria-hidden="true"[^>]*\binert\b', home)
    assert re.search(r'id="theme-toggle"[^>]*aria-label="Light theme"', home)

    kerala_page = client.get('/state/kerala').text
    assert re.search(r'class="state-marquee-item"[^>]*aria-hidden="true"[^>]*\binert\b', kerala_page)

    app_js = (ASSETS / 'app.js').read_text(encoding='utf-8')
    assert 's.inert = i !== current' in app_js
    assert 'drawer.inert = !open' in app_js
    assert 'overlay.inert = false' in app_js
    assert 'overlay.inert = true' in app_js
    assert "navTheme.setAttribute('aria-label', dark ? 'Light theme' : 'Dark theme')" in app_js


def test_saved_page_accepts_shared_collection_query(client):
    response = client.get('/saved?places=alappuzha-beach,taj-mahal&name=Kerala%20and%20Agra')
    assert response.status_code == 200
    assert 'id="profile-drawer"' in response.text
    assert 'noindex' in response.text


def test_nagaland_directory_lists_all_17_districts(client):
    expected = {
        'Chumoukedima', 'Dimapur', 'Kiphire', 'Kohima', 'Longleng', 'Meluri',
        'Mokokchung', 'Mon', 'Niuland', 'Noklak', 'Peren', 'Phek', 'Shamator',
        'Tseminyu', 'Tuensang', 'Wokha', 'Zunheboto',
    }
    nagaland = client.get('/api/states/nagaland').json()
    names = {district['name'] for district in nagaland['districts']}
    assert names == expected
    assert len(nagaland['districts']) == 17
    state_page = client.get('/state/nagaland').text
    assert '17' in state_page
    assert 'Meluri' in state_page
    meluri = client.get('/district/meluri')
    assert meluri.status_code == 200
    assert 'Meluri' in meluri.text


def test_nagaland_festival_calendar(client):
    festivals = {festival['name']: festival for festival in client.get('/api/festivals').json()}
    expected_months = {
        'Sekrenyi': 2, 'Tsükhenyie': 4, 'Moatsü': 5, 'Tuluni': 7,
        'Mungmung': 9, 'Tsokum': 10, 'Yemshe': 10, 'Ngada': 11, 'Hornbill Festival': 12,
    }
    for name, month in expected_months.items():
        assert name in festivals, name
        assert month in festivals[name]['months'], name
    sekrenyi = festivals['Sekrenyi']
    assert any(d['slug'] == 'kohima' for d in sekrenyi['districts'])
    yemshe = festivals['Yemshe']
    assert any(d['slug'] == 'meluri' for d in yemshe['districts'])
    october = {f['name'] for f in client.get('/api/festivals?month=10').json()}
    assert {'Yemshe', 'Tsokum', 'Tsonglaknyi'}.issubset(october)
    haryana_festivals = [
        f for f in festivals.values()
        if any(d['state_slug'] == 'haryana' for d in f['districts'])
    ]
    assert len(haryana_festivals) == 21
    assert any(d['slug'] == 'yamunanagar'
               for d in festivals['Chhath Puja (Haryana)']['districts'])
    assert {d['slug'] for d in festivals['Siang Rush']['districts']} >= {'east-siang', 'siang'}
    assert any(d['slug'] == 'west-garo-hills'
               for d in festivals['Wangala']['districts'])
    assert 'Surajkund International Crafts Mela' in festivals
    assert 'Kurukshetra Mahotsav and Gita Jayanti' in festivals
    bihar_festivals = [
        f for f in festivals.values()
        if any(d['state_slug'] == 'bihar' for d in f['districts'])
    ]
    assert len(bihar_festivals) == 10
    assert 'Chhath Puja (Bihar)' in festivals
    assert 'Mahabodhi Temple' not in festivals
    assam_festivals = [
        f for f in festivals.values()
        if any(d['state_slug'] == 'assam' for d in f['districts'])
    ]
    assert len(assam_festivals) == 10
    assert 'Rongali Bihu' in festivals
    assert 'Ambubachi Mela' in festivals
    maharashtra_festivals = [
        f for f in festivals.values()
        if any(d['state_slug'] == 'maharashtra' for d in f['districts'])
    ]
    assert len(maharashtra_festivals) == 13
    assert 'Ganesh Chaturthi (Maharashtra)' in festivals
    assert 'Gudi Padwa' in festivals
    kerala_festivals = [
        f for f in festivals.values()
        if any(d['state_slug'] == 'kerala' for d in f['districts'])
    ]
    assert len(kerala_festivals) == 12
    assert 'Onam' in festivals
    assert 'Thrissur Pooram' in festivals
    kerala_festivals = [
        f for f in festivals.values()
        if any(d['state_slug'] == 'kerala' for d in f['districts'])
    ]
    assert len(kerala_festivals) == 12
    assert 'Onam' in festivals
    assert 'Thrissur Pooram' in festivals
    nagaland_festivals = [
        f for f in festivals.values()
        if any(d['state_slug'] == 'nagaland' for d in f['districts'])
    ]
    assert len(nagaland_festivals) == 22
    dnh_festivals = [
        f['name'] for f in festivals.values()
        if any(d['state_slug'] == 'dadra-and-nagar-haveli-and-daman-and-diu' for d in f['districts'])
    ]
    assert len(dnh_festivals) == 7
    assert {
        'Festa De Diu', 'Nariyal Poornima', 'Christmas in Daman',
        'Makar Sankranti Kite Festival, Silvassa', 'Tarpa Dance Festival',
        'DNH & DD Monsoon Festival', 'National Tribal Art & Food Festival',
    }.issubset(dnh_festivals)


def test_puducherry_uses_only_verified_official_destination_records(client):
    places = client.get('/api/states/puducherry').json()['places']
    assert len(places) == 44
    assert all(place['entry_fee'] == UNKNOWN_ENTRY_FEE for place in places)
    assert all(place['source_url'].startswith('https://') for place in places)
    sources = json.loads((ASSETS / 'assets' / 'places' / 'sources.json').read_text(encoding='utf-8'))
    official_domains = (
        'pondicherrytourism.co.in', 'pdymun.in', 'incredibleindia.gov.in'
    )
    assert_asset_exists('/assets/places/white-town-pondicherry.jpg')
    for place in places:
        src = sources[place['slug']]
        assert src['file'] == f"{place['slug']}.jpg"
        assert any(domain in src['source_page'] for domain in official_domains), place['slug']
        assert src['download_url'].startswith('https://'), place['slug']
        assert 'commons.wikimedia.org' not in src['source_page'], place['slug']
        assert not any(
            phrase in src['note'].lower()
            for phrase in ('reference', 'lead image', 'best available', 'matched to the landmark', 'not available')
        ), place['slug']
        assert_asset_exists(place['image_url'])
    assert sources['white-town-pondicherry']['source_page'] == (
        'https://www.incredibleindia.gov.in/en/puducherry/puducherry/the-french-quarter'
    )
    assert sources['white-town-pondicherry']['download_url'].startswith('https://s7ap1.scene7.com/is/image/incredibleindia/')


def test_odisha_uses_only_verified_official_destination_records(client):
    places = client.get('/api/states/odisha').json()['places']
    assert len(places) == 147
    assert all(
        p['verification_status'] == 'verified' and p['last_verified_at'] == '2026-11-27'
        for p in places
    )
    sources = json.loads((ASSETS / 'assets' / 'places' / 'sources.json').read_text(encoding='utf-8'))
    official_domains = ('odishatourism.gov.in', 'incredibleindia.gov.in')
    for place in places:
        src = sources[place['slug']]
        assert src['file'] == f"{place['slug']}.jpg"
        assert any(domain in src['source_page'] for domain in official_domains), place['slug']
        assert src['download_url'].startswith('https://'), place['slug']
        assert src['content_type'].startswith('image/'), place['slug']
        assert 'placeholder-attr-hero' not in src['download_url'], place['slug']
        assert 'commons.wikimedia.org' not in src['source_page'], place['slug']
        assert not any(
            phrase in src['note'].lower()
            for phrase in ('reference', 'lead image', 'best available', 'matched to the landmark', 'not available')
        ), place['slug']
        assert_asset_exists(place['image_url'])

    state_sources = json.loads((ASSETS / 'assets' / 'states' / 'sources.json').read_text(encoding='utf-8'))
    cover = state_sources['odisha.jpg']
    assert 'sri-jagannath-temple' in cover['source_page']
    assert 'jagannath' in cover['download_url']
    assert cover['content_type'].startswith('image/')
    assert_asset_exists('/assets/states/odisha.jpg')


def test_dwarka_and_jagannath_descriptions_are_clean_and_detailed(client):
    dwarka = client.get('/api/places/dwarkadhish-temple').json()
    assert 'class=' not in dwarka['description']
    assert '<!--' not in dwarka['description']
    assert '2,500 years' in dwarka['description']
    assert 'Vajranabh' in dwarka['description']
    assert '43 m' in dwarka['description']
    assert 'Char Dham' in dwarka['description']
    assert '<!--' not in dwarka['how_to_reach']

    jagannath = client.get('/api/places/puri-jagannath-temple').json()
    for phrase in ('12th century', 'Balabhadra', 'Subhadra', 'Rath Yatra',
                   'Gundicha Temple', 'Char Dham', 'Vishnu'):
        assert phrase in jagannath['description']


def test_legacy_html_is_stripped_from_imported_place_text(client):
    assert normalize_text('class="tab-pane active animated fadeInUpShort" data-id="1">\n\nAalloa Hills Resort.').startswith('Aalloa Hills Resort.')
    assert '<!--' not in normalize_text('By Road\nAhmedabad is 45 km away.\n\n<!-- Start')
    assert normalize_text('">\n\n<a class="scrollLink" href="#whereToStay" title="') == ''
    assert normalize_text('imated fadeInUpShort" data-id="1">\n\nAbout Place: Somnath Temple.').startswith('About Place:')
    assert normalize_text('India´s &#215; &#8230;\ufeff\u00ad') == "India's × …"

    for slug in ('aalloa-hills-resort', 'champaner-pavagadh', 'dwarkadhish-temple',
                 'rukmini-temple', 'meenakshi-temple', 'somnath-temple'):
        place = client.get('/api/places/' + slug).json()
        for field in ('description', 'how_to_reach', 'practical_notes'):
            text = place[field]
            assert '<' not in text and '>' not in text, (slug, field)
            assert '<!--' not in text, (slug, field)
            assert not text.startswith('class='), (slug, field)
            assert 'data-id=' not in text, (slug, field)

    meenakshi = client.get('/api/places/meenakshi-temple').json()
    assert meenakshi['description'].endswith('It was a nominee for the "New Seven Wonders of The World".')
    assert '11 km' in meenakshi['how_to_reach']
    palace = client.get('/api/places/thirumalai-nayak-palace').json()
    assert palace['description'].endswith("It's thought that the king hired an Italian architect to create the palace's design.")


def test_no_generic_seasonal_recommendation_is_published(client):
    places = client.get('/api/places').json()
    forbidden = {1, 2, 10, 11, 12}
    assert all(set(place['best_months']) != forbidden for place in places)
    assert client.get('/api/places/alappuzha-beach').json()['best_months'] == []

    page = client.get('/place/alappuzha-beach').text
    assert 'Not yet documented' in page
    assert 'January, February, October, November, December' not in page
    assert 'Peak Season' not in page


def test_place_catalogue_is_unique_and_canonically_parented(client):
    places = client.get('/api/places').json()
    districts = client.get('/api/districts').json()
    assert len(places) == 3568
    assert len(districts) == 792
    assert len({p['slug'] for p in places}) == len(places)
    assert len({p['id'] for p in places}) == len(places)
    district_ids = {d['id'] for d in districts}
    assert {p['district_id'] for p in places} <= district_ids


def test_best_months_are_not_published_without_sources(client):
    places = client.get('/api/places').json()
    assert all(p['best_months'] == [] for p in places)
    for month in (1, 6, 12):
        assert client.get(f'/api/places?month={month}').json() == []


def test_legacy_district_slugs_redirect_to_canonical_entries(client):
    aliases = {
        'puducherry-district': 'puducherry',
        'chandigarh-district': 'chandigarh',
        'lakshadweep-district': 'lakshadweep',
    }
    for legacy, target in aliases.items():
        response = client.get(f'/district/{legacy}', follow_redirects=False)
        assert response.status_code == 301, legacy
        assert response.headers['location'] == f'/district/{target}'
        assert client.get(f'/district/{target}').status_code == 200
    slugs = {d['slug'] for d in client.get('/api/districts').json()}
    assert set(aliases.values()) <= slugs
    assert not (set(aliases) & slugs)


UNSOURCED_PLACE_CLAIM = re.compile(
    r'₹|\bRs\.?\s*\d|\b\d{1,2}(?:[:.]\d{2})?\s*(?:AM|PM)\b'
    r'|\b(?:Last verified|Verified with|Verified by)\b',
    re.I,
)


def test_published_place_fields_do_not_assert_unsourced_claims(client):
    places = client.get('/api/places').json()
    assert all(place['entry_fee'] == UNKNOWN_ENTRY_FEE for place in places)
    for place in places:
        for field in ('practical_notes', 'how_to_reach'):
            text = place[field] or ''
            assert not UNSOURCED_PLACE_CLAIM.search(text), (place['slug'], field)
        assert place['practical_notes'].strip(), place['slug']


def test_homepage_and_explore_use_the_same_place_count(client):
    places = client.get('/api/places').json()
    count = len(places)
    assert client.get('/healthz').json()['places'] == count
    explore = client.get('/explore').text
    # Explore intentionally hides legacy duplicate alias records from the grid/map
    # (Option A: URLs/count remain stable; canonical_only=true for listing UI).
    assert '<strong>3562</strong> detailed places found' in explore
    assert count == 3568
    homepage = client.get('/').text
    assert f'{count} detailed places' in homepage


def test_arunachal_state_page_labels_area_records_and_cleans_addresses(client):
    arunachal = client.get('/api/states/arunachal-pradesh').json()
    assert len(arunachal['districts']) == 28
    assert len(arunachal['places']) == 97
    assert client.get('/api/places/golden-pagoda-namsai').json()['address'] == 'Golden Pagoda, Namsai, Arunachal Pradesh'
    assert client.get('/api/places/namsai').json()['address'] == 'Namsai, Arunachal Pradesh'
    assert app_module.collapse_address_repeats('A, A, B') == 'A, B'

    page = client.get('/state/arunachal-pradesh').text
    assert '<strong>28</strong> administrative districts' in page
    assert '<strong>97</strong> curated attractions' in page
    assert len(re.findall(r'<a href="/district/', page)) == 28
    assert page.count('<article class="card place-card"') == 97
    assert 'Namsai, Namsai' not in page
    assert '📍 Golden Pagoda, Namsai, Arunachal Pradesh' in page
    assert '📍 Namsai, Arunachal Pradesh' in page
    assert 'Town / locality' in page
    assert 'Towns & localities' in page
    assert 'Locality / area' in page
    assert 'Hill station' in page


def test_placeholder_addresses_display_verified_district_and_state(client):
    achabal = client.get('/api/places/achabal-gardens').json()
    assert achabal['address'].startswith('Check locally')
    page = client.get('/place/achabal-gardens').text
    assert 'Location / Address</h2><p>📍 Anantnag, Jammu and Kashmir</p>' in page
    assert '📍 Check locally' not in page

    ladakh = client.get('/place/pangong-tso').text
    assert '📍 Check locally' not in ladakh


def test_andhra_pradesh_places_use_district_names_from_their_own_addresses(client):
    expected = {
        'talakona-waterfalls': 'Tirupati',
        'raghavendra-swamy-matha-mantralayam': 'Kurnool',
        'ahobilam-nava-narasimha-temples': 'Nandyal',
        'ramakrishna-beach': 'Visakhapatnam',
        'prasanthi-nilayam-puttaparthi': 'Sri Sathya Sai',
        'prakasam-barrage': 'Ntr',
        'lambasingi-hill-station': 'Alluri Sitharama Raju',
        'ubbalamadugu-waterfalls': 'Sri Potti Sriramulu Nellore',
    }
    for slug, district in expected.items():
        assert client.get('/api/places/' + slug).json()['district'] == district


def test_cross_state_deogarh_entries_are_kept_separate(client):
    up = client.get('/api/places/deogarh').json()
    chhattisgarh = client.get('/api/places/deogarh-surajpur').json()
    assert up['state'] == 'Uttar Pradesh'
    assert up['district'] == 'Lalitpur'
    assert chhattisgarh['state'] == 'Chhattisgarh'
    assert chhattisgarh['district'] == 'Surajpur'

    sources = json.loads((ASSETS / 'assets' / 'places' / 'sources.json').read_text(encoding='utf-8'))
    source = sources['deogarh-surajpur']
    assert source['content_type'].startswith('image/')
    assert source['source_page'] == 'https://surajpur.nic.in/en/gallery/mahamaya-temple/'
    assert source['download_url'].startswith('https://cdn.s3waas.gov.in/')
    assert source['sha256_download'] == source['sha256_local']
    assert_asset_exists(chhattisgarh['image_url'])


def test_lakshadweep_uses_only_verified_official_destination_records(client):
    places = client.get('/api/states/lakshadweep').json()['places']
    assert len(places) == 10
    assert all(
        p['verification_status'] == 'verified' and p['last_verified_at'] == '2026-11-27'
        for p in places
    )
    sources = json.loads((ASSETS / 'assets' / 'places' / 'sources.json').read_text(encoding='utf-8'))
    official_domains = ('lakshadweep.gov.in', 'incredibleindia.gov.in')
    for place in places:
        src = sources[place['slug']]
        assert src['file'] == f"{place['slug']}.jpg"
        assert any(domain in src['source_page'] for domain in official_domains), place['slug']
        assert src['download_url'].startswith('https://'), place['slug']
        assert src['content_type'].startswith('image/'), place['slug']
        assert 'placeholder-attr-hero' not in src['download_url'], place['slug']
        assert 'commons.wikimedia.org' not in src['source_page'], place['slug']
        assert not any(
            phrase in src['note'].lower()
            for phrase in ('reference', 'lead image', 'best available', 'matched to the landmark', 'not available')
        ), place['slug']
        assert_asset_exists(place['image_url'])

    state_sources = json.loads((ASSETS / 'assets' / 'states' / 'sources.json').read_text(encoding='utf-8'))
    cover = state_sources['lakshadweep.jpg']
    assert cover['source_page'] == 'https://www.incredibleindia.gov.in/en/lakshadweep'
    assert 'coral-reefs-kavaratti' in cover['download_url']
    assert cover['content_type'].startswith('image/')
    assert_asset_exists('/assets/states/lakshadweep.jpg')


def test_tamil_nadu_exact_provenance_audit_is_recorded(client):
    places = client.get('/api/states/tamil-nadu').json()['places']
    assert len(places) == 120
    assert all(
        p['verification_status'] == 'verified' and p['last_verified_at'] == '2026-11-27'
        for p in places
    )
    sources = json.loads((ASSETS / 'assets' / 'places' / 'sources.json').read_text(encoding='utf-8'))
    for place in places:
        src = sources[place['slug']]
        assert src['source_page'] == place['source_url'], place['slug']
        assert src['download_url'].startswith('https://'), place['slug']
        assert src['content_type'].startswith('image/'), place['slug']
        assert src['verified_at'] == '2026-11-27', place['slug']
        assert len(src['sha256_download']) == 64, place['slug']
        assert len(src['sha256_local']) == 64, place['slug']
        assert_asset_exists(place['image_url'])


def test_andaman_exact_provenance_subset_is_recorded(client):
    places = client.get('/api/states/andaman-and-nicobar-islands').json()['places']
    assert len(places) == 60
    overlay = json.loads((ASSETS.parent / 'data' / 'verified-places.json').read_text(encoding='utf-8'))
    exact = [p for p in places if p['slug'] in overlay]
    assert len(exact) == 53
    assert all(
        p['verification_status'] == 'verified' and p['last_verified_at'] == '2026-11-27'
        for p in exact
    )
    reviewed = [p for p in places if p['verification_status'] == 'verified']
    assert len(reviewed) == 60
    by_slug = {p['slug']: p for p in places}
    assert by_slug['little-andaman-island']['verification_status'] == 'verified'
    assert by_slug['little-andaman-island']['last_verified_at'] == '2026-12-21'
    assert 'Veer Savarkar International Airport' in by_slug['little-andaman-island']['how_to_reach']

    sample = by_slug['austin-creek-limestone-formation']
    assert sample['verification_status'] == 'verified'
    assert sample['last_verified_at'] == '2026-11-27'
    sources = json.loads((ASSETS / 'assets' / 'places' / 'sources.json').read_text(encoding='utf-8'))
    src = sources[sample['slug']]
    assert sample['source_url'] == src['source_page']
    assert src['download_url'].startswith('https://')
    assert src['content_type'].startswith('image/')
    assert src['verified_at'] == '2026-11-27'
    assert len(src['sha256_download']) == 64
    assert len(src['sha256_local']) == 64
    assert_asset_exists(sample['image_url'])


def test_verification_overlay_changes_deployment_database_version():
    overlay = ASSETS.parent / 'data' / 'verified-places.json'
    assert overlay.exists()
    entries = json.loads(overlay.read_text(encoding='utf-8'))
    assert entries, 'expected at least one source-verified place'
    for slug, meta in entries.items():
        assert meta['verification_status'] == 'verified', slug
        assert meta['last_verified_at'], slug
        assert meta['source_url'].startswith('https://'), slug
    assert overlay.read_bytes() in dataset_version_bytes()


def test_dynamic_content_is_never_cached():
    config = json.loads((ASSETS.parent / 'vercel.json').read_text(encoding='utf-8'))
    dynamic = next(rule for rule in config['headers'] if rule['source'] == '/(.*)')
    headers = {h['key'].lower(): h['value'].lower() for h in dynamic['headers']}
    assert 'no-store' in headers['cache-control']
    assert 'must-revalidate' in headers['cache-control']
    assert headers['pragma'] == 'no-cache'
    assert headers['expires'] == '0'
    security = {h['key'].lower(): h['value'].lower() for h in dynamic['headers']}
    assert 'geolocation=(self)' in security['permissions-policy']
    assets = next(rule for rule in config['headers'] if rule['source'] == '/assets/(.*)')
    asset_headers = {h['key'].lower(): h['value'].lower() for h in assets['headers']}
    assert 'immutable' in asset_headers['cache-control']
    versioned = next(rule for rule in config['headers'] if rule['source'] == '/(style\\.css|app\\.js)')
    versioned_headers = {h['key'].lower(): h['value'].lower() for h in versioned['headers']}
    assert 'immutable' in versioned_headers['cache-control']
    vendor = next(rule for rule in config['headers'] if rule['source'] == '/vendor/leaflet/(.*)')
    vendor_headers = {h['key'].lower(): h['value'].lower() for h in vendor['headers']}
    assert 'immutable' in vendor_headers['cache-control']
    csp = security['content-security-policy']
    assert "script-src 'self'" in csp
    assert "'unsafe-inline'" not in csp.split('script-src')[1].split(';')[0]
    assert 'unpkg.com' not in csp


def test_self_hosted_leaflet_and_no_inline_handlers(client):
    vendor = ASSETS / 'vendor' / 'leaflet'
    for name in ('leaflet.css', 'leaflet.js', 'MarkerCluster.css',
                 'MarkerCluster.Default.css', 'leaflet.markercluster.js'):
        assert (vendor / name).is_file(), name
    for name in ('marker-icon.png', 'marker-icon-2x.png', 'marker-shadow.png',
                 'layers.png', 'layers-2x.png'):
        assert (vendor / 'images' / name).is_file(), name
    page = client.get('/explore?view=map').text
    assert '/vendor/leaflet/leaflet.js' in page
    assert '/vendor/leaflet/leaflet.markercluster.js' in page
    assert 'unpkg.com' not in page
    script = (ASSETS / 'app.js').read_text(encoding='utf-8')
    assert 'https://unpkg.com' not in script
    assert '/vendor/leaflet/leaflet.js' in script
    assert not re.search(r'\son(?:click|error|load)=', script)
    assert 'data-fallback-src=' in script
    assert 'data-remove-on-error=' in script
    assert 'data-print=' in script


def test_leaflet_loaded_only_on_map_pages(client):
    home = client.get('/').text
    assert 'leaflet.js' not in home
    assert 'MarkerCluster.css' not in home
    for path in ('/explore', '/saved', '/circuit/bastar-waterfalls-and-heritage'):
        page = client.get(path).text
        assert 'leaflet.js' in page, path


def test_responsive_images_are_additive(client):
    home = client.get('/').text
    assert '<picture><source type="image/webp" srcset=' in home
    assert 'sizes=' in home
    assert 'width="' in home and 'height="' in home
    assert 'fetchpriority="high"' in home
    assert 'src="/assets/places/amber-fort.jpg"' in home
    assert 'image-set(' in home and 'puri-jagannath-temple-960.webp' in home
    place = client.get('/place/puri-jagannath-temple').text
    assert '<picture><source type="image/webp" srcset=' in place
    assert 'src="/assets/places/puri-jagannath-temple.jpg"' in place


def test_editorial_status(client):
    assert client.get('/api/editorial-status').json() == {
        'detailed_places': 3568,
        'reviewed_places': 961,
        'unreviewed_places': 2607,
        'confirmed_festival_dates': 23,
    }


def test_duplicate_place_aliases_are_canonicalized_without_breaking_urls(client):
    canonical = client.get('/api/places/garampani-wildlife-sanctuary').json()
    alias = client.get('/api/places/garampani-wildlife-sanctuary-karbi').json()
    assert canonical['is_canonical'] == 1
    assert alias['is_canonical'] == 0
    assert alias['canonical_slug'] == 'garampani-wildlife-sanctuary'
    assert alias['canonical']['slug'] == 'garampani-wildlife-sanctuary'

    alias_page = client.get('/place/garampani-wildlife-sanctuary-karbi')
    assert alias_page.status_code == 200
    assert 'Legacy duplicate listing' in alias_page.text
    assert 'href="/place/garampani-wildlife-sanctuary"' in alias_page.text
    assert '<link rel="canonical" href="https://traveling-ketch.vercel.app/place/garampani-wildlife-sanctuary">' in alias_page.text

    all_places = client.get('/api/places').json()
    canonical_only = client.get('/api/places?canonical_only=true').json()
    assert len(all_places) == 3568
    assert len(canonical_only) == 3562
    assert 'garampani-wildlife-sanctuary-karbi' not in {p['slug'] for p in canonical_only}


def test_insights_dashboard_uses_existing_directory_data(client):
    data = client.get('/api/insights').json()
    assert data['places'] == 3568
    assert data['districts'] == 792
    assert data['states'] == 28
    assert data['union_territories'] == 8
    assert data['festivals'] == 295
    assert data['circuits'] >= 20
    assert sum(data['accessibility'].values()) == 3568
    assert sum(item['places'] for item in data['category_mix']) == 3568
    assert len(data['top_regions']) == 10
    assert data['districts_with_places'] + data['districts_without_places'] == 792
    assert sum(item['festivals'] for item in data['festival_sources']) == 295

    page = client.get('/insights')
    assert page.status_code == 200
    assert 'The shape of the directory.' in page.text
    assert 'Top states by place count' in page.text
    assert 'Festival source mix' in page.text
    assert 'Documentation coverage' in page.text
    assert 'no accessibility claims are inferred' in page.text
    assert 'href="/insights"' in page.text
    assert '<link rel="canonical" href="https://traveling-ketch.vercel.app/insights">' in page.text


def test_recommendation_engine_is_explainable_and_grounded(client):
    data = client.get('/api/recommendations?interests=nature,heritage&limit=6').json()
    assert data['strategy'] == 'personalised'
    assert data['generated_from'] == 'stored directory fields'
    items = data['items']
    assert len(items) == 6
    assert len({item['slug'] for item in items}) == len(items)
    assert all(item['reason'] for item in items)
    assert all(item['reason'] == item['reasons'][0]['text'] for item in items)
    assert all(item['reasons'][0]['kind'] in ('interest', 'directory') for item in items)
    assert all(item['recommendation_score'] >= 0 for item in items)
    assert any(item['matched_interests'] for item in items)
    state_counts = {}
    category_counts = {}
    for item in items:
        state_counts[item['state']] = state_counts.get(item['state'], 0) + 1
        category_counts[item['category']] = category_counts.get(item['category'], 0) + 1
    assert max(state_counts.values()) <= 2
    assert max(category_counts.values()) <= 2

    cold = client.get('/api/recommendations?limit=3').json()
    assert cold['strategy'] == 'directory'
    assert len(cold['items']) == 3
    assert all(item['reasons'][0]['kind'] == 'directory' for item in cold['items'])

    saved = client.get('/api/recommendations?saved=puri-jagannath-temple&limit=6').json()
    assert saved['strategy'] == 'personalised'
    assert 'puri-jagannath-temple' not in {item['slug'] for item in saved['items']}
    assert any(item['reasons'][0]['kind'] == 'similar' for item in saved['items'])


def test_place_pages_show_similar_places(client):
    place = client.get('/api/places/puri-jagannath-temple').json()
    similar = place['similar']
    assert 1 <= len(similar) <= 6
    assert 'puri-jagannath-temple' not in {item['slug'] for item in similar}
    assert all(item['reason'] and 'similarity' in item for item in similar)

    detail = client.get('/place/puri-jagannath-temple').text
    assert 'Similar places' in detail
    assert 'never paid placement' in detail
    assert 'card-reason' in detail


def test_semantic_search_returns_grounded_citations(client):
    data = client.get('/api/search?q=Taj%20Mahal').json()
    assert data['mode'] == 'semantic'
    assert data['generated_from'] == 'stored directory fields'
    assert data['tokens'] == ['taj', 'mahal']
    assert data['total'] >= len(data['results']) >= 1
    assert data['facets'].get('place', 0) >= 1
    assert data['results'][0]['slug'] == 'taj-mahal'
    assert data['results'][0]['url'] == '/place/taj-mahal'

    answer = data['answer']
    assert answer is not None
    assert 'Taj Mahal' in answer['text']
    assert answer['citations'][0] == {
        'label': 'Destination: Taj Mahal, Agra',
        'url': '/place/taj-mahal',
        'external': False,
    }
    assert any(item['external'] for item in answer['citations'])
    assert all(item['url'].startswith('http') for item in answer['citations'] if item['external'])

    for item in data['results']:
        assert item['name'] and item['snippet'] and item['url'].startswith('/')
        assert item['score'] > 0
        assert item['matched_terms']
        assert item['source_url'] == '' or item['source_url'].startswith('http')

    limited = client.get('/api/search?q=Puri&limit=3').json()
    assert len(limited['results']) == 3
    assert limited['total'] > 3

    places_only = client.get('/api/search?q=Puri&kind=place').json()
    assert places_only['results']
    assert {item['kind'] for item in places_only['results']} == {'place'}
    assert set(places_only['facets']) == {'place'}


def test_semantic_search_covers_districts_festivals_and_trails(client):
    puri = client.get('/api/search?q=Puri&kind=district').json()
    assert puri['results'][0]['name'] == 'Puri'
    assert puri['results'][0]['url'] == '/district/puri'

    onam = client.get('/api/search?q=Onam').json()
    assert onam['results'][0]['kind'] == 'festival'
    assert onam['results'][0]['name'] == 'Onam'
    assert onam['results'][0]['months'] == [8, 9]
    assert 'recorded in August' in onam['answer']['text']
    assert all('Poonam' not in item['name'] for item in onam['results'])

    trail = client.get('/api/search?q=Char%20Dham').json()
    assert trail['results'][0]['kind'] == 'circuit'
    assert trail['results'][0]['url'] == '/circuit/char-dham'
    assert 'with 4 stops' in trail['answer']['text']


def test_semantic_search_never_invents_a_fallback(client):
    empty = client.get('/api/search?q=').json()
    assert empty['results'] == []
    assert empty['answer'] is None
    assert empty['total'] == 0
    assert empty['facets'] == {}

    missing = client.get('/api/search?q=qqqzzzxxx').json()
    assert missing['results'] == []
    assert missing['answer'] is None
    assert missing['total'] == 0


def test_search_page_is_server_rendered_and_cited(client):
    landing = client.get('/search')
    assert landing.status_code == 200
    assert 'Ask the directory.' in landing.text
    assert 'Grounded, not generated.' in landing.text
    assert 'Beaches in Goa' in landing.text
    assert 'href="/search?q=beaches+in+Goa"' in landing.text

    home = client.get('/').text
    assert 'Ask the directory' in home
    assert 'href="/search"' in home
    assert '/search?q=' in (ASSETS / 'app.js').read_text(encoding='utf-8')

    page = client.get('/search?q=Taj%20Mahal')
    assert page.status_code == 200
    assert 'Results for “Taj Mahal”' in page.text
    assert 'Grounded answer' in page.text
    assert 'From the directory' in page.text
    assert 'Sources:' in page.text
    assert 'href="/place/taj-mahal"' in page.text
    assert 'Official source ↗' in page.text
    assert 'Directory matches' in page.text
    assert 'search-result' in page.text
    assert '<meta name="robots" content="noindex, follow">' in page.text

    filtered = client.get('/search?q=Puri&kind=place')
    assert '<input type="hidden" name="kind" value="place">' in filtered.text
    assert 'data-kind="place"' in filtered.text
    assert 'data-kind="district"' not in filtered.text

    missing = client.get('/search?q=qqqzzzxxx')
    assert 'No stored entry matched' in missing.text
    assert 'Grounded answer' not in missing.text

    sitemap = client.get('/sitemap.xml').text
    assert '<loc>https://traveling-ketch.vercel.app/search</loc>' in sitemap


def test_place_pages_show_editorial_verification_state(client):
    verified = client.get('/place/ananta-basudeva-temple').text
    assert 'Official-source verified' in verified
    assert 'Last checked: 2026-11-27' in verified
    assert 'Not yet independently verified' not in verified

    unreviewed = client.get('/place/alappuzha-beach').text
    assert 'Source-linked editorial entry' in unreviewed
    assert 'Not yet independently verified' not in unreviewed

    app_js = (ASSETS / 'app.js').read_text(encoding='utf-8')
    assert 'Not yet independently verified' not in app_js
    assert 'Source-linked editorial entry' in app_js


def test_audit_fixes_and_structured_data(client):
    stadium = client.get('/api/places/birsa-munda-international-hockey-stadium').json()
    assert stadium['category'] == 'landmark'
    assert 'beach' not in stadium['category'].lower()

    astaranga = client.get('/api/places/astaranga-beach').json()
    assert 'Puri Beach' not in astaranga['description']
    assert 'twilight' in astaranga['description'].lower() or 'sunset' in astaranga['description'].lower()

    odisha = client.get('/api/states/odisha').json()
    district_names = {d['name']: d['slug'] for d in odisha['districts']}
    assert 'Cuttack' in district_names and district_names['Cuttack'] == 'cuttack'
    assert 'Angul' in district_names and district_names['Angul'] == 'angul'
    assert 'Bargarh' in district_names and district_names['Bargarh'] == 'bargarh'
    assert 'Kandhamal' in district_names and district_names['Kandhamal'] == 'kandhamal'
    assert 'Balasore' in district_names and district_names['Balasore'] == 'balasore'
    assert 'Sundargarh' in district_names and district_names['Sundargarh'] == 'sundargarh'
    assert 'Kataka' not in district_names
    assert 'Anugola' not in district_names

    home = client.get('/').text
    assert 'application/ld+json' in home
    assert '"@type": "WebSite"' in home
    assert 'SearchAction' in home
    assert '<meta property="og:image"' in home
    assert '<title>India Explorer — Discover somewhere new</title>' in home
    assert 'recent-places-section" hidden' in home
    assert 'Incredible India' not in home

    amber = client.get('/place/amber-fort').text
    assert 'application/ld+json' in amber
    assert '"@type": "TouristAttraction"' in amber
    assert '"@type": "BreadcrumbList"' in amber
    assert 'og:image' in amber

    district = client.get('/district/cuttack').text
    assert 'og:image' in district

    trails = client.get('/circuits').text
    assert 'og:image' in trails

    char_dham = client.get('/circuit/char-dham').text
    assert 'Not estimated' in char_dham
    assert 'No shrine-to-shrine through route is asserted.' in char_dham
    assert 'multi-region — plan separate legs' in client.get('/circuits').text
    assert '<h1 class="region-title">Char Dham</h1>' in char_dham
    assert 'Four cardinal-direction shrines' in char_dham
    assert 'Adi Shankaracharya' in char_dham
    assert '<strong>Badrinath</strong> (North, Uttarakhand) – Dedicated to Lord Vishnu.' in char_dham
    assert '<strong>Dwarka</strong> (West, Gujarat) – Dedicated to Lord Krishna.' in char_dham
    assert '<strong>Puri</strong> (East, Odisha) – Dedicated to Lord Jagannath (Krishna).' in char_dham
    assert '<strong>Rameswaram</strong> (South, Tamil Nadu) – Dedicated to Lord Shiva.' in char_dham
    assert 'not the Chota Char Dham yatra in Uttarakhand' in char_dham
    assert 'Yamunotri → Gangotri → Kedarnath → Badrinath' in char_dham
    assert 'Sacred Char Dham & Shakti Peethas' not in char_dham
    assert 'Matabari' not in char_dham
    assert 'Solophok' not in char_dham
    assert 'Meenakshi Temple' not in char_dham
    assert char_dham.count('data-picture-slide="true"') == 4
    assert client.get('/circuit/sacred-char-dham-shakti-peethas',
                      follow_redirects=False).status_code == 308
    trails = client.get('/api/circuits').json()
    assert trails[0]['slug'] == 'char-dham'
    assert trails[0]['name'] == 'Char Dham'
    char_api = client.get('/api/circuits/char-dham').json()
    assert [s['name'] for s in char_api['stops']] == [
        'Badrinath Temple', 'Dwarkadhish Temple Devbhoomi Dwarka',
        'Shree Jagannath Temple, Puri', 'Rameswaram',
    ]
    assert all('Dedicated to' in s['notes'] for s in char_api['stops'])
    assert 'Getting there:' in char_dham
    assert 'Dashed lines connect stop coordinates in straight lines' in char_dham
    assert 'Nearby places are sorted by straight-line distance' in client.get('/place/amber-fort').text

    chota = client.get('/api/circuits/chota-char-dham-uttarakhand').json()
    assert [s['slug'] for s in chota['stops']] == [
        'yamunotri-temple', 'gangotri-temple', 'kedarnath-temple', 'badrinath-temple'
    ]
    assert 'Chota Char Dham, Uttarakhand' in client.get('/circuit/chota-char-dham-uttarakhand').text

    island = client.get('/api/circuits/tropical-island-corals').json()
    assert all(s['state'] == 'Andaman and Nicobar Islands' for s in island['stops'])
    lacc = client.get('/api/circuits/lakshadweep-atolls').json()
    assert [s['slug'] for s in lacc['stops']] == [
        'agatti-island-lagoon', 'bangaram-atoll', 'kadmat-island-diving'
    ]
    assert 'no rail or road link' in client.get('/circuit/lakshadweep-atolls').text

    circuit = client.get('/circuit/golden-triangle').text
    assert 'Transport' in circuit
    assert 'Trip costs' in circuit
    assert 'Not estimated' in circuit
    assert 'Estimated Trip Budget' not in circuit
    assert '5–6 Days' not in circuit
    assert 'Best season' not in circuit
    assert '₹' not in circuit
    assert 'Route distances, road conditions, travel times, seasonal closures and transport options have not been validated' in circuit
    assert 'circuit-leaflet-map' in circuit
    assert '"@type": "TouristTrip"' in circuit
    app_js = (ASSETS / 'app.js').read_text(encoding='utf-8')
    assert 'Route distances, road conditions, travel times, seasonal closures and transport options have not been validated' in app_js

    area = client.get('/area').text
    assert 'state-sort-select' in area
    assert 'destinations covered' in area
    assert 'og:image' in area

    festivals = client.get('/festivals').text
    assert festivals.index('>January<') < festivals.index('>February<') < festivals.index('>March<')
    assert 'Traditional Celebration' not in festivals
    assert 'Pan-India' not in festivals

    all_festivals = client.get('/api/festivals').json()
    festival_names = [f['name'] for f in all_festivals]
    assert len(festival_names) == len(set(festival_names)), 'Duplicate festival names in API'
    assert len(all_festivals) == 295
    descriptions = [f['description'] for f in all_festivals]
    assert len(descriptions) == len(set(descriptions)), 'Duplicate festival descriptions in API'
    assert all(f['districts'] for f in all_festivals), 'Festival without a district mapping'
    assert 'Chatth Puja (Bihar)' not in festival_names
    assert 'Kumbh Mela' not in festival_names
    karnataka = client.get('/').text
    assert 'href="/state/karnataka"' in karnataka

    # Verify JSON-LD does not emit unescaped closing script tags
    assert '</script>' not in home.split('<script type="application/ld+json">')[1].split('</script>')[0]


def test_every_place_image_resolves_to_a_real_file(client):
    """Guard against image URLs pointing at artwork that was never written, or left behind after a photo swap."""
    problems = []
    for place in client.get('/api/places').json():
        url = place['image_url']
        if not url.startswith('/assets/places/'):
            problems.append(f"{place['slug']}: bad prefix {url}")
            continue
        target = ASSETS / url.split('?', 1)[0].lstrip('/')
        if not target.exists():
            problems.append(f"{place['slug']}: missing {url}")
            continue
        if target.stat().st_size == 0:
            problems.append(f"{place['slug']}: empty asset {url}")
            continue
        if target.suffix.lower() in ('.jpg', '.png') and target.stat().st_size < 3000:
            problems.append(f"{place['slug']}: suspiciously small raster asset {url}")
    assert not problems, "image asset problems:\n" + "\n".join(problems[:25])


def test_state_photo_policies(client):
    """Karnataka uses Commons; Arunachal, Himachal, Tripura, Delhi and Puducherry use official photographs."""
    sources = json.loads((ASSETS / 'assets' / 'places' / 'sources.json').read_text(encoding='utf-8'))
    ap_official_domains = ('arunachaltourism.com', '.nic.in', '.gov.in')
    hp_official_domains = ('incredibleindia.gov.in', 'himachaltourism.gov.in')
    tripura_official_domains = ('incredibleindia.gov.in', 'tripuratourism.gov.in')
    delhi_official_domains = ('incredibleindia.gov.in', 'delhitourism.gov.in')
    puducherry_official_domains = ('pondicherrytourism.co.in', 'pdymun.in', 'incredibleindia.gov.in')
    photo_slugs, vector_slugs = [], []
    for place in client.get('/api/places').json():
        if place['state_slug'] not in (
            'karnataka', 'arunachal-pradesh', 'himachal-pradesh', 'tripura',
            'delhi', 'puducherry',
        ):
            continue
        src = sources.get(place['slug'])
        assert src, f"{place['slug']} has no attribution record"
        if place['image_url'].endswith('.svg'):
            vector_slugs.append(place['slug'])
            assert 'vector' in src['file'].lower(), f"{place['slug']} artwork record must be labelled"
            continue
        photo_slugs.append(place['slug'])
        if place['state_slug'] == 'karnataka':
            assert 'commons.wikimedia.org' in src['source_page'], f"{place['slug']} missing Commons source page"
        elif place['state_slug'] == 'arunachal-pradesh':
            assert any(domain in src['source_page'] for domain in ap_official_domains), (
                f"{place['slug']} missing official Arunachal source page"
            )
        elif place['state_slug'] == 'tripura':
            assert any(domain in src['source_page'] for domain in tripura_official_domains), (
                f"{place['slug']} missing official Tripura source page"
            )
            assert 'commons.wikimedia.org' not in src['source_page'], (
                f"{place['slug']} still attributed to Wikimedia Commons"
            )
        elif place['state_slug'] == 'delhi':
            assert any(domain in src['source_page'] for domain in delhi_official_domains), (
                f"{place['slug']} missing official Delhi source page"
            )
            assert any(domain in src['download_url'] for domain in delhi_official_domains), (
                f"{place['slug']} missing official Delhi download URL"
            )
            assert 'commons.wikimedia.org' not in src['source_page'], (
                f"{place['slug']} still attributed to Wikimedia Commons"
            )
        elif place['state_slug'] == 'puducherry':
            assert any(domain in src['source_page'] for domain in puducherry_official_domains), (
                f"{place['slug']} missing official Puducherry source page"
            )
            assert 'commons.wikimedia.org' not in src['source_page'], (
                f"{place['slug']} still attributed to Wikimedia Commons"
            )
        else:
            assert any(domain in src['source_page'] for domain in hp_official_domains), (
                f"{place['slug']} missing official Himachal source page"
            )
            assert 'commons.wikimedia.org' not in src['source_page'], (
                f"{place['slug']} still attributed to Wikimedia Commons"
            )
        assert src['download_url'].startswith('https://'), f"{place['slug']} missing download url"
        assert 'vector' not in src['file'].lower(), f"{place['slug']} still labelled artwork"
    assert len(vector_slugs) <= 8, f"too many places still without a photo: {sorted(vector_slugs)}"
    assert len(photo_slugs) >= 170, f"expected near-complete photographic coverage, got {len(photo_slugs)}"


def test_phase_one_place_features(client):
    """Accessibility fields are explicit, exposed through APIs, and shown on pages."""
    sample = client.get('/api/places?limit=1').json()[0]
    place = client.get(f"/api/places/{sample['slug']}").json()
    assert place['accessibility_status'] == 'unknown'
    assert place['accessibility_notes'] == ''

    unknown = client.get('/api/places?accessibility=unknown&limit=5').json()
    assert unknown and all(p['accessibility_status'] == 'unknown' for p in unknown)

    detail = client.get(f"/place/{sample['slug']}").text
    assert 'Accessibility' in detail
    assert 'Not yet documented' in detail

    saved = client.get('/saved').text
    assert 'straight-line distance estimates' in saved
    assert 'calculate road distances' not in saved


def test_food_and_structured_data_features(client):
    """Food notes are searchable and dated festivals emit source-backed Event markup."""
    food = client.get('/api/food').json()
    assert food
    assert all({'district', 'slug', 'food_notes', 'state', 'state_slug'} <= item.keys() for item in food)
    assert all(item['food_notes'].strip() for item in food)

    festivals = client.get('/festivals?month=12').text
    assert '"@type": "Event"' in festivals
    assert '"startDate": "2026-' in festivals
    assert '"@type": "FAQPage"' in festivals

    about = client.get('/about').text
    assert '"@type": "FAQPage"' in about
    assert 'straight-line distance' in about

    script = (ASSETS / 'app.js').read_text(encoding='utf-8')
    assert 'Local food' in script
    assert "api('food')" in script
    assert 'trip-day-meta' in script
    assert '📏 ~${dist} km straight-line' in script


def test_weather_endpoint_uses_open_meteo_and_is_cached(client, monkeypatch):
    """Live weather is source-attributed, India-only and short-lived."""
    calls = []
    upstream = {
        'timezone': 'Asia/Kolkata',
        'current': {
            'time': '2026-11-28T20:15', 'temperature_2m': 29.4,
            'relative_humidity_2m': 61, 'precipitation': 0.0,
            'weather_code': 2, 'wind_speed_10m': 9.2,
        },
        'daily': {
            'time': ['2026-11-28', '2026-11-29', '2026-11-30', '2026-12-01'],
            'weather_code': [2, 61, 0, 3],
            'temperature_2m_max': [31.0, 29.0, 30.0, 28.0],
            'temperature_2m_min': [22.0, 21.0, 22.0, 20.0],
            'precipitation_probability_max': [10, 70, 5, 20],
        },
    }

    def fake_urlopen(request, timeout):
        calls.append((request.full_url, timeout))
        return io.BytesIO(json.dumps(upstream).encode('utf-8'))

    monkeypatch.setattr(app_module.urllib.request, 'urlopen', fake_urlopen)
    response = client.get('/api/weather', params={'lat': 20.46, 'lon': 85.88})
    assert response.status_code == 200
    data = response.json()
    assert data['condition'] == 'Partly cloudy'
    assert data['temperature_c'] == 29.4
    assert data['is_live'] is True
    assert data['attribution'] == 'Weather data by Open-Meteo.com'
    assert len(data['forecast']) == 3
    assert data['forecast'][1]['condition'] == 'Slight rain'
    assert 'api.open-meteo.com' in calls[0][0]
    assert 'latitude=20.46' in calls[0][0]

    assert client.get('/api/weather', params={'lat': 20.46, 'lon': 85.88}).json() == data
    assert len(calls) == 1
    assert client.get('/api/weather', params={'lat': 0, 'lon': 85}).status_code == 422
    detail = client.get('/place/taj-mahal').text
    assert 'id="weather-box"' in detail
    assert 'Live weather' in detail
    assert 'seasonal guidance is listed separately' in detail


def test_source_checked_stay_notes_are_only_shown_where_confirmed(client):
    """Stay notes come from exact official pages; unconfirmed pages stay blank."""
    dhenkanal = client.get('/api/places/dhenkanal-palace').json()
    assert dhenkanal['accommodation_notes'].startswith('Can Stay & Visit By Prior Booking')
    assert dhenkanal['accommodation_source_url'] == (
        'https://odishatourism.gov.in/en/places/dhenkanal-palace'
    )
    assert dhenkanal['accommodation_verified_at'] == '2026-11-01'

    detail = client.get('/place/dhenkanal-palace').text
    assert 'Stay information' in detail
    assert 'Stay details on the official page' in detail
    assert 'Odisha Tourism' not in detail or dhenkanal['accommodation_source_url'] in detail

    unconfirmed = client.get('/api/places/taj-mahal').json()
    assert unconfirmed['accommodation_notes'] == ''
    assert unconfirmed['accommodation_source_url'] == ''
    assert 'Stay information' not in client.get('/place/taj-mahal').text

    script = (ASSETS / 'app.js').read_text(encoding='utf-8')
    assert 'initPlaceEnhancements' in script
    assert 'accommodationBox' in script
    assert 'loadPlaceWeather' in script


def test_accommodation_overlay_has_exact_official_provenance(client):
    overlay_path = Path(__file__).resolve().parents[1] / 'data' / 'accommodation.json'
    overlay = json.loads(overlay_path.read_text(encoding='utf-8'))
    assert len(overlay) == 7
    for slug, meta in overlay.items():
        assert meta['notes'].strip(), slug
        assert meta['source_url'] == f'https://odishatourism.gov.in/en/places/{slug}', slug
        assert re.fullmatch(r'\d{4}-\d{2}-\d{2}', meta['verified_at']), slug
        assert client.get(f'/api/places/{slug}').status_code == 200, slug


def test_correction_intake_and_moderation_queue(client, monkeypatch):
    """Corrections are validated, rate-limited and readable only with a token."""
    monkeypatch.delenv('CORRECTIONS_WEBHOOK_URL', raising=False)
    monkeypatch.setenv('CORRECTIONS_ADMIN_TOKEN', 'moderation-secret')
    sample = client.get('/api/places?limit=1').json()[0]

    response = client.post('/api/corrections', json={
        'place_slug': sample['slug'],
        'field': 'practical_notes',
        'value': 'Confirm opening hours with the official tourism office.',
        'reason': 'Older guidance was too vague.',
        'source_url': 'https://example.com/correction',
        'website': '',
    })
    assert response.status_code == 201
    data = response.json()
    assert data['status'] == 'pending'
    assert data['durable'] is False
    assert 'server instance' in data['message']

    assert client.get('/api/corrections').status_code == 403
    assert client.get('/api/corrections', headers={'X-Admin-Token': 'moderation-secret'}).status_code == 200
    queue = client.get('/api/corrections', params={'token': 'moderation-secret'}).json()
    assert len(queue) == 1
    assert queue[0]['place_slug'] == sample['slug']
    assert queue[0]['status'] == 'pending'
    assert client.get(
        '/api/corrections', params={'token': 'moderation-secret', 'status': 'unknown'}
    ).status_code == 422

    assert client.post('/api/corrections', json={
        'place_slug': sample['slug'], 'field': 'practical_notes', 'value': 'x',
    }).status_code == 422
    assert client.post('/api/corrections', json={
        'place_slug': sample['slug'], 'field': 'secret_notes', 'value': 'A detailed correction',
    }).status_code == 422
    assert client.post('/api/corrections', json={
        'place_slug': sample['slug'], 'field': 'practical_notes',
        'value': 'A detailed correction', 'website': 'bot',
    }).status_code == 400
    assert client.post('/api/corrections', json={
        'place_slug': 'missing-place', 'field': 'practical_notes',
        'value': 'A detailed correction',
    }).status_code == 404

    detail = client.get(f"/place/{sample['slug']}").text
    assert 'Suggest a correction' in detail
    assert 'id="correction-form"' in detail
    script = (ASSETS / 'app.js').read_text(encoding='utf-8')
    assert "'/api/corrections'" in script


def test_correction_webhook_marks_submissions_forwarded(client, monkeypatch):
    """A configured webhook makes the moderation queue durable."""
    monkeypatch.setenv('CORRECTIONS_WEBHOOK_URL', 'https://example.com/review-hook')
    monkeypatch.setenv('CORRECTIONS_ADMIN_TOKEN', 'moderation-secret')
    received = []

    class HookResponse:
        status = 200

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

    def fake_urlopen(request, timeout):
        received.append(request.data)
        return HookResponse()

    monkeypatch.setattr(app_module.urllib.request, 'urlopen', fake_urlopen)
    response = client.post('/api/corrections', json={
        'place_slug': 'taj-mahal',
        'field': 'practical_notes',
        'value': 'Confirm the current entry rules before travelling.',
    })
    assert response.status_code == 201
    assert response.json()['durable'] is True
    assert response.json()['status'] == 'forwarded'
    assert len(received) == 1
    assert json.loads(received[0])['place_slug'] == 'taj-mahal'

    queue = client.get(
        '/api/corrections',
        params={'token': 'moderation-secret', 'status': 'forwarded'},
    ).json()
    assert len(queue) == 1
    assert queue[0]['status'] == 'forwarded'
