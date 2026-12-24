#ifndef PID_H
#define PID_H

typedef struct {
    float kp, ki;
    float out_min, out_max;
    float integ;
} pid_t_;

void  pid_init(pid_t_ *p, float kp, float ki, float out_min, float out_max);
void  pid_reset(pid_t_ *p);
/* One step, dt in seconds. Integrator is clamped (anti-windup by conditional integration). */
float pid_step(pid_t_ *p, float setpoint, float measurement, float dt);
#endif
