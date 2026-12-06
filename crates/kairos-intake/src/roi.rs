//! Downscaled change-detection masks and centre-weighted ROI extraction.

use kairos_core::{Frame, FrameOrigin};

#[derive(Clone, Debug)]
pub struct ChangeMask {
    pub w: usize,
    pub h: usize,
    /// 1 = cell changed, 0 = static.
    pub cells: Vec<u8>,
    /// Fraction of changed cells.
    pub changed_frac: f64,
    /// Inclusive bounding box (x0, y0, x1, y1) of changed cells in cell units.
    pub bbox: (usize, usize, usize, usize),
    /// Intensity-weighted centroid in normalised [0,1] coordinates.
    pub centroid: (f64, f64),
}

#[derive(Clone, Copy, Debug)]
pub struct Roi {
    pub x: usize,
    pub y: usize,
    pub w: usize,
    pub h: usize,
}

/// Compute a change mask at grid resolution `gw x gh`. Each cell is sampled on a
/// 4-pixel stride so cost scales with the grid, not the frame.
pub fn change_mask(a: &Frame, b: &Frame, gw: usize, gh: usize, threshold: f64) -> ChangeMask {
    assert_eq!((a.width, a.height), (b.width, b.height), "dimension mismatch");
    let gw = gw.max(1);
    let gh = gh.max(1);
    let mut cells = vec![0u8; gw * gh];
    let mut changed = 0usize;
    let mut sx = 0f64;
    let mut sy = 0f64;
    let mut sw = 0f64;
    let mut x0 = gw;
    let mut y0 = gh;
    let mut x1 = 0usize;
    let mut y1 = 0usize;
    let stride = 4usize;

    for cy in 0..gh {
        for cx in 0..gw {
            let px0 = cx * a.width / gw;
            let px1 = ((cx + 1) * a.width / gw).max(px0 + 1).min(a.width);
            let py0 = cy * a.height / gh;
            let py1 = ((cy + 1) * a.height / gh).max(py0 + 1).min(a.height);
            let mut sum = 0f64;
            let mut n = 0u32;
            let mut y = py0;
            while y < py1 {
                let mut x = px0;
                while x < px1 {
                    let i = (y * a.width + x) * 3;
                    let d = (a.data[i] as f64 - b.data[i] as f64).abs()
                        + (a.data[i + 1] as f64 - b.data[i + 1] as f64).abs()
                        + (a.data[i + 2] as f64 - b.data[i + 2] as f64).abs();
                    sum += d / 3.0;
                    n += 1;
                    x += stride;
                }
                y += stride;
            }
            let mean = if n > 0 { sum / n as f64 } else { 0.0 };
            if mean > threshold {
                cells[cy * gw + cx] = 1;
                changed += 1;
                x0 = x0.min(cx);
                y0 = y0.min(cy);
                x1 = x1.max(cx);
                y1 = y1.max(cy);
                let weight = mean;
                sx += (cx as f64 + 0.5) * weight;
                sy += (cy as f64 + 0.5) * weight;
                sw += weight;
            }
        }
    }

    let changed_frac = changed as f64 / (gw * gh) as f64;
    let centroid = if sw > 1e-9 {
        (sx / sw / gw as f64, sy / sw / gh as f64)
    } else {
        (0.5, 0.5)
    };
    if changed == 0 {
        x0 = 0;
        y0 = 0;
        x1 = gw.saturating_sub(1);
        y1 = gh.saturating_sub(1);
    }

    ChangeMask {
        w: gw,
        h: gh,
        cells,
        changed_frac,
        bbox: (x0, y0, x1, y1),
        centroid,
    }
}

/// Centre-biased ROI used for centre-weighted (crosshair) synthesis.
pub fn center_weighted_roi(width: usize, height: usize, frac: f64) -> Roi {
    let frac = frac.clamp(0.1, 1.0);
    let w = ((width as f64 * frac) as usize).max(1);
    let h = ((height as f64 * frac) as usize).max(1);
    let x = (width - w) / 2;
    let y = (height - h) / 2;
    Roi { x, y, w, h }
}

/// A trivially "captured" frame used by fully synthetic live loops.
pub fn retag(mut f: Frame, origin: FrameOrigin, index: u64) -> Frame {
    f.origin = origin;
    f.index = index;
    f
}
