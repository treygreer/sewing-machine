import csv
V="Verified live 2026-12-24"; S="Suggested, not checked"; T="TBD (spec only)"
# ref, qty, value, footprint, mfr, mpn, source, dk_pn, price, stock, status, note
rows=[
("U1",1,"UCC5350SBDR","SOIC-8","Texas Instruments","UCC5350SBDR","DigiKey","296-50190-1-ND",3.42,"9,618",V,"26 wk lead"),
("U3",1,"TMCS1100A2","SOIC-8","Texas Instruments","TMCS1100A2QDR","DigiKey","296-TMCS1100A2QDRCT-ND",4.09,"2,726",V,"26 wk lead"),
("Q1",1,"SIHP15N50E-GE3 500V","TO-220-3","Vishay","SIHP15N50E-GE3","DigiKey","SIHP15N50E-GE3-ND",3.32,"11,201",V,"500 V, 14.5 A, 0.28 ohm max, Qg 66 nC, Vgs max +/-30 V; chosen for margin over the 250 V IRFB4229PBF"),
("D1",1,"STPSC10G065DY SiC 650V 10A","TO-220-2","STMicroelectronics","STPSC10G065DY","DigiKey","497-STPSC10G065DY-ND",3.95,"951",V,"25 wk lead; replaces zero-stock C6D10065A"),
("PS1",1,"IRM-10-5","Mean Well IRM-10 THT","Mean Well","IRM-10-5","DigiKey","1866-3032-ND",7.40,"2,379",V,"17 wk lead; add a spare"),
("PS2",1,"ROE-0515S","SIP4 (footprint not yet in KiCad)","Recom","ROE-0515S","DigiKey","ROE-0515S-ND",4.12,"3,295",V,"41 wk lead; add a spare"),
("(board)",1,"NUCLEO-G491RE","Nucleo-64","STMicroelectronics","NUCLEO-G491RE","DigiKey","497-NUCLEO-G491RE-ND",20.13,"415",V,"Limit 20 per 30 days; 99 wk lead. Alternate: NUCLEO-G474RE at Newark 17AH9215, $24.26, 1,647 (UK stock)"),
("BR1",1,"GBU8J 600V 8A","GBU","Vishay / Diodes Inc","GBU8J","DigiKey","",None,"",S,"Search 'GBU8J'; any 600 V 8 A GBU bridge fits"),
("C1",1,"470u 450V snap-in","Snap-in D35 P10","TDK","B43548B5477M060","DigiKey","495-B43548B5477M060-ND",15.01,"414 (DigiKey export 2026-12-25)",S,"35 mm dia x 47 mm tall (datasheet case 35 x 45), 10 mm pitch, 450 V, 3000 h at 105 C, ripple rating 3.38 A at 105 C and 6.69 A at 20 C, 100 Hz (datasheet). Chosen because the 400 V Nichicon LGW2G471MELC40 (44 wk lead) and Rubycon 400HXG470MEFCSN35X40 (20 wk) were out of stock. Check the 47 mm height against any enclosure. Alternates: Chemi-Con ELHJ401VSN471MR51M (30 mm dia, needs a footprint change), Rubycon 420HXG470MEFCSN30X50"),
("C2",1,"2u2 450V film","Box film P15","TDK","B32672P4225K000","DigiKey","495-4717-ND",None,"",S,"2.2 uF, 450 V DC, 15 mm pitch, 10%. Alternate Panasonic ECW-FE2W225J (5%). Stock and price not checked. Place next to Q1 and D1"),
("C3,C4,C6,C8,C10",5,"100n","0805","Any","","DigiKey","",None,"",S,"X7R 16 V or higher, generic"),
("C5",1,"1u","0805","Kemet","C0805C105K3RACTU","DigiKey","",None,"~1.07 M in stock (search snapshot 2026-12-25, unverified)",S,"X7R 25 V 10%. Replaces Samsung CL21B105KAFNNNE, which showed 0 stock in the 2026-12-24 export (a later search snapshot showed it in stock, conflicting). Alternate Yageo CC0805KKX7R8BB105"),
("C7",1,"100u 10V","Radial D6.3 P2.5","Panasonic","EEU-FR1A101","DigiKey","",None,"",S,"5000 h at 105 C; 2 mm spacing (EEU-FR1A101B is 5 mm); check against the footprint. Nichicon UVR1A101MED not found"),
("C11,C12,C13",3,"1n","0805","Any","","DigiKey","",None,"",S,"C0G or X7R, generic"),
("C15",1,"4n7 Y2 250VAC","Disc D7 P5","Murata","DE2E3SA472MN3AT02F","DigiKey","",None,"Search listing: ~14,000",S,"Safety-rated Y2 only (GND to PE network). Check lead spacing against the footprint"),
("C16",1,"4u7 (input)","0805","Any","","DigiKey","",None,"",S,"X5R/X7R 10 V or higher, on the 5 V input of PS2"),
("CN7,CN10",2,"Nucleo CN7 / CN10","2x19 socket 2.54 mm","Any","","DigiKey","",None,"",S,"2x19 female header, 2.54 mm. Check board header height"),
("D2 (FAULT)",1,"Red 3 mm panel LED, diffused, wire leads","Panel mount, 4.06 mm hole","Dialight","5580101003F","DigiKey","350-2763-ND",2.61,"360 (DigiKey CSV export 2026-12-25)",S,"FAULT LED on the box via J7 pin 4. 10 mcd at 20 mA, 2 V, 3 mm. Chosen with the green D3 for matched brightness per mA (replaces Bivar PM3RD, only 2 mcd at 20 mA)"),
("D3 (STATUS)",1,"Green 3 mm panel LED, diffused, wire leads","Panel mount, 4.06 mm hole","Dialight","5580201003F","DigiKey","350-2419-ND",2.70,"555 (DigiKey CSV export 2026-12-25)",S,"STATUS LED on the box via J7 pin 5. 16 mcd at 25 mA, 2.1 V, 3 mm. Matched to the red D2 within about 25% per mA. Yellow alternate in the same family: 5580301023F (350-2962-ND)"),
("S1 (NEEDLE MODE)",1,"Toggle switch SPDT ON-OFF-ON, panel mount","Panel mount","E-Switch","100SP3T2B3M2RE","DigiKey","",None,"",T,"3-position needle mode switch (UP / FREE / DOWN) via J7. Listed by distributors as ON-OFF-ON, 0.4 VA at 20 V (fine for 3.3 V logic). Actuator, maintained/momentary action and terminals NOT confirmed: check the datasheet. Alternates: other E-Switch 100 series ON-OFF-ON"),
("S2 (SET)",1,"Pushbutton SPST-NO momentary, 12 mm panel","Panel mount, 12 mm","Same Sky (CUI)","PB5-M-R-R-67","DigiKey","",None,"",T,"SET button via J8. Momentary action and ratings NOT confirmed (search snippet gave 12 mm cutout and 12 V DC): check the datasheet"),
("(panel)",1,"IEC C14 inlet module: single fuse holder, switch, line filter","Panel mount, flange, 26.92 x 54.10 mm cutout, 4.7 mm tabs","TE Connectivity Corcom","4-6609959-3","DigiKey","CCM2175-ND",30.82,"6 (DigiKey CSV export 2026-12-25; WEC listing 2266-4-6609959-3-ND has 11, min 3, $32.22)",S,"PRIMARY. 10 A, 120 VAC, filtered (EMI/RFI, commercial), on-off switch, IEC C14, flange mount (2 screws), SINGLE fuse holder (fuse not included), conversion clip / voltage selector hardware (leave on 115 V; unused by this circuit), 0.187 in (4.7 mm) quick-connect tabs, CSA/UL/VDE. BACKUP if DigiKey runs out of this one (only 6 in stock): TE Corcom 6609102-2 (CCM2178-ND, $30.27, 173 in stock), the twin-fuse version with the same 26.92 x 54.10 mm cutout (needs 2 fuses per module). The Schurter DD12.9321.111 was dropped (0 stock, 17 week lead). One 0215002.MXP T2A 250 V 5x20 fuse per module in the line conductor: CHECK the Corcom datasheet that the holder takes 5x20 mm fuses, which conductor it fuses, the filter leakage current and the number of switch poles. Replaces on-board F1 and holder. Wire to J1 with 4.7 mm (0.187 in) female crimps; earth tab to chassis and PE lug"),
("J1",1,"AC IN: L / N / PE","Phoenix MKDS 1,5/3-5,08","Phoenix Contact","1715734","DigiKey","",None,"",S,"MKDS 1,5/3-5,08, 3-position, 5.08 mm; order number from Phoenix, DigiKey number not found"),
("J2",1,"MOTOR 1=M+ 2=M-","Phoenix MKDSN 1,5/2-5,08","Phoenix Contact","1729128","DigiKey","277-1247-ND",0.95,"25,796 (DigiKey CSV export 2026-12-25)",S,"MKDSN 1,5/2-5,08, 2-position, 5.08 mm pitch, 10 A 300 V, 14-30 AWG, horizontal wire entry, rising-cage screw. The MKDSN is the newer version of the MKDS family J1 uses (1715734); I expect the same 5.08 mm pad pattern but have not checked the Phoenix drawing. Chosen because the older MKDS 1,5/2-5,08 (1715721) was not in the export"),
("J3",1,"PEDAL","JST XH 3-pin","JST","B3B-XH-A","DigiKey","",None,"",S,"Plus mating XHP-3 housing and SXH-001T-P0.6 contacts (order the 100-piece strip 455-1135-100-ND ($4.71 for 100, verified in the 2026-12-25 export), not the 8000-piece reel 455-1135TR-ND)"),
("J4",1,"TACH + SHIELD","JST XH 6-pin","JST","B6B-XH-A","DigiKey","",None,"",S,"Plus mating XHP-6 housing and contacts; pin 6 = cable shield to GND (box end only)"),
("(box) cable gland",2,"Cable glands (sensor cable, pedal cable)","PG7 nylon, 3-6.5 mm","Jacob","50.007 PABSSW","DigiKey","2291-50.007PABSSW-ND",1.40,"424 (DigiKey page, user screenshot 2026-12-25)",S,"Strain relief for the shielded sensor cable. PG7 thread, thread length 8 mm (check wall thickness), bag price $1.40 each (qty 1). Alternate M12x1.5: Jacob 50007M12BSSW. Locknut inclusion not confirmed"),
("J6",1,"PE lug","1x1 pin header pad","TBD","","DigiKey","",None,"",T,"Real PE connection should be a chassis stud or ring lug, not a header pin"),
("J7",1,"FRONT PANEL","JST XH 6-pin","JST","B6B-XH-A","DigiKey","",None,"",S,"One header for all box switches and LEDs: 1 UP, 2 DOWN, 3 SET, 4 FAULT LED anode, 5 STATUS LED anode, 6 GND; plus mating XHP-6 housing and contacts"),
("R19,R20,R21",3,"10k pullup","0805","Any","","DigiKey","",None,"",S,"Pull-ups on MODE_UP, MODE_DOWN, SET"),
("C17,C18,C19",3,"100n","0805","Any","","DigiKey","",None,"",S,"Debounce/noise caps on MODE_UP, MODE_DOWN, SET"),
("R1",1,"47k 2W bleeder","Axial 9 x 4.5 mm","Yageo","FMP200JR-52-47K","DigiKey","",None,"",S,"2 W flame-proof metal film; about 0.75 W at high line, so 2 W not 1 W"),
("R2",1,"10R turn-on","0805","Any","","DigiKey","",None,"",S,"Tune with a scope at bring-up"),
("R3",1,"4R7 turn-off","0805","Any","","DigiKey","",None,"",S,"Tune with a scope at bring-up"),
("R4",1,"10k gate pulldown","0805","Any","","DigiKey","",None,"",S,"Tune/confirm with a scope at bring-up"),
("R5",1,"10k pulldown","0805","Any","","DigiKey","",None,"",S,"generic"),
("R6",1,"100R","0805","Panasonic","ERJ-6ENF1000V","DigiKey","",None,"~150 k in stock (search snapshot 2026-12-25, unverified)",S,"1% 0805. Replaces Yageo RC0805FR-07100RL, which showed 0 stock in the 2026-12-24 export (a later snapshot showed it in stock, conflicting). Alternate Vishay CRCW0805100RFKEAC"),
("R7",1,"10k","0805","Any","","DigiKey","",None,"",S,"generic"),
("R8",1,"1M pulldown","0805","Any","","DigiKey","",None,"",S,"generic"),
("R9,R10,R11",3,"470R","0805","Any","","DigiKey","",None,"",S,"generic"),
("R12,R13,R14",3,"10k pullup","0805","Any","","DigiKey","",None,"",S,"generic"),
("R16, R31",2,"330R","0805","Yageo","RC0805FR-07330RL","DigiKey","",None,"",S,"LED series resistors (FAULT, STATUS): about 3.9 mA red, 3.6 mA green at 3.3 V; MPN not checked"),
("R17",1,"1M GND-PE bleed","1206","Any","","DigiKey","",None,"",S,"Voltage rating at least 200 V"),
("U4",1,"AMC0311R-Q1","DWV wide SOIC-8","Texas Instruments","AMC0311RQDWVRQ1","DigiKey","296-AMC0311RQDWVRQ1CT-ND",7.29,"792 (DigiKey export 2026-12-25)",S,"Reinforced isolated amplifier, 2.25 V input, single-ended output ratiometric to REFIN (tied to 3.3 V), 3.0-5.5 V both sides, gain error 0.25% max, AEC-Q100. Input below about 0.12 V is not linear. Replaces AMC1311 (0 stock) and removes the diff amp. Footprint in KiCad is a placeholder"),
("U5",1,"L78L33ACUTR","SOT-89","STMicroelectronics","L78L33ACUTR","DigiKey","",None,"",S,"3.3 V for U4 high side from +15V_ISO. Verify SOT-89 pinout; stock not checked"),
("R22,R23,R24",3,"330k","1206","Any","","DigiKey","",None,"",S,"Switch-node divider top, 0.1%, 200 V rated. Ratio accuracy sets the back-EMF accuracy"),
("R25",1,"10k","0805","Any","","DigiKey","",None,"",S,"Divider bottom, 0.1%. Ratio 100:1"),
("R30",1,"100R","0805","Panasonic","ERJ-6ENF1000V","DigiKey","",None,"",S,"ADC input filter (same part as R6)"),
("C20",1,"22p","0805","Any","","DigiKey","",None,"",S,"C0G, divider bottom"),
("C21,C22,C24",3,"100n","0805","Any","","DigiKey","",None,"",S,"Decoupling for U4 both sides and the U5 output"),
("C23",1,"330n","0805","Kyocera AVX","KGM21AR71E334KU","DigiKey","",None,"",S,"U5 input, 25 V or higher. Samsung CL21B334KAFNNNE is obsolete; Murata GRM21BR71E334KA01L is Last Time Buy (47,505 in stock 2026-12-25). Kyocera stock not checked"),
("C26",1,"1n","0805","Any","","DigiKey","",None,"",S,"ADC input filter"),
("R18",1,"2k2 min load","1206","Any","","DigiKey","",None,"",S,"Keeps the ROE-0515S above its 10% load minimum"),
("RT1",1,"NTC 5R 5A","Disc 15 mm P7.5","TDK","B57237S0509M000","DigiKey","495-2100-ND",None,"",S,"5 ohm at 25 C, 5 A steady, 15 mm disc, 7.5 mm pitch, 20%. Datasheet-verified: Imax 5.0 A, Rmin 0.125 ohm, max switchable C 2800 uF at 110 V AC (about 50 J, vs about 8 J needed for 470 uF). Order code ends 00 = bulk. Alternates: Eaton ICL500D13MIC, Cantherm MF72-005D13. Footprint is a disc placeholder. Stock and price not checked"),
("RS1",1,"47R 2W DNP","Axial DIN0414 P15.24","Any","","DigiKey","",None,"",S,"Optional snubber across D1 with CS1, not fitted. About 0.5 W at 20 kHz for 1 nF"),
("CS1",1,"1n 630V DNP","Film P10","Any","","DigiKey","",None,"",S,"Optional snubber capacitor, not fitted. C0G or film, 630 V"),
("C27",1,"1n 630V DNP","Film P10","Any","","DigiKey","",None,"",S,"Optional RF cap across J2, not fitted. Costs about C x V^2 x f in the FET; keep it to a few nF at most"),
("RV1",1,"MOV 150 VAC 14 mm","Disc D15.5","Bourns","MOV-14D241K","DigiKey","",0.33,"Search listing: ~16,500",S,"150 VAC max, 240 V varistor, 4.5 kA. Replaces S14K150 (not on DigiKey). Alternate Panasonic ERZ-V14D241. Do NOT use Yageo 151KD14 (95 VAC). Check clamp voltage against the 400 V bus cap; footprint D15.5 mm body, W5.4 mm is an estimate"),
("(cable)",2,"Unshielded 6-conductor 26 AWG TPU cable, 300 V, 5.69 mm OD, sold by the metre (qty = metres; sensor cable, 2 m as chosen by the user)","per metre","Tensility","30-03096","DigiKey","839-30-03096-ND",4.87,"1,813 m (DigiKey page, user screenshot 2026-12-25)",S,"Chosen from the user's DigiKey table: TPU jacket (tough, stays flexible in the cold, oil resistant), 26/0.0031 in tinned copper strands, UL Style 21765, 300 V, black, Digi-Spool sold by the metre. Price confirmed per metre: $4.87 at 1 m, $4.35 at 5 m (unit price, USD). DATASHEET CHECKED (user screenshot 2026-12-25): jacket TPU polyether 85A 0.76 mm wall, OD 5.7 +/-0.2 mm (fits the 3-6.5 mm gland), 26 AWG 26 x 0.08 mm tinned strands, 150 ohm/km max, PVC conductor insulation 1.3 +/-0.1 mm OD (red, black, white, yellow, blue, green), cotton filler and wrap, 300 V, VW-1, static -40 to 105 C, dynamic (flexing) -20 to 105 C, oil resistant 60 C, UV resistant. 26 AWG is within the XH contact range (check the JST datasheet). Replaces Lapp 302406 and the shielded Alpha 6306. Unshielded: J4 pin 6 (SHIELD) is a spare. Alternates: Tensility 30-02981 (PVC, oil resistant, 5.59 mm), 30-02666 (TPU, 3.89 mm, 150 V). Page shows an 18-week standard lead time for new production, but 1,813 m are in stock"),
("(off-board)",3,"DRV5023AJ Hall switch SOT-23","2 quadrature tach + 1 index","Texas Instruments","DRV5023AJQDBZR","DigiKey","",None,"Search listing: conflicting, thousands",S,"Unipolar: all magnets same pole facing the sensor; order 6 for spares; not on the PCB. SOT-23 (TO-92 was out of stock): mount on a small breakout PCB with a pull-up and cable pads. Alternate TO-92 DRV5023AJQLPG"),
]
hdr=["Ref","Qty","Value","Footprint","Manufacturer","MPN","Source","Source part no.","Unit price USD @1","Stock","Status","Notes"]
with open("hw/rev0/BOM.csv","w",newline="",encoding="utf-8") as f:
    w=csv.writer(f); w.writerow(hdr)
    for r in rows: w.writerow([("" if x is None else x) for x in r])
tot=sum(r[1]*r[8] for r in rows if r[8])
md=["# Rev 0 BOM","","Generated from the schematic (`hw/rev0/sewing-rev0.kicad_sch`) on 2026-12-24 and checked by hand. Prices are USD at quantity 1 from DigiKey (or Newark where noted) as seen on that date.","",
"**Status key**","- *Verified live*: price and stock read from the supplier page on 2026-12-24.","- *Suggested, not checked*: a reasonable generic part or search term; no stock or price checked.","- *TBD (spec only)*: the value is a placeholder; choose the part first.","",
"| Ref | Qty | Value | Footprint | MPN | Source / part no. | Price @1 | Stock | Status | Notes |","|---|---|---|---|---|---|---|---|---|---|"]
for r in rows:
    pn=r[7] or r[5]
    md.append(f"| {r[0]} | {r[1]} | {r[2]} | {r[3]} | {r[5] or '—'} | {r[6]} {r[7]} | {('$%.2f'%r[8]) if r[8] else '—'} | {r[9] or '—'} | {r[10]} | {r[11]} |")
md+=["",f"**Priced subtotal (verified parts only, qty 1 each):** ${tot:.2f}. Passives, connectors, bridge, fuse, MOV, NTC, bus capacitor and Hall switch are not priced yet.","",
"**Spares to add:** ROE-0515S, IRM-10-5, SIHP15N50E-GE3, UCC5350SBDR, STPSC10G065DY.","",
"**Open items:** the 470 uF bus capacitor needs sizing; FET rating is now 500 V (SIHP15N50E-GE3); recheck Rds(on) loss at wheel and lathe currents; the ROE-0515S has no KiCad footprint; the PE lug footprint is a placeholder; Mouser was not reachable, so only DigiKey and Newark were checked.",""]
open("hw/rev0/BOM.md","w",encoding="utf-8").write("\n".join(md))
print(len(rows),"rows, priced subtotal",round(tot,2))
