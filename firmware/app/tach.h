/* Speed estimate from tach edge timestamps (M/T method): speed = counts between two edges / time between them.
 * Resolution is set by the timer clock, not by the speed-loop interval. Call tach_edge() on every count
 * (timer capture or ISR), tach_update() once per speed-loop tick. Timestamps are free-running ticks (wrap-safe). */
#ifndef TACH_H
#define TACH_H
#include <stdint.h>

typedef struct {
    float tick_hz, counts_per_rev;
    uint32_t t_ref, t_last;
    int32_t n;          /* edges since t_ref */
    int started;
    float rpm;
} tach_mt_t;

void  tach_init(tach_mt_t *t, float tick_hz, float counts_per_rev);
void  tach_edge(tach_mt_t *t, uint32_t ticks);
/* Returns rpm. With no new edge, the estimate can only fall: bounded by one count per time since the last edge. */
float tach_update(tach_mt_t *t, uint32_t now_ticks);
#endif
