/* Hardware access API. Implemented in board.c (not yet written); app/ code never includes ST headers. */
#ifndef BOARD_H
#define BOARD_H
#include <stdint.h>
#include <stdbool.h>

void  board_init(void);                 /* clocks, GPIO, TIM1 PWM + break, COMP3/DAC3, ADC, TIM4, EXTI */
void  board_pwm_set_duty(float duty);   /* 0.0 .. 1.0, clamped by DUTY_MAX_PERMILLE */
void  board_pwm_disable(void);
float board_read_motor_current(void);   /* amps */
float board_read_pedal(void);           /* 0.0 .. 1.0 */
int32_t board_tach_count(void);         /* TIM4 quadrature count, wraps */
bool  board_fault_latched(void);        /* COMP3/TIM1 break has tripped */
void  board_fault_led(bool on);
bool  board_enable_switch(void);
#endif
