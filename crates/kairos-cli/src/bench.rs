//! Reproducible benchmark matrix: 720p / 1080p x Competitive / Quality / Offline.
//!
//! Each run measures the real CPU-reference synthesis pipeline against an
//! analytic ground-truth frame at the exact fractional timestep, so PSNR/SSIM
//! are true reconstruction errors rather than proxies.

use std::fs;
use std::io::Write;
use std::path::Path;

use anyhow::Result;
use clap::Args;
use serde::Serialize;

use kairos_core::quality::{mean_abs_diff, psnr, ssim};
use kairos_core::timing::Stopwatch;
use kairos_core::{Config, Frame, Mode, Synthesis, PROJECT, VERSION};
use kairos_detail::DetailFabric;
use kairos_governor::Governor;
use kairos_intake::SyntheticSource;
use kairos_motion::MotionEstimator;
use kairos_temporal::TemporalFabric;

use crate::gpu::{probe_adapters, AdapterRecord};
use crate::hardware::{
    collect, round1, round2, round3, sample_gpu, timestamp_utc, GpuSample, HardwareInfo,
};

#[derive(Args)]
pub struct BenchArgs {
    /// Input frame pairs per run.
    #[arg(long, default_value_t = 120)]
    pub frames: usize,
    /// Output path for results.json.
    #[arg(long, default_value = "benchmarks/results.json")]
    pub out: String,
    /// Quick mode (caps at 60 frames per run).
    #[arg(long)]
    pub quick: bool,
    /// Benchmark the v2 wgpu compute pipeline instead of the CPU reference.
    #[arg(long)]
    pub gpu: bool,
}

#[derive(Serialize)]
pub(crate) struct LatStats {
    pub(crate) mean: f64,
    pub(crate) median: f64,
    pub(crate) p95: f64,
    pub(crate) p99: f64,
    pub(crate) min: f64,
    pub(crate) max: f64,
    pub(crate) std: f64,
}

#[derive(Serialize)]
struct QualityStats {
    psnr_db: f64,
    ssim: f64,
    tof: f64,
    temporal_flicker: f64,
    fallback_rate: f64,
}

#[derive(Serialize)]
struct GovernorStats {
    avg_flow_scale: f64,
    bypass_rate: f64,
    final_state: String,
    budget_ms: f64,
}

#[derive(Serialize)]
pub(crate) struct GpuStats {
    util_pct_max: f64,
    temp_c_max: f64,
    clock_mhz_max: f64,
    vram_used_mb_max: f64,
    vram_used_mb_start: f64,
    vram_delta_mb: f64,
    vram_budget_mb: f64,
    power_w_max: f64,
}

#[derive(Serialize)]
struct RunResult {
    resolution: String,
    width: usize,
    height: usize,
    mode: String,
    synthesis: String,
    multiplier: u32,
    frames: usize,
    latency_ms: LatStats,
    throughput_input_fps: f64,
    effective_output_fps: f64,
    source_fps: f64,
    quality: QualityStats,
    governor: GovernorStats,
    gpu: GpuStats,
    notes: String,
}

#[derive(Serialize)]
struct Results {
    project: String,
    version: String,
    timestamp_utc: String,
    tagline: String,
    hardware: HardwareInfo,
    wgpu_adapters: Vec<AdapterRecord>,
    frames_per_run: usize,
    source_fps: f64,
    runs: Vec<RunResult>,
}

pub(crate) fn avg(v: &[f64]) -> f64 {
    if v.is_empty() {
        0.0
    } else {
        v.iter().sum::<f64>() / v.len() as f64
    }
}

pub(crate) fn compute_lat(v: &[f64]) -> LatStats {
    if v.is_empty() {
        return LatStats {
            mean: 0.0,
            median: 0.0,
            p95: 0.0,
            p99: 0.0,
            min: 0.0,
            max: 0.0,
            std: 0.0,
        };
    }
    let mut s = v.to_vec();
    s.sort_by(|a, b| a.partial_cmp(b).unwrap_or(std::cmp::Ordering::Equal));
    let n = s.len();
    let mean = s.iter().sum::<f64>() / n as f64;
    let median = if n % 2 == 0 {
        (s[n / 2 - 1] + s[n / 2]) / 2.0
    } else {
        s[n / 2]
    };
    let pct = |p: f64| {
        let idx = ((p * (n as f64 - 1.0)).round() as usize).min(n - 1);
        s[idx]
    };
    let var = s.iter().map(|x| (x - mean) * (x - mean)).sum::<f64>() / n as f64;
    LatStats {
        mean: round3(mean),
        median: round3(median),
        p95: round3(pct(0.95)),
        p99: round3(pct(0.99)),
        min: round3(s[0]),
        max: round3(s[n - 1]),
        std: round3(var.sqrt()),
    }
}

pub(crate) fn gpu_stats(samples: &[GpuSample], start: &GpuSample, budget: f64) -> GpuStats {
    let mut util = start.util_pct;
    let mut temp = start.temp_c;
    let mut clk = start.clock_mhz;
    let mut used = start.used_mb;
    let mut power = start.power_w;
    for s in samples {
        util = util.max(s.util_pct);
        temp = temp.max(s.temp_c);
        clk = clk.max(s.clock_mhz);
        used = used.max(s.used_mb);
        power = power.max(s.power_w);
    }
    GpuStats {
        util_pct_max: round1(util),
        temp_c_max: round1(temp),
        clock_mhz_max: round1(clk),
        vram_used_mb_max: round1(used),
        vram_used_mb_start: round1(start.used_mb),
        vram_delta_mb: round1((used - start.used_mb).max(0.0)),
        vram_budget_mb: round1(budget),
        power_w_max: round1(power),
    }
}

fn run_case(width: usize, height: usize, mode: Mode, frames: usize) -> Result<RunResult> {
    let cfg = Config::for_mode(width, height, mode);
    let synth = cfg.synthesis();
    let t_val = match synth {
        Synthesis::Interpolate => 0.5,
        Synthesis::Extrapolate => 1.5,
    };
    let dt = 1.0 / 60.0;

    let mut src = SyntheticSource::new(width, height, cfg.seed);
    let mut motion = MotionEstimator::from_config(&cfg);
    let temporal = TemporalFabric::new(cfg.confidence_gate, 96.0);
    let detail = DetailFabric::new(cfg.detail_strength);
    let mut governor = Governor::new(cfg.budget_ms(), cfg.vram_budget_mb as f64, cfg.flow_scale);

    let start_gpu = sample_gpu();
    let profile = std::env::var("KAIROS_PROFILE").is_ok();
    let mut t_est = 0.0;
    let mut t_syn = 0.0;
    let mut t_det = 0.0;

    let mut latencies = Vec::with_capacity(frames);
    let mut psnrs = Vec::with_capacity(frames);
    let mut ssims = Vec::with_capacity(frames);
    let mut tofs = Vec::with_capacity(frames);
    let mut flickers = Vec::with_capacity(frames);
    let mut fallback_count = 0u64;
    let mut prev_out: Option<Frame> = None;

    let warmup = frames.min(4);

    for i in 0..frames {
        let t0 = i as f64 * dt;
        let a = src.frame_at(t0);
        let b = src.frame_at(t0 + dt);
        let ground = src.scene.render(t0 + t_val * dt);

        let sw = Stopwatch::new();
        let s1 = Stopwatch::new();
        let est = motion.estimate(&a, &b);
        let d1 = s1.elapsed_ms();
        let s2 = Stopwatch::new();
        let syn = temporal.synthesize(
            &a,
            &b,
            &est,
            t_val,
            synth,
            (i as u64) * (cfg.multiplier as u64),
        );
        let d2 = s2.elapsed_ms();
        let s3 = Stopwatch::new();
        let (out, _sal) = detail.refine(&syn.frame, est.complexity, true);
        let d3 = s3.elapsed_ms();
        let dur = sw.elapsed_ms();
        if profile {
            t_est += d1;
            t_syn += d2;
            t_det += d3;
        }

        let _dec = governor.sample(dur, start_gpu.used_mb, est.complexity, 0);

        if i >= warmup {
            latencies.push(dur);
            psnrs.push(psnr(&out, &ground));
            ssims.push(ssim(&out, &ground));
            tofs.push(est.mean_conf);
            if syn.used_fallback {
                fallback_count += 1;
            }
            if let Some(p) = &prev_out {
                flickers.push(mean_abs_diff(p, &out) / 255.0);
            }
        }
        prev_out = Some(out);
    }

    // Sample once after the timed loop (no subprocess interference while timing).
    let samples = vec![sample_gpu()];
    if profile {
        let n = frames.max(1) as f64;
        eprintln!(
            "[profile {}x{} {}] estimate {:.2} ms  synthesize {:.2} ms  detail {:.2} ms",
            width,
            height,
            mode.as_str(),
            t_est / n,
            t_syn / n,
            t_det / n
        );
    }
    let lat = compute_lat(&latencies);
    let throughput = if lat.mean > 0.0 {
        1000.0 / lat.mean
    } else {
        0.0
    };
    let gpu = gpu_stats(&samples, &start_gpu, cfg.vram_budget_mb as f64);
    let n = latencies.len().max(1) as f64;

    Ok(RunResult {
        resolution: format!("{}x{}", width, height),
        width,
        height,
        mode: mode.as_str().to_string(),
        synthesis: match synth {
            Synthesis::Interpolate => "interpolate".to_string(),
            Synthesis::Extrapolate => "extrapolate".to_string(),
        },
        multiplier: cfg.multiplier,
        frames,
        latency_ms: lat,
        throughput_input_fps: round2(throughput),
        effective_output_fps: round2(throughput * cfg.multiplier as f64),
        source_fps: round2(1.0 / dt),
        quality: QualityStats {
            psnr_db: round3(avg(&psnrs)),
            ssim: round3(avg(&ssims)),
            tof: round3(avg(&tofs)),
            temporal_flicker: round3(avg(&flickers)),
            fallback_rate: round3(fallback_count as f64 / n),
        },
        governor: GovernorStats {
            avg_flow_scale: round3(governor.avg_flow_scale()),
            bypass_rate: round3(governor.bypass_rate()),
            final_state: governor.state.as_str().to_string(),
            budget_ms: round2(cfg.budget_ms()),
        },
        gpu,
        notes: "CPU-reference synthesis measured end-to-end; GPU compute kernels are DESIGNED and adapter-probed."
            .to_string(),
    })
}

pub fn run(args: BenchArgs) -> Result<()> {
    let frames = if args.quick {
        args.frames.min(60)
    } else {
        args.frames.max(8)
    };

    if args.gpu {
        let out = if args.out == "benchmarks/results.json" {
            "benchmarks/results_v2_gpu.json".to_string()
        } else {
            args.out.clone()
        };
        return crate::bench_gpu::run(frames, &out);
    }

    let hardware = collect();
    let adapters = probe_adapters();

    println!(
        "KAIROS {} benchmark  |  {} logical cores  |  {:.1} GB RAM  |  {}",
        VERSION,
        hardware.logical_cores,
        hardware.ram_gb,
        if hardware.gpu.name.is_empty() {
            "GPU unavailable"
        } else {
            &hardware.gpu.name
        }
    );
    for a in &adapters {
        println!("  adapter: {}  [{}, {}]", a.name, a.backend, a.device_type);
    }
    println!("  frames per run: {}", frames);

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
            "  running {:>9}  {:<11} synthesis={:<12} ... ",
            format!("{}x{}", w, h),
            m.as_str(),
            match m.synthesis() {
                Synthesis::Interpolate => "interpolate",
                Synthesis::Extrapolate => "extrapolate",
            }
        );
        let _ = std::io::stdout().flush();
        let r = run_case(w, h, m, frames)?;
        println!(
            "mean {:>6.2} ms  p95 {:>6.2} ms  PSNR {:>5.2} dB  SSIM {:.3}",
            r.latency_ms.mean, r.latency_ms.p95, r.quality.psnr_db, r.quality.ssim
        );
        runs.push(r);
    }

    let results = Results {
        project: PROJECT.to_string(),
        version: VERSION.to_string(),
        timestamp_utc: timestamp_utc(),
        tagline: kairos_core::TAGLINE.to_string(),
        hardware,
        wgpu_adapters: adapters,
        frames_per_run: frames,
        source_fps: 60.0,
        runs,
    };

    let path = Path::new(&args.out);
    if let Some(parent) = path.parent() {
        let _ = fs::create_dir_all(parent);
    }
    fs::write(path, serde_json::to_string_pretty(&results)?)?;
    println!("wrote {}", path.display());
    Ok(())
}
