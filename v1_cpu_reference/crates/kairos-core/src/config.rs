//! Runtime configuration and operating-mode presets.

use serde::{Deserialize, Serialize};

use crate::config::Mode::*;

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub enum Mode {
    /// Extrapolation + late-latch reprojection + centre-weighted detail + zero queue.
    Competitive,
    /// Bidirectional interpolation + full-resolution confidence warping + detail fabric.
    Quality,
    /// Offline / cinema: quality path with an offline latency budget and audio mux.
    Offline,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub enum Synthesis {
    Interpolate,
    Extrapolate,
}

impl Mode {
    pub fn parse(s: &str) -> Mode {
        match s.to_ascii_lowercase().as_str() {
            "competitive" | "comp" | "latency" => Competitive,
            "quality" | "cinema" => Quality,
            "offline" => Offline,
            _ => Quality,
        }
    }

    pub fn as_str(&self) -> &'static str {
        match self {
            Competitive => "competitive",
            Quality => "quality",
            Offline => "offline",
        }
    }

    /// Hard input-to-photon tail budget for this mode.
    pub fn latency_budget_ms(&self) -> f64 {
        match self {
            Competitive => 4.2,
            Quality => 8.3,
            Offline => 33.3,
        }
    }

    /// Nominal display refresh this mode targets.
    pub fn target_hz(&self) -> f64 {
        match self {
            Competitive => 240.0,
            Quality => 120.0,
            Offline => 30.0,
        }
    }

    pub fn synthesis(&self) -> Synthesis {
        match self {
            Competitive => Synthesis::Extrapolate,
            Quality | Offline => Synthesis::Interpolate,
        }
    }
}

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct Config {
    pub width: usize,
    pub height: usize,
    pub mode: Mode,
    pub multiplier: u32,
    pub target_hz: f64,
    /// Fraction of native resolution at which dense flow is estimated.
    pub flow_scale: f64,
    /// Block-match search radius (in flow-resolution pixels).
    pub search_radius: i32,
    /// Block size for block matching (flow-resolution pixels).
    pub block: usize,
    /// Forward-backward consistency gate (below => advisory occlusion / fallback).
    pub confidence_gate: f64,
    /// Detail-refinement strength.
    pub detail_strength: f64,
    /// VRAM ceiling reserved for synthesis (MiB). Game keeps the remainder.
    pub vram_budget_mb: u32,
    pub seed: u64,
    /// Number of pairs to synthesize in a benchmark run.
    pub frames: usize,
}

impl Default for Config {
    fn default() -> Self {
        Self::for_mode(1280, 720, Quality)
    }
}

impl Config {
    pub fn for_mode(width: usize, height: usize, mode: Mode) -> Self {
        let (flow_scale, detail_strength, multiplier, search_radius) = match mode {
            Competitive => (0.35, 0.55, 2, 2),
            Quality => (0.5, 0.8, 2, 3),
            Offline => (0.5, 0.9, 2, 3),
        };
        Self {
            width,
            height,
            mode,
            multiplier,
            target_hz: mode.target_hz(),
            flow_scale,
            search_radius,
            block: 8,
            confidence_gate: 0.45,
            detail_strength,
            vram_budget_mb: 2560,
            seed: 0x4B41_4952_4F53,
            frames: 120,
        }
    }

    pub fn synthesis(&self) -> Synthesis {
        self.mode.synthesis()
    }

    pub fn budget_ms(&self) -> f64 {
        self.mode.latency_budget_ms()
    }

    /// Output frames per input frame (>= 1).
    pub fn generated_per_pair(&self) -> u32 {
        self.multiplier.max(1) - 1
    }

    pub fn resolution_label(&self) -> String {
        format!("{}x{}", self.width, self.height)
    }
}
