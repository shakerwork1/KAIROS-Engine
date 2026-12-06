//! P0 — Signal Intake
//!
//! Zero-copy on the GPU path is *designed* around DXGI Desktop Duplication /
//! `Windows.Graphics.Capture` handing `ID3D11Texture2D` / `ID3D12Resource`
//! directly to compute. This reference crate provides (a) a deterministic
//! continuous-time synthetic source for reproducible benchmarking and (b) a
//! safe, user-mode GDI screen grab for live validation.

pub mod capture;
pub mod roi;

pub use capture::ScreenGrabber;
pub use roi::{change_mask, center_weighted_roi, ChangeMask, Roi};

use kairos_core::{Frame, SyntheticScene};

/// A reproducible frame source backed by the analytic scene.
pub struct SyntheticSource {
    pub scene: SyntheticScene,
    pub index: u64,
}

impl SyntheticSource {
    pub fn new(width: usize, height: usize, seed: u64) -> Self {
        Self {
            scene: SyntheticScene::new(width, height, seed),
            index: 0,
        }
    }

    pub fn frame_at(&mut self, t: f64) -> Frame {
        let mut f = self.scene.render(t);
        f.index = self.index;
        self.index += 1;
        f
    }
}
