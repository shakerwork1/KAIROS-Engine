//! VRR-aware presentation pacing using the QueryPerformanceCounter clock.

use std::time::Duration;

use kairos_core::timing::{elapsed_ms, now_qpc, qpc_freq};

pub struct Pacer {
    pub target_hz: f64,
    pub vrr: bool,
    period_qpc: i64,
    next: i64,
    pub jitter_ms: f64,
    pub drops: u64,
}

impl Pacer {
    pub fn new(target_hz: f64, vrr: bool) -> Self {
        let target_hz = target_hz.max(1.0);
        let period_qpc = (qpc_freq() as f64 / target_hz) as i64;
        Self {
            target_hz,
            vrr,
            period_qpc: period_qpc.max(1),
            next: now_qpc(),
            jitter_ms: 0.0,
            drops: 0,
        }
    }

    pub fn period_ms(&self) -> f64 {
        self.period_qpc as f64 * 1000.0 / qpc_freq() as f64
    }

    pub fn begin(&mut self) {
        self.next = now_qpc();
    }

    /// Sleep/spin until the next presentation deadline and return jitter (ms).
    pub fn wait_next(&mut self) -> f64 {
        self.next += self.period_qpc;
        let now = now_qpc();
        let sleep_ms = elapsed_ms(now, self.next);
        if sleep_ms > 0.2 {
            std::thread::sleep(Duration::from_secs_f64((sleep_ms - 0.15) / 1000.0));
        }
        while now_qpc() < self.next {
            std::hint::spin_loop();
        }
        let actual = now_qpc();
        let jitter = elapsed_ms(self.next, actual).abs();
        self.jitter_ms = 0.8 * self.jitter_ms + 0.2 * jitter;

        // Resync if we fell far behind (avoid a death spiral).
        if elapsed_ms(now_qpc(), self.next) < -(self.period_ms() * 3.0) {
            self.next = now_qpc();
        }
        jitter
    }

    /// A frame is stale if it has aged past `max_age_ms` before scanout.
    pub fn is_stale(&self, capture_qpc: i64, max_age_ms: f64) -> bool {
        elapsed_ms(capture_qpc, now_qpc()) > max_age_ms
    }
}
