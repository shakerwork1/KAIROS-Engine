//! P2 — Temporal Fabric
//!
//! One pair-state engine serves arbitrary timestep conditioning: `t` in (0, 1)
//! is interpolation, `t > 1` is extrapolation. Confidence- and occlusion-aware
//! warping plus an explicit safety gate keep the worst case bounded (a clean
//! fallback to the nearest real frame, never a hallucinated ghost).

use kairos_core::timing::now_qpc;
use kairos_core::{Frame, FrameOrigin, Synthesis};
use kairos_motion::MotionEstimate;
use rayon::prelude::*;

pub struct SynthResult {
    pub frame: Frame,
    pub used_fallback: bool,
    pub mean_conf: f64,
    pub occlusion_frac: f64,
}

pub struct TemporalFabric {
    /// Per-pixel forward-backward confidence gate.
    pub gate: f64,
    /// Maximum extrapolated displacement in pixels (rubber-banding guard).
    pub max_extrap_disp: f64,
}

impl TemporalFabric {
    pub fn new(gate: f64, max_extrap_disp: f64) -> Self {
        Self {
            gate,
            max_extrap_disp,
        }
    }

    pub fn synthesize(
        &self,
        a: &Frame,
        b: &Frame,
        est: &MotionEstimate,
        t: f64,
        synth: Synthesis,
        out_index: u64,
    ) -> SynthResult {
        let occ = est
            .conf
            .v
            .iter()
            .filter(|c| (**c as f64) < self.gate)
            .count() as f64
            / est.conf.v.len().max(1) as f64;

        let hard_extrap = synth == Synthesis::Extrapolate && est.mean_mag * t > self.max_extrap_disp;
        let too_uncertain = est.mean_conf < self.gate * 0.5;

        if hard_extrap || too_uncertain {
            let near = if t < 0.5 { a } else { b };
            let mut f = near.clone();
            f.origin = FrameOrigin::Duplicated;
            f.index = out_index;
            f.qpc = now_qpc();
            return SynthResult {
                frame: f,
                used_fallback: true,
                mean_conf: est.mean_conf,
                occlusion_frac: occ,
            };
        }

        let w = a.width;
        let h = a.height;
        let s = est.scale.max(1e-6) as f32;
        let mut data = vec![0u8; w * h * 3];

        let origin = if synth == Synthesis::Interpolate {
            FrameOrigin::Interpolated
        } else {
            FrameOrigin::Extrapolated
        };

        data.par_chunks_mut(w * 3).enumerate().for_each(|(y, row)| {
            for x in 0..w {
                let fx_flow = x as f32 * s;
                let fy_flow = y as f32 * s;
                let (ufx, ufy) = est.fwd.sample(fx_flow, fy_flow);
                let (ubx, uby) = est.bwd.sample(fx_flow, fy_flow);
                let ux = ufx / s; // full-resolution displacement A -> B
                let uy = ufy / s;
                let vx = ubx / s; // full-resolution displacement B -> A
                let vy = uby / s;

                let mut ta = t as f32;
                let mut tb = (1.0 - t) as f32;

                if synth == Synthesis::Extrapolate {
                    let maxd = self.max_extrap_disp as f32;
                    let disp_a = ta.abs() * (ux * ux + uy * uy).sqrt();
                    if disp_a > maxd && disp_a > 1e-3 {
                        ta *= maxd / disp_a;
                    }
                    let disp_b = tb.abs() * (vx * vx + vy * vy).sqrt();
                    if disp_b > maxd && disp_b > 1e-3 {
                        tb *= maxd / disp_b;
                    }
                }

                let ax = x as f32 - ta * ux;
                let ay = y as f32 - ta * uy;
                let bxp = x as f32 + tb * vx;
                let byp = y as f32 + tb * vy;
                let i = x * 3;

                let conf = est.conf.sample_nearest(fx_flow, fy_flow) as f64;

                // Occluded / low-confidence: use the nearest real frame only.
                if conf < self.gate {
                    let c = if t < 0.5 {
                        a.sample_bilinear(ax, ay)
                    } else {
                        b.sample_bilinear(bxp, byp)
                    };
                    row[i] = c[0].clamp(0.0, 255.0) as u8;
                    row[i + 1] = c[1].clamp(0.0, 255.0) as u8;
                    row[i + 2] = c[2].clamp(0.0, 255.0) as u8;
                    continue;
                }

                let pa = a.sample_bilinear(ax, ay);
                let pb = b.sample_bilinear(bxp, byp);
                let mut wb = match synth {
                    Synthesis::Interpolate => t.clamp(0.0, 1.0) as f32,
                    Synthesis::Extrapolate => ((0.5 + 0.5 * (t - 1.0)).clamp(0.5, 0.85)) as f32,
                };

                // Ghosting guard: when warped colors disagree, snap to nearest.
                let diff = ((pa[0] - pb[0]).abs()
                    + (pa[1] - pb[1]).abs()
                    + (pa[2] - pb[2]).abs())
                    / 3.0;
                let g = (diff / 48.0).clamp(0.0, 1.0);
                let snap = if wb >= 0.5 { 1.0 } else { 0.0 };
                wb = wb * (1.0 - g) + snap * g;

                for c in 0..3 {
                    row[i + c] = (pa[c] * (1.0 - wb) + pb[c] * wb).clamp(0.0, 255.0) as u8;
                }
            }
        });

        SynthResult {
            frame: Frame::new(w, h, data, origin, out_index, now_qpc()),
            used_fallback: false,
            mean_conf: est.mean_conf,
            occlusion_frac: occ,
        }
    }
}
