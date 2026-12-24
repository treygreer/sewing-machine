#include "tach.h"

void tach_init(tach_mt_t *t, float tick_hz, float cpr)
{
    t->tick_hz = tick_hz; t->counts_per_rev = cpr;
    t->t_ref = t->t_last = 0; t->n = 0; t->started = 0; t->rpm = 0.0f;
}

void tach_edge(tach_mt_t *t, uint32_t ticks)
{
    if (!t->started) { t->t_ref = ticks; t->t_last = ticks; t->n = 0; t->started = 1; return; }
    t->t_last = ticks;
    t->n++;
}

float tach_update(tach_mt_t *t, uint32_t now)
{
    if (!t->started) return 0.0f;
    if (t->n > 0) {
        uint32_t dt = t->t_last - t->t_ref;
        if (dt > 0) t->rpm = 60.0f * (float)t->n * t->tick_hz / (t->counts_per_rev * (float)dt);
        t->t_ref = t->t_last; t->n = 0;
    } else {
        uint32_t since = now - t->t_last;
        if (since > 0) {
            float bound = 60.0f * t->tick_hz / (t->counts_per_rev * (float)since);
            if (bound < t->rpm) t->rpm = bound;
        }
    }
    return t->rpm;
}
