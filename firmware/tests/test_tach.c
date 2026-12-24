#include <assert.h>
#include <math.h>
#include <stdio.h>
#include "../app/tach.h"

int main(void)
{
    tach_mt_t t; tach_init(&t, 1e6f, 100.0f);        /* 1 MHz ticks, 100 counts/rev */
    /* constant 600 rpm = 1000 counts/s = one edge per 1000 ticks */
    uint32_t now = 5000;
    for (int k = 0; k < 50; k++) { now += 1000; tach_edge(&t, now); }
    float r = tach_update(&t, now);
    assert(fabsf(r - 600.0f) < 0.5f);
    /* stop: no edges for a long time, estimate must fall below half */
    r = tach_update(&t, now + 20000);
    assert(r < 300.0f);
    /* timer wrap */
    tach_init(&t, 1e6f, 100.0f);
    now = 0xFFFFFF00u;
    for (int k = 0; k < 10; k++) { now += 1000; tach_edge(&t, now); }
    assert(fabsf(tach_update(&t, now) - 600.0f) < 0.5f);
    printf("tach tests passed\n");
    return 0;
}
