#include <assert.h>
#include <stdio.h>
#include <math.h>
#include "../app/pid.h"

int main(void)
{
    pid_t_ p;
    pid_init(&p, 1.0f, 0.0f, -1.0f, 1.0f);
    assert(fabsf(pid_step(&p, 0.5f, 0.0f, 0.001f) - 0.5f) < 1e-6f);   /* P only */
    assert(pid_step(&p, 5.0f, 0.0f, 0.001f) == 1.0f);                 /* clamps high */

    pid_init(&p, 0.0f, 100.0f, -1.0f, 1.0f);
    for (int i = 0; i < 100000; i++) pid_step(&p, 1.0f, 0.0f, 0.001f);   /* long saturation */
    assert(p.integ <= 1.0f + 1e-3f);                                   /* anti-windup */
    pid_step(&p, -1.0f, 0.0f, 0.001f);
    printf("pid tests passed\n");
    return 0;
}
