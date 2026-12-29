# Rev 0, bare STM32G431 variant (branch `rev0-bare-g431`)

Replaces the Nucleo plug-in with a bare **STM32G431CBT6 (LQFP-48, hand-soldered)** on a 2-layer board, plus a small off-the-shelf SWD probe.
Branched 2026-12-29 from `nucleo-top-mount`; the Nucleo work is still on that branch's history and in the working tree.

## Checked against DS12589 Rev 6 (`docs/datasheets/STM32G431xx_datasheet.pdf`) and RM0440
- G431x6/x8/xB: **4 comparators, DAC1 and DAC3, two 12-bit ADCs (17 channels in LQFP48), advanced timers TIM1 and TIM8, 38 GPIOs in LQFP48.** LQFP-48 is 7x7 mm, 0.5 mm pitch, no exposed pad.
- COMP3 inverting input from DAC3_CH1 and COMP3 non-inverting input on PA0 hold at family level (RM0440 comparator input tables). The G431 pin table extracts scrambled (rows misaligned), so **confirm PA0 = COMP3_INP and TIM1 break routing in CubeMX** before layout.
- No HRTIM, which this design does not use.

## Pins that do not exist on LQFP-48 (affects `hw/rev0/PINMAP.md`)
Not bonded out: **PC2, PC4-PC9** (and all of port D/E). Signals on the Nucleo map that need a new pin:

| Signal | Nucleo pin | Needs |
|---|---|---|
| Armature voltage sense | PC2 (ADC12_IN8) | an ADC2 input: PA6 (but reserved for field PWM), PA7 (reserved for field current), PB2 (ADC2_IN12), PB11 (ADC12_IN14), PB15 (ADC2_IN15) |
| Fault LED | PC7 | any GPIO |
| Needle UP / DOWN / Set | PC8 / PC9 / PC6 | three GPIOs (PB13, PB14, PA9, PA10, PA11 are free) |

Unchanged and present: PA0, PA1, PA2/PA3 (LPUART1), PA4, PA8 (TIM1_CH1), PA12, PB6/PB7 (TIM4), PB10, PB12 (TIM1_BKIN), PA6/PA7 (field stage).

## Debug probe
- **ST-LINK-V3MINIE:** per ST's product page (as summarised by a web search, not yet opened directly): USB Type-C, STDC14 1.27 mm debug connector, VCP up to 15 Mbps. Full ST tool support. Prices seen: about EUR 10 (Farnell IE) to about $33 (element14 AU); Avnet US showed no stock. Check live.
- **Raspberry Pi Debug Probe:** about $12-13 (SparkFun US), CMSIS-DAP, 3-pin JST-SH SWD plus 3-pin JST-SH UART, OpenOCD / pyOCD. Needs 3V3 SWD I/O.
- **Decision 2026-12-29: ST-LINK-V3MINIE.** The board has one STDC14 header (J8, 1.27 mm 2x7) carrying SWD, SWO, reset, the 3V3 reference and the VCP UART; the probe's own flat cable plugs straight in. See PINMAP.md. The earlier 5-pin SWD and 3-pin UART headers (J8, J9) were dropped. A Raspberry Pi Debug Probe would need an adapter.

## Hand-solder footprint
KiCad 10 has no HandSolder variant for QFP. `tools/mk_lqfp48_hand.py` copies `Package_QFP:LQFP-48_7x7mm_P0.5mm` and lengthens every pad 0.6 mm outward (pad 0.3 x 2.075 mm), courtyard grown to match. Output: `hw/rev0/fp/sewing.pretty/LQFP-48_7x7mm_P0.5mm_HandSolder.kicad_mod` (the library still has to be added to a `fp-lib-table`).
