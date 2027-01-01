/* Rev 0 pin map, bare STM32G431CBT6 (LQFP-48). Keep in step with hw/rev0/PINMAP.md (pin moves of 2026-12-31 applied here). */
#ifndef PINS_H
#define PINS_H

/* Chopper PWM to gate driver IN: PA8, TIM1_CH1 (pin 30) */
#define PIN_PWM_PORT        GPIOA
#define PIN_PWM_PIN         8

/* Motor current sense (U3 TMCS1123B4AQDVGR out, 100 mV/A, 1.65 V at zero): PA0, ADC1_IN1 and COMP3_INP (pin 8) */
#define PIN_ISENSE_PORT     GPIOA
#define PIN_ISENSE_PIN      0

/* Foot pedal wiper: PF0, ADC1_IN10 (pin 5) */
#define PIN_PEDAL_PORT      GPIOF
#define PIN_PEDAL_PIN       0

/* Tach quadrature: PB6 = TIM4_CH1 (pin 43), PB7 = TIM4_CH2 (pin 44) */
#define PIN_TACH_A_PIN      6
#define PIN_TACH_B_PIN      7

/* Needle index: PB9, EXTI9 (pin 46) */
#define PIN_INDEX_PIN       9

/* Fault LED (J7 pin 4): PA5, output (pin 13) */
#define PIN_FAULT_LED_PORT  GPIOA
#define PIN_FAULT_LED_PIN   5

/* Status LED (J7 pin 5): PB0, output (pin 16) */
#define PIN_STATUS_LED_PORT GPIOB
#define PIN_STATUS_LED_PIN  0

/* Needle mode switch (J7 pins 1-2, centre-off, active low, external 10k pull-ups): PF1 = UP (pin 6, EXTI1), PA2 = DOWN (pin 10, EXTI2); both high = FREE */
#define PIN_MODE_UP_PORT    GPIOF
#define PIN_MODE_UP_PIN     1
#define PIN_MODE_DOWN_PORT  GPIOA
#define PIN_MODE_DOWN_PIN   2

/* Set button (J7 pin 3, momentary to GND, active low): PA3 (pin 11, EXTI3) */
#define PIN_SET_PORT        GPIOA
#define PIN_SET_PIN         3

/* Armature (switch-node) voltage: PB2, ADC2_IN12 (pin 18; net VSW_SENSE, 0-2.58 V for 0-200 V; AMC0311R, ratiometric to 3V3). Read on ADC2 so it samples with ADC1's current. Optional: heatsink NTC PA4 (ADC2_IN17), external break PB12 (TIM1_BKIN) */
#define PIN_VSW_SENSE_PORT  GPIOB
#define PIN_VSW_SENSE_PIN   2

/* Telemetry UART to J8: USART1 TX = PA9 (pin 31), RX = PA10 (pin 32), AF7 */

/* Reserved for Rev 0a field stage: field PWM PA6 (TIM3_CH1); field current sense PA7 (ADC2_IN4 / COMP2_INP). */

/* Do not use: PA13/PA14 (SWD), PB3 (SWO), PB8 (BOOT0), PA11/PA12 (USB). PC13-PC15 and PA1 are free.
 * Do not enable the COMP3 GPIO output on PB7 (it is the quadrature B input). */
#endif
