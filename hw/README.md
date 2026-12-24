# Hardware (KiCad)

Tooling on this laptop: **KiCad 10.0.6** (per-user install at
`C:\Users\tgreer\AppData\Local\Programs\KiCad\10.0`). CLI: `bin\kicad-cli.exe` (not on PATH).
Pin this version for the project; winget lists 10.0.9 as available, so upgrade deliberately, not automatically.

## rev0/ - sewing machine, Nucleo-based

`rev0/sewing-rev0.*` started as KiCad's built-in **STM32 Nucleo-64 Morpho** template
(`share/kicad/template/STM32_Nucleo-64_Morpho`). That gives two 2x19 Morpho sockets (CN7, CN10) and a Nucleo-64 outline
on a 2.54 mm pitch footprint. As copied it is only a shell: 4 power symbols, 2 connectors, 4 mounting holes.
`kicad-cli sch erc` reports 95 violations on the untouched template (mostly unconnected pins and off-grid endpoints).
That is the baseline noise, not a regression.

### Not yet done
- Real schematic (power stage, isolation, sensing, Nucleo interface, pedal/tach/index headers).
- Final **verified** Nucleo pin map. The pins in the design conversation were inconsistent (tach on PA15/TIM2 vs. TIM4 PB6/PB7,
  BKIN dropped when the LM393 was replaced by COMP3). Check every function against ST UM2505 (Morpho table) and the
  STM32G474 datasheet before placing labels.
- Symbols/footprints missing from the stock KiCad libraries (confirmed absent: TMCS1100, UCC5350, DRV5023, IRFB4229,
  C6D10065A, LM2940, V150LA20AP, RB-1215S; STM32G474RETx and Mean Well IRM-10-xx symbols do exist). These need project libraries.
- Open design choices carried into Rev 0 (see `../docs/design-decisions.md`): bus cap type/size, aux supply (Mean Well vs. transformer, footprints for both),
  FET voltage rating, current-sense bias/window check.
