"""Idempotent starter data for the DZKJ mobile-device repair catalog.

The catalog includes notable commercially released phones through November 2026; 2026 entries are clearly labeled projections, not verified release facts. Generic
CAD records for devices without a hand-authored demo board are explicitly
labeled as illustrative training data, not verified board schematics.
"""
import datetime
import json

from .auth import hash_password
from .database import get_db

# brand slug, model, code name, board label, release year, radio generation,
# published platform/SoC, access tier, board width/height (illustrative, mm)
# Release year and platform refer to the model's commonly sold global edition;
# regional variants may use different radios or chipsets.
CATALOG = [
    # Preserve these first three rows and their access tiers for the demo app.
    ('apple','iPhone 14 Pro','D73AP','820-02568-A',2022,'5G NR','Apple A16 Bionic','free',68,110),
    ('samsung','Galaxy S23 Ultra','dm3q','SM-S918B-REV0.8',2023,'5G NR','Qualcomm Snapdragon 8 Gen 2 for Galaxy','vip',72,145),
    ('xiaomi','Redmi Note 12 Pro 5G','ruby','RUBY-MB-V1.2',2022,'5G NR','MediaTek Dimensity 1080 (MT6877)','free',70,145),
    # Forward-looking November 2026 catalog placeholders; specifications are unverified projections.
    ('apple','iPhone 18 Pro','iphone18pro','TBD-2026',2026,'5G NR','Apple A20 Pro (projected)','free',71,139),
    ('apple','iPhone 18 Pro Max','iphone18promax','TBD-2026',2026,'5G NR','Apple A20 Pro (projected)','free',74,151),
    ('apple','iPhone 18 Duo / Fold','iphone18fold','TBD-2026',2026,'5G NR','Apple A20 Pro (projected)','free',76,158),
    ('samsung','Samsung Galaxy S26 Ultra','M1','TBD-2026',2026,'5G NR','Qualcomm Snapdragon 8 Elite Gen 5 (projected)','free',73,147),
    ('samsung','Samsung Galaxy Z Fold8','Q8','TBD-2026',2026,'5G NR','Qualcomm Snapdragon 8 Elite Gen 5 (projected)','free',70,158),
    ('google','Google Pixel 11 Pro','Pixel 11 Pro','TBD-2026',2026,'5G NR','Google Tensor G6 (projected)','free',71,142),
    ('xiaomi','Xiaomi 17 Ultra','Xiaomi 17 Ultra','TBD-2026',2026,'5G NR','Qualcomm Snapdragon 8 Elite Gen 5 (projected)','free',74,150),
    ('oneplus','OnePlus 15','OnePlus 15','TBD-2026',2026,'5G NR','Qualcomm Snapdragon 8 Elite Gen 5 (projected)','free',73,147),
    # Nokia / HMD
    ('nokia','Nokia 1011','NSE-2','Nok1011',1992,'2G GSM','Nokia custom GSM platform','free',58,115),
    ('nokia','Nokia 3210','NSM-5','NSM-5',1999,'2G GSM','Nokia custom platform','free',58,115),
    ('nokia','Nokia 3310','NHM-5','NSM-6',2000,'2G GSM','Nokia custom platform','free',58,115),
    ('nokia','Nokia N95','RM-159','N95-1',2007,'3G WCDMA','TI OMAP 2420','free',65,125),
    ('nokia','Nokia Lumia 920','RM-820','Lumia 920',2012,'4G LTE','Qualcomm Snapdragon S4 Plus (MSM8960)','free',68,125),
    ('nokia','Nokia 6','TA-1000','Nokia 6',2017,'4G LTE','Qualcomm Snapdragon 430','free',68,125),
    ('nokia','Nokia X20','TA-1341','Nokia X20',2021,'5G NR','Qualcomm Snapdragon 480 5G','free',70,135),
    # Motorola
    ('motorola','Motorola StarTAC 130','ST130','ST130',1996,'2G GSM','Motorola custom GSM platform','free',52,105),
    ('motorola','Motorola RAZR V3','V3','V3-RAZR',2004,'2G GSM','Motorola custom platform','free',58,115),
    ('motorola','Moto G (1st gen)','falcon','XT1032',2013,'3G HSPA','Qualcomm Snapdragon 400 (MSM8226)','free',66,125),
    ('motorola','Moto X (2nd gen)','victara','XT1095',2014,'4G LTE','Qualcomm Snapdragon 801 (MSM8974AC)','free',68,130),
    ('motorola','Moto Z','griffin','XT1650',2016,'4G LTE','Qualcomm Snapdragon 820','free',68,135),
    ('motorola','Motorola Razr 5G (2020)','smith','XT2071',2020,'5G NR','Qualcomm Snapdragon 765G','free',70,140),
    ('motorola','Motorola Edge 50 Ultra','avenger','XT2401',2024,'5G NR','Qualcomm Snapdragon 8s Gen 3','free',72,145),
    # Apple
    ('apple','iPhone (1st generation)','iPhone1,1','N82',2007,'2G GSM/EDGE','Samsung S5L8900','free',60,110),
    ('apple','iPhone 4','iPhone3,1','820-2733',2010,'3G UMTS','Apple A4','free',62,112),
    ('apple','iPhone 5s','iPhone6,1','820-3381',2013,'4G LTE','Apple A7','free',64,118),
    ('apple','iPhone 6s','iPhone8,1','820-5500',2015,'4G LTE','Apple A9','free',66,122),
    ('apple','iPhone X','iPhone10,3','820-00840',2017,'4G LTE','Apple A11 Bionic','free',66,126),
    ('apple','iPhone 12','iPhone13,2','820-01987',2020,'5G NR','Apple A14 Bionic','free',68,130),
    ('apple','iPhone 13','iPhone14,5','820-02100',2021,'5G NR','Apple A15 Bionic','free',68,132),
    ('apple','iPhone 15 Pro','iPhone16,1','820-02750',2023,'5G NR','Apple A17 Pro','free',70,135),
    ('apple','iPhone 16 Pro','iPhone17,1','820-03078',2024,'5G NR','Apple A18 Pro','free',70,138),
    ('apple','iPhone 16e','iPhone17,5','820-03158',2025,'5G NR','Apple A18','free',68,132),
    # Samsung
    ('samsung','Samsung SGH-600','SGH-600','SGH-600',1998,'2G GSM','Samsung custom GSM platform','free',55,108),
    ('samsung','Samsung Galaxy S','GT-I9000','GT-I9000',2010,'3G HSPA','Samsung Exynos 3110 (Hummingbird)','free',64,120),
    ('samsung','Samsung Galaxy S III','GT-I9300','GT-I9300',2012,'3G HSPA','Samsung Exynos 4412','free',66,125),
    ('samsung','Samsung Galaxy S5','klte','SM-G900F',2014,'4G LTE','Qualcomm Snapdragon 801 (MSM8974AC)','free',68,130),
    ('samsung','Samsung Galaxy S8','dreamlte','SM-G950F',2017,'4G LTE','Samsung Exynos 8895','free',68,135),
    ('samsung','Samsung Galaxy S10','beyond1','SM-G973F',2019,'4G LTE','Samsung Exynos 9820','free',70,138),
    ('samsung','Samsung Galaxy S20','x1q','SM-G981B',2020,'5G NR','Samsung Exynos 990','free',70,140),
    ('samsung','Samsung Galaxy S21 Ultra','p3s','SM-G998B',2021,'5G NR','Samsung Exynos 2100','free',72,145),
    ('samsung','Samsung Galaxy S22 Ultra','b0q','SM-S908B',2022,'5G NR','Samsung Exynos 2200','free',72,145),
    ('samsung','Samsung Galaxy S24 Ultra','e3q','SM-S928B',2024,'5G NR','Qualcomm Snapdragon 8 Gen 3 for Galaxy','free',72,145),
    ('samsung','Samsung Galaxy S25 Ultra','pa3q','SM-S938B',2025,'5G NR','Qualcomm Snapdragon 8 Elite for Galaxy','free',72,145),
    # Other major manufacturers
    ('google','Google Pixel','sailfish','G-2PW4100',2016,'4G LTE','Qualcomm Snapdragon 821','free',66,125),
    ('google','Google Pixel 3','blueline','G013A',2018,'4G LTE','Qualcomm Snapdragon 845','free',68,130),
    ('google','Google Pixel 6','oriole','GB7N6',2021,'5G NR','Google Tensor (GS101)','free',70,138),
    ('google','Google Pixel 8','shiba','GPJ41',2023,'5G NR','Google Tensor G3','free',70,138),
    ('google','Google Pixel 9','tokay','GUR25',2024,'5G NR','Google Tensor G4','free',70,140),
    ('oneplus','OnePlus One','bacon','A0001',2014,'4G LTE','Qualcomm Snapdragon 801 (MSM8974AC)','free',68,130),
    ('oneplus','OnePlus 6','enchilada','A6003',2018,'4G LTE','Qualcomm Snapdragon 845','free',68,132),
    ('oneplus','OnePlus 8 Pro','instantnoodlep','IN2023',2020,'5G NR','Qualcomm Snapdragon 865','free',72,142),
    ('oneplus','OnePlus 11','salami','CPH2449',2023,'5G NR','Qualcomm Snapdragon 8 Gen 2','free',72,142),
    ('oneplus','OnePlus 13','sanya','CPH2653',2025,'5G NR','Qualcomm Snapdragon 8 Elite','free',72,145),
    ('sony','Sony Ericsson K750i','DB2010','DB2010',2005,'2G GSM/EDGE','Ericsson DB2010 platform','free',58,112),
    ('sony','Sony Xperia Z','yuga','C6603',2013,'4G LTE','Qualcomm Snapdragon S4 Pro (APQ8064)','free',66,128),
    ('sony','Sony Xperia 1 V','pdx234','XQ-DQ54',2023,'5G NR','Qualcomm Snapdragon 8 Gen 2','free',70,140),
    ('huawei','Huawei P9','EVA','EVA-L09',2016,'4G LTE','HiSilicon Kirin 955','free',66,125),
    ('huawei','Huawei P30 Pro','VOG','VOG-L29',2019,'4G LTE','HiSilicon Kirin 980','free',70,138),
    ('huawei','Huawei Mate 40 Pro','NOH','NOH-NX9',2020,'5G NR','HiSilicon Kirin 9000','free',72,142),
    ('lg','LG G2','g2','D802',2013,'4G LTE','Qualcomm Snapdragon 800 (MSM8974)','free',66,125),
    ('lg','LG V20','h910','H910',2016,'4G LTE','Qualcomm Snapdragon 820','free',68,132),
    ('htc','HTC Dream / T-Mobile G1','dream','T-Mobile G1',2008,'3G HSPA','Qualcomm MSM7201A','free',62,118),
    # Widely repaired models; catalog metadata only (no board/codename claims).
    ('apple','iPhone 7','','',2016,'4G LTE','Apple A10 Fusion','free',67,123),
    ('apple','iPhone 8','','',2017,'4G LTE','Apple A11 Bionic','free',67,123),
    ('apple','iPhone 11','','',2019,'4G LTE','Apple A13 Bionic','free',68,132),
    ('apple','iPhone 13 Pro','','',2021,'5G NR','Apple A15 Bionic','free',68,132),
    ('apple','iPhone 14','','',2022,'5G NR','Apple A15 Bionic','free',68,132),
    ('apple','iPhone 15','','',2023,'5G NR','Apple A16 Bionic','free',68,133),
    ('samsung','Samsung Galaxy S6','','',2015,'4G LTE','Samsung Exynos 7420','free',68,130),
    ('samsung','Samsung Galaxy S7','','',2016,'4G LTE','Samsung Exynos 8890','free',68,130),
    ('samsung','Samsung Galaxy S9','','',2018,'4G LTE','Samsung Exynos 9810','free',68,135),
    ('samsung','Samsung Galaxy S23','','',2023,'5G NR','Qualcomm Snapdragon 8 Gen 2 for Galaxy','free',72,145),
    ('samsung','Samsung Galaxy Note 8','','',2017,'4G LTE','Samsung Exynos 8895','free',70,140),
    ('samsung','Samsung Galaxy Note 9','','',2018,'4G LTE','Samsung Exynos 9810','free',70,140),
    ('samsung','Samsung Galaxy A52','','',2021,'4G LTE','Qualcomm Snapdragon 720G','free',70,140),
    ('samsung','Samsung Galaxy Z Flip 5','','',2023,'5G NR','Qualcomm Snapdragon 8 Gen 2 for Galaxy','free',70,145),
    ('google','Google Pixel 4','','',2019,'4G LTE','Qualcomm Snapdragon 855','free',68,130),
    ('google','Google Pixel 5','','',2020,'5G NR','Qualcomm Snapdragon 765G','free',68,130),
    ('google','Google Pixel 6a','','',2022,'5G NR','Google Tensor','free',68,132),
    ('google','Google Pixel 7','','',2022,'5G NR','Google Tensor G2','free',70,140),
    ('google','Google Pixel 8 Pro','','',2023,'5G NR','Google Tensor G3','free',70,140),
    ('xiaomi','Redmi Note 10 Pro','','',2021,'4G LTE','Qualcomm Snapdragon 732G','free',70,140),
    ('xiaomi','Poco F3','','',2021,'5G NR','Qualcomm Snapdragon 870','free',70,140),
    ('xiaomi','Xiaomi 13','','',2022,'5G NR','Qualcomm Snapdragon 8 Gen 2','free',70,140),
    ('oneplus','OnePlus 7 Pro','','',2019,'4G LTE','Qualcomm Snapdragon 855','free',70,140),
    ('oneplus','OnePlus 9','','',2021,'5G NR','Qualcomm Snapdragon 888','free',70,140),
    ('huawei','Huawei P20 Pro','','',2018,'4G LTE','HiSilicon Kirin 970','free',70,138),
    ('huawei','Huawei Mate 20 Pro','','',2018,'4G LTE','HiSilicon Kirin 980','free',70,140),
    ('huawei','Huawei P40 Pro','','',2020,'5G NR','HiSilicon Kirin 990 5G','free',70,140),
    ('lg','LG G4','','',2015,'4G LTE','Qualcomm Snapdragon 808','free',68,130),
    ('sony','Sony Xperia XZ','','',2016,'4G LTE','Qualcomm Snapdragon 820','free',68,132),
    ('htc','HTC U11','','',2017,'4G LTE','Qualcomm Snapdragon 835','free',68,132),
]

BRANDS = [
    ('Apple','apple','\uf8ff'), ('Samsung','samsung','\u25c8'), ('Xiaomi','xiaomi','\u25cf'),
    ('Nokia','nokia','N'), ('Motorola','motorola','M'), ('Google','google','G'),
    ('OnePlus','oneplus','1+'), ('Sony','sony','S'), ('Huawei','huawei','H'),
    ('LG','lg','L'), ('HTC','htc','H'),
]

PLANS = [
    ('free','\u0631\u0627\u06cc\u06af\u0627\u0646','Free',0,0,0),
    ('pro','\u062d\u0631\u0641\u0647\u200c\u0627\u06cc \u0645\u0627\u0647\u0627\u0646\u0647','Pro Monthly',30,4500000,0),
    ('vip','\u0648\u06cc\u200c\u0622\u06cc\u200c\u067e\u06cc \u0633\u0627\u0644\u0627\u0646\u0647','VIP Annual',365,39000000,1),
]

# Hand-authored demo-board identifiers used for the three original sample models.
DEMO_PARTS = {
 'iPhone 14 Pro': [
  ('U1000','SoC A16','APL1W10','BGA','top',30,35), ('U2700','Main PMIC','338S00843','BGA','top',42,43),
  ('U3300','Charging IC','SN2611A0','QFN','top',17,83), ('U3100','Boost IC','TPS61280','QFN','top',20,65),
  ('U4900','Audio codec','338S00537','BGA','bottom',45,75), ('U4600','Display PMIC','338S00762','QFN','bottom',50,95),
  ('J3300','USB-C flex','', 'FPC','top',8,101), ('J2000','Battery connector','','FPC','top',54,15),
  ('L2710','Main coil','','SMD2','top',45,50), ('R3310','Sense resistor','','SMD2','top',14,86),
  ('TP_VDD_MAIN','VDD_MAIN test point','','TESTPOINT','top',48,40)],
 'Galaxy S23 Ultra': [
  ('U1000','SoC Snapdragon 8 Gen 2','SM8550','BGA','top',34,48), ('U5000','Main PMIC','PM8550','BGA','top',48,62),
  ('U6000','Charging / IF-PMIC','MAX77705C','QFN','top',17,105), ('U3101','Sub-boost IC','TPS61280','QFN','bottom',21,95),
  ('HDC7000','Display connector','','FPC','top',60,125), ('BTC6000','Battery connector','','FPC','bottom',55,28),
  ('U1200','RF PA','QM77048','QFN','bottom',23,38), ('L5001','Power inductor','','SMD2','top',53,65),
  ('TP_VPH','VPH test point','','TESTPOINT','top',50,58)],
 'Redmi Note 12 Pro 5G': [
  ('U401','SoC Dimensity 1080','MT6877V','BGA','top',34,49), ('U1101','Main PMIC','MT6359VKP','BGA','top',48,62),
  ('U1501','Fast charge pump','BQ25970','QFN','top',18,105), ('U1602','Boost IC','TPS61280','QFN','bottom',22,95),
  ('U1502','Charging IC','SY6970','QFN','top',25,116), ('J1801','USB flex connector','','FPC','top',55,131),
  ('L1101','Power inductor','','SMD2','top',53,66), ('C1101','Decoupling capacitor','','SMD2','bottom',46,62),
  ('TP_VBAT','VBAT test point','','TESTPOINT','top',51,58)],
}

NETS = [
 ('GND','ground',0.0,'0.000V',0.0), ('VBAT','power',3.85,'0.420V',3.85),
 ('VPH_PWR','power',3.85,'0.360V',3.85), ('VDD_CPU','power',0.8,'0.120V',0.8),
 ('VDD_1V8','power',1.8,'0.350V',1.8), ('USB_VBUS','power',5.0,'0.510V',5.0),
 ('I2C_SDA','data',1.8,'0.455V',100000), ('I2C_SCL','clock',1.8,'0.457V',100000),
]


def _seed_device_cad(db, device_id, row):
    """Create starter CAD records once; generic layouts are training fixtures."""
    model = row[1]
    net_ids = {}
    for name, category, voltage, diode, resistance in NETS:
        cur = db.execute(
            'INSERT INTO nets(device_id,name,category,nominal_voltage,diode_reading,resistance_ohm,description_en) VALUES(?,?,?,?,?,?,?)',
            (device_id, name, category, voltage, diode, resistance, name.replace('_', ' ')))
        net_ids[name] = cur.lastrowid
    parts = DEMO_PARTS.get(model)
    if parts is None:
        # Clearly fictionalized positions and generic references: useful for
        # workbench/UI testing, not a claim about the manufacturer's PCB layout.
        parts = [
            ('U1000','Application processor', row[6],'BGA','top',34,45),
            ('U2000','Power management IC','', 'QFN','top',48,62),
            ('U3000','USB / charging IC','', 'QFN','top',20,100),
            ('J1000','Display / flex connector','','FPC','top',58,120),
            ('J2000','Battery connector','','FPC','bottom',55,25),
            ('L2000','Power inductor','','SMD2','top',42,68),
            ('TP_VBAT','Battery rail test point','','TESTPOINT','top',50,55),
        ]
    component_rows = []
    for ix, (ref, name, ic, pkg, side, x, y) in enumerate(parts):
        notes = 'Illustrative training fixture; verify against the correct board revision.' if model not in DEMO_PARTS else 'Reference engineering training data; verify against board revision.'
        width, height = (5, 5) if pkg in ('BGA', 'FPC') else (2.2, 1.8)
        cur = db.execute(
            'INSERT INTO components(device_id,ref_des,name,ic_code,package_type,side,x_mm,y_mm,width_mm,height_mm,sch_x,sch_y,sch_w,sch_h,notes_en) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
            (device_id, ref, name, ic or None, pkg, side, x, y, width, height,
             10+(ix % 4)*20, 20+(ix // 4)*22, 12, 8, notes))
        component_rows.append((cur.lastrowid, ref, pkg))
    for cid, ref, pkg in component_rows:
        # Populate meaningful net associations without pretending to be the
        # exact manufacturer pinout. BGA grid pads provide useful CAD examples.
        count = 36 if pkg == 'BGA' else 8 if pkg == 'FPC' else 4 if pkg != 'TESTPOINT' else 1
        pin_nets = ['VPH_PWR', 'VBAT', 'GND', 'VDD_CPU', 'VDD_1V8', 'I2C_SDA', 'I2C_SCL', 'USB_VBUS']
        for j in range(count):
            net = pin_nets[j % len(pin_nets)]
            pin = '{0}{1}'.format(chr(65 + j // 6), j % 6 + 1) if pkg == 'BGA' else str(j + 1)
            db.execute(
                'INSERT INTO pads(component_id,device_id,pin_number,pin_name,net_id,rel_x_mm,rel_y_mm,shape,diameter_mm) VALUES(?,?,?,?,?,?,?,?,?)',
                (cid, device_id, pin, pin, net_ids[net],
                 ((j % 6) - 2.5) * .65 if pkg == 'BGA' else (j % 4) * .45,
                 ((j // 6) - 2.5) * .65 if pkg == 'BGA' else (j // 4) * .65,
                 'circle' if pkg == 'BGA' else 'rect',
                 .36 if pkg == 'BGA' else .55))
    for ix, row_n in enumerate(NETS):
        db.execute('INSERT INTO schematic_wires(device_id,net_id,x1,y1,x2,y2,label) VALUES(?,?,?,?,?,?,?)',
                   (device_id, net_ids[row_n[0]], 10, ix * 12 + 10, 85, ix * 12 + 10, row_n[0]))
    cases = [
        ('power', 'Power-on fault / inspect main supply rails', 'Fault symptoms vary; verify the board revision', 'VPH_PWR', ['U1000', 'U2000']),
        ('charging', 'Charging fault / inspect USB and charge path', 'Charging behavior varies by model and board revision', 'USB_VBUS', ['U3000', 'J1000']),
    ]
    for category, title, symptoms, highlight, refs in cases:
        db.execute(
            '''INSERT INTO repair_cases(device_id,category,title_fa,title_en,symptoms_fa,symptoms_en,steps_fa,steps_en,highlight_nets,highlight_refs,jumper_paths_json)
               VALUES(?,?,?,?,?,?,?,?,?,?,?)''',
            (device_id, category,
             '\u0628\u0631\u0631\u0633\u06cc \u0645\u0633\u06cc\u0631 \u062a\u063a\u0630\u06cc\u0647 \u06cc\u0627 \u0634\u0627\u0631\u0698\u061b \u0628\u0627 \u0646\u0642\u0634\u0647 \u0628\u0631\u062f \u062a\u0637\u0628\u06cc\u0642 \u062f\u0647\u06cc\u062f',
             title,
             '\u062f\u0627\u062f\u0647 \u0622\u0645\u0648\u0632\u0634\u06cc \u0639\u0645\u0648\u0645\u06cc\u061b \u0628\u0627 \u0645\u062f\u0644 \u0648 \u0628\u0627\u0632\u0628\u06cc\u0646\u06cc \u0628\u0631\u062f \u062a\u0637\u0628\u06cc\u0642 \u062f\u0647\u06cc\u062f',
             symptoms,
             '\u06f1. \u0628\u0631\u0631\u0633\u06cc \u0627\u062a\u0635\u0627\u0644 \u0628\u0647 \u0632\u0645\u06cc\u0646 \u0648 \u0627\u0646\u062f\u0627\u0632\u0647 \u06af\u06cc\u0631\u06cc \u0645\u0633\u06cc\u0631\n\u06f2. \u0645\u062d\u062f\u0648\u062f \u06a9\u0631\u062f\u0646 \u062c\u0631\u06cc\u0627\u0646 \u067e\u06cc\u0634 \u0627\u0632 \u062a\u0632\u0631\u06cc\u0642\n\u06f3. \u062a\u0637\u0628\u06cc\u0642 \u0628\u0627 \u0634\u0645\u0627\u062a\u06cc\u06a9 \u0645\u0639\u062a\u0628\u0631',
             '1. Check ground and rail measurements\n2. Use current-limited injection\n3. Confirm against a verified schematic',
             json.dumps([highlight]), json.dumps(refs), json.dumps([])))


def seed_if_empty():
    """Add missing starter rows without deleting or duplicating user data."""
    db = get_db()
    added = {'brands': 0, 'plans': 0, 'users': 0, 'devices': 0, 'cad_devices': 0}
    try:
        brand_ids = {}
        for name, slug, icon in BRANDS:
            found = db.execute('SELECT id FROM brands WHERE slug=?', (slug,)).fetchone()
            if found:
                brand_ids[slug] = found['id']
            else:
                cur = db.execute('INSERT INTO brands(name,slug,icon) VALUES(?,?,?)', (name, slug, icon))
                brand_ids[slug] = cur.lastrowid
                added['brands'] += 1

        for code, fa, en, days, price, vip in PLANS:
            if not db.execute('SELECT 1 FROM plans WHERE code=?', (code,)).fetchone():
                db.execute('INSERT INTO plans(code,name_fa,name_en,duration_days,price_irr,features_fa,features_en,is_vip) VALUES(?,?,?,?,?,?,?,?)',
                           (code, fa, en, days, price,
                            '\u062f\u0633\u062a\u0631\u0633\u06cc \u0628\u0647 \u0628\u0631\u062f\u0647\u0627 \u0648 \u0627\u0628\u0632\u0627\u0631\u0647\u0627\u06cc \u062a\u0639\u0645\u06cc\u0631',
                            'Board access and repair tools', vip))
                added['plans'] += 1

        expires = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(days=300)).isoformat()
        demo_users = [
            ('admin', 'admin@example.local', 'Admin@1234', 'admin', 'vip', expires),
            ('tech_vip', 'vip@example.local', 'Vip@1234', 'technician', 'vip', expires),
            ('tech_free', 'free@example.local', 'Free@1234', 'technician', 'free', None),
        ]
        for username, email, password, role, plan, expiry in demo_users:
            if not db.execute('SELECT 1 FROM users WHERE username=?', (username,)).fetchone():
                db.execute('INSERT INTO users(username,email,password_hash,role,plan,sub_expires_at) VALUES(?,?,?,?,?,?)',
                           (username, email, hash_password(password), role, plan, expiry))
                added['users'] += 1

        device_ids = []
        for row in CATALOG:
            slug, model, code_name, board, year, network, soc, access, width, height = row
            brand_id = brand_ids[slug]
            existing = db.execute('SELECT id,release_year,network_gen,soc_chipset FROM devices WHERE brand_id=? AND model=?',
                                  (brand_id, model)).fetchone()
            if existing:
                # Backfill metadata for older installations; never overwrite a
                # value an administrator has already supplied.
                db.execute('UPDATE devices SET release_year=COALESCE(release_year,?),network_gen=COALESCE(network_gen,?),soc_chipset=COALESCE(soc_chipset,?) WHERE id=?',
                           (year, network, soc, existing['id']))
                device_id = existing['id']
            else:
                cur = db.execute(
                    '''INSERT INTO devices(brand_id,model,code_name,board_number,release_year,network_gen,soc_chipset,access_level,description_fa,description_en,board_width_mm,board_height_mm)
                       VALUES(?,?,?,?,?,?,?,?,?,?,?,?)''',
                    (brand_id, model, code_name, board, year, network, soc, access,
                     model + '\u061b \u0627\u0637\u0644\u0627\u0639\u0627\u062a \u0646\u0633\u0644 \u0634\u0628\u06a9\u0647 \u0648 \u062a\u0631\u0627\u0634\u0647 \u0628\u0631\u0627\u06cc \u0645\u0631\u062c\u0639 \u0622\u0645\u0648\u0632\u0634\u06cc.',
                     model + ' catalog entry; release, network and platform metadata are reference information.',
                     width, height))
                device_id = cur.lastrowid
                added['devices'] += 1
            device_ids.append((device_id, row))

        # Model-specific examples supplement generic cases, including on
        # installations whose CAD records were seeded by an earlier run.
        targeted_cases = {
            'iPhone X': [
                ('display', 'Face ID / display inspection', 'Inspect display flex connections and verify the correct board revision', 'VDD_1V8', ['J1000']),
            ],
            'iPhone 7': [
                ('audio', 'Audio IC issue', 'No audio, voice-memo failure, or boot-loop symptoms may indicate an audio-path fault', 'VDD_1V8', ['U2000']),
            ],
            'iPhone 6s': [
                ('touch', 'Touch IC Disease', 'Intermittent or unresponsive touch; inspect touch connectors and verify board-level symptoms', 'VDD_1V8', ['J1000']),
            ],
            'Samsung Galaxy S8': [
                ('display', 'Display or charging-path inspection', 'Check display and charging connectors, then compare measurements with the board revision', 'USB_VBUS', ['J1000', 'U3000']),
            ],
        }
        for device_id, row in device_ids:
            for category, title, symptoms, highlight, refs in targeted_cases.get(row[1], []):
                if not db.execute('SELECT 1 FROM repair_cases WHERE device_id=? AND title_en=?', (device_id, title)).fetchone():
                    db.execute(
                        '''INSERT INTO repair_cases(device_id,category,title_fa,title_en,symptoms_fa,symptoms_en,steps_fa,steps_en,highlight_nets,highlight_refs,jumper_paths_json)
                           VALUES(?,?,?,?,?,?,?,?,?,?,?)''',
                        (device_id, category, title, title, symptoms, symptoms,
                         '1. Inspect connectors and surrounding components\n2. Measure relevant rails\n3. Confirm against a verified board schematic',
                         '1. Inspect connectors and nearby components\n2. Measure relevant rails\n3. Confirm against a verified board schematic',
                         json.dumps([highlight]), json.dumps(refs), json.dumps([])))
        for device_id, row in device_ids:
            if not db.execute('SELECT 1 FROM components WHERE device_id=? LIMIT 1', (device_id,)).fetchone():
                _seed_device_cad(db, device_id, row)
                added['cad_devices'] += 1
        # Provenance for rows this seeder owns; imported rows keep their source.
        db.execute("UPDATE devices SET catalog_source=COALESCE(catalog_source,'seed'),catalog_license=COALESCE(catalog_license,'project')")
        db.commit()
    except Exception:
        db.rollback()
        raise

    if not any(added.values()):
        return None
    return ("catalog ready: {0} devices ({1} added), {2} CAD boards seeded, "
            "{3} brands; spans 1992-2026".format(
                len(CATALOG), added['devices'], added['cad_devices'], len(BRANDS)))
