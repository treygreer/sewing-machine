# Rev 0 silkscreen label positions (applied 2027-01-01)

**Status:** the labels are on the board. The tables below are the first draft; the board was then finished by hand: all text is 1.2 mm / 0.15 mm, J7 was shortened to `U D S F+ S+ G`, and J9 (`C+`, `C-`) and J6 (`GROUND`, twice) were added. `tools/add_silk_labels.py` now lists the board as finished, so running it adds nothing.

Proposed pin and polarity labels for `sewing-rev0.kicad_pcb`. These were added to the board on 2027-01-01 (see the status above). All coordinates are board coordinates in mm (the same ones KiCad shows), text centre, layer **F.Silkscreen**, not mirrored.

Every spot below was checked against the board as saved on 2027-01-01 (about 19:45): no overlap with another footprint's outline or any pad, at least 0.6 mm from the board edge. Copper tracks and zones were not checked (silkscreen over copper is fine, only pads and holes matter). If you move parts after that, re-check the ones next to the moved part.

Draft text size was 1.0 mm / 0.15 mm (J7 0.8 mm / 0.12 mm); the finished board uses 1.2 mm / 0.15 mm everywhere.

Why these labels: `docs/datasheets/README.md` (pin and lead order table) found no pin-function labels anywhere on the board. J1 matters most: pin 1 is N and pin 2 is L after the fuse, the reverse of the BOM text "L / N".

## Mains and motor terminals

Each label sits in line with its pad, just past the end of the terminal block.

| Ref | Pad | Net | Label | X | Y | Rot |
|---|---|---|---|---|---|---|
| J1 | 1 | /N | `N` | 12.3 | 90.8 | 0 |
| J1 | 2 | /L_F | `L` | 12.3 | 104.2 | 0 |
| J2 | 1 | VBUS | `M+` | 8.5 | 69.7 | 0 |
| J2 | 2 | /M- | `M-` | 8.5 | 56.2 | 0 |

## Low-voltage connectors

| Ref | Pad | Net | Label | X | Y | Rot | Note |
|---|---|---|---|---|---|---|---|
| J3 | 1 | +3V3 | `3V3` | 142.0 | 67.7 | 0 | pin 1 end |
| J3 | 3 | GND | `GND` | 142.0 | 54.3 | 0 | pin 3 end; pin 2 (pedal wiper) is between them, no room for its own label |
| J4 | 1 | +3V3 | `3V3` | 125.5 | 114.65 | 90 | reads bottom to top, below the row |
| J4 | 2 | tach A | `A` | 128.0 | 113.7 | 90 | |
| J4 | 3 | tach B | `B` | 130.5 | 113.7 | 90 | |
| J4 | 4 | index | `IDX` | 133.0 | 114.65 | 90 | |
| J4 | 5 | GND | `GND` | 135.5 | 114.65 | 90 | |
| J4 | 6 | GND | `GND` | 138.0 | 114.65 | 90 | spare (was shield), tied to GND |
| J7 | 1 | /MODE_UP | `UP` | 128.5 | 57.3 | 0 | 0.8 mm text: only 1.9 mm of free height under the row (C17, C18, C19, R16, R31 are right below) |
| J7 | 2 | /MODE_DOWN | `DN` | 126.0 | 57.3 | 0 | |
| J7 | 3 | /SET | `SET` | 123.5 | 57.3 | 0 | |
| J7 | 4 | /LED_F_A | `F+` | 121.0 | 57.3 | 0 | fault LED anode |
| J7 | 5 | /LED_S_A | `S+` | 118.5 | 57.3 | 0 | status LED anode |
| J7 | 6 | GND | `GND` | 116.0 | 57.3 | 0 | both LED cathodes |

## Polarity

| Ref | Label | X | Y | Rot | Note |
|---|---|---|---|---|---|
| BR1 | `+` | 17.42 | 113.8 | 0 | above pad 1 (VBUS) |
| BR1 | `~` | 22.5 | 113.8 | 0 | pad 2 (N) |
| BR1 | `~` | 27.58 | 113.8 | 0 | pad 3 (L_RT) |
| BR1 | `-` | 32.66 | 113.8 | 0 | pad 4 (HOT_GND) |
| C1 | `+` | 40.0 | 70.0 | 0 | 3 mm from pad 1 (VBUS) on the side away from pad 2; inside the can's outline, visible before the can is fitted. The project footprint has no "+" mark near pad 1 (I found none in its silkscreen); check it on a plot before adding this |

C7 and C41 use the stock KiCad polarized footprint, which carries its own "+" mark, so they need nothing.

## Not possible or not worth a label

- J3 pin 2: no free room beside the middle pin of a 3-pin header; the two end labels identify it.
- J8 (debug header): the probe cable is keyed, and its pin numbers are in the datasheet.
- Tab-mounted Q1 and D1: orientation is fixed by the tab against the wall.
