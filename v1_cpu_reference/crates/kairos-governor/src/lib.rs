//! P4 — Adaptive Quality Governor
//!
//! Closed-loop controller over EMA latency, p95 tail latency, VRAM pressure,
//! motion complexity, and queue depth. It degrades flow resolution, then detail,
//! then cleanly bypasses synthesis when the tail budget is threatened.

use std::collections::VecDeque;

use serde::{Deserialize, Serialize};

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub enum GovernorState {
    Full,
    Reduced,
    Minimal,
    Bypass,
}

impl GovernorState {
    pub fn as_str(&self) -> &'static str {
        match self {
            GovernorState::Full => "FULL",
            GovernorState::Reduced => "REDUCED",
            GovernorState::Minimal => "MINIMAL",
            GovernorState::Bypass => "BYPASS",
        }
    }
}

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct Decision {
    pub state: GovernorState,
    pub run_synth: bool,
    pub run_detail: bool,
    pub flow_scale: f64,
    pub reason: String,
    pub p95_ms: f64,
    pub ema_ms: f64,
}

pub struct Governor {
    pub budget_ms: f64,
    pub vram_budget_mb: f64,
    pub base_flow_scale: f64,
    pub state: GovernorState,
    ema: f64,
    window: VecDeque<f64>,
    flow_scale: f64,
    flow_sum: f64,
    flow_samples: u64,
    pub samples: u64,
    pub bypass_count: u64,
    good_streak: u32,
    cooldown: u32,
    bypass_frames: u32,
}

impl Governor {
    pub fn new(budget_ms: f64, vram_budget_mb: f64, base_flow_scale: f64) -> Self {
        Self {
            budget_ms,
            vram_budget_mb,
            base_flow_scale,
            state: GovernorState::Full,
            ema: 0.0,
            window: VecDeque::with_capacity(240),
            flow_scale: base_flow_scale,
            flow_sum: 0.0,
            flow_samples: 0,
            samples: 0,
            bypass_count: 0,
            good_streak: 0,
            cooldown: 0,
            bypass_frames: 0,
        }
    }

    pub fn p95(&self) -> f64 {
        if self.window.is_empty() {
            return 0.0;
        }
        let mut v: Vec<f64> = self.window.iter().copied().collect();
        v.sort_by(|a, b| a.partial_cmp(b).unwrap_or(std::cmp::Ordering::Equal));
        let idx = ((0.95 * v.len() as f64).floor() as usize).min(v.len() - 1);
        v[idx]
    }

    pub fn ema(&self) -> f64 {
        self.ema
    }

    pub fn avg_flow_scale(&self) -> f64 {
        if self.flow_samples == 0 {
            self.base_flow_scale
        } else {
            self.flow_sum / self.flow_samples as f64
        }
    }

    pub fn bypass_rate(&self) -> f64 {
        if self.samples == 0 {
            0.0
        } else {
            self.bypass_count as f64 / self.samples as f64
        }
    }

    pub fn current_flow_scale(&self) -> f64 {
        self.flow_scale
    }

    pub fn sample(
        &mut self,
        latency_ms: f64,
        vram_used_mb: f64,
        motion_complexity: f64,
        queue_depth: usize,
    ) -> Decision {
        let l = if latency_ms.is_finite() {
            latency_ms.max(0.0)
        } else {
            0.0
        };
        if self.samples == 0 {
            self.ema = l;
        } else {
            self.ema = 0.85 * self.ema + 0.15 * l;
        }
        self.window.push_back(l);
        if self.window.len() > 240 {
            self.window.pop_front();
        }
        self.samples += 1;

        let p95 = self.p95();
        let vram_over = vram_used_mb > self.vram_budget_mb * 0.95;
        let queue_over = queue_depth > 2;
        let over = p95 > self.budget_ms;
        let pressure = over || vram_over || queue_over || motion_complexity > 0.92;

        let mut reason = String::from("headroom held");

        if pressure {
            self.good_streak = 0;
            let hard = p95 > self.budget_ms * 1.8
                || vram_used_mb > self.vram_budget_mb
                || queue_depth > 5;
            if hard {
                self.state = GovernorState::Bypass;
                reason = format!("hard overrun p95={:.2}ms -> bypass", p95);
            } else {
                self.flow_scale = (self.flow_scale - 0.05).max(0.25);
                self.state = match self.state {
                    GovernorState::Full => GovernorState::Reduced,
                    GovernorState::Reduced => GovernorState::Minimal,
                    GovernorState::Minimal => GovernorState::Bypass,
                    GovernorState::Bypass => GovernorState::Bypass,
                };
                reason = format!("p95={:.2}ms over budget -> {:?}", p95, self.state);
            }
            self.cooldown = 6;
        } else if self.cooldown > 0 {
            self.cooldown -= 1;
        } else if p95 < self.budget_ms * 0.7
            && vram_used_mb < self.vram_budget_mb * 0.8
            && queue_depth <= 1
        {
            self.good_streak += 1;
            if self.good_streak > 20 {
                self.flow_scale = (self.flow_scale + 0.03).min(self.base_flow_scale);
                self.state = match self.state {
                    GovernorState::Bypass => GovernorState::Minimal,
                    GovernorState::Minimal => GovernorState::Reduced,
                    GovernorState::Reduced => GovernorState::Full,
                    GovernorState::Full => GovernorState::Full,
                };
                self.good_streak = 0;
                reason = String::from("sustained headroom -> upgrade");
            }
        } else {
            self.good_streak = 0;
        }

        self.flow_sum += self.flow_scale;
        self.flow_samples += 1;

        let mut run_synth = self.state != GovernorState::Bypass;
        if !run_synth {
            self.bypass_count += 1;
            self.bypass_frames += 1;
            // Never latch in bypass forever: periodically re-probe so the engine can
            // recover if the load that caused the overrun has gone away.
            if self.bypass_frames >= 90 {
                self.bypass_frames = 0;
                self.state = GovernorState::Minimal;
                self.flow_scale = (self.base_flow_scale * 0.4).max(0.25);
                self.good_streak = 0;
                run_synth = true;
                reason = String::from("periodic re-probe -> minimal");
            }
        } else {
            self.bypass_frames = 0;
        }

        Decision {
            state: self.state,
            run_synth,
            run_detail: matches!(self.state, GovernorState::Full),
            flow_scale: self.flow_scale,
            reason,
            p95_ms: p95,
            ema_ms: self.ema,
        }
    }
}
