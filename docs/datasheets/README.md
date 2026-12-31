# Datasheets

Vendor PDFs used for this design. One large file is not committed:

- **STM32G4_RM0440_reference-manual.pdf** (39 MB): ST RM0440, STM32G4 series reference manual. Download from ST's website and save here under that name.

| File | Part(s) | Notes |
|---|---|---|
| STM32G491xx_datasheet.pdf, STM32G474xx_datasheet.pdf | MCU | G491RE is the target |
| NUCLEO-G474RE_UM2505.pdf | Nucleo-64 board | covers the G491RE board's pin layout |
| UCC5350_gate-driver.pdf | U1 gate driver | |
| TMCS1100_current-sensor.pdf | OLDER current sensor (superseded) | TMCS1100 datasheet, A2 = 100 mV/A, basic isolation only. U3 is now the TMCS1123B4AQDVGR (reinforced, 100 mV/A, 1.65 V at zero); its datasheet is `TI_TMCS1123_current-sensor.pdf` |
| AMC1311_isolated-amplifier.pdf | AMC1311 and AMC1311B | |
| TI_AMC1311-Q1_isolated-amplifier.pdf | AMC1311-Q1 (not used) | high side 4.5-5.5 V, gain error 1% max |
| TI_AMC0311R-Q1_isolated-amplifier.pdf | U4 AMC0311RQDWVRQ1 | single-ended ratiometric output, 3.0-5.5 V both sides |
| MeanWell_IRM-10_acdc.pdf, RECOM_ROE-0515S_dcdc.pdf | PS1, PS2 | |
| Vishay_SIHP15N50E_mosfet.pdf | Q1 | |
| DRV5023_hall-switch_off-board.pdf | tach/index Hall sensors | unipolar switch |
| TDK_B57237_inrush-ntc.pdf | RT1 B57237S0509M000 | series sheet; max capacitance table covers 470 uF at 110 V AC; 5 ohm row: Imax 5.0 A, 2800 uF at 110 V AC |
| TDK_B32672_film-capacitor.pdf | C2 B32672P4225K000 | B32671Z..B32676Z series sheet (2018) |
| TDK_B43548_bus-capacitor.pdf | C1 B43548B5477M060 | ripple 3.38 A at 105 C (IAC,R), case 35 x 45 |
| Rubycon_HXG_bus-capacitor.pdf | former C1 400HXG470MEFCSN35X40 (out of stock) | ripple current table |
| Yageo_FMP_bleeder-resistor.pdf | R1 FMP200JR-52-47K | copy from a distributor mirror, 2020 revision |
| ST_L78L_3v3-regulator.pdf | U5 L78L33ACUTR | L78L family sheet |
| Microchip_MCP6001_op-amp.pdf | former U6 MCP6001 (removed) | |
| STM32G431xx_datasheet.pdf | MCU | DS12589 Rev 6; G431CBT6 (LQFP48) is the bare-MCU candidate for the `rev0-bare-g431` branch |
| Samtec_FTSH_through-hole-micro-header.pdf | J8 STDC14 header | FTSH-107-01-L-D-K: 0.40 mm square pins, 1.27 mm pitch, -K = keying shroud for the FFSD cable (Samtec F-224, Rev 11MAR25) |
| ST_UM2910_STLINK-V3MINIE.pdf | J8 STDC14 pinout, probe | UM2910 Rev 5: STDC14 table 4 (page 11), pin types are from the probe side |
| Diodes_AP2112.pdf | U7 3V3 regulator | AP2112 datasheet DS39724 Rev 2-2 (June 2017): SOT25 thermal resistance 184 C/W, no copper-area or layout guidance |
| TI_UCC5390_isolated-gate-driver.pdf | U1 gate driver (alternates) | SLLSER8J (Aug 2024), covers UCC5310/5320/5350/5390. DWV package: 5 kVrms, 8.5 mm creepage and clearance, VIORM 2121 Vpk, reinforced per VDE 0884-11. DWV options are only UCC5310MC, UCC5320SC, UCC5350MC and UCC5390EC (UCC5390SC is D package, 3 kVrms). E version: single OUT, pin 7 = GND2 (UVLO referenced to GND2), 12 V UVLO rising 12 V typ / 13 V max |
| Littelfuse_TMOV-iTMOV.pdf | RV1 thermally protected varistor | TMOV/iTMOV rev 2025-10-15. TMOV14RP150E: 150 Vrms / 200 Vdc, 216-264 V at 1 mA, clamp 395 V at 50 A, 6 kA, 60 J, 800 pF, -55 to +85 C; 17 mm max dia, 9 mm max thick, leads 7.5 mm pitch, 0.76-0.86 mm; thermal element opens on overheating |
| Bourns_MOV-14D_varistor.pdf | RV1 varistor | MOV-14DxxxK series. 14D241K: 150 Vrms / 200 Vdc, 216-264 V at 1 mA, clamp 395 V at 50 A (8/20 us), 4.5 kA, 63 J, 996 pF, -40 to +105 C; 16.5 mm max dia, T 4.0 mm max, leads 7.5 mm |
| Infineon_1ED312x_gate-driver.pdf | U1 gate driver (alternate) | 1ED31xxMC12H rev 1.10 (2021-10-04). PG-DSO-8 300 mil, reinforced per VDE 0884-11 (VIOTM 8000 Vpk, VIORM 1767 Vpk), UL 1577 5.7 kVrms, clearance and creepage over 8 mm, CTI 400. 1ED3120/21/23/24 have split outputs. Pinout: 1 VCC1, 2 IN+, 3 IN-, 4 GND1, 5 VEE2, 6 OUT-, 7 OUT+, 8 VCC2 (VCC2/VEE2 and the output pins are swapped against the UCC5320SC) |
| Nichicon_LGX_snap-in.pdf | C1, C9 bus capacitor | Nichicon LGX catalogue pages (CAT.8100N, 3 pages). LGX2E471MELA35: 25 x 35 mm, 470 uF 250 V, rated ripple 1600 mArms at 105 C 120 Hz, frequency coefficient 1.45 at 10 kHz and 1.50 at 50 kHz or more (200 to 250 V), 5000 h endurance at rated ripple, flat 0.8 x 1.5 mm terminals, 2 holes of 2 mm at 10 mm pitch. No temperature multiplier table in these pages |
| TI_AMC0x11R-Q1_isolated-amplifier.pdf | U4 isolated amplifier (wheel) | AMC0x11R-Q1 Rev. B (automotive version; the BOM part is the commercial AMC0311R). Linear input range 77 mV to 2.25 V (clipping 2.56 V), offset +/-1.5 mV max, gain error +/-0.25% max, bandwidth 120 kHz min, REFIN 96 k to GND2 |
| TI_TMCS1123_current-sensor.pdf | U3 current sensor | TMCS1123 Rev. D (SBOSA24D, May 2026). B4A: 100 mV/A, 1.65 V zero, range +-15.5 A at VS = 3.3 V, 250 kHz bandwidth, 1 us response, noise 170 uA/sqrt(Hz), offset +-1.5 mV max, 5 kVrms reinforced |
| Adam-Tech_IEC-GS-1-100_inlet.pdf | AC inlet candidate | Adam Tech IEC-GS-1-100 drawing (rev C, image-only PDF). C14 inlet with rocker switch and one 5x20 mm fuse drawer ("accepts 1 fuse only", recommended 2.5 W, 10 A, 250 V), snap-in panel, 0.187 in tabs. Rating 15 A at 125 VAC (UL), 10 A at 250 VAC; switch 10 A at 125 VAC, 6 A at 250 VAC. Cutout 47.0 x 27.8 mm. Pole count is not stated; the bottom view shows 4 switch tabs (likely DPST, confirm). Fuse is in one conductor only. |
| MeanWell_IRM-03_acdc.pdf | PS1, PS2 AC-DC modules | IRM-03 series spec (2025-08-08). 3 W, 85-305 VAC, 47-63 Hz. AC current typ 70 mA at 115 VAC and 40 mA at 230 VAC (per the 5 V model column set), inrush typ 10 A at 115 VAC (cold start), leakage under 0.25 mA at 277 VAC, I/P-O/P withstand 4.2 kVac, Class II (no FG pin), built-in EMI filter (EN55032 Class B), OVC II. Models 5 V 600 mA (IRM-03-5) and 15 V 200 mA (IRM-03-15). THT body 37 x 24 x 15 mm; pins 1 AC/L, 3 AC/N, 14 -Vo, 16 +Vo, others NC. The spec states NO recommended input fuse and no internal fuse |
| Bel_5HT_ceramic-fuse.pdf | F2 and inlet fuses | Bel 5HT/5HTP time-lag 5x20 mm ceramic (5HTD0903). 250 mA to 10 A, 250 VAC at 1,500 A breaking, IEC 127-2 sheet 5. Melting I2t (A2s, below 10 ms / at 10 In): 3.15 A 31 / 38, 10 A 601 / 812 (0.5 A 0.46 per the DigiKey page); cold-resistance and volt-drop table; maximum dissipation 1.2 W at 3.15 A and 2.9 W at 10 A (the Adam Tech drawer is rated 2.5 W). Time-current curve included. Approvals CCC, CE, CSA, cULus |
| TI_AMC0x11R_isolated-amplifier.pdf | U4 isolated amplifier (wheel), the actual BOM part | AMC0211R / AMC0311R commercial datasheet, SBASAR1A (July 2025, revised November 2025). Compared 2026-12-31 against the saved -Q1 datasheet: the electrical, timing and isolation tables carry the same numbers (77 mV to 2.25 V linear range, offset +-1.5 mV, gain error +-0.25%, CMTI 150 V/ns min, same DWV package and insulation table); the differences are the AEC-Q100 and automotive wording only. Fully specified -40 to +125 C |
| Diotec_GBU8_bridge-rectifier.pdf | BR1 candidate (Diotec GBU8J) | Diotec GBU8A...GBU8M bridge (GBU8J: 600 V, IFAV 5.6 A free-standing R-load / 4.5 A C-load at 40 C, 8 A with 300 cm2 fin, IFSM 200 A, VF below 1.0 V at 8 A, RthJA 19 K/W, RthJC 3.0 K/W), checked 2026-12-31 |
| ST_STPSC10G065-Y_sic-diode.pdf | D1 SiC freewheel diode | ST STPSC10G065-Y 650 V 10 A SiC Schottky (D1: VF 1.30 typ / 1.45 max at 10 A, IFSM 70 A, Rth(j-c) 1.35 typ / 1.9 max, conduction loss P = 0.879 IF(AV) + 0.082 IF(RMS)^2, Qc 29 nC), checked 2026-12-31 |
| Panasonic_ECW-F_film-capacitor.pdf | C2 film capacitor | Panasonic ECW-F(A) metallized polypropylene catalogue pages (2016-02-01). 250 VDC row, 2.2 uF (ECWF2225J): L max 18.8, T max 12.6, H max 17.6 straight leads, lead pitch 15.0 +/-1.0, lead dia 0.8; tan d below 0.1% at 1 kHz; category 105 C. Footnote: peak-to-peak 240 Vp-p / zero-to-peak 450 V (appears with the 450 V row, not clear for 250 V). NOT included: permissible AC voltage page, dV/dt and ripple-current ratings. Checked 2026-12-31 |
| Wurth_890334023028CS_X2-capacitor.pdf | CX1 X2 capacitor | Wurth WCAP-FTXX 0.22 uF +/-10%, 310 VAC X2 MKP. L 13.0, W 8.0, H 14.0, pitch 10.0, pin dia 0.6, recommended hole 0.9 mm; dV/dt 300 V/us; 2.5 kV surge (24 pulses); DF below 0.10% at 1 kHz; self-heating 7 C. Checked 2026-12-31 |
| Panasonic_EEU-FR-A_electrolytic.pdf | C7 aluminium electrolytic | Panasonic EEU-FR (FR-A) radial aluminium electrolytic. EEUFR1A101: 100 uF 10 V, D5.0 x L11.0 mm, lead spacing 2.0 mm, lead dia 0.5 mm, ripple 280 mA rms at 100 kHz / 105 C, impedance 0.300 ohm at 100 kHz, 5000 h at 105 C, checked 2026-12-31 |
| Phoenix_1729128_MKDSN-1,5-2-5,08.pdf | J1, J2, J9 terminal block | Phoenix MKDSN 1,5/2-5,08: nominal 13.5 A, 400 V, pitch 5.08 mm, solder pin 0.5 x 1 mm, hole 1.3 mm, width 10.16, height 13.5, checked 2026-12-31 |
