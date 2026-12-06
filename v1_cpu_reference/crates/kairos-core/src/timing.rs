//! High-precision timing. On Windows this is QueryPerformanceCounter (the same
//! clock used by the presentation scheduler); elsewhere a monotonic Instant.

#[cfg(windows)]
mod imp {
    use windows_sys::Win32::System::Performance::{QueryPerformanceCounter, QueryPerformanceFrequency};

    pub fn freq() -> i64 {
        let mut f: i64 = 0;
        unsafe {
            QueryPerformanceFrequency(&mut f);
        }
        if f <= 0 {
            1
        } else {
            f
        }
    }

    pub fn now() -> i64 {
        let mut c: i64 = 0;
        unsafe {
            QueryPerformanceCounter(&mut c);
        }
        c
    }
}

#[cfg(not(windows))]
mod imp {
    use std::sync::OnceLock;
    use std::time::Instant;

    static ORIGIN: OnceLock<Instant> = OnceLock::new();

    pub fn freq() -> i64 {
        1_000_000_000
    }

    pub fn now() -> i64 {
        let origin = ORIGIN.get_or_init(Instant::now);
        origin.elapsed().as_nanos() as i64
    }
}

pub fn qpc_freq() -> i64 {
    imp::freq()
}

pub fn now_qpc() -> i64 {
    imp::now()
}

/// Convert a QPC delta to milliseconds.
#[inline]
pub fn elapsed_ms(start: i64, end: i64) -> f64 {
    (end - start) as f64 * 1000.0 / qpc_freq() as f64
}

/// Simple wall-clock stopwatch built on QPC.
pub struct Stopwatch {
    start: i64,
    last: i64,
}

impl Stopwatch {
    pub fn new() -> Self {
        let t = now_qpc();
        Self { start: t, last: t }
    }

    pub fn elapsed_ms(&self) -> f64 {
        elapsed_ms(self.start, now_qpc())
    }

    /// Milliseconds since the previous `lap` (or since start on first call).
    pub fn lap_ms(&mut self) -> f64 {
        let t = now_qpc();
        let d = elapsed_ms(self.last, t);
        self.last = t;
        d
    }

    pub fn reset(&mut self) {
        let t = now_qpc();
        self.start = t;
        self.last = t;
    }
}

impl Default for Stopwatch {
    fn default() -> Self {
        Self::new()
    }
}
