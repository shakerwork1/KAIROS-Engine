//! Runtime smoke test + tuning sweep for the wgpu synthesis pipeline.

use kairos_core::quality::{psnr, ssim};
use kairos_core::{Config, Mode, Synthesis};
use kairos_gpu::GpuEngine;
use kairos_intake::SyntheticSource;

fn run(engine: &mut GpuEngine, label: &str, scale: f64, radius: i32) -> anyhow::Result<()> {
    let mut cfg = Config::for_mode(1280, 720, Mode::Quality);
    cfg.flow_scale = scale;
    cfg.search_radius = radius;
    engine.ensure_resolution(&cfg)?;

    let mut src = SyntheticSource::new(cfg.width, cfg.height, cfg.seed);
    let dt = 1.0 / 60.0;
    let t_val = 0.5;
    let mut gpu = Vec::new();
    let mut scores = Vec::new();
    for i in 0..8 {
        let t0 = i as f64 * dt;
        let a = src.frame_at(t0);
        let b = src.frame_at(t0 + dt);
        let ground = src.scene.render(t0 + t_val * dt);
        let out = engine.synthesize(&a, &b, t_val, Synthesis::Interpolate, &cfg)?;
        let p = psnr(&out.frame, &ground);
        if std::env::var("KAIROS_SSIM").is_ok() { let _ = ssim(&out.frame, &ground); }
        if std::env::var("KAIROS_SLEEP").is_ok() { std::thread::sleep(std::time::Duration::from_millis(20)); }
        if i >= 4 {
            gpu.push(out.gpu_ms);
            scores.push(p);
        }
        if i == 7 {
            println!(
                "{label:<18} scale {scale:<4} r{radius}: gpu {:>6.3} ms  flow {:>5.3}/{:<5.3} warp {:>5.3}  up {:>5.3}  rb {:>5.3}  psnr {:.2}",
                out.gpu_ms, out.flow_fwd_ms, out.flow_bwd_ms, out.warp_ms,
                out.upload_ms, out.readback_ms, p
            );
        }
    }
    let mean_gpu = gpu.iter().sum::<f64>() / gpu.len() as f64;
    let mean_psnr = scores.iter().sum::<f64>() / scores.len() as f64;
    println!("    -> mean gpu {mean_gpu:.3} ms, mean psnr {mean_psnr:.2} dB");
    Ok(())
}

fn main() -> anyhow::Result<()> {
    if std::env::var("KAIROS_PREP").is_ok() {
        let _ = std::process::Command::new("nvidia-smi").output();
        let _ = std::process::Command::new("powershell").args(["-NoProfile", "-Command", "(Get-CimInstance Win32_Processor).Name"]).output();
        let inst = wgpu::Instance::default();
        let n = inst.enumerate_adapters(wgpu::Backends::all()).len();
        eprintln!("prep adapters: {n}");
    }
    let mut engine = GpuEngine::new()?;
    println!("adapter: {:?}", engine.info());

    run(&mut engine, "quality baseline", 0.50, 3)?;
    run(&mut engine, "quality mid", 0.35, 3)?;
    run(&mut engine, "quality fast", 0.25, 2)?;
    run(&mut engine, "quality fast+", 0.25, 3)?;
    run(&mut engine, "competitive", 0.25, 2)?;
    Ok(())
}
