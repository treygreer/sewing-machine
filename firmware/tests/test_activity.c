#include <assert.h>
#include <stdio.h>
#include "../app/activity.h"

int main(void)
{
    activity_t a; activity_init(&a);
    uint32_t t = 1000;

    /* Fresh and quiet: teach allowed. */
    activity_update(&a, t, false, 0.0f, 0.02f);
    assert(!activity_teach_blocked(&a, t));

    /* Small noise below threshold does not count. */
    activity_update(&a, t += 10, false, 0.0f, 0.12f);
    assert(!a.cur_active && !activity_teach_blocked(&a, t));

    /* Current above threshold: driven. Hysteresis keeps it driven at 0.12 A. */
    activity_update(&a, t += 10, false, 0.0f, 0.5f);
    assert(activity_teach_blocked(&a, t));
    activity_update(&a, t += 10, false, 0.0f, 0.12f);
    assert(a.cur_active);

    /* Current falls: still blocked during hold-off, then allowed. */
    activity_update(&a, t += 10, false, 0.0f, 0.01f);
    assert(!a.cur_active && activity_teach_blocked(&a, t));
    assert(activity_teach_blocked(&a, t + 150));
    assert(!activity_teach_blocked(&a, t + 250));

    /* Pedal pressed or duty above zero counts as driven even at zero current. */
    t += 1000;
    activity_update(&a, t, true, 0.0f, 0.0f);
    assert(activity_teach_blocked(&a, t));
    t += 1000;
    activity_update(&a, t, false, 0.05f, 0.0f);
    assert(activity_teach_blocked(&a, t));

    /* Hand-turning: no drive, but tach edges block teach until the wheel has been still for 250 ms. */
    t += 1000;
    activity_update(&a, t, false, 0.0f, 0.0f);
    assert(!activity_teach_blocked(&a, t));
    activity_edge(&a, t);
    assert(activity_teach_blocked(&a, t + 100));
    assert(activity_teach_blocked(&a, t + 249));
    assert(!activity_teach_blocked(&a, t + 300));

    /* Timer wrap. */
    activity_init(&a);
    uint32_t w = 0xFFFFFFF0u;
    activity_edge(&a, w);
    assert(activity_moving(&a, w + 100));        /* wraps past zero */
    assert(!activity_moving(&a, w + 300));

    printf("activity tests passed\n");
    return 0;
}
