//! GPU benchmark matrix using the real wgpu compute pipeline in `kairos-gpu`.
//!
//! Every run measures the full GPU synthesis call (upload, flow, fused warp,
//! readback) and separately reports GPU timestamp deltas for the kernel itself.

use std::fs;
use std::io::Write;
use std::path::Path;

use anyhow::Result;
use serde::Serialize;

use kairos_core::quality::{mean_abs_diff, psnr, ssim};
use kairos_core::{Config, Frame, Mode, PROJECT, VERSION};
use kairos_gpu::{GpuEngine, GpuInfo};
use kairos_intake::SyntheticSource;

use crate::bench::{avg, compute_lat, gpu_stats, GpuStats, LatStats};
use crate::gpu::{probe_adapters, AdapterRecord};
use crate::hardware::{collect, round2, round3, sample_gpu, timestamp_utc, GpuSample, HardwareInfo};

#[derive(Serialize)]
struct GpuQuality {
    psnr_db: f64,
    ssim: f64,
    temporal_flicker: f64,
}

#[derive(Serialize)]
struct GpuRun {
    resolution: String,
    width: usize,
    height: usize,
    mode: String,
    synthesis: String,
    multiplier: u32,
    frames: usize,
    e2e_latency_ms: LatStats,
    gpu_kernel_ms: LatStats,
    flow_fwd_ms: f64,
    flow_bwd_ms: f64,
    warp_ms: f64,
    upload_ms: f64,
    readback_ms: f64,
    e2e_throughput_fps: f64,
    kernel_throughput_fps: f64,
    quality: GpuQuality,
    gpu: GpuStats,
    timestamps: bool,
    notes: String,
}

#[derive(Serialize)]
struct GpuResults {
    project: String,
    version: String,
    timestamp_utc: String,
    tagline: String,
    hardware: HardwareInfo,
    wgpu_adapters: Vec<AdapterRecord>,
    gpu_info: GpuInfo,
    frames_per_run: usize,
    source_fps: f64,
    runs: Vec<GpuRun>,
}

fn run_case(
    engine: &mut GpuEngine,
    width: usize,
    height: usize,
    mode: Mode,
    frames: usize,
) -> Result<GpuRun> {
    let cfg = Config::for_mode(width, height, mode);
    let synth = cfg.synthesis();
    let t_val = match synth {
        kairos_core::Synthesis::Interpolate => 0.5,
        kairos_core::Synthesis::Extrapolate => 1.5,
    };
    let dt = 1.0 / 60.0;

    engine.ensure_resolution(&cfg)?;
    if std::env::var("KAIROS_GPU_DEBUG").is_ok() {
        eprintln!(
            "[gpu-debug {}x{} {}] cfg scale {} radius {} block {} -> grid {:?}",
            width,
            height,
            mode.as_str(),
            cfg.flow_scale,
            cfg.search_radius,
            cfg.block,
            engine.debug_grid()
        );
    }
    let mut src = SyntheticSource::new(width, height, cfg.seed);

    let no_smi = std::env::var("KAIROS_NO_SMI").is_ok();
    let start_gpu = if no_smi {
        GpuSample::default()
    } else {
        sample_gpu()
    };
    let warmup = frames.min(4);
    let mut e2e = Vec::with_capacity(frames);
    let mut kerns = Vec::with_capacity(frames);
    let mut psnrs = Vec::with_capacity(frames);
    let mut ssims = Vec::with_capacity(frames);
    let mut flickers = Vec::with_capacity(frames);
    let mut flow_fwd = Vec::with_capacity(frames);
    let mut flow_bwd = Vec::with_capacity(frames);
    let mut warp = Vec::with_capacity(frames);
    let mut upload = Vec::with_capacity(frames);
    let mut readback = Vec::with_capacity(frames);
    let mut prev_out: Option<Frame> = None;
    let mut timestamps = false;

    for i in 0..frames {
        let t0 = i as f64 * dt;
        let a = src.frame_at(t0);
        let b = src.frame_at(t0 + dt);
        let ground = src.scene.render(t0 + t_val * dt);
        let out = engine.synthesize(&a, &b, t_val, synth, &cfg)?;
        timestamps = out.timestamp_supported;

        if i >= warmup {
            e2e.push(out.e2e_ms);
            kerns.push(out.gpu_ms);
            flow_fwd.push(out.flow_fwd_ms);
            flow_bwd.push(out.flow_bwd_ms);
            warp.push(out.warp_ms);
            upload.push(out.upload_ms);
            readback.push(out.readback_ms);
            psnrs.push(psnr(&out.frame, &ground));
            ssims.push(ssim(&out.frame, &ground));
            if let Some(p) = &prev_out {
                flickers.push(mean_abs_diff(p, &out.frame) / 255.0);
            }
        }
        prev_out = Some(out.frame);
    }

    let samples = if no_smi { Vec::new() } else { vec![sample_gpu()] };
    let gpu = gpu_stats(&samples, &start_gpu, cfg.vram_budget_mb as f64);
    let lat = compute_lat(&e2e);
    let kern = compute_lat(&kerns);
    let e2e_fps = if lat.mean > 0.0 { 1000.0 / lat.mean } else { 0.0 };
    let kern_fps = if kern.mean > 0.0 { 1000.0 / kern.mean } else { 0.0 };

    Ok(GpuRun {
        resolution: format!("{width}x{height}"),
        width,
        height,
        mode: mode.as_str().to_string(),
        synthesis: match synth {
            kairos_core::Synthesis::Interpolate => "interpolate".to_string(),
            kairos_core::Synthesis::Extrapolate => "extrapolate".to_string(),
        },
        multiplier: cfg.multiplier,
        frames,
        e2e_latency_ms: lat,
        gpu_kernel_ms: kern,
        flow_fwd_ms: round3(avg(&flow_fwd)),
        flow_bwd_ms: round3(avg(&flow_bwd)),
        warp_ms: round3(avg(&warp)),
        upload_ms: round3(avg(&upload)),
        readback_ms: round3(avg(&readback)),
        e2e_throughput_fps: round2(e2e_fps),
        kernel_throughput_fps: round2(kern_fps),
        quality: GpuQuality {
            psnr_db: round3(avg(&psnrs)),
            ssim: round3(avg(&ssims)),
            temporal_flicker: round3(avg(&flickers)),
        },
        gpu,
        timestamps,
        notes: "MEASURED on the wgpu compute pipeline: shared-memory SAD block matching \
                (fwd+bwd) plus a single fused warp/detail kernel. e2e_latency_ms includes \
                host pack, texture upload and readback; gpu_kernel_ms is the timestamped \
                device window only."
            .to_string(),
    })
}

pub fn run(frames: usize, out_path: &str) -> Result<()> {
    let frames = frames.max(8);
    let (hardware, adapters) = if std::env::var("KAIROS_NO_PROBE").is_ok() {
        (HardwareInfo::default(), Vec::new())
    } else {
        (collect(), probe_adapters())
    };
    let mut engine = GpuEngine::new()?;
    let info = engine.info().clone();

    println!(
        "KAIROS {} GPU benchmark  |  {}  |  backend {}  |  timestamps {}",
        VERSION,
        info.name,
        info.backend,
        if info.timestamp_supported { "on" } else { "off" }
    );
    println!("  frames per run: {frames}");

    let cases: [(usize, usize, Mode); 5] = [
        (1280, 720, Mode::Competitive),
        (1280, 720, Mode::Quality),
        (1920, 1080, Mode::Competitive),
        (1920, 1080, Mode::Quality),
        (1280, 720, Mode::Offline),
    ];

    let mut runs = Vec::with_capacity(cases.len());
    for (w, h, m) in cases {
        print!(
            "  running {:>9}  {:<11} ... ",
            format!("{w}x{h}"),
            m.as_str()
        );
        let _ = std::io::stdout().flush();
        let r = run_case(&mut engine, w, h, m, frames)?;
        println!(
            "kernel {:>6.3} ms (flow {:.3}+{:.3}, warp {:.3})  e2e {:>6.2} ms  PSNR {:>5.2} dB  SSIM {:.3}",
            r.gpu_kernel_ms.mean,
            r.flow_fwd_ms,
            r.flow_bwd_ms,
            r.warp_ms,
            r.e2e_latency_ms.mean,
            r.quality.psnr_db,
            r.quality.ssim
        );
        runs.push(r);
    }

    let results = GpuResults {
        project: PROJECT.to_string(),
        version: VERSION.to_string(),
        timestamp_utc: timestamp_utc(),
        tagline: kairos_core::TAGLINE.to_string(),
        hardware,
        wgpu_adapters: adapters,
        gpu_info: info,
        frames_per_run: frames,
        source_fps: 60.0,
        runs,
    };

    let path = Path::new(out_path);
    if let Some(parent) = path.parent() {
        let _ = fs::create_dir_all(parent);
    }
    fs::write(path, serde_json::to_string_pretty(&results)?)?;
    println!("wrote {}", path.display());
    Ok(())
}
