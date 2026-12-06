//! Reference quality metrics: PSNR, SSIM, and mean absolute difference.
//! All metrics operate on RGB8 frames and the BT.601 luma plane for SSIM.

use rayon::prelude::*;

use crate::frame::Frame;

/// Mean squared error over all RGB channels.
pub fn mse(a: &Frame, b: &Frame) -> f64 {
    assert_eq!((a.width, a.height), (b.width, b.height), "dimension mismatch");
    let mut sum = 0f64;
    for (x, y) in a.data.iter().zip(b.data.iter()) {
        let d = *x as f64 - *y as f64;
        sum += d * d;
    }
    sum / a.data.len() as f64
}

/// Peak signal-to-noise ratio in dB (peak = 255). Identical frames return 99 dB.
pub fn psnr(a: &Frame, b: &Frame) -> f64 {
    let m = mse(a, b);
    if m <= 1e-12 {
        99.0
    } else {
        10.0 * (255.0 * 255.0 / m).log10()
    }
}

/// Mean absolute difference per channel, in [0, 255].
pub fn mean_abs_diff(a: &Frame, b: &Frame) -> f64 {
    let mut sum = 0f64;
    for (x, y) in a.data.iter().zip(b.data.iter()) {
        sum += (*x as f64 - *y as f64).abs();
    }
    sum / a.data.len() as f64
}

/// Structural similarity on the luma plane, mean over 8x8 windows.
pub fn ssim(a: &Frame, b: &Frame) -> f64 {
    let la = a.to_luma();
    let lb = b.to_luma();
    ssim_luma(&la, &lb, a.width, a.height)
}

pub fn ssim_luma(a: &[f32], b: &[f32], w: usize, h: usize) -> f64 {
    const C1: f64 = 6.5025; // (0.01 * 255)^2
    const C2: f64 = 58.5225; // (0.03 * 255)^2
    const WIN: usize = 8;
    if w == 0 || h == 0 {
        return 1.0;
    }
    let bx = (w + WIN - 1) / WIN;
    let by = (h + WIN - 1) / WIN;

    let row_scores: Vec<f64> = (0..by)
        .into_par_iter()
        .map(|byi| {
            let mut acc = 0f64;
            let mut count = 0u32;
            for bxi in 0..bx {
                let x0 = bxi * WIN;
                let y0 = byi * WIN;
                let x1 = (x0 + WIN).min(w);
                let y1 = (y0 + WIN).min(h);
                let n = ((x1 - x0) * (y1 - y0)) as f64;
                if n < 4.0 {
                    continue;
                }
                let mut sa = 0f64;
                let mut sb = 0f64;
                let mut saa = 0f64;
                let mut sbb = 0f64;
                let mut sab = 0f64;
                for y in y0..y1 {
                    for x in x0..x1 {
                        let va = a[y * w + x] as f64;
                        let vb = b[y * w + x] as f64;
                        sa += va;
                        sb += vb;
                        saa += va * va;
                        sbb += vb * vb;
                        sab += va * vb;
                    }
                }
                let ma = sa / n;
                let mb = sb / n;
                let va = (saa / n - ma * ma).max(0.0);
                let vb = (sbb / n - mb * mb).max(0.0);
                let cov = sab / n - ma * mb;
                let s = ((2.0 * ma * mb + C1) * (2.0 * cov + C2))
                    / ((ma * ma + mb * mb + C1) * (va + vb + C2));
                acc += s;
                count += 1;
            }
            if count > 0 {
                acc / count as f64
            } else {
                1.0
            }
        })
        .collect();

    row_scores.iter().sum::<f64>() / row_scores.len().max(1) as f64
}

/// Round to a fixed number of decimals for stable JSON serialization.
pub fn round(v: f64, decimals: u32) -> f64 {
    if !v.is_finite() {
        return 0.0;
    }
    let f = 10f64.powi(decimals as i32);
    (v * f).round() / f
}
