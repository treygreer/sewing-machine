/* Software-in-the-loop simulation of the Rev 0 power stage with the real app/ control code.
 *
 * Plant: PMDC motor, 120 V AC bridge + bulk cap, single-quadrant low-side chopper with SiC freewheel diode,
 * TMCS1123B4 (U3, 100 mV/A) current sense, 12-bit ADC, quadrature tach. Cascaded loops from app/loops.c.
 *
 * DEFAULT MOTOR (2026-12-31): the Sailrite TM-1150 series motor, modelled as a PM motor. RA = 18 ohm is MEASURED (armature + field,
 * cold, multimeter). LA, KE, JROT and BVISC are still ASSUMPTIONS: LA about 90 mH comes from a hand-held 3 A near-stall reading
 * through the original triac controller (about 38 ohm impedance at 115 V, so about 33 ohm reactance at 60 Hz, which includes the series
 * field); KE 0.16 is from the design notes. A series motor's flux, and so Ke, changes with current: this is an approximation.
 * Replace LA, KE, J, BVISC with measured values before trusting absolute numbers. For the potter's wheel use -DRA=... etc.
 * Current limit: 3 A peak (speed-loop clamp) and a 4 A cycle-by-cycle hardware trip, matching firmware/board/config.h.
 *
 * Build: gcc -std=gnu99 -O2 -I app sim/sim.c app/loops.c app/pid.c app/tach.c -lm -o sim.exe
 * Run:   sim.exe [speed_loop_hz] [tach_counts_per_motor_rev] [bus_cap_uF] [load_Nm] [estimator 0=window 1=edge-timing] [target_rpm] [bus feedforward 0/1]
 *        Motor and line can be overridden at build time, e.g. -DRA=8 -DLA=0.03 -DKE=0.16 -DJROT=0.002 -DVAC_PK=152.7
 */
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include "loops.h"
#include "tach.h"

/* ---- Assumed motor and load ---- */
#ifndef RA
#define RA 18.0   /* ohm, measured (Sailrite, armature + field, cold) */
#endif
#ifndef LA
#define LA 0.090   /* H, assumed (see header) */
#endif
#ifndef KE
#define KE 0.16   /* V.s/rad (= N.m/A), assumed */
#endif
#ifndef JROT
#define JROT 0.002   /* kg.m^2, assumed */
#endif
#ifndef BVISC
#define BVISC 0.00025   /* N.m.s/rad: calibrated so no load at about 5000 rpm draws the measured 0.8 A (speed assumed) */
#endif
#define LOAD_STEP_T 1.5   /* s */

/* ---- Power stage ---- */
#ifndef VAC_PK
#define VAC_PK 169.7   /* 120 V RMS nominal; 186.7 = 132 V high line; 152.7 = 108 V low line */
#endif
#define RSRC      1.5     /* ohm: fuse + hot NTC + line */
#define VBR       1.8     /* two bridge diodes */
#define VF_D      1.4     /* SiC diode Vf */
#define RDS_HOT   0.56    /* SIHP15N50E 0.28 ohm max at 25 C, about 2x hot */
#define TRTF      100e-9  /* assumed FET rise+fall time for switching loss */
#ifndef I_TRIP
#define I_TRIP    4.0     /* cycle-by-cycle hardware trip, amps (Sailrite; config.h) */
#endif
#ifndef I_PEAK_A
#define I_PEAK_A  3.0f    /* speed-loop output clamp, amps (SAILRITE_CURRENT_PEAK_A in config.h) */
#endif

#ifndef DUTY_MAX
#define DUTY_MAX  0.80    /* leaves 10 us of off-time per 50 us period for the VBUS sample */
#endif
#define DT        1e-7
#define PERIOD    500     /* steps per 20 kHz PWM period */
#define TPWM      (PERIOD * DT)
#define T_END     3.0

static unsigned rng = 12345u;
static float gauss(void)
{
    float s = 0;
    for (int i = 0; i < 12; i++) { rng = rng * 1664525u + 1013904223u; s += (rng >> 8) / 16777216.0f; }
    return s - 6.0f;
}

typedef struct { double t0, t1, sum_i, sum_i2, n, ipk, imin_rip, imax_rip, vmin, vmax, p_fet, p_diode, p_motor, rip_sum; int rip_n; } win_t;
static void win_init(win_t *w, double t0, double t1) { *w = (win_t){0}; w->t0 = t0; w->t1 = t1; w->vmin = 1e9; w->vmax = -1e9; }

int main(int argc, char **argv)
{
    double speed_hz = argc > 1 ? atof(argv[1]) : 100.0;
    double cpr      = argc > 2 ? atof(argv[2]) : 256.0;
    double cap      = (argc > 3 ? atof(argv[3]) : 470.0) * 1e-6;
    double load_nm  = argc > 4 ? atof(argv[4]) : 0.05;
    int est_mt      = argc > 5 ? atoi(argv[5]) : 0;
    double target   = argc > 6 ? atof(argv[6]) : 800.0;
    int ff          = argc > 7 ? atoi(argv[7]) : 0;
    double rl_min = 1e9, rl_max = -1e9, rl_sum = 0; long rl_n = 0, sat_n = 0, per_n = 0;
    double pv_sum = 0, pi_sum = 0, pv_min = 1e9, pv_max = -1e9, pi_min = 1e9, pi_max = -1e9;
    tach_mt_t tmt; tach_init(&tmt, 1.0f / (float)DT, (float)cpr);
    double rmin = 1e9, rmax = -1e9;

    const double wc_s = 2 * M_PI * 15.0, wc_i = 2 * M_PI * 600.0;
    loop_gains_t g;
    g.speed_kp = (float)(JROT * wc_s / KE * (M_PI / 30.0));   /* A per rpm */
    g.speed_ki = g.speed_kp * (float)(wc_s / 5.0);
    g.current_kp = (float)(wc_i * LA / 165.0);
    g.current_ki = g.current_kp * (float)(RA / LA);
    g.current_max_a = I_PEAK_A;
    g.duty_max = (float)DUTY_MAX;
    loops_init(&g);

    int speed_div = (int)(20000.0 / speed_hz + 0.5);
    double tsp = speed_div * TPWM;

    double i = 0, w = 0, theta = 0, vbus = 165.0;
    double i_cmd = 0, duty = 0, i_meas = 0;
    double rpm_meas = 0, rpm_cmd = 0;
    long cnt_prev = 0; int trips = 0;
    double sample_i = 0;

    win_t ws, wl; win_init(&ws, 1.2, 1.45); win_init(&wl, 2.7, 3.0);
    double t_rise = -1, peak_rpm = 0, i_start_pk = 0, dip_min = 1e9, t_rec = -1;
    long period = 0; double t = 0;

    for (long step = 0; step * DT < T_END; step++) {
        int k = (int)(step % PERIOD);
        t = step * DT;
        if (k == 0) {
            double pedal = t > 0.1 ? 1.0 : 0.0;
            rpm_cmd = pedal_to_speed_rpm((float)pedal, (float)target);
            /* ADC sample taken mid on-time last period, with 12-bit quantization and noise */
            double v = 1.65 + 0.10 * sample_i + 0.002 * gauss();
            long code = (long)floor(v / 3.3 * 4095.0 + 0.5);
            if (code < 0) code = 0;
            if (code > 4095) code = 4095;
            i_meas = ((double)code * 3.3 / 4095.0 - 1.65) / 0.10;
            if (period % speed_div == 0) {
                if (est_mt) {
                    rpm_meas = tach_update(&tmt, (uint32_t)step);
                } else {
                    long cnt = (long)floor(theta * cpr / (2 * M_PI));
                    rpm_meas = tach_counts_to_rpm((int32_t)(cnt - cnt_prev), (float)tsp, (float)cpr);
                    cnt_prev = cnt;
                }
                i_cmd = speed_loop_step((float)rpm_cmd, (float)rpm_meas, (float)tsp);
            }
            duty = current_loop_step((float)i_cmd, (float)i_meas, (float)TPWM);
            if (ff) { duty *= 165.0 / vbus; if (duty > DUTY_MAX) duty = DUTY_MAX; }   /* bus feedforward: loop output is a fraction of 165 V */
            if (t >= 2.7) { per_n++; if (duty >= DUTY_MAX - 0.001) sat_n++; }
            if (rpm_cmd == 0.0) { loops_reset(); duty = 0; i_cmd = 0; }
            period++;
        }
        if (k == (int)(duty * PERIOD / 2.0)) sample_i = i;

        int on = (k < (int)(duty * PERIOD + 0.5));
        static int tripped = 0; if (k == 0) tripped = 0;
        if (on && i > I_TRIP) { tripped = 1; trips++; }
        if (tripped) on = 0;

        /* bus: bridge charges cap through source resistance */
        double vac = VAC_PK * sin(2 * M_PI * 60.0 * t);
        double iin = fabs(vac) - VBR - vbus; iin = iin > 0 ? iin / RSRC : 0;
        double iload = on ? i : 0;
        vbus += (iin - iload) * DT / cap;

        /* motor: on = bus applied; off = freewheel through diode */
        double v = on ? vbus : (i > 0 ? -VF_D : 0);
        pv_sum += v; pi_sum += i;
        if (k == PERIOD - 1) {   /* per-PWM-period averages of armature voltage and current: what the motor sees at 120 Hz */
            double pv = pv_sum / PERIOD, pa = pi_sum / PERIOD; pv_sum = pi_sum = 0;
            /* 20-period (1 ms) boxcar: removes period-to-period dither, keeps the 120 Hz component (about 2% attenuation) */
            static double bv[20], ba[20]; static int bi = 0, bn = 0;
            bv[bi] = pv; ba[bi] = pa; bi = (bi + 1) % 20; if (bn < 20) bn++;
            if (bn == 20) { double sv = 0, sa = 0; for (int q = 0; q < 20; q++) { sv += bv[q]; sa += ba[q]; } pv = sv / 20; pa = sa / 20; } else { pv = 0; pa = 0; }
            if (t >= 2.7 && bn == 20) { if (pv < pv_min) pv_min = pv; if (pv > pv_max) pv_max = pv; if (pa < pi_min) pi_min = pa; if (pa > pi_max) pi_max = pa; }
        }
        double di = (v - RA * i - KE * w) / LA * DT;
        if (!on && i + di < 0) { i = 0; di = 0; }
        i += di;
        double tl = (t > LOAD_STEP_T && w > 1.0) ? load_nm : 0.0;
        if (w < 1.0 && KE * i < tl + 0.0) tl = KE * i;   /* static friction, no reverse */
        w += (KE * i - BVISC * w - tl) / JROT * DT;
        if (w < 0) w = 0;
        {
            long c0 = (long)floor(theta * cpr / (2 * M_PI));
            theta += w * DT;
            long c1 = (long)floor(theta * cpr / (2 * M_PI));
            for (long c = c0; c < c1; c++) tach_edge(&tmt, (uint32_t)step);
        }

        double rpm = w * 30.0 / M_PI;
        if (rpm > peak_rpm) peak_rpm = rpm;
        if (t_rise < 0 && rpm >= 0.9 * target) t_rise = t - 0.1;
        if (t >= 2.7) { if (rpm < rl_min) rl_min = rpm; if (rpm > rl_max) rl_max = rpm; rl_sum += rpm; rl_n++; }
        if (t >= 1.2 && t < 1.45) { if (rpm < rmin) rmin = rpm; if (rpm > rmax) rmax = rpm; }
        if (t < 1.0 && i > i_start_pk) i_start_pk = i;
        if (t > LOAD_STEP_T) { if (rpm < dip_min) dip_min = rpm; if (fabs(rpm - target) > 0.02 * target) t_rec = t - LOAD_STEP_T; }

        win_t *wn[2] = { &ws, &wl };
        for (int j = 0; j < 2; j++) {
            win_t *a = wn[j];
            if (t >= a->t0 && t < a->t1) {
                a->n++; a->sum_i += i; a->sum_i2 += i * i;
                if (i > a->ipk) a->ipk = i;
                if (vbus < a->vmin) a->vmin = vbus;
                if (vbus > a->vmax) a->vmax = vbus;
                a->p_fet += on ? i * i * RDS_HOT : 0;
                a->p_diode += (!on && i > 0) ? VF_D * i : 0;
                a->p_motor += RA * i * i;
                if (k == 0) { a->imin_rip = 1e9; a->imax_rip = -1e9; }
                if (i < a->imin_rip) a->imin_rip = i;
                if (i > a->imax_rip) a->imax_rip = i;
                if (k == PERIOD - 1) { a->rip_sum += a->imax_rip - a->imin_rip; a->rip_n++; }
            }
        }
    }

    printf("Assumed: Ra=%.1f La=%.0f mH Ke=%.2f J=%.3f cap=%.0f uF load=%.2f Nm | speed loop %.0f Hz, tach %.0f counts/motor rev\n",
           RA, LA * 1e3, KE, JROT, cap * 1e6, load_nm, speed_hz, cpr);
    printf("Speed resolution: 1 count per speed-loop interval = %.1f rpm\n", 60.0 / (cpr * tsp));
    printf("Estimator: %s | steady speed spread (no load) %.1f rpm p-p of %.0f target\n", est_mt ? "edge timing" : "fixed window count", rmax - rmin, target);
    printf("Startup: 90%% of target in %.0f ms, overshoot %.1f%%, peak current %.2f A, HW trips %d\n",
           t_rise * 1e3, (peak_rpm - target) / target * 100.0, i_start_pk, trips);
    win_t *wn[2] = { &ws, &wl }; const char *nm[2] = { "No load", "Loaded" };
    for (int j = 0; j < 2; j++) {
        win_t *a = wn[j];
        double iavg = a->sum_i / a->n, irms = sqrt(a->sum_i2 / a->n);
        double pf = a->p_fet / a->n, pd = a->p_diode / a->n, pm = a->p_motor / a->n;
        double vm = 0.5 * (a->vmin + a->vmax);
        double psw = 0.5 * vm * iavg * TRTF * 20000.0;
        printf("%-8s: Iavg %.2f A, Irms %.2f A, peak %.2f A, 20 kHz ripple p-p %.2f A, bus %.0f-%.0f V (ripple %.1f V p-p)\n"
               "          losses: FET cond %.2f W + FET sw %.2f W, diode %.2f W, motor copper %.1f W\n",
               nm[j], iavg, irms, a->ipk, a->rip_sum / a->rip_n, a->vmin, a->vmax, a->vmax - a->vmin, pf, psw, pd, pm);
    }
    printf("Loaded window (t>2.7 s): rpm mean %.0f, min %.0f, max %.0f (p-p %.0f), duty at cap %.1f%% of PWM periods, feedforward %s\n",
           rl_sum / rl_n, rl_min, rl_max, rl_max - rl_min, 100.0 * sat_n / per_n, ff ? "on" : "off");
    printf("Armature (1 ms average, so 120 Hz content only, t>2.7 s): voltage %.1f-%.1f V (ripple %.1f V p-p), current %.2f-%.2f A (ripple %.2f A p-p)\n", pv_min, pv_max, pv_max - pv_min, pi_min, pi_max, pi_max - pi_min);
    printf("After load step (t>1.5 s): min speed %.0f rpm, last time outside +/-2%% of target: %.0f ms after the step\n", dip_min, t_rec < 0 ? 0.0 : t_rec * 1e3);
    return 0;
}
