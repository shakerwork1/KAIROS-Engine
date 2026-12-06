//! Runtime configuration and operating-mode presets.

use serde::{Deserialize, Serialize};

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub enum Mode {
    /// Extrapolation + late-latch reprojection + centre-weighted detail + zero queue.
    Competitive,
    /// Bidirectional interpolation + full-resolution confidence warping + detail fabric.
    Quality,
    /// Offline / cinema: quality path with an offline latency budget and audio mux.
    Offline,
    /// Input-semantic auto switching (Quality <-> Competitive) with dwell/ramp guards.
    Auto,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub enum Synthesis {
    Interpolate,
    Extrapolate,
}

impl Mode {
    pub fn parse(s: &str) -> Mode {
        match s.to_ascii_lowercase().as_str() {
            "competitive" | "comp" | "latency" => Mode::Competitive,
            "quality" | "cinema" => Mode::Quality,
            "offline" => Mode::Offline,
            "auto" | "semantic" => Mode::Auto,
            _ => Mode::Quality,
        }
    }

    pub fn as_str(&self) -> &'static str {
        match self {
            Mode::Competitive => "competitive",
            Mode::Quality => "quality",
            Mode::Offline => "offline",
            Mode::Auto => "auto",
        }
    }

    /// Hard input-to-photon tail budget for this mode.
    pub fn latency_budget_ms(&self) -> f64 {
        match self {
            Mode::Competitive | Mode::Auto => 4.2,
            Mode::Quality => 8.3,
            Mode::Offline => 33.3,
        }
    }

    /// Nominal display refresh this mode targets.
    pub fn target_hz(&self) -> f64 {
        match self {
            Mode::Competitive | Mode::Auto => 240.0,
            Mode::Quality => 120.0,
            Mode::Offline => 30.0,
        }
    }

    pub fn synthesis(&self) -> Synthesis {
        match self {
            Mode::Competitive => Synthesis::Extrapolate,
            Mode::Quality | Mode::Offline | Mode::Auto => Synthesis::Interpolate,
        }
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub enum FlowProviderKind {
    /// Cross-vendor default: hierarchical block-matching WGSL path (FFX-inspired).
    FfxWgsl,
    /// High-speed tiled FP16/shared-memory WGSL path (NVIDIA/RTX optimized).
    TiledFp16,
}

impl FlowProviderKind {
    pub fn parse(s: &str) -> Self {
        match s.to_ascii_lowercase().as_str() {
            "tiled" | "tiled_fp16" | "nvidia" => Self::TiledFp16,
            _ => Self::FfxWgsl,
        }
    }
    pub fn as_str(&self) -> &'static str {
        match self {
            Self::FfxWgsl => "ffx_wgsl_hierarchical",
            Self::TiledFp16 => "tiled_fp16_shared_memory",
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
    pub flow_scale: f64,
    pub search_radius: i32,
    pub block: usize,
    pub confidence_gate: f64,
    pub detail_strength: f64,
    pub vram_budget_mb: u32,
    pub seed: u64,
    pub frames: usize,
    pub flow_provider: FlowProviderKind,
    pub overlay: bool,
    pub auto_mode: bool,
}

impl Default for Config {
    fn default() -> Self { Self::for_mode(1280, 720, Mode::Quality) }
}

impl Config {
    pub fn for_mode(width: usize, height: usize, mode: Mode) -> Self {
        let active = match mode { Mode::Auto => Mode::Quality, m => m };
        let (flow_scale, detail_strength, multiplier, search_radius) = match active {
            Mode::Competitive => (0.35, 0.55, 2, 2),
            Mode::Quality => (0.5, 0.8, 2, 3),
            Mode::Offline => (0.5, 0.9, 2, 3),
            Mode::Auto => (0.5, 0.8, 2, 3),
        };
        Self {
            width, height, mode, multiplier,
            target_hz: active.target_hz(),
            flow_scale, search_radius, block: 8, confidence_gate: 0.45,
            detail_strength, vram_budget_mb: 2560, seed: 0x4B41_4952_4F53, frames: 120,
            flow_provider: FlowProviderKind::FfxWgsl, overlay: false,
            auto_mode: matches!(mode, Mode::Auto),
        }
    }

    pub fn synthesis_for(&self, active: Mode) -> Synthesis {
        match active {
            Mode::Competitive => Synthesis::Extrapolate,
            Mode::Quality | Mode::Offline | Mode::Auto => Synthesis::Interpolate,
        }
    }

    pub fn synthesis(&self) -> Synthesis {
        self.synthesis_for(match self.mode { Mode::Auto => Mode::Quality, m => m })
    }

    pub fn budget_ms_for(&self, active: Mode) -> f64 {
        match active { Mode::Auto => 4.2, m => m.latency_budget_ms() }
    }

    pub fn budget_ms(&self) -> f64 {
        self.budget_ms_for(match self.mode { Mode::Auto => Mode::Quality, m => m })
    }

    pub fn generated_per_pair(&self) -> u32 { self.multiplier.max(1) - 1 }
    pub fn resolution_label(&self) -> String { format!("{}x{}", self.width, self.height) }
}
