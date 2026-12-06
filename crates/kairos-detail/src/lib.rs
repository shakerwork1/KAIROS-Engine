//! P3 — Detail Fabric
//!
//! Saliency- and motion-adaptive detail transfer. A single luma high-pass is
//! computed once and added back to all three channels ("detail transfer"), with
//! energy concentrated around the centre/crosshair ROI and suppressed in
//! fast-motion regions (motion/saliency-guided VRS). This is the portable CPU
//! reference for an FP16 compute-shader / distilled-ONNX refiner on the GPU path.

use kairos_core::Frame;
use rayon::prelude::*;

pub struct DetailFabric {
    pub strength: f64,
}

impl DetailFabric {
    pub fn new(strength: f64) -> Self {
        Self { strength }
    }

    /// Returns the refined frame and the mean saliency actually applied.
    pub fn refine(&self, frame: &Frame, motion_level: f64, enabled: bool) -> (Frame, f64) {
        if !enabled || self.strength <= 0.0 {
            return (frame.clone(), 0.0);
        }
        let w = frame.width;
        let h = frame.height;
        let motion = motion_level.clamp(0.0, 1.0);

        // Luma plane for the high-pass.
        let luma: Vec<f32> = frame
            .data
            .par_chunks_exact(3)
            .map(|p| 0.299 * p[0] as f32 + 0.587 * p[1] as f32 + 0.114 * p[2] as f32)
            .collect();

        // 5-tap box blur of luma (cross kernel).
        let mut blur = vec![0f32; w * h];
        blur.par_chunks_mut(w).enumerate().for_each(|(y, row)| {
            for x in 0..w {
                let c = luma[y * w + x];
                let up = if y > 0 { luma[(y - 1) * w + x] } else { c };
                let dn = if y + 1 < h { luma[(y + 1) * w + x] } else { c };
                let lf = if x > 0 { luma[y * w + x - 1] } else { c };
                let rt = if x + 1 < w { luma[y * w + x + 1] } else { c };
                row[x] = (4.0 * c + up + dn + lf + rt) / 8.0;
            }
        });

        // Separable centre saliency priors.
        let sigma2 = 2.0 * 0.35 * 0.35;
        let gx: Vec<f64> = (0..w)
            .map(|x| {
                let dx = x as f64 / w as f64 - 0.5;
                (-(dx * dx) / sigma2).exp()
            })
            .collect();
        let gy: Vec<f64> = (0..h)
            .map(|y| {
                let dy = y as f64 / h as f64 - 0.5;
                (-(dy * dy) / sigma2).exp()
            })
            .collect();

        let mut out = frame.data.clone();
        let strength = self.strength;

        let row_sal: Vec<f64> = out
            .par_chunks_mut(w * 3)
            .enumerate()
            .map(|(y, row)| {
                let gyv = gy[y];
                let mut ssum = 0f64;
                let base = y * w;
                for x in 0..w {
                    let center = gx[x] * gyv;
                    ssum += center;
                    let sal = (0.45 + 0.55 * center) * (1.0 - 0.6 * motion);
                    let k = (strength * sal * 1.4).clamp(0.0, 1.5) as f32;
                    let hp = luma[base + x] - blur[base + x];
                    let boost = k * hp;
                    let i = x * 3;
                    row[i] = (row[i] as f32 + boost).clamp(0.0, 255.0) as u8;
                    row[i + 1] = (row[i + 1] as f32 + boost).clamp(0.0, 255.0) as u8;
                    row[i + 2] = (row[i + 2] as f32 + boost).clamp(0.0, 255.0) as u8;
                }
                ssum / w.max(1) as f64
            })
            .collect();

        let mean_center = row_sal.iter().sum::<f64>() / row_sal.len().max(1) as f64;
        let mean_sal = (0.45 + 0.55 * mean_center) * (1.0 - 0.6 * motion);

        let mut refined = frame.clone();
        refined.data = out;
        (refined, mean_sal)
    }
}
