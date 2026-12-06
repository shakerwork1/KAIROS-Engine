//! P4 - Adaptive Quality Governor (v3)
//!
//! Predictive multi-signal controller: EMA/p95 latency, VRAM pressure, motion
//! complexity, queue depth, scene-change spikes, consecutive deadline misses,
//! and laptop thermal trend (750ms poll, 10-sample linear predictor).
//! Anti-flapping semantic switching uses dwell times + smoothed timestep ramp.

use std::collections::VecDeque;
use serde::{Deserialize, Serialize};
use kairos_core::Mode;

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub enum GovernorState { Full, Reduced, Minimal, Bypass }
impl GovernorState {
    pub fn as_str(&self) -> &'static str {
        match self { Self::Full=>"FULL", Self::Reduced=>"REDUCED", Self::Minimal=>"MINIMAL", Self::Bypass=>"BYPASS" }
    }
}

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct Decision {
    pub state: GovernorState,
    pub run_synth: bool,
    pub run_detail: bool,
    pub flow_scale: f64,
    pub multiplier: u32,
    pub reason: String,
    pub p95_ms: f64,
    pub ema_ms: f64,
    pub active_mode: Mode,
    pub t_value: f64,
}

#[derive(Clone, Debug, Default)]
pub struct InputSignals {
    pub mouse_velocity: f64,      // px/s
    pub mouse_acceleration: f64,  // px/s^2 (abs)
    pub apm: f64,                 // actions per minute (keys+clicks)
    pub scene_change_rate: f64,   // 0..1
    pub gpu_temp_c: f64,
    pub gpu_power_w: f64,
    pub vram_used_mb: f64,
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
    // v3 predictive / semantic
    consecutive_misses: u32,
    active_mode: Mode,
    configured_mode: Mode,
    _competitive_dwell_ms: f64,
    _quality_dwell_ms: f64,
    pending_competitive_ms: f64,
    pending_quality_ms: f64,
    t_current: f64,
    t_target: f64,
    thermal_samples: VecDeque<f64>,
    thermal_trend_c_per_min: f64,
    last_thermal_poll_ms: f64,
    last_scene_change: f64,
    mode_switches: u64,
}

impl Governor {
    pub fn new(budget_ms: f64, vram_budget_mb: f64, base_flow_scale: f64) -> Self {
        Self::new_with_mode(budget_ms, vram_budget_mb, base_flow_scale, Mode::Quality)
    }

    pub fn new_with_mode(budget_ms: f64, vram_budget_mb: f64, base_flow_scale: f64, configured_mode: Mode) -> Self {
        let active = match configured_mode { Mode::Auto => Mode::Quality, m => m };
        Self {
            budget_ms, vram_budget_mb, base_flow_scale, state: GovernorState::Full,
            ema: 0.0, window: VecDeque::with_capacity(240), flow_scale: base_flow_scale,
            flow_sum: 0.0, flow_samples: 0, samples: 0, bypass_count: 0, good_streak: 0, cooldown: 0, bypass_frames: 0,
            consecutive_misses: 0, active_mode: active, configured_mode,
            _competitive_dwell_ms: 0.0, _quality_dwell_ms: 0.0, pending_competitive_ms: 0.0, pending_quality_ms: 0.0,
            t_current: if active == Mode::Competitive { 1.5 } else { 0.5 },
            t_target: if active == Mode::Competitive { 1.5 } else { 0.5 },
            thermal_samples: VecDeque::with_capacity(16), thermal_trend_c_per_min: 0.0,
            last_thermal_poll_ms: 0.0, last_scene_change: 0.0, mode_switches: 0,
        }
    }

    pub fn active_mode(&self) -> Mode { self.active_mode }
    pub fn mode_switches(&self) -> u64 { self.mode_switches }
    pub fn t_current(&self) -> f64 { self.t_current }
    pub fn p95(&self) -> f64 {
        if self.window.is_empty() { return 0.0; }
        let mut v: Vec<f64> = self.window.iter().copied().collect();
        v.sort_by(|a,b| a.partial_cmp(b).unwrap_or(std::cmp::Ordering::Equal));
        let idx = ((0.95 * v.len() as f64).floor() as usize).min(v.len()-1); v[idx]
    }
    pub fn ema(&self) -> f64 { self.ema }
    pub fn avg_flow_scale(&self) -> f64 { if self.flow_samples==0 { self.base_flow_scale } else { self.flow_sum / self.flow_samples as f64 } }
    pub fn bypass_rate(&self) -> f64 { if self.samples==0 { 0.0 } else { self.bypass_count as f64 / self.samples as f64 } }
    pub fn current_flow_scale(&self) -> f64 { self.flow_scale }

    fn update_thermal(&mut self, sig: &InputSignals, now_ms: f64) {
        if sig.gpu_temp_c <= 0.0 { return; }
        if self.last_thermal_poll_ms > 0.0 && (now_ms - self.last_thermal_poll_ms) < 750.0 { return; }
        // 750ms poll interval (spec 500-1000ms)
        if self.last_thermal_poll_ms > 0.0 && (now_ms - self.last_thermal_poll_ms) < 500.0 { return; }
        self.last_thermal_poll_ms = now_ms;
        self.thermal_samples.push_back(sig.gpu_temp_c);
        while self.thermal_samples.len() > 10 { self.thermal_samples.pop_front(); }
        if self.thermal_samples.len() >= 3 {
            let n = self.thermal_samples.len() as f64;
            let (mut sx, mut sy, mut sxy, mut sxx) = (0.0,0.0,0.0,0.0);
            for (i,t) in self.thermal_samples.iter().enumerate() { let x=i as f64; sx+=x; sy+=*t; sxy+=x*(*t); sxx+=x*x; }
            let denom = n*sxx - sx*sx;
            let slope_per_sample = if denom.abs() > 1e-9 { (n*sxy - sx*sy)/denom } else { 0.0 };
            // sample every ~750ms => per minute
            self.thermal_trend_c_per_min = slope_per_sample * (60000.0/750.0);
        }
    }

    fn semantic_switch(&mut self, sig: &InputSignals, dt_ms: f64) -> Option<String> {
        if self.configured_mode != Mode::Auto { return None; }
        let fast = sig.mouse_velocity > 900.0 || sig.mouse_acceleration > 6000.0 || sig.apm > 180.0 || sig.scene_change_rate > 0.35;
        let calm = sig.mouse_velocity < 120.0 && sig.mouse_acceleration < 1200.0 && sig.apm < 60.0 && sig.scene_change_rate < 0.08;
        let mut reason = None;
        match self.active_mode {
            Mode::Quality => {
                if fast { self.pending_competitive_ms += dt_ms; } else { self.pending_competitive_ms = 0.0; }
                if self.pending_competitive_ms >= 500.0 {
                    self.active_mode = Mode::Competitive; self.mode_switches += 1;
                    self.t_target = 1.5; // ramp from current toward 1.5
                    if self.t_current < 1.2 { self.t_current = 1.2; }
                    self.pending_competitive_ms = 0.0; self.pending_quality_ms = 0.0;
                    reason = Some(format!("AUTO->COMPETITIVE (v={:.0}px/s a={:.0} apm={:.0} sc={:.2})", sig.mouse_velocity, sig.mouse_acceleration, sig.apm, sig.scene_change_rate));
                }
            }
            Mode::Competitive => {
                if calm { self.pending_quality_ms += dt_ms; } else { self.pending_quality_ms = 0.0; }
                if self.pending_quality_ms >= 2000.0 {
                    self.active_mode = Mode::Quality; self.mode_switches += 1;
                    self.t_target = 0.5; self.t_current = 0.5;
                    self.pending_quality_ms = 0.0; self.pending_competitive_ms = 0.0;
                    reason = Some("AUTO->QUALITY (calm dwell 2000ms)".to_string());
                }
            }
            _ => {}
        }
        // smooth timestep ramp 1.2 -> 1.5 over 100ms
        if self.active_mode == Mode::Competitive {
            let step = (1.5 - 1.2) * (dt_ms / 100.0);
            if self.t_current < self.t_target { self.t_current = (self.t_current + step).min(self.t_target); }
        } else { self.t_current = 0.5; }
        reason
    }

    pub fn sample(&mut self, latency_ms: f64, vram_used_mb: f64, motion_complexity: f64, queue_depth: usize) -> Decision {
        self.sample_v3(latency_ms, vram_used_mb, motion_complexity, queue_depth, &InputSignals::default(), 16.7, 0.0)
    }

    pub fn sample_v3(&mut self, latency_ms: f64, vram_used_mb: f64, motion_complexity: f64, queue_depth: usize, sig: &InputSignals, dt_ms: f64, now_ms: f64) -> Decision {
        let l = if latency_ms.is_finite() { latency_ms.max(0.0) } else { 0.0 };
        if self.samples == 0 { self.ema = l; } else { self.ema = 0.85*self.ema + 0.15*l; }
        self.window.push_back(l); if self.window.len() > 240 { self.window.pop_front(); }
        self.samples += 1;
        let p95 = self.p95();
        let vram_over = vram_used_mb > self.vram_budget_mb * 0.95;
        let queue_over = queue_depth > 2;
        let over = p95 > self.budget_ms;
        if l > self.budget_ms { self.consecutive_misses += 1; } else { self.consecutive_misses = 0; }
        let scene_spike = sig.scene_change_rate > 0.60 || (sig.scene_change_rate - self.last_scene_change).abs() > 0.35;
        self.last_scene_change = sig.scene_change_rate;
        self.update_thermal(sig, now_ms);
        let thermal_pressure = sig.gpu_temp_c >= 85.0 || self.thermal_trend_c_per_min > 6.0 || sig.gpu_power_w > 95.0;

        let mut reason = self.semantic_switch(sig, dt_ms).unwrap_or_else(|| "headroom held".to_string());
        let pressure = over || vram_over || queue_over || motion_complexity > 0.92 || scene_spike || thermal_pressure;

        if pressure {
            self.good_streak = 0;
            let hard = p95 > self.budget_ms * 1.8 || vram_used_mb > self.vram_budget_mb || queue_depth > 5
                || self.consecutive_misses >= 2 || (thermal_pressure && sig.gpu_temp_c >= 90.0);
            if hard {
                self.state = GovernorState::Bypass;
                reason = format!("hard overrun/thermal/misses p95={:.2}ms miss={} temp={:.0}C -> bypass", p95, self.consecutive_misses, sig.gpu_temp_c);
            } else {
                let step = if scene_spike || thermal_pressure { 0.08 } else { 0.05 };
                self.flow_scale = (self.flow_scale - step).max(0.25);
                self.state = match self.state { GovernorState::Full=>GovernorState::Reduced, GovernorState::Reduced=>GovernorState::Minimal, _=>GovernorState::Bypass };
                reason = format!("pressure p95={:.2}ms scene={:.2} therm_trend={:.1}C/min -> {:?}", p95, sig.scene_change_rate, self.thermal_trend_c_per_min, self.state);
            }
            self.cooldown = 6;
        } else if self.cooldown > 0 { self.cooldown -= 1; }
        else if p95 < self.budget_ms * 0.7 && vram_used_mb < self.vram_budget_mb * 0.8 && queue_depth <= 1 && !thermal_pressure {
            self.good_streak += 1;
            if self.good_streak > 20 {
                self.flow_scale = (self.flow_scale + 0.03).min(self.base_flow_scale);
                self.state = match self.state { GovernorState::Bypass=>GovernorState::Minimal, GovernorState::Minimal=>GovernorState::Reduced, GovernorState::Reduced=>GovernorState::Full, GovernorState::Full=>GovernorState::Full };
                self.good_streak = 0;
                reason = "sustained headroom -> upgrade".to_string();
            }
        } else { self.good_streak = 0; }

        self.flow_sum += self.flow_scale; self.flow_samples += 1;

        let mut run_synth = self.state != GovernorState::Bypass;
        if !run_synth {
            self.bypass_count += 1; self.bypass_frames += 1;
            if self.bypass_frames >= 90 {
                self.bypass_frames = 0; self.state = GovernorState::Minimal;
                self.flow_scale = (self.base_flow_scale * 0.4).max(0.25);
                self.good_streak = 0; run_synth = true; reason = "periodic re-probe -> minimal".to_string();
            }
        } else { self.bypass_frames = 0; }

        // Multiplier safety bounds
        let mut multiplier = match self.active_mode {
            Mode::Competitive => 2u32, // strict 2x ceiling
            Mode::Quality | Mode::Offline => 3u32, // adaptive 3x allowed
            Mode::Auto => 2u32,
        };
        let extreme_flick = sig.mouse_velocity > 2200.0 || sig.mouse_acceleration > 18000.0;
        if extreme_flick || self.consecutive_misses >= 2 { multiplier = 1; run_synth = false; self.state = GovernorState::Bypass; reason = format!("safety: extreme flick/misses -> 1x native ({})", reason); self.bypass_count += 1; }
        if self.active_mode == Mode::Competitive && multiplier > 2 { multiplier = 2; }

        let t_value = match self.active_mode { Mode::Competitive => self.t_current, _ => 0.5 };
        Decision { state: self.state, run_synth, run_detail: matches!(self.state, GovernorState::Full), flow_scale: self.flow_scale, multiplier, reason, p95_ms: p95, ema_ms: self.ema, active_mode: self.active_mode, t_value }
    }
}
