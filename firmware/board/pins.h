/* Rev 0 pin map, NUCLEO-G491RE. Keep in step with hw/rev0/PINMAP.md. */
#ifndef PINS_H
#define PINS_H

/* Chopper PWM to gate driver IN: PA8, TIM1_CH1 (Morpho CN10-23) */
#define PIN_PWM_PORT        GPIOA
#define PIN_PWM_PIN         8

/* Motor current sense (TMCS1100 out): PA0, ADC1_IN1 and COMP3_INP (CN7-28) */
#define PIN_ISENSE_PORT     GPIOA
#define PIN_ISENSE_PIN      0

/* Foot pedal wiper: PA1, ADC1_IN2 (CN7-30) */
#define PIN_PEDAL_PORT      GPIOA
#define PIN_PEDAL_PIN       1

/* Tach quadrature: PB6 = TIM4_CH1 (CN10-17), PB7 = TIM4_CH2 (CN7-21) */
#define PIN_TACH_A_PIN      6
#define PIN_TACH_B_PIN      7

/* Needle index: PB10, EXTI10 (CN10-25) */
#define PIN_INDEX_PIN       10

/* Run / enable switch: PB5, input with pull-up (CN10-29) */
#define PIN_ENABLE_PIN      5

/* Fault LED (external): PC7, output (CN10-19) */
#define PIN_FAULT_LED_PIN   7

/* Status LED (external, J9 pin 2): PA12, output (CN10-12) */
#define PIN_STATUS_LED_PIN  12   /* GPIOA */

/* Needle mode switch (J7, centre-off, active low, external 10k pull-ups): PC8 = UP (CN10-2), PC9 = DOWN (CN10-1); both high = FREE */
#define PIN_MODE_UP_PIN     8    /* GPIOC */
#define PIN_MODE_DOWN_PIN   9    /* GPIOC */

/* Set button (J8, momentary to GND, active low): PC6 (CN10-4) */
#define PIN_SET_PIN       6    /* GPIOC */

/* Armature (switch-node) voltage PC2 (ADC12_IN8, net VSW_SENSE, 0-2.58 V for 0-200 V; AMC0311R, ratiometric to 3V3). Optional: heatsink NTC PA4 (ADC2_IN17), external break PB12 (TIM1_BKIN) */

/* Reserved for Rev 0a field stage: field PWM PA6 (TIM3_CH1, CN10-13); field current sense PA7 (ADC2_IN4 / COMP2_INP, CN10-15). */

/* Do not use: PA13/PA14 (SWD), PB3 (SWO), PA15, PA5 (LD2), PC13, PB8 (BOOT0), PC14/15, PF0/1.
 * Do not enable the COMP3 GPIO output on PB7 (it is the quadrature B input). */
#endif
