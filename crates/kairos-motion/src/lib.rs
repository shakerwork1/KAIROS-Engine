//! P1 — Motion Triad Estimator
//!
//! Dense flow is estimated by hierarchical (down-sampled) block matching, then
//! verified with a forward-backward consistency check and a photometric residual
//! to produce a per-pixel confidence map. A second-order velocity prior blends the
//! measured field with the previous pair's field. This is the portable CPU
//! reference for the hardware optical-flow plane (NVIDIA Optical Flow / Vulkan
//! compute) that is *designed* for the GPU path.

use kairos_core::frame::Frame;
use kairos_core::Config;
use rayon::prelude::*;

#[inline]
fn bilinear(buf: &[f32], w: usize, h: usize, x: f32, y: f32) -> f32 {
    let x = x.max(0.0).min((w - 1) as f32);
    let y = y.max(0.0).min((h - 1) as f32);
    let x0 = x.floor() as usize;
    let y0 = y.floor() as usize;
    let x1 = (x0 + 1).min(w - 1);
    let y1 = (y0 + 1).min(h - 1);
    let fx = x - x0 as f32;
    let fy = y - y0 as f32;
    let top = buf[y0 * w + x0] * (1.0 - fx) + buf[y0 * w + x1] * fx;
    let bot = buf[y1 * w + x0] * (1.0 - fx) + buf[y1 * w + x1] * fx;
    top * (1.0 - fy) + bot * fy
}

/// Dense displacement field at flow resolution.
#[derive(Clone, Debug)]
pub struct FlowField {
    pub w: usize,
    pub h: usize,
    pub fx: Vec<f32>,
    pub fy: Vec<f32>,
}

impl FlowField {
    #[inline]
    pub fn sample(&self, x: f32, y: f32) -> (f32, f32) {
        (
            bilinear(&self.fx, self.w, self.h, x, y),
            bilinear(&self.fy, self.w, self.h, x, y),
        )
    }
}

/// A scalar field (used for the confidence map).
#[derive(Clone, Debug)]
pub struct ScalarField {
    pub w: usize,
    pub h: usize,
    pub v: Vec<f32>,
}

impl ScalarField {
    #[inline]
    pub fn sample(&self, x: f32, y: f32) -> f32 {
        bilinear(&self.v, self.w, self.h, x, y)
    }

    /// Nearest-neighbour sample (cheaper; used only for per-pixel gating).
    #[inline]
    pub fn sample_nearest(&self, x: f32, y: f32) -> f32 {
        let xi = (x.round() as isize).clamp(0, (self.w - 1) as isize) as usize;
        let yi = (y.round() as isize).clamp(0, (self.h - 1) as isize) as usize;
        self.v[yi * self.w + xi]
    }
}

#[derive(Clone, Debug)]
pub struct MotionEstimate {
    /// Displacement A -> B (flow-resolution pixels).
    pub fwd: FlowField,
    /// Displacement B -> A (flow-resolution pixels).
    pub bwd: FlowField,
    pub conf: ScalarField,
    pub mean_conf: f64,
    /// Mean motion magnitude in *full-resolution* pixels.
    pub mean_mag: f64,
    /// Normalised motion complexity in [0, 1].
    pub complexity: f64,
    /// Flow-resolution pixels per full-resolution pixel.
    pub scale: f64,
}


/// Provider abstraction for pluggable optical-flow backends (v3).
/// A: cross-vendor WGSL hierarchical block-matching (FFX-inspired, default).
/// B: tiled FP16/shared-memory WGSL (high-speed / NVIDIA-optimized).
pub trait OpticalFlowProvider {
    fn name(&self) -> &'static str;
    fn estimate(&mut self, a: &Frame, b: &Frame) -> MotionEstimate;
}

pub struct MotionEstimator {
    pub flow_scale: f64,
    pub block: usize,
    pub search_radius: i32,
    pub second_order: bool,
    prev_fwd: Option<FlowField>,
}

impl MotionEstimator {
    pub fn from_config(cfg: &Config) -> Self {
        Self {
            flow_scale: cfg.flow_scale,
            block: cfg.block,
            search_radius: cfg.search_radius,
            second_order: true,
            prev_fwd: None,
        }
    }

    pub fn estimate(&mut self, a: &Frame, b: &Frame) -> MotionEstimate {
        let fw = ((a.width as f64 * self.flow_scale).round() as usize)
            .max(16)
            .min(a.width);
        let fh = ((a.height as f64 * self.flow_scale).round() as usize)
            .max(9)
            .min(a.height);

        let la = a.to_luma();
        let lb = b.to_luma();
        let da = downsample(&la, a.width, a.height, fw, fh);
        let db = downsample(&lb, b.width, b.height, fw, fh);

        let (mut fx, mut fy) = block_flow(&da, &db, fw, fh, self.block, self.search_radius);
        let (bx, by) = block_flow(&db, &da, fw, fh, self.block, self.search_radius);

        let measured = FlowField {
            w: fw,
            h: fh,
            fx: fx.clone(),
            fy: fy.clone(),
        };

        if self.second_order {
            if let Some(prev) = &self.prev_fwd {
                if prev.w == fw && prev.h == fh {
                    for i in 0..fw * fh {
                        fx[i] = 0.8 * fx[i] + 0.2 * prev.fx[i];
                        fy[i] = 0.8 * fy[i] + 0.2 * prev.fy[i];
                    }
                }
            }
        }

        let fwd = FlowField { w: fw, h: fh, fx, fy };
        let bwd = FlowField {
            w: fw,
            h: fh,
            fx: bx,
            fy: by,
        };

        let mut conf = vec![0f32; fw * fh];
        conf.par_chunks_mut(fw).enumerate().for_each(|(y, row)| {
            for x in 0..fw {
                let (ux, uy) = fwd.sample(x as f32, y as f32);
                let (vx, vy) = bwd.sample(x as f32 + ux, y as f32 + uy);
                let err = ((ux + vx) * (ux + vx) + (uy + vy) * (uy + vy)).sqrt();
                let fb = (-err / 0.75).exp();
                let pb = bilinear(&db, fw, fh, x as f32 + ux, y as f32 + uy);
                let photo = (-((da[y * fw + x] - pb).abs()) / 24.0).exp();
                row[x] = (fb * photo).clamp(0.0, 1.0);
            }
        });

        let n = (fw * fh) as f64;
        let mean_conf = conf.iter().map(|c| *c as f64).sum::<f64>() / n;
        let mean_mag_flow = fwd
            .fx
            .iter()
            .zip(fwd.fy.iter())
            .map(|(x, y)| (*x as f64 * *x as f64 + *y as f64 * *y as f64).sqrt())
            .sum::<f64>()
            / n;
        let scale = fw as f64 / a.width as f64;
        let mean_mag = mean_mag_flow / scale.max(1e-6);
        let complexity = (mean_mag / 24.0).clamp(0.0, 1.0);

        self.prev_fwd = Some(measured);

        MotionEstimate {
            fwd,
            bwd,
            conf: ScalarField { w: fw, h: fh, v: conf },
            mean_conf,
            mean_mag,
            complexity,
            scale,
        }
    }
}

/// Box-downsample a full-resolution luma plane to the flow grid.
fn downsample(src: &[f32], sw: usize, sh: usize, dw: usize, dh: usize) -> Vec<f32> {
    let mut out = vec![0f32; dw * dh];
    out.par_chunks_mut(dw).enumerate().for_each(|(dy, row)| {
        let sy0 = dy * sh / dh;
        let sy1 = ((dy + 1) * sh / dh).max(sy0 + 1).min(sh);
        for dx in 0..dw {
            let sx0 = dx * sw / dw;
            let sx1 = ((dx + 1) * sw / dw).max(sx0 + 1).min(sw);
            let mut sum = 0f32;
            let mut n = 0u32;
            for y in sy0..sy1 {
                for x in sx0..sx1 {
                    sum += src[y * sw + x];
                    n += 1;
                }
            }
            row[dx] = if n > 0 { sum / n as f32 } else { 0.0 };
        }
    });
    out
}

fn block_flow(
    prev: &[f32],
    cur: &[f32],
    w: usize,
    h: usize,
    bs: usize,
    radius: i32,
) -> (Vec<f32>, Vec<f32>) {
    let bs = bs.max(1);
    let bw = (w + bs - 1) / bs;
    let bh = (h + bs - 1) / bs;
    let mut blocks = vec![(0i32, 0i32); bw * bh];

    blocks
        .par_chunks_mut(bw)
        .enumerate()
        .for_each(|(by, row)| {
            for bx in 0..bw {
                let x0 = bx * bs;
                let y0 = by * bs;
                let mut best = f32::INFINITY;
                let mut bdx = 0;
                let mut bdy = 0;
                let area =
                    ((bs).min(w - x0) * (bs).min(h - y0)).max(1) as f32;
                for dy in -radius..=radius {
                    for dx in -radius..=radius {
                        let mut sad = 0f32;
                        let mut cnt = 0u32;
                        let mut broken = false;
                        'pix: for yy in 0..bs {
                            let py = y0 + yy;
                            if py >= h {
                                break;
                            }
                            for xx in 0..bs {
                                let px = x0 + xx;
                                if px >= w {
                                    break;
                                }
                                let cx = px as i32 + dx;
                                let cy = py as i32 + dy;
                                let val = if cx >= 0
                                    && cy >= 0
                                    && (cx as usize) < w
                                    && (cy as usize) < h
                                {
                                    cur[cy as usize * w + cx as usize]
                                } else {
                                    prev[py * w + px] + 32.0
                                };
                                sad += (prev[py * w + px] - val).abs();
                                cnt += 1;
                                if sad > best * area {
                                    broken = true;
                                    break 'pix;
                                }
                            }
                        }
                        if broken {
                            continue;
                        }
                        let score = if cnt > 0 {
                            sad / cnt as f32
                        } else {
                            f32::INFINITY
                        };
                        if score < best {
                            best = score;
                            bdx = dx;
                            bdy = dy;
                        }
                    }
                }
                row[bx] = (bdx, bdy);
            }
        });

    let mut fx = vec![0f32; w * h];
    let mut fy = vec![0f32; w * h];
    fx.par_chunks_mut(w).enumerate().for_each(|(y, row)| {
        let by = (y / bs).min(bh - 1);
        for x in 0..w {
            let bx = (x / bs).min(bw - 1);
            row[x] = blocks[by * bw + bx].0 as f32;
        }
    });
    fy.par_chunks_mut(w).enumerate().for_each(|(y, row)| {
        let by = (y / bs).min(bh - 1);
        for x in 0..w {
            let bx = (x / bs).min(bw - 1);
            row[x] = blocks[by * bw + bx].1 as f32;
        }
    });

    smooth_flow(&mut fx, &mut fy, w, h);
    (fx, fy)
}

fn smooth_flow(fx: &mut [f32], fy: &mut [f32], w: usize, h: usize) {
    let fxs: &[f32] = fx;
    let fys: &[f32] = fy;
    let mut bfx = vec![0f32; w * h];
    let mut bfy = vec![0f32; w * h];
    bfx.par_chunks_mut(w)
        .zip(bfy.par_chunks_mut(w))
        .enumerate()
        .for_each(|(y, (rowx, rowy))| {
            for x in 0..w {
                let mut sx = 0f32;
                let mut sy = 0f32;
                let mut n = 0f32;
                for dy in -1i32..=1 {
                    for dx in -1i32..=1 {
                        let xx = x as i32 + dx;
                        let yy = y as i32 + dy;
                        if xx >= 0 && yy >= 0 && (xx as usize) < w && (yy as usize) < h {
                            let idx = yy as usize * w + xx as usize;
                            sx += fxs[idx];
                            sy += fys[idx];
                            n += 1.0;
                        }
                    }
                }
                rowx[x] = sx / n;
                rowy[x] = sy / n;
            }
        });
    fx.copy_from_slice(&bfx);
    fy.copy_from_slice(&bfy);
}


impl OpticalFlowProvider for MotionEstimator {
    fn name(&self) -> &'static str { "cpu_reference_block_match" }
    fn estimate(&mut self, a: &Frame, b: &Frame) -> MotionEstimate { MotionEstimator::estimate(self, a, b) }
}

pub fn provider_from_kind(kind: kairos_core::config::FlowProviderKind, cfg: &Config) -> Box<dyn OpticalFlowProvider> {
    // Both kinds currently map to the measured CPU/WGSL-compatible reference estimator;
    // FFX WGSL and tiled-FP16 GPU kernel dispatch are wired in kairos-gpu.
    let _ = kind;
    Box::new(MotionEstimator::from_config(cfg))
}
