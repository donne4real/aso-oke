"""Glossary of proper nouns (52 entries with use=yes). Copied unchanged from zerogpu-speed-test/app.py on Nov 18, 2026."""
import csv, io

GLOSSARY_CSV = """yo,en,type,use,check_tones,notes
Nàìjíríà,Nigeria,country,yes,,
Èkó,Lagos,city,yes,,"Differs from the English name, so this is one of the most useful entries."
Ìbàdàn,Ibadan,city,yes,,The runbook seed had Íbàdàn (wrong first tone); this is the fix.
Abẹ́òkúta,Abeokuta,city,yes,,
Ọ̀yọ́,Oyo,city/state,yes,,
Ilé-Ifẹ̀,Ile-Ife,city,yes,,Kept only in the full hyphenated form; plain Ifẹ̀ is excluded (see below).
Òṣogbo,Osogbo,city,yes,,
Ìlọrin,Ilorin,city,yes,,
Ògbómọ̀ṣọ́,Ogbomoso,city,yes,"ok (user, Oct 14)",
Àkúrẹ́,Akure,city,yes,,
Adó-Èkìtì,Ado-Ekiti,city,yes,,
Èkìtì,Ekiti,state,yes,,
Oǹdó,Ondo,city/state,yes,,
Ọ̀ṣun,Osun,state/river/deity,yes,,"Same spelling for all three meanings, so it's safe."
Ìjẹ̀bú,Ijebu,region,yes,,
Ìjẹ̀bú-Òde,Ijebu-Ode,city,yes,,
Iléṣà,Ilesa,city,yes,,
Ìsẹ́yìn,Iseyin,city,yes,"ok (user, Oct 14)",Aṣọ òkè weaving town.
Ìkòròdú,Ikorodu,city,yes,,
Ìkẹjà,Ikeja,city,yes,"ok (user, Oct 14)",
Ṣàgámù,Sagamu,city,yes,"ok (user, Oct 14)",
Àgbádárígì,Badagry,city,yes,"ok (user, Oct 14)","Differs from the English name, so useful."
Àbújá,Abuja,city,yes,,
Kánò,Kano,city,yes,,
Gánà,Ghana,country,yes,,
Áfíríkà,Africa,continent,yes,,
Amẹ́ríkà,America,country,yes,"ok (user, Oct 14)",
Ilẹ̀ Gẹ̀ẹ́sì,England,country,yes,,"Differs from the English name, so useful."
Yorùbá,Yoruba,people/language,yes,,
Haúsá,Hausa,people/language,yes,"ok (user, Oct 14)",
Ẹ̀gbá,Egba,people/region,yes,,
Ìjẹ̀ṣà,Ijesha,people/region,yes,,
Ṣàngó,Sango,deity,yes,,
Ọbàtálá,Obatala,deity,yes,,
Odùduwà,Oduduwa,ancestor,yes,,
Ọ̀rúnmìlà,Orunmila,deity,yes,,
Yemọja,Yemoja,deity,yes,,
Ifá,Ifa,divination system,yes,,
Mọremí,Moremi,heroine,yes,"ok (user, Oct 14)",
Ọ̀rànmíyàn,Oranmiyan,king,yes,"ok (user, Oct 14)",
Ọọ̀ni,Ooni,royal title,yes,"ok (user, Oct 14)",
Aláàfin,Alaafin,royal title,yes,,
Olúmọ,Olumo,rock (Abeokuta),yes,,
Bíbélì,Bible,book,yes,,
Kùránì,Quran,book,yes,"ok (user, Oct 14)",
Jésù,Jesus,person,yes,,
Kérésìmesì,Christmas,festival,yes,"ok (user, Oct 14)",
Ọbáfẹ́mi Awólọ́wọ̀,Obafemi Awolowo,person,yes,,
Awólọ́wọ̀,Awolowo,person,yes,,
Wọlé Ṣóyínká,Wole Soyinka,person,yes,,
Ṣóyínká,Soyinka,person,yes,,
Fẹlá Kútì,Fela Kuti,person,yes,,
Ògún,Ogun,deity,no,,"EXCLUDED: same letters as ogun (war, twenty, inheritance), and the state/river is spelled Ògùn. The runbook seed had this entry; remove it."
Ògùn,Ogun,state/river,no,,EXCLUDED: same clash as above. English 'Ogun' can't tell the deity from the state.
Ifẹ̀,Ife,city,no,,EXCLUDED: ìfẹ́ (love) has the same letters once tones are removed.
Ìgbò,Igbo,people/language,no,,EXCLUDED: igbó (forest) has the same letters.
Èṣù,Esu,deity,no,,EXCLUDED: eṣú (locust) has the same letters. Also a sensitive term; leave for a linguist (v2).
Egúngún,Egungun,festival,no,,EXCLUDED: egungun (bones) has the same letters.
Ìwó,Iwo,city,no,,EXCLUDED: ìwọ/ìwo (you / horn) clash.
Ẹdẹ,Ede,city,no,,EXCLUDED: èdè (language) clash.
Ọ̀fà,Offa,city,no,,EXCLUDED: ọfà (arrow) clash.
Ọ̀wọ̀,Owo,city,no,,EXCLUDED: ọwọ́ (hand) clash.
Ọ̀tà,Ota,city,no,,EXCLUDED: ọ̀tá (enemy) clash.
Ṣakí,Saki,city,no,,EXCLUDED: ṣàkì (tripe) clash.
Ìbìní,Benin,city/country,no,,EXCLUDED: English 'Benin' can mean the Nigerian city or the country.
aṣọ òkè,aso oke,cultural term,no,,"EXCLUDED: a cultural term, not a proper noun. Flagged for v2 (linguist rule)."
"""

def load_glossary_pairs(csv_text):
    reader = csv.DictReader(io.StringIO(csv_text))
    pairs = [(row['yo'], row['en']) for row in reader if row['use'].strip().lower() == 'yes']
    return pairs

GLOSSARY_PAIRS = load_glossary_pairs(GLOSSARY_CSV)
