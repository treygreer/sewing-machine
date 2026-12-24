#include "pid.h"

void pid_init(pid_t_ *p, float kp, float ki, float out_min, float out_max)
{
    p->kp = kp; p->ki = ki;
    p->out_min = out_min; p->out_max = out_max;
    p->integ = 0.0f;
}

void pid_reset(pid_t_ *p) { p->integ = 0.0f; }

float pid_step(pid_t_ *p, float setpoint, float measurement, float dt)
{
    float err = setpoint - measurement;
    float out = p->kp * err + p->integ;
    float sat = out;
    if (sat > p->out_max) sat = p->out_max;
    if (sat < p->out_min) sat = p->out_min;
    /* Only integrate when not pushing further into saturation. */
    if (!((out > p->out_max && err > 0.0f) || (out < p->out_min && err < 0.0f)))
        p->integ += p->ki * err * dt;
    return sat;
}
