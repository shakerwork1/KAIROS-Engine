//! Frame container. RGB8 images are the canonical CPU representation used by the
//! reference pipeline; GPU planes (ID3D11Texture2D / ID3D12Resource / wgpu
//! textures) are handed to this type only for the reference measurement path.

use serde::{Deserialize, Serialize};

use crate::timing::now_qpc;

/// Provenance of every presented frame. Synthesized frames are *never*
/// misrepresented as native simulation ticks.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub enum FrameOrigin {
    Native,
    Interpolated,
    Extrapolated,
    Duplicated,
}

impl FrameOrigin {
    pub fn as_str(&self) -> &'static str {
        match self {
            FrameOrigin::Native => "native",
            FrameOrigin::Interpolated => "interpolated",
            FrameOrigin::Extrapolated => "extrapolated",
            FrameOrigin::Duplicated => "duplicated",
        }
    }
}

/// A single RGB8 frame plus provenance and high-precision capture timestamp.
#[derive(Clone, Debug)]
pub struct Frame {
    pub width: usize,
    pub height: usize,
    /// Packed RGB8, length == width * height * 3.
    pub data: Vec<u8>,
    pub origin: FrameOrigin,
    pub index: u64,
    pub qpc: i64,
}

impl Frame {
    pub fn new(
        width: usize,
        height: usize,
        data: Vec<u8>,
        origin: FrameOrigin,
        index: u64,
        qpc: i64,
    ) -> Self {
        assert_eq!(data.len(), width * height * 3, "frame buffer size mismatch");
        Self {
            width,
            height,
            data,
            origin,
            index,
            qpc,
        }
    }

    pub fn black(width: usize, height: usize) -> Self {
        Self {
            width,
            height,
            data: vec![0u8; width * height * 3],
            origin: FrameOrigin::Native,
            index: 0,
            qpc: now_qpc(),
        }
    }

    #[inline]
    pub fn pixels(&self) -> usize {
        self.width * self.height
    }

    /// ITU-R BT.601 luma in [0, 255], used by the motion estimator.
    pub fn to_luma(&self) -> Vec<f32> {
        let mut out = vec![0f32; self.pixels()];
        for (i, px) in self.data.chunks_exact(3).enumerate() {
            out[i] = 0.299 * px[0] as f32 + 0.587 * px[1] as f32 + 0.114 * px[2] as f32;
        }
        out
    }

    /// Bilinearly sample an RGB triplet. Coordinates outside the frame are clamped.
    #[inline]
    pub fn sample_bilinear(&self, x: f32, y: f32) -> [f32; 3] {
        let w = self.width;
        let h = self.height;
        let x = x.max(0.0).min((w - 1) as f32);
        let y = y.max(0.0).min((h - 1) as f32);
        let x0 = x.floor() as usize;
        let y0 = y.floor() as usize;
        let x1 = (x0 + 1).min(w - 1);
        let y1 = (y0 + 1).min(h - 1);
        let fx = x - x0 as f32;
        let fy = y - y0 as f32;

        let p00 = (y0 * w + x0) * 3;
        let p10 = (y0 * w + x1) * 3;
        let p01 = (y1 * w + x0) * 3;
        let p11 = (y1 * w + x1) * 3;
        let d = &self.data;

        let mut out = [0f32; 3];
        for c in 0..3 {
            let top = d[p00 + c] as f32 * (1.0 - fx) + d[p10 + c] as f32 * fx;
            let bot = d[p01 + c] as f32 * (1.0 - fx) + d[p11 + c] as f32 * fx;
            out[c] = top * (1.0 - fy) + bot * fy;
        }
        out
    }

    /// Bilinearly sample the luma plane directly from an existing luma buffer.
    #[inline]
    pub fn sample_luma_bilinear(luma: &[f32], w: usize, h: usize, x: f32, y: f32) -> f32 {
        let x = x.max(0.0).min((w - 1) as f32);
        let y = y.max(0.0).min((h - 1) as f32);
        let x0 = x.floor() as usize;
        let y0 = y.floor() as usize;
        let x1 = (x0 + 1).min(w - 1);
        let y1 = (y0 + 1).min(h - 1);
        let fx = x - x0 as f32;
        let fy = y - y0 as f32;
        let top = luma[y0 * w + x0] * (1.0 - fx) + luma[y0 * w + x1] * fx;
        let bot = luma[y1 * w + x0] * (1.0 - fx) + luma[y1 * w + x1] * fx;
        top * (1.0 - fy) + bot * fy
    }

    /// Write a binary PPM (handy for offline inspection of synthesized frames).
    pub fn write_ppm(&self, path: &std::path::Path) -> std::io::Result<()> {
        use std::io::Write;
        let mut f = std::fs::File::create(path)?;
        write!(f, "P6\n{} {}\n255\n", self.width, self.height)?;
        f.write_all(&self.data)?;
        Ok(())
    }
}
