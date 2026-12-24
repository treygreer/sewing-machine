# Firmware (Rev 0: sewing machine / potter's wheel)

Target: **NUCLEO-G491RE** (STM32G491RET6, 170 MHz Cortex-M4F). Pin assignments are in `board/pins.h`
and come from `../hw/rev0/PINMAP.md`. Update both together.

## Status
Skeleton only. **Nothing here has been compiled or run** (no C compiler or ARM toolchain on the dev machine yet).
The hardware-independent code in `app/` is written so it can be built and tested on a PC.

## Layout
- `app/`: portable C with no ST headers. PI controller, speed loop, current loop, tach, pedal mapping. Testable on a PC.
- `board/`: everything that touches the chip. `pins.h` (pin map), `config.h` (clock, PWM, limits), `board.h` (init API).
- `tests/`: host tests (plain `assert`, no framework). Build with any C99 compiler, e.g. `cc -std=c99 -I app tests/test_pid.c app/pid.c`.

## Still to do
1. **Toolchain decision and pinning.** Options: STM32CubeIDE, or CMake + `arm-none-eabi-gcc` + ST's HAL/CMSIS. Record exact versions here (see "Dev-environment continuity" in `../docs/design-decisions.md`).
2. **Create the CubeMX project** (`.ioc`) for the G491RE from `board/pins.h`; keep generated code in a separate folder from `app/`.
3. Implement `board/board.c` (clocks, TIM1 PWM + break, COMP3/DAC3, ADC1, TIM4 encoder, EXTI10).
4. Fill in the loop stubs and add tests as each is written.

## Design anchors (from the design doc and pin map)
- PWM 20 kHz on TIM1_CH1 (PA8). At 170 MHz, edge-aligned, ARR = 8499.
- Hardware overcurrent trip: COMP3 (PA0 input, DAC3_CH1 threshold, TIM1_OC5 blanking) into the TIM1 break input (BKCMP6E). It must stay independent of firmware.
- Max duty capped at about 65-70% in firmware (universal-motor overspeed protection on the sewing machine).
- Power-up order on E5V: power the board first, then plug in USB.
