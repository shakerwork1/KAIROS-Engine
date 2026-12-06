use kairos_core::quality::{mean_abs_diff, psnr, ssim};
use kairos_core::{Config, Frame, Mode, Synthesis};
use kairos_gpu::GpuEngine;
use kairos_intake::SyntheticSource;

fn main() -> anyhow::Result<()> {
    let mut cfg = Config::for_mode(1280, 720, Mode::Quality);
    cfg.flow_scale = 0.5;
    cfg.search_radius = 3;
    let mut engine = GpuEngine::new()?;
    engine.ensure_resolution(&cfg)?;
    println!("grid {:?}", engine.debug_grid());
    let mut src = SyntheticSource::new(cfg.width, cfg.height, cfg.seed);
    let dt = 1.0 / 60.0;
    let mut gpu = Vec::new();
    let mut ps = Vec::new();
    let mut prev: Option<Frame> = None;
    for i in 0..8 {
        let t0 = i as f64 * dt;
        let a = src.frame_at(t0);
        let b = src.frame_at(t0 + dt);
        let ground = src.scene.render(t0 + 0.5 * dt);
        let out = engine.synthesize(&a, &b, 0.5, Synthesis::Interpolate, &cfg)?;
        let _ = ssim(&out.frame, &ground);
        if let Some(p) = &prev {
            let _ = mean_abs_diff(p, &out.frame);
        }
        if i >= 4 {
            gpu.push(out.gpu_ms);
            ps.push(psnr(&out.frame, &ground));
        }
        if i == 7 {
            println!(
                "kernel {:.3} ms (flow {:.3}/{:.3}, warp {:.3}) e2e {:.2}",
                out.gpu_ms, out.flow_fwd_ms, out.flow_bwd_ms, out.warp_ms, out.e2e_ms
            );
        }
        prev = Some(out.frame);
    }
    println!("mean kernel {:.3} ms", gpu.iter().sum::<f64>() / gpu.len() as f64);
    println!("mean psnr {:.2}", ps.iter().sum::<f64>() / ps.len() as f64);
    Ok(())
}
