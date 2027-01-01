# Rev 0 pin map (bare STM32G431CBT6, LQFP-48; branch `rev0-bare-g431`)

Replaces the Nucleo-G491RE map (still in git history on `nucleo-top-mount`). The MCU is now soldered to the board, so there are no Morpho pins, solder bridges or on-board ST-LINK: programming and telemetry are by an ST-LINK-V3MINIE on the STDC14 header J8 (SWD plus the LPUART1 virtual COM port).

Sources, checked 2026-12-29:
- **Pin numbers, package, which GPIOs are bonded out:** ST **DS12589 Rev 6** (`docs/datasheets/STM32G431xx_datasheet.pdf`), Table 12, LQFP48 column.
- **Signal routing (COMP3 input on PA0, DAC3_CH1 as COMP3 inverting input, TIM1 break from comp3_out, OC5 blanking):** carried over from the G474/G491 checks in `nucleo-top-mount`'s PINMAP (RM0440 Rev 9, family-wide tables).
- **The G431 datasheet's pin table extracts with scrambled row alignment**, so alternate functions below are read from the stacked text and from the family's standard assignments. **TO VERIFY in CubeMX** before the schematic is frozen: PA0 = COMP3_INP, PB11 = ADC12_IN14, PA8 = TIM1_CH1, PB6/PB7 = TIM4_CH1/CH2, PB12 = TIM1_BKIN.
- The G431 has four comparators, DAC1 and DAC3 (DAC3_CH1 drives the COMP3 trip threshold), two ADCs, TIM1 and TIM8, no HRTIM.

## What changed from the Nucleo map
LQFP-48 does **not** bond out **PC2, PC4-PC9**, or ports D and E. Moved:

| Signal | Was | Now | Why |
|---|---|---|---|
| Armature (switch-node) voltage sense | PC2 (ADC12_IN8) | **PB11** (ADC12_IN14) | ADC2 can sample it at the same instant as ADC1 reads current on PA0; PB11 is an FT_a analog-capable pin |
| Fault LED | PC7 | **PB13** | any GPIO |
| Needle mode UP | PC8 | **PB14** | any GPIO |
| Needle mode DOWN | PC9 | **PB15** | any GPIO |
| Set button | PC6 | **PA9** | any GPIO |

Everything else keeps its pin: PA0, PA1, PA4, PA8, PB6, PB7, PB12, PA6, PA7.

**Second layout pass, 2026-12-29** (`tools/remap_uart.py`): J8 moved to the southeast, so the virtual-COM UART moved from PA2/PA3 (top edge) to USART1 on PA9/PA10 (bottom edge). Firmware uses USART1, not LPUART1. NRST stays on its fixed pin 7.

**Layout remap, 2026-12-29** (after the MCU and connectors were placed; `tools/remap_mcu_pins.py`): the five UI signals moved to the top-right pins 2-6 in the order UP, DOWN, SET, FAULT, STATUS so their wires fan out to J7 and the LED resistors without crossing; INDEX to PB9 beside the tach pins; armature sense to PA5. PC13-PC15 are low-speed and weakly driven, so they carry only inputs (the active-low buttons); the LEDs are on PF0/PF1. The three button pins are EXTI lines 13/14/15, INDEX is EXTI9, so no two inputs share an EXTI line.

**Third pass, 2026-12-31** (after the cold side was re-placed; `tools/remap_mcu_pins_2.py`, scored against the new placement with each pin's alternate functions from the KiCad symbol): pedal to PF0 (ADC1_IN10), armature sense to PB2 (ADC2_IN12), mode UP/DOWN/SET to PF1/PA2/PA3 (EXTI lines 1/2/3), fault LED to PA5 and status LED to PB0, so the pedal wire no longer crosses the UI wires (straight-line crossings 11 to 6; what is left is PWM / NRST / UART around J8, a placement matter). PA0 (COMP3_INP) and PA8 (TIM1_CH1) are the only pins that can do their jobs, so ISENSE and PWM stay. INDEX stays on PB9 (EXTI9), so no two inputs share an EXTI line. PC13-PC15 and PA1 are now free.

## Assigned signals

| Signal | MCU pin | LQFP48 pin | Function used | Status |
|---|---|---|---|---|
| Chopper PWM (to gate driver IN) | PA8 | 30 | TIM1_CH1 | Carried over; verify in CubeMX |
| Motor current sense (TMCS1123 VOUT) | PA0 | 8 | ADC1_IN1 and COMP3_INP (same pin) | Carried over; verify COMP3_INP on the G431 |
| Foot pedal (3.3 V wiper) | PF0 | 5 | ADC1_IN10 | **Moved 2026-12-31** from PA1 (pin 9); PF0 has no crystal role here. Verify ADC1_IN10 in CubeMX |
| Tach / quadrature A | PB6 | 43 | TIM4_CH1 | Carried over |
| Tach / quadrature B | PB7 | 44 | TIM4_CH2 (leave COMP3_OUT off this pin) | Carried over |
| Needle index | PB9 | 46 | EXTI9 (also TIM4_CH4) | **Moved 2026-12-29** from PB10 (pin 22) to the tach side of the chip |
| Armature voltage sense | PB2 | 18 | ADC2_IN12 (read on ADC2) | **Moved 2026-12-31** from PA5 (pin 13; 2026-12-29 from PB11); verify ADC2_IN12 in CubeMX |
| Heatsink NTC (optional, reserve) | PA4 | 12 | ADC2_IN17 | Carried over |
| Telemetry TX / RX | PA9 / PA10 | 31 / 32 | USART1 TX/RX (AF7) to J8 pins 14 / 13 | **Moved 2026-12-29** from PA2/PA3 (LPUART1) to the bottom edge, facing J8; goes to the probe's COM pins, not an on-board ST-LINK |
| Fault LED (J7 pin 4) | PA5 | 13 | GPIO out | **Moved 2026-12-31** from PF0 (pin 5) |
| Status LED (J7 pin 5) | PB0 | 16 | GPIO out | **Moved 2026-12-31** from PF1 (pin 6) |
| Needle mode UP (J7 pin 1, active low) | PF1 | 6 | GPIO in (EXTI1) | **Moved 2026-12-31** from PC13 (pin 2) |
| Needle mode DOWN (J7 pin 2, active low) | PA2 | 10 | GPIO in (EXTI2) | **Moved 2026-12-31** from PC14 (pin 3) |
| Set button (J7 pin 3, active low) | PA3 | 11 | GPIO in (EXTI3) | **Moved 2026-12-31** from PC15 (pin 4) |
| Spare external hardware break | PB12 | 26 | TIM1_BKIN | Optional |

## Fixed by the chip
| Pin | LQFP48 | Needs |
|---|---|---|
| PA13 / PA14 | 37 / 38 | SWDIO / SWCLK to J8 pins 4 / 6; keep free |
| PB3 | 40 | SWO (optional trace to the header); keep free |
| PG10-NRST | 7 | reset: 100 nF to GND, to J8 pin 12 (NRST) |
| PB8-BOOT0 | 45 | 10 k to GND (boots from flash); optional jumper to 3V3 for the system bootloader |
| VDD (x3: pins 24, 36, 48), VSS (23, 35, 47) | | 100 nF at every VDD pin plus one 4.7 uF bulk |
| VDDA / VREF+ / VSSA | 21 / 20 / 19 | VDDA from 3V3 through a ferrite or 10 ohm plus 1 uF and 100 nF; VREF+ tied to VDDA (ratiometric pedal reading; no on-board 3.25 V reference as on the Nucleo, so the old JP8 scale error is gone). The TMCS1123 is not ratiometric, so supply noise on VDDA shows in the current reading: keep this filter |
| VBAT | 1 | tie to 3V3 (no RTC battery) |
| PF0 / PF1 | 5 / 6 | used as GPIO (pedal ADC1_IN10 on PF0, mode-UP input on PF1); no crystal: HSI plus PLL is enough for 170 MHz control, though less accurate for UART baud and timing. An 8 MHz crystal would need these pins back |
| PC13-PC15 | 2-4 | free (no-connect flags) |

## Reserved for the Rev 0a field stage (not used in Rev 0)
- **Field PWM:** PA6 (pin 14), TIM3_CH1 (alternate TIM16_CH1). Use TIM3 so the field chopper is not killed by the TIM1 break that protects the armature; synchronize to TIM1 through TRGO if needed.
- **Field current sense:** PA7 (pin 15), ADC2_IN4 and COMP2_INP, mirroring the armature's PA0 arrangement. COMP2 can feed a field-loss trip into the TIM1 break, so losing field current cuts the armature drive in hardware.
- Do not use PA6 or PA7 for anything else in Rev 0.

## Free after this map
PA1, PA11, PA12, PA15, PB1, PB4, PB5, PB10, PB11, PB13, PB14, PB15, and PC13-PC15 (PA11 is USB_DM; PA1 is ADC1_IN2 / COMP1_INP; PA4 is the heatsink-NTC reserve, PB12 the spare break input). That is enough headroom for a field-stage input or two and a spare UART.

## COMP3 over-current trip (unchanged; checked against RM0440 Rev 9 for the G4 family)
- Non-inverting input: PA0 (COMP3_INP).
- Inverting input: INMSEL selects **DAC3_CH1**, so the trip threshold comes from the on-chip DAC3 (RM0440 Table 200). No external reference or LM393.
- Break: comp3_out feeds TIM1 as **tim_brk_cmp6**, enabled with BKCMP6E in TIM1_AF1 (Table 269); set the polarity bit and BKE too. Confirm the BKCMP6 row at first bring-up.
- Blanking: BLANKSEL selects **TIM1_OC5** for COMP3 (Table 201), masking the turn-on current spike.
- Cycle-by-cycle limiting is also possible: comp3_out feeds TIM1 tim_ocref_clr2 (Table 272).
- **Do not enable the COMP3 GPIO output** on PB7, which is also quadrature B.

## Debug and programming connector (J8, STDC14)
One 1.27 mm 2x7 header (`Connector_PinHeader_1.27mm:PinHeader_2x07_P1.27mm_Vertical`) in the ST **STDC14** pinout, for an **ST-LINK-V3MINIE** with its flat cable. Pin order is from KiCad's `Connector:Conn_ST_STDC14` symbol (which cites ST's document); **checked against UM2910 Rev 5, Table 4 (page 11), on 2026-12-29: all 14 pins match** (pins 1, 2 and 9 are reserved, do not connect).

| STDC14 pin | Name | Board net |
|---|---|---|
| 1, 2 | reserved | NC |
| 3 | VCC (target voltage reference) | +3V3 |
| 4 | SWDIO | PA13 |
| 5, 7 | GND | GND |
| 6 | SWCLK | PA14 |
| 8 | SWO | PB3 |
| 9, 10 | JRCLK / JTDI | NC (SWD only) |
| 11 | GNDDetect | GND |
| 12 | NRST | PG10 / NRST |
| 13 | VCP_RX (target RX) | PA10, USART1_RX |
| 14 | VCP_TX (target TX) | PA9, USART1_TX |

**VCP direction (confirmed in UM2910 Table 4, types are from the probe side):** pin 13 T_VCP_RX is a probe output, so it drives the target's receive pin (PA10); pin 14 T_VCP_TX is a probe input, so it takes the target's transmit pin (PA9). The former 2.54 mm SWD header and UART header are gone. Cold side only.
