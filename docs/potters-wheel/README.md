# Potter's wheel: photo catalog

Photos of the Robert Brent potter's wheel the rev0 board is meant to drive later. They were taken 2026-12-12 and 2026-12-13 with the wheel opened up. Originals (3072x4080, about 4 MB each) are still in the zip `Photos-1-001 (14).zip` plus three loose phone images. The copies here are cut to 1800 px on the long side.

What the photos show: a classic brushed-DC wheel. The motor is a 1975 DC motor with carbon brushes and a belt-and-pulley drive to the wheel head. Speed is set by a foot pedal with a slide control. A small control box under the wheel holds a single-sided phenolic PCB, marked `AD 0167 A`, with a stud-mount power semiconductor on a bracket (an SCR or rectifier; the RCA stamp is legible but the part number is not confirmed). The PCB also carries a CDE 0.47 uF 200 V film capacitor, an orange 0.1 uF 200 V capacitor, four small diodes and several resistors.

Facts read off the photos (verify against the real hardware before relying on them):

- Nameplate: Robert Brent Corp, potter's wheels, clay, kilns, Healdsburg CA. **115 V**, serial and model are scratched or painted over.
- Motor label: `34287-11-100-07`, AUG 1975. No hp, rpm or voltage rating is visible.
- Brushes: stamped `K224`, rectangular carbon with a spring and a brass terminal.
- Wheel head: about 12 in across, with concentric scribe rings (photo 02).

## Kept photos (`photos/`)

| # | File | What it shows | Why it matters |
|---|------|---------------|----------------|
| 01 | `01-underside-overview.jpg` | Wheel upside down: cabinet, motor, belt pulley, legs | Mechanical layout and where a board could mount |
| 02 | `02-wheel-head-12in-ruler.jpg` | Wheel head with a ruler across it | Head diameter (about 12 in) and the three-hole mounting pattern |
| 03 | `03-nameplate-robert-brent-115v.jpg` | Orange Robert Brent nameplate | Maker and 115 V rating |
| 04 | `04-motor-label-34287-11-100-07.jpg` | Stamped motor label | Motor part number and date |
| 05 | `05-motor-in-cabinet-with-pulley.jpg` | Motor lying in the cabinet from above, drive pulley at top | Motor size and orientation |
| 06 | `06-motor-brush-K224.jpg` | Brush in hand with the K224 marking | Brush part number and size |
| 07 | `07-pedal-interior-overview.jpg` | Pedal casting with the cover off: lever, slide, red/blue pads | Pedal mechanism |
| 08 | `08-pedal-slider-and-burn-mark.jpg` | Close-up of the slider and a burn mark on the plastic | Evidence of a failure in the pedal |
| 09 | `09-pedal-red-blue-pads-closeup.jpg` | Red and blue knobs with soldered brown contact strips | Pedal circuit detail |
| 10 | `10-pedal-exterior.jpg` | Pedal top with the Robert Brent logo and cable | Pedal form factor and cable |
| 11 | `11-control-box-in-situ.jpg` | Control box mounted under the wheel | Where the original electronics sit |
| 12 | `12-control-box-wiring-closeup.jpg` | Box interior: terminal block, ground wire, capacitors, wire nuts | Wiring and mains entry |
| 13 | `13-control-pcb-component-side.jpg` | PCB seen from the component side with the CDE and orange capacitors | Parts list and circuit topology |
| 14 | `14-control-pcb-edge-AD0167A.jpg` | PCB tilted, `AD 0167 A` visible, connected to the bracket and stud device | Board part number |
| 15 | `15-control-pcb-trace-side.jpg` | Full trace side of the PCB | Best view for tracing the circuit |
| 16 | `16-control-pcb-corroded-joint.jpg` | Macro of a corroded, flux-stained solder joint | Likely reason the wheel was not working |
| 17 | `17-control-pcb-parts-overview.jpg` | PCB in hand: stud device on its bracket, CDE capacitor, resistors | Part placement |
| 18 | `18-stud-device-RCA-closeup.jpg` | RCA-stamped stud-mount device with wires | Power device identification |
| 19 | `19-control-pcb-diodes-resistors.jpg` | Four diodes and resistors mounted vertically | Diode/resistor group, likely the control or snubber network |
| 20 | `20-pedal-slide-pot-with-meter-probes.jpg` | Slide control removed from the pedal, meter probes on it, `...-50K`-style label | Pedal control element (slide pot; check the value) |
| 21 | `21-pedal-slide-mechanism-board.jpg` | Pedal plastic board with slide pot wiring and arm | How the pedal wires up |
| 22 | `22-pedal-board-red-blue-pads.jpg` | Pedal board out of the casting, red and blue knobs, burn mark visible | Pedal board layout |

## Rejected photos (not copied)

All are still in the zip.

- `PXL_20261212_145445363` and `PXL_20261212_145932060`: more brush shots (duplicates of 06, one with the same K224 marking).
- `PXL_20261212_145724709`: blurry look at the commutator through the brush hole.
- `PXL_20261212_145731058`: brush face wear, low value.
- `PXL_20261213_131629746`, `131637058`, `131713083`, `131718521`: near-duplicates of 17, 18 and 19.
- `PXL_20261213_131724346`: second corroded-joint macro, duplicate of 16.
- `PXL_20261213_151530950` and `151534869`: dangling cable and pedal board shots that add nothing beyond 20 to 22.

## Findings from the photos and web search (2026-12-30)

- **Control circuit.** The stud device on the bracket (photos 17 and 18; marking read from the full-resolution originals) is an **RCA T4120B**, an isolated-stud triac with the stud as MT2 and two small pins for gate and MT1. A distributor lists it at 15 A and 200 V; the original RCA datasheet I found was an OCR'd fragment, so confirm before design use. The box also has a square bridge rectifier with a centre bolt, no legible markings. Triac on the AC side plus a bridge feeding the motor is the usual way to run a permanent-magnet DC motor, which supports the PM reading.
- **Motor winding.** Permanent-magnet is likely (single two-wire motor cord, bridge-fed, and every Brent model I found lists PM). Not confirmed by measurement.
- **Motor markings.** The stamp `34287-11-100-07 AUG 1975` is a manufacturer part number and date, not a rating. The `K224` on the brush is a carbon grade (Helwig Carbon lists it), so it says nothing about the motor.
- **Brent's listed motors** (retailer listings, not official sheets): Model B 1/2 hp, 5 A, PM DC; Model C 3/4 hp, 7 A; Model EX 1.5 hp, 15 A.
- **Current estimate.** About **5-7 A** armature current, 1/2 to 3/4 hp, at roughly 100 V armature. Reasoning: a 15 A triac on a small bracket with no real heatsink would not have run above about 5-8 A continuous, and the figure matches Brent's 5 A and 7 A listings. Budget at least 10 A for peaks and stall. This is an inference, not a measurement.
- **Older estimate to reconcile.** `design-decisions.md` assumes a 1/3 hp, 3-4 A, ~100 V wheel. The evidence above suggests the motor is larger.

## What rev0 would need for a 5-7 A wheel

Checked against `design-decisions.md` (the potter's wheel section and the power-stage notes). Line current assumes 100 V armature, 70-75% efficiency and power factor 0.65 with the bus capacitor.

| Part | Sewing machine value | Wheel at 5-7 A | Verdict |
|------|----------------------|----------------|---------|
| Line current | 1-2 A | about 6-9 A rms (500-700 W in) | Plan for it |
| Fuse | 2 A to 3.15 A | 10-12 A slow-blow | Too small as drawn |
| Inlet module | 10 A | 10 A | Marginal at 9 A |
| Inrush NTC RT1 (5 A max) | fine | about 9 A rms | Too small; use a bigger NTC or a bypass relay |
| Bridge BR1 (GBU8J, 8 A) | fine | about 4 A average, high peak | Workable with heatsinking; peaks need checking |
| Q1 (SIHP15N50E, 14.5 A) and D1 (10 A SiC) | fine | 5-7 A, peaks to 10-12 A | Adequate, check heat and derating |
| Bus capacitor (470 uF) | fine | ripple about 50-75 V p-p at 5-7 A | Marginal: at low line the bus can sag below the armature voltage; 1000 uF is better |
| Current trip | 5-6 A | 12-15 A (already planned) | OK; check the sense part's range |
| PCB copper | 1 oz, 2-layer | 7 A on the motor and bus nets | **Not yet checked**: needs trace widths of roughly 150 mil or pour/plane for about 10 C rise |

Open: nameplate data, the motor's Ra, La, Ke and J, and whether the existing cord and connector suit the motor current.

## Open questions for the rev0 work

- Motor nameplate data (hp, V, A, rpm) is not in these photos. Brushed 115 V DC could be a permanent-magnet or a series-wound motor; check before choosing the drive stage.
- Confirm the stud device and the pedal slide pot values with a meter.
- The old control PCB looks like a phase-control style circuit working directly from the 115 V line. If rev0 replaces it, the pedal would need a low-voltage reference (the slide pot as a divider into the MCU ADC), and the mains wiring still needs the isolation treatment in [design-decisions.md](../design-decisions.md). This is my reading of the photos, not confirmed.
