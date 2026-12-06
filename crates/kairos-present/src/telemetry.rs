//! Live telemetry model and terminal dashboard renderer.

use std::collections::VecDeque;

use kairos_core::timing::{elapsed_ms, now_qpc};
use kairos_core::FrameOrigin;
use serde::Serialize;

#[derive(Clone, Debug, Serialize)]
pub struct Snapshot {
    pub ema_ms: f64,
    pub p95_ms: f64,
    pub p99_ms: f64,
    pub input_fps: f64,
    pub output_fps: f64,
    pub frames: u64,
    pub dropped: u64,
    pub origin_native: u64,
    pub origin_interpolated: u64,
    pub origin_extrapolated: u64,
    pub origin_duplicated: u64,
    pub vram_used_mb: f64,
    pub vram_budget_mb: f64,
    pub gpu_temp_c: f64,
    pub gpu_clock_mhz: f64,
    pub gpu_util: f64,
    pub governor: String,
    pub queue_depth: usize,
    pub uptime_s: f64,
}

pub struct Telemetry {
    lat: VecDeque<f64>,
    ema: f64,
    pub frames: u64,
    pub dropped: u64,
    origin_native: u64,
    origin_interpolated: u64,
    origin_extrapolated: u64,
    origin_duplicated: u64,
    pub vram_used_mb: f64,
    pub vram_budget_mb: f64,
    pub gpu_temp_c: f64,
    pub gpu_clock_mhz: f64,
    pub gpu_util: f64,
    pub governor: String,
    pub queue_depth: usize,
    pub latency_budget_ms: f64,
    start_qpc: i64,
    multiplier: u32,
}

impl Telemetry {
    pub fn new(vram_budget_mb: f64, multiplier: u32) -> Self {
        Self {
            lat: VecDeque::with_capacity(240),
            ema: 0.0,
            frames: 0,
            dropped: 0,
            origin_native: 0,
            origin_interpolated: 0,
            origin_extrapolated: 0,
            origin_duplicated: 0,
            vram_used_mb: 0.0,
            vram_budget_mb,
            gpu_temp_c: 0.0,
            gpu_clock_mhz: 0.0,
            gpu_util: 0.0,
            governor: String::from("FULL"),
            queue_depth: 0,
            latency_budget_ms: 8.3,
            start_qpc: now_qpc(),
            multiplier: multiplier.max(1),
        }
    }

    pub fn record(&mut self, origin: FrameOrigin, latency_ms: f64) {
        let l = if latency_ms.is_finite() {
            latency_ms.max(0.0)
        } else {
            0.0
        };
        if self.frames == 0 {
            self.ema = l;
        } else {
            self.ema = 0.85 * self.ema + 0.15 * l;
        }
        self.lat.push_back(l);
        if self.lat.len() > 240 {
            self.lat.pop_front();
        }
        self.frames += 1;
        match origin {
            FrameOrigin::Native => self.origin_native += 1,
            FrameOrigin::Interpolated => self.origin_interpolated += 1,
            FrameOrigin::Extrapolated => self.origin_extrapolated += 1,
            FrameOrigin::Duplicated => self.origin_duplicated += 1,
        }
    }

    pub fn record_drop(&mut self) {
        self.dropped += 1;
    }

    fn pct(&self, p: f64) -> f64 {
        if self.lat.is_empty() {
            return 0.0;
        }
        let mut v: Vec<f64> = self.lat.iter().copied().collect();
        v.sort_by(|a, b| a.partial_cmp(b).unwrap_or(std::cmp::Ordering::Equal));
        let idx = ((p * v.len() as f64).floor() as usize).min(v.len() - 1);
        v[idx]
    }

    pub fn ema(&self) -> f64 {
        self.ema
    }

    pub fn p95(&self) -> f64 {
        self.pct(0.95)
    }

    pub fn uptime_s(&self) -> f64 {
        elapsed_ms(self.start_qpc, now_qpc()) / 1000.0
    }

    pub fn snapshot(&self) -> Snapshot {
        // Honest rates: presented frames per wall-clock second, and the implied
        // input rate after the temporal multiplier. Never derive fps from latency.
        let uptime = self.uptime_s();
        let output_fps = if uptime > 0.0 {
            self.frames as f64 / uptime
        } else {
            0.0
        };
        let input_fps = output_fps / self.multiplier as f64;
        Snapshot {
            ema_ms: self.ema,
            p95_ms: self.p95(),
            p99_ms: self.pct(0.99),
            input_fps,
            output_fps,
            frames: self.frames,
            dropped: self.dropped,
            origin_native: self.origin_native,
            origin_interpolated: self.origin_interpolated,
            origin_extrapolated: self.origin_extrapolated,
            origin_duplicated: self.origin_duplicated,
            vram_used_mb: self.vram_used_mb,
            vram_budget_mb: self.vram_budget_mb,
            gpu_temp_c: self.gpu_temp_c,
            gpu_clock_mhz: self.gpu_clock_mhz,
            gpu_util: self.gpu_util,
            governor: self.governor.clone(),
            queue_depth: self.queue_depth,
            uptime_s: self.uptime_s(),
        }
    }

    pub fn dashboard(&self) -> String {
        let s = self.snapshot();
        let bar_w = 24usize;
        let frac = if self.latency_budget_ms > 0.0 {
            (s.p95_ms / self.latency_budget_ms).min(1.0)
        } else {
            0.0
        };
        let filled = (frac * bar_w as f64).round() as usize;
        let bar: String = (0..bar_w)
            .map(|i| if i < filled { '#' } else { '.' })
            .collect();

        let mut out = String::new();
        out.push_str("+------------------------------------------------------------+\n");
        out.push_str("|  K A I R O S   ::   live telemetry                         |\n");
        out.push_str("+------------------------------------------------------------+\n");
        out.push_str(&format!(
            "|  latency  EMA {:>6.2} ms   p95 {:>6.2} ms   p99 {:>6.2} ms      |\n",
            s.ema_ms, s.p95_ms, s.p99_ms
        ));
        out.push_str(&format!(
            "|  fps      in {:>7.1}      out {:>7.1}     frames {:>8}       |\n",
            s.input_fps, s.output_fps, s.frames
        ));
        out.push_str(&format!(
            "|  gpu      util {:>4.0}%   temp {:>4.0}C   clk {:>5.0} MHz          |\n",
            s.gpu_util, s.gpu_temp_c, s.gpu_clock_mhz
        ));
        out.push_str(&format!(
            "|  vram     {:>6.0} / {:>5.0} MB   queue {:>2}   dropped {:>6}       |\n",
            s.vram_used_mb, s.vram_budget_mb, s.queue_depth, s.dropped
        ));
        out.push_str(&format!(
            "|  governor {:<10}  origin n/i/e/d = {}/{}/{}/{}          |\n",
            s.governor,
            s.origin_native,
            s.origin_interpolated,
            s.origin_extrapolated,
            s.origin_duplicated
        ));
        out.push_str(&format!("|  budget   [{}] {:.0}%\n", bar, frac * 100.0));
        out.push_str(&format!("|  uptime   {:.1} s\n", s.uptime_s));
        out.push_str("+------------------------------------------------------------+\n");
        out
    }
}
