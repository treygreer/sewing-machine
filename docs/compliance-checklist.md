# Design-to-comply checklist (Rev 0, Sailrite sewing machine)

Goal: build the board and box so they would pass a safety and EMC lab, without actually paying for certification.
Written 2026-12-27 from the design notes and the generated board, **not from the standards themselves**. Nobody has opened
IEC/UL text for this; every numeric limit below is from memory and must be confirmed against the standard that is
chosen. Status: **done** = in the design and checked, **partial** = designed but not verified, **open** = not done.

## 1. Which standard, and what the product is

| Question | Working answer |
|---|---|
| Product | Class I (protective earth) mains-powered speed controller in an aluminum box, driving a series/PM DC sewing-machine motor, 120 V / about 5 A |
| Safety standard (pick one and read it) | UL/CSA 62368-1, or UL 60335-1 with 60335-2-28 if it is judged part of the sewing machine; UL 60730-1 if assessed as an automatic control (adds software-safety rules for firmware that protects against hazards) |
| EMC | FCC Part 15B, Class B (household). EU equivalent EN 55014-1 / 55014-2 if ever relevant |
| Mains | 120 V nominal, 132 V high line, about 187 V peak on the bus |

Decision for the owner: confirm the standard first. The clause numbers and limits below change with it.

## 2. Insulation and spacing

| Item | Requirement (verify) | This design | Status |
|---|---|---|---|
| Hot side to earthed box (basic insulation) | about 1.5 mm creepage and less air clearance at 120 V, pollution degree 2 | 2.2 mm minimum at the BR1 pads; 2.0 mm floor accepted for Rev 0 (design-decisions.md, Enclosure); worst case about 1.7 mm with 0.5 mm of board and standoff tolerance | partial |
| Hot side to touchable cold side (reinforced) | about twice basic, about 3 mm or more, plus about 3 kV hipot | Required (IEC 60664-1 tables, from memory, unverified against the standard; 120 V, PD2, group IIIa): clearance about 1.5 mm (OVC II) to 3.0 mm (OVC III), creepage about 2.8 to 3.6 mm. Achieved, measured on the 2027-01-01 board (copper to copper across the moat, fills included): top layer about 5.0 mm (moat keepout x 95.2 to 100.0 mm, 4.8 mm wide, widened from 4.2 mm on 2027-01-01, plus fill clearances; narrowest at y = 112.4 mm by U1), bottom layer about 7.1 mm; the closest hot and cold copper anywhere on the board (HOT_15V fill to the +3V3 fill) is between 4.8 and 5.0 mm. The earlier "8 mm moat, 5.5 mm" figures were stale: the board has a 4.8 mm keepout, not 8 mm. That passes the 2.8 to 3.6 mm creepage above, but not an 8 mm target. Isolator pad gaps: U1 8.2 mm, U3 8.1 mm, U4 9.1 mm (the packages set these; U1 is only 0.2 mm over the Infineon 8 mm figure). The isolator packages are rated for more (8 mm) than the board surface gives (5.0 mm), so the board surface is the limit. Accepted for Rev 0 on 2027-01-01 (120 V only, closed clean enclosure, FR-4 group IIIa, under 2000 m, cold GND earthed through J6); see design-decisions, Moat decision. Revisit before a wet or dusty wheel build, 240 V use or certification; megger hot to cold at bring-up | accepted (Rev 0)
| Insulating pads under Q1, D1, BR1 | rated for the voltage, overhang each tab by at least the creepage floor; BR1 needs about 1.5 mm | specified, not purchased or measured | open |
| Isolation parts rated for the barrier | reinforced rating from the datasheet | **Swapped 2026-12-27:** U1 UCC5320SCDWVR (5 kVrms, 8.5 mm, TI datasheet checked), **replaced 2026-12-30 by Infineon 1ED3121MC12HXUMA1 (reinforced per VDE 0884-11, VIOTM 8000 Vpk, VIORM 1767 Vpk, UL 1577 5.7 kVrms, clearance and creepage over 8 mm, CTI 400; datasheet rev 1.10 checked) because the TI part was out of stock**, U3 TMCS1123B4AQDVGR (5 kVrms reinforced, 8.1 mm land pattern, TI datasheet checked), PS2 Murata MGJ2D051505SC (5.2 kVDC; **checked 2026-12-27 on the Murata MGJ2 datasheet (kdc_mgj2.pdf, E151252): reinforced insulation to UL60950 at a working voltage of 150 Vrms max, basic/supplementary 300 Vrms; ES60601-1 1 MOOP at 300 Vrms or 2 MOOP at 200 Vrms; internal creepage/clearance 2 mm, OVC II; pinout matches the footprint**. The barrier sees HOT_GND (the bridge DC-, 0 to -187 V against N, about 120 Vrms) against cold GND, so 150 Vrms covers 120 V and 132 V high line but with thin margin; it is below the 187 V DC peak, so do not treat HOT_GND as a steady DC level. The unit also wants a 1.25 A anti-surge UL-recognised input fuse on +5 V (not fitted yet). U4 AMC0311R-Q1 reinforced; PS1 is now the IRM-03-5 (Class II, 4.2 kVac input-to-output withstand, Mean Well datasheet). Parts not yet bought: stock and prices unchecked. **Revised 2026-12-31:** PS2 is now Mean Well IRM-03-15 on the AC line with its output on HOT_GND, so it no longer crosses the barrier and needs no reinforced rating (the MGJ2 150 Vrms margin above is historical). Barrier parts are now PS1 (IRM-03-5, Class II; read the datasheet for the isolation class), U1, U3 and U4 (commercial AMC0311R, same reinforced rating as the Q1 part) | partial |
| Placeholder footprints | real footprints with real creepage | PS1 and PS2 use the IRM-03 footprint (spacing and pins checked against the Mean Well mechanical page 2027-01-01). U4 matches the TI DWV0008A example land pattern exactly (1.8 x 0.6 mm pads, 10.9 mm centres, 9.1 mm nominal clearance, read 2027-01-01). U1 pads 1.6 x 0.6 mm at 9.8 mm centres against the Infineon PG-DSO-8 drawing (lead tip span 10.3, width 0.4, foot 0.81 +/-0.4, pitch 1.27; Infineon gives no land pattern): toe 0.55 mm beyond the lead tip, reasonable | closed |
| BR1 lead order | GBU leads are - ~ ~ + (Diotec and Vishay agree); AC on the two middle leads | Schematic fixed 2027-01-01 (symbol sewing-rev0:D_Bridge_GBU). PCB updated and rerouted (pad 1 VBUS, 2 N, 3 L_RT, 4 HOT_GND), DRC and schematic parity clean 2027-01-01. Still check the pad 1 (+) end against the real part's chamfer when it arrives | closed (layout); verify on the part |
| Y capacitor | none: PE is wired to the box and to a cold-side GND lug (J6); C15 and R17 removed 2026-12-29 | no Y cap to rate; the cold side is earthed, so the touch-current question moves to the Q1 tab and filter leakage | closed |
| Hot-side track spacing | about 0.6 mm between uncoated outer-layer conductors at 101-300 V (IPC-2221B figure, from memory) | enforced in DRC since 2026-12-27 by a 0.6 mm rule in `hw/rev0/sewing-rev0.kicad_dru` for the VBUS, VSW, L_F, N, J2 and BR1 nets (a net class in the project file was dropped by KiCad on save); the router has its own copy | done |
| Conformal coating | do not count on it for spacing | agreed in design notes | done |

## 3. Protective earth and the box

| Item | Requirement (verify) | This design | Status |
|---|---|---|---|
| Earth path | low-resistance bond from inlet earth to box and every exposed metal part; ground-bond test at about 25 A | box bonded at the inlet earth tab; continuity test is in the bring-up list | partial |
| Parts that touch the wall | no live contact with the box | front-panel LEDs and switches must be insulated (noted); Q1/D1/BR1 through pads | partial |
| Mounting hardware | M3 screws through pads need shoulder washers | specified | open |
| Insulation test | 500 V (home megger) before any hipot | bring-up item 0 | open |

## 4. Fault behavior and abnormal operation

| Item | This design | Status |
|---|---|---|
| Overcurrent | Hardware trip (COMP3 into TIM1 BKIN), threshold set by firmware and locked before PWM is on | done in design; verify on the bench |
| FET shorted on | The motor then sees full bus voltage with no electronic protection. The fuse is the only protection; confirm its rating and speed and that it fits both the motor and the thermal limits. Standards usually require a single-fault test of this | open |
| Motor stall | Trip at about 5 to 6 A; temperature and the fuse need to be shown | open |
| Fuse position | **Updated 2026-01-01:** the inlet is the Adam Tech IEC-GS-1-100 (design-decisions, Inlet module): one 5x20 fuse drawer, fuse in L only, neutral unfused (the earlier Corcom and Qualtek notes are obsolete). Confirm on the received part that the fuse is in the L leg (continuity through the drawer) and that the rocker is DPST | open |
| AC-tap fuse for PS1 and PS2 | PS1 and PS2 hang off the AC line after RV1; without a fuse of their own only the inlet fuse protects them (T3.15 A Sailrite, T10 A wheel). One mains-rated 0.5 A slow-blow 5x20 ceramic fuse (F2, Bel 5HTP 500-R axial, 250 VAC, 1.5 kA, soldered in, no holder) feeds both (decided 2026-12-31); measure the IRM-03 inrush against the fuse I2t (0.42 A2s) at first power-up | open |
| Class I enclosure and earth | The aluminium box is earthed through the inlet earth tab; Q1 and D1 tabs sit on 0.5 mm pads (basic insulation), so safety relies on the earth bond. Continuity test of the earth path to the box is mandatory; never run it unearthed | open |
| 120 V only | 250 V bus caps and the 150 VAC MOV (395 V clamp at 50 A) limit the design to 120 V mains; label the box | open |
| MOV | RV1 is the Littelfuse TMOV14RP150E (thermally protected, 150 Vrms), switched 2026-12-30 from the Bourns MOV-14D241K so a worn MOV opens its own thermal element instead of relying on the inlet fuse. Datasheet read: clamp 395 V max at 50 A, 6 kA, 60 J, -55 to +85 C. The clamp rises at higher surge current, so the 450 V bus cap margin is proven only at 50 A. The datasheet warns some units heat, arc and vent before the element opens: keep it enclosed and test. Body 17 mm dia x 9 mm thick; heat-sink the leads when soldering | partial |
| Controller reset / hang | 10 k pull-down on the PWM line, watchdog, fail-safe pedal reading (open pedal reads 0 V = stop) | done in design |
| Runaway on pedal or tach fault | Out-of-range sense inputs should trip a fail-safe, not read as zero | partial |
| Firmware safety | If the lab rules the firmware is a safety function, UL 60730-1 expects specific software measures (self-test, redundancy). For a hobby build, document that hardware limits stand alone | open |

## 5. Energy storage and touch current

| Item | This design | Status |
|---|---|---|
| Bus capacitor discharge after unplugging | R1 47 k 2 W bleeder across the bus: time constant about 22 s with C1 at 470 uF, so about 23 s to fall from 170 V to 60 V (revised 2026-12-31: about 27 s to 50 V with one 470 uF can, about 54 s on the wheel with two; wait about a minute before touching the hot side on the wheel). Standards usually care about discharge of capacitors reachable at the plug, within about 1 to 2 s (that is the filter in the inlet module, not C1); for C1 the box is closed, so label it and consider a faster bleeder | partial |
| Touch (leakage) current | Filter leakage under 0.5 mA per the inlet datasheet; the Q1 tab capacitance to the wall adds to it. Measure with the standard network | open |
| Inrush | NTC RT1 sized for about 7 to 8 J per switch-on | done in design |
| Hot HOT_GND with a scope | HOT_GND floats with the mains: isolation transformer or isolated probe only (bench safety) | done |

## 6. Thermal and fire

| Item | This design | Status |
|---|---|---|
| Temperature rise | Q1/D1/BR1 on a metal wall; the estimate is rough and unmeasured. Measure at full load on the surface of the wall, the board near the copper, and C1 | open |
| High-current copper | 3 mm at 1 oz is about 7 A at 20 C rise; the bridge DC- path through 8 vias is estimated at 6 to 8 A, **unmeasured**; the narrow copper stretches are listed in `hw/README.md` | partial |
| RT1 next to RV1 | inrush NTC runs hot at load; the thermally protected MOV is rated -55 to +85 C | Was 0.5 mm. RV1 moved: gap is now 4.8 mm (2027-01-01 board). RT1 to C1 is 6.9 mm. RT1 to RS1 (DNP snubber resistor) is 1.2 mm | closed |
| PCB and plastics flammability | FR-4 rated V-0; connector bodies and standoffs should be V-0 or V-2 | open |
| Enclosure | metal box satisfies the fire enclosure idea; ventilation openings and the cord/strain-relief arrangement still need checking | open |
| C1, C9 | Nichicon LGX2E471MELA35 250 V snap-in (25 mm x 35 mm long per the Nichicon datasheet in `docs/datasheets/`; pressure vent on top): check clearance to the lid and pressure vent direction, and the 120 Hz ripple rating (1.6 A per can): recomputed 2026-12-31 at about 2.4 A for the Sailrite at 150 W (acceptable on the assumptions in design-decisions, provided the firmware current limit of 1.8 A continuous / 3 A peak is implemented: 18 ohm winding resistance makes 5 A a 450 W stall) and 6.5 to 8.7 A for the wheel pair (not acceptable) | open |

## 7. EMC

| Item | This design | Status |
|---|---|---|
| Conducted emissions | 20 kHz chopper at 165 V; there is NO filter in the inlet since 2026-12-31 (Adam Tech IEC-GS-1-100 is unfiltered); see the line-filter decision in design-decisions. Measure with a LISN (or borrow one) from 150 kHz to 30 MHz | open |
| Radiated | motor leads are the antenna; keep the motor cord short, twisted pair, or add a common-mode choke | open |
| Q1 tab to wall noise | known common-mode path into PE; thicker pad lowers it | open |
| Immunity | TVS on every external input, locking connectors (design notes) | partial |

## 8. Parts, markings, documents

- Critical parts should be certified or recognized: inlet module (Adam Tech IEC-GS-1-100, UL/cUL/VDE per drawing; confirm marking on the part), fuse, bridge, bus cap, MOV, NTC, isolation parts, Y capacitor. Keep datasheets in `docs/datasheets/`. **open**
- Markings on the box: voltage and current rating, fuse type, earth symbol, "disconnect power before opening", capacitor discharge warning. **open**
- Manual with warnings and a statement that nothing inside is user-serviceable. **open**
- A critical-components list (ratings, vendor, certificate) next to the BOM. **open**
- Cord set, inlet, strain relief of the motor cord, locking motor connector J2 (so a live motor lead cannot be touched). **partial**

## 9. Pre-compliance test list (home lab)

Do these on a built board, in this order, behind the isolation transformer with a current limit:

1. Continuity from the inlet earth to the box and exposed metal (and a high-current bond test if possible).
2. 500 V megger: mains (L and N shorted) to box, with pads fitted; then hot side to cold side across the moat.
3. Leakage current with the standard measuring network.
4. Capacitor discharge time with a scope.
5. Temperature rise at full load and at stall until thermal steady state.
6. Single-fault tests on a current-limited supply: Q1 short, motor stall, pedal open, tach loss, firmware hang.
7. Conducted emissions with a LISN.
8. If you ever send it to a lab, bring this file and the critical-parts list.

## 10. Known gaps ranked by effect on passing

1. ~~Confirm PS2's reinforced working voltage and pinout~~ Done 2026-12-27: 150 Vrms reinforced, pinout confirmed. Still open: the datasheet asks for a 1.25 A anti-surge fuse in the +5 V input for UL, and the 150 Vrms margin at 132 V line is thin.
2. Straddler spacing of about 3 to 3.5 mm.
3. Single-fault behavior with a shorted FET, and fuse choice.
4. MOV part and thermal protection: resolved 2026-12-30 (TMOV14RP150E, integrated thermal element).
5. IRM-03 footprints for PS1 and PS2 (U4 is done).
6. Bleeder speed and leakage current.
7. EMC filtering and motor-lead emissions.

## 11. Datasheet checks, 2026-12-28

Read from the datasheets (TI SBOSA24D, SLLSER8J, AMC0311R-Q1; Murata MGJ2 older copy; L78L; SiHP15N50E). Estimates are marked.

| Part | Result | Status |
|---|---|---|
| U1 1ED3121MC12H | VCC2-VEE2 10 to 35 V (UVLO off min 10.5 V, on max 12.5 V, measured to VEE2);  we run about 20 V (minimum about 19.2 V). Bypass: 220 nF to 10 uF plus 100 nF on VCC2-VEE2, at least 100 nF on VCC1; C3/C4 and C5/C6 meet this and now sit 3 to 4 mm from the pins | done |
| Q1 gate loop | Ciss 1162 pF typ, internal Rg 0.85 ohm. Turn-on loop about 14 ohm (overdamped); turn-off about 6 ohm, zeta about 0.6, about 9 % overshoot (assumes 30 nH loop, **estimated**). Bench-check the gate waveform and VEE2 bounce | open |
| U3 TMCS1123 | Pinout and ALERT/OC/VOC/VREF wiring match. 0.1 uF on VS fitted; an extra 10 uF is optional where common-mode edges are fast. VOUT load limit 4.7 nF | partial |
| U4 AMC0311R | Linear range 0.077 to 2.25 V (VSW/100 max 1.87 V), so the dead zone is VSW below about 7.7 V. REFIN minimum 2.7 V. CLOAD max 500 pF (ours 1 nF behind R30 100 ohm). C30 (VDD1) and C31 (VDD2) 1 uF added alongside C21/C22 100 nF as the datasheet shows. C20 22 pF input filter gives about 720 kHz, well above the 100 to 160 kHz the datasheet suggests; ask why it was chosen | partial |
| PS2 IRM-03-15 (2026-12-31, replaces the MGJ2 below) | 15 V 200 mA. Gate drive average about 1.3 mA (66 nC x 20 kHz) plus U1 supply current: wide margin. Needs a local 100 nF plus 1 to 4.7 uF bypass at U1 pins 8 and 5 for the 5.5 A gate peak. Input fuse and inrush advice in the IRM-03 spec not yet read | open |
| PS2 MGJ2 (historical) | Rated 80 mA (+15 V) and 40 mA (-5 V). Minimum load 10 %: R26 1k on -5 V gives 5 mA against the 4 mA minimum. Below 5 % load the output can rise to 1.25 times. No external output cap required. 1.25 A input fuse recommended. This older copy says reinforced 200 Vrms, the newer one 150 Vrms: **keep 150 until the current official PDF is read** | open |
| U5 L78L | Pinout (SOT-89: 1 VOUT, 2 GND, 3 VIN) matches; C23/C24 within 3 to 5 mm | done |

Net names: the isolated rails were renamed HOT_15V and HOT_-5V on 2026-12-28 to match HOT_3V3 and HOT_GND.
