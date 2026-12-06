//! Deterministic, continuous-time synthetic scene.
//!
//! Because `render(t)` is an analytic function of continuous time, the benchmark
//! can compute *ground truth* at any fractional time and therefore measure true
//! interpolation / extrapolation error (PSNR, SSIM) rather than proxy metrics.

use rayon::prelude::*;

use crate::frame::{Frame, FrameOrigin};
use crate::timing::now_qpc;

pub struct SyntheticScene {
    pub width: usize,
    pub height: usize,
    pub seed: u64,
}

#[inline]
fn frac(x: f64) -> f64 {
    x - x.floor()
}

#[inline]
fn blend(data: &mut [u8], i: usize, c: (f64, f64, f64), a: f64) {
    data[i] = (data[i] as f64 * (1.0 - a) + c.0 * a).clamp(0.0, 255.0) as u8;
    data[i + 1] = (data[i + 1] as f64 * (1.0 - a) + c.1 * a).clamp(0.0, 255.0) as u8;
    data[i + 2] = (data[i + 2] as f64 * (1.0 - a) + c.2 * a).clamp(0.0, 255.0) as u8;
}

fn draw_circle(
    data: &mut [u8],
    w: usize,
    h: usize,
    cx: f64,
    cy: f64,
    r: f64,
    color: (f64, f64, f64),
    opacity: f64,
) {
    let cxp = cx * w as f64;
    let cyp = cy * h as f64;
    let rp = r * w as f64;
    let x0 = (cxp - rp - 2.0).floor().max(0.0) as usize;
    let x1 = (cxp + rp + 2.0).ceil().min(w as f64) as usize;
    let y0 = (cyp - rp - 2.0).floor().max(0.0) as usize;
    let y1 = (cyp + rp + 2.0).ceil().min(h as f64) as usize;
    for y in y0..y1 {
        for x in x0..x1 {
            let dx = x as f64 - cxp;
            let dy = y as f64 - cyp;
            let d = (dx * dx + dy * dy).sqrt();
            let a = ((rp + 1.0 - d) / 2.0).clamp(0.0, 1.0) * opacity;
            if a > 0.001 {
                blend(data, (y * w + x) * 3, color, a);
            }
        }
    }
}

fn dist_to_segment(px: f64, py: f64, ax: f64, ay: f64, bx: f64, by: f64) -> f64 {
    let vx = bx - ax;
    let vy = by - ay;
    let wx = px - ax;
    let wy = py - ay;
    let len2 = vx * vx + vy * vy;
    let t = if len2 > 1e-9 {
        ((wx * vx + wy * vy) / len2).clamp(0.0, 1.0)
    } else {
        0.0
    };
    let dx = px - (ax + t * vx);
    let dy = py - (ay + t * vy);
    (dx * dx + dy * dy).sqrt()
}

fn draw_bar(
    data: &mut [u8],
    w: usize,
    h: usize,
    cx: f64,
    cy: f64,
    angle: f64,
    half_len: f64,
    half_thk: f64,
    color: (f64, f64, f64),
) {
    let cxp = cx * w as f64;
    let cyp = cy * h as f64;
    let hl = half_len * w as f64;
    let ht = half_thk * w as f64;
    let (s, c) = angle.sin_cos();
    let ax = cxp - hl * c;
    let ay = cyp - hl * s;
    let bx = cxp + hl * c;
    let by = cyp + hl * s;
    let x0 = (cxp - hl - ht - 2.0).floor().max(0.0) as usize;
    let x1 = (cxp + hl + ht + 2.0).ceil().min(w as f64) as usize;
    let y0 = (cyp - hl - ht - 2.0).floor().max(0.0) as usize;
    let y1 = (cyp + hl + ht + 2.0).ceil().min(h as f64) as usize;
    for y in y0..y1 {
        for x in x0..x1 {
            let d = dist_to_segment(x as f64, y as f64, ax, ay, bx, by);
            let a = ((ht + 1.0 - d) / 2.0).clamp(0.0, 1.0);
            if a > 0.001 {
                blend(data, (y * w + x) * 3, color, a * 0.95);
            }
        }
    }
}

fn draw_rect(
    data: &mut [u8],
    w: usize,
    h: usize,
    cx: f64,
    cy: f64,
    halfw: f64,
    halfh: f64,
    color: (f64, f64, f64),
    opacity: f64,
) {
    let cxp = cx * w as f64;
    let cyp = cy * h as f64;
    let hw = (halfw * w as f64).max(1.0);
    let hh = (halfh * h as f64).max(1.0);
    let x0 = (cxp - hw - 1.0).floor().max(0.0) as usize;
    let x1 = (cxp + hw + 1.0).ceil().min(w as f64) as usize;
    let y0 = (cyp - hh - 1.0).floor().max(0.0) as usize;
    let y1 = (cyp + hh + 1.0).ceil().min(h as f64) as usize;
    for y in y0..y1 {
        for x in x0..x1 {
            let dx = (x as f64 - cxp).abs();
            let dy = (y as f64 - cyp).abs();
            let ax = ((hw + 1.0 - dx) / 2.0).clamp(0.0, 1.0);
            let ay = ((hh + 1.0 - dy) / 2.0).clamp(0.0, 1.0);
            let a = ax.min(ay) * opacity;
            if a > 0.001 {
                blend(data, (y * w + x) * 3, color, a);
            }
        }
    }
}

impl SyntheticScene {
    pub fn new(width: usize, height: usize, seed: u64) -> Self {
        Self {
            width,
            height,
            seed,
        }
    }

    fn background(&self, fx: f64, fy: f64, t: f64) -> (f64, f64, f64) {
        let phase = (self.seed as f64 * 0.000_001).fract();
        let s1 = (fx * 6.2831853 * 3.0 + t * 1.1 + phase).sin() * 0.5 + 0.5;
        let s2 = (fy * 6.2831853 * 4.0 - t * 0.7).sin() * 0.5 + 0.5;
        let s3 = ((fx + fy) * 6.2831853 * 2.0 + frac(t * 0.11) * 6.2831853).sin() * 0.5 + 0.5;
        let v = 0.35 * s1 * s2 + 0.25 * s3 + 0.08;
        let r = 12.0 + 30.0 * v + 10.0 * fy;
        let g = 18.0 + 58.0 * v + 8.0 * fx;
        let b = 34.0 + 95.0 * v + 18.0 * (1.0 - fy);
        let dx = fx - 0.5;
        let dy = fy - 0.5;
        let vig = (1.0 - 0.55 * (dx * dx + dy * dy)).clamp(0.25, 1.0);
        (r * vig, g * vig, b * vig)
    }

    /// Render the scene at continuous time `t` (seconds).
    pub fn render(&self, t: f64) -> Frame {
        let w = self.width;
        let h = self.height;
        let mut data = vec![0u8; w * h * 3];

        data.par_chunks_mut(w * 3).enumerate().for_each(|(y, row)| {
            let fy = y as f64 / h.max(1) as f64;
            for x in 0..w {
                let fx = x as f64 / w.max(1) as f64;
                let (r, g, b) = self.background(fx, fy, t);
                let i = x * 3;
                row[i] = r.clamp(0.0, 255.0) as u8;
                row[i + 1] = g.clamp(0.0, 255.0) as u8;
                row[i + 2] = b.clamp(0.0, 255.0) as u8;
            }
        });

        // Foreground objects with continuous, sub-pixel motion.
        let c1x = 0.18 + 0.62 * frac(t * 0.22);
        let c1y = 0.30 + 0.12 * (t * 1.4).sin();
        draw_circle(&mut data, w, h, c1x, c1y, 0.105, (255.0, 140.0, 60.0), 1.0);

        let c2x = 0.82 - 0.55 * frac(t * 0.17 + 0.3);
        let c2y = 0.68 + 0.10 * (t * 1.1).cos();
        draw_circle(&mut data, w, h, c2x, c2y, 0.080, (70.0, 210.0, 230.0), 1.0);

        let sqx = 0.5 + 0.34 * (t * 0.9).sin();
        let sqy = 0.22 + 0.30 * frac(t * 0.38 + 0.15);
        draw_rect(
            &mut data,
            w,
            h,
            sqx,
            sqy,
            0.055 * h as f64 / w as f64 * (w as f64 / h as f64),
            0.055,
            (235.0, 235.0, 245.0),
            1.0,
        );

        draw_bar(
            &mut data,
            w,
            h,
            0.5,
            0.5,
            t * 0.75,
            0.22,
            0.012,
            (200.0, 120.0, 255.0),
        );

        let c3x = 0.5 + 0.25 * (t * 1.7).cos();
        let c3y = 0.5 + 0.25 * (t * 1.7).sin();
        draw_circle(&mut data, w, h, c3x, c3y, 0.040, (120.0, 255.0, 140.0), 1.0);

        // Static HUD crosshair: a fixed high-saliency ROI independent of motion.
        let thick_x = 0.0025;
        let thick_y = (0.0025 * w as f64 / h as f64).min(0.02);
        draw_rect(&mut data, w, h, 0.5, 0.5, 0.030, thick_y, (90.0, 255.0, 120.0), 0.9);
        draw_rect(&mut data, w, h, 0.5, 0.5, thick_x, 0.030 * w as f64 / h as f64, (90.0, 255.0, 120.0), 0.9);

        Frame::new(w, h, data, FrameOrigin::Native, 0, now_qpc())
    }
}
