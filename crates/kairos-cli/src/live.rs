//! Live low-latency loop with a real-time CLI telemetry dashboard.
//!
//! A capture producer thread hands frames to the synthesis thread over a lock-free
//! `rtrb` SPSC queue. MMCSS "Games" priority is requested for the synthesis
//! thread, the governor actively degrades / bypasses under tail pressure, and the
//! pacer enforces the target refresh with stale-frame dropping.

use std::fs;
use std::io::{stdout, Write};
use std::path::Path;
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::Arc;
use std::time::{Duration, Instant};

use anyhow::Result;
use clap::Args;
use crossterm::cursor::{Hide, MoveTo, Show};
use crossterm::execute;
use crossterm::terminal::{Clear, ClearType};

use kairos_core::timing::Stopwatch;
use kairos_core::{Config, Frame, FrameOrigin, Mode, Synthesis};
use kairos_detail::DetailFabric;
use kairos_governor::Governor;
use kairos_intake::{ScreenGrabber, SyntheticSource};
use kairos_motion::MotionEstimator;
use kairos_present::{enter_game_mode, frame_queue_parts, Pacer, Telemetry};
use kairos_temporal::TemporalFabric;

use crate::hardware::{round2, sample_gpu};

#[derive(Args)]
pub struct LiveArgs {
    /// competitive | quality | offline | auto
    #[arg(long, default_value = "quality")]
    pub mode: String,
    /// synthetic | screen
    #[arg(long, default_value = "synthetic")]
    pub source: String,
    /// Run duration in seconds.
    #[arg(long, default_value_t = 12)]
    pub seconds: u64,
    /// Presentation target (0 = mode default, capped at 120 Hz for the laptop).
    #[arg(long, default_value_t = 0.0)]
    pub fps: f64,
    /// Do not request MMCSS "Games" scheduling priority.
    #[arg(long)]
    pub no_mmcss: bool,
    /// Telemetry JSON output path.
    #[arg(long, default_value = "benchmarks/live_telemetry.json")]
    pub out: String,
    /// Opt-in transparent click-through HUD overlay (disabled by default).
    #[arg(long)]
    pub overlay: bool,
    /// Optical flow provider: ffx (default, cross-vendor) | tiled (high-speed).
    #[arg(long, default_value = "ffx")]
    pub provider: String,
    /// Run semantic flapping stress test (intermittent rapid mouse flick simulation).
    #[arg(long)]
    pub semantic_stress: bool,
}

pub fn run(args: LiveArgs) -> Result<()> {
    let mode = Mode::parse(&args.mode);
    let mut cfg = Config::for_mode(1280, 720, mode);
    cfg.overlay = args.overlay;
    cfg.flow_provider = kairos_core::config::FlowProviderKind::parse(&args.provider);

    let mut grabber: Option<ScreenGrabber> = None;
    if args.source.eq_ignore_ascii_case("screen") {
        match ScreenGrabber::new() {
            Ok(g) => {
                cfg.width = g.width;
                cfg.height = g.height;
                grabber = Some(g);
            }
            Err(e) => {
                eprintln!("screen capture unavailable ({e}); falling back to synthetic source");
            }
        }
    }

    let target_hz = if args.fps > 0.0 {
        args.fps
    } else {
        mode.target_hz().min(120.0)
    };

    let (mut producer, mut consumer) = frame_queue_parts(4);
    let stop = Arc::new(AtomicBool::new(false));
    let stop_capture = Arc::clone(&stop);
    let pw = cfg.width;
    let ph = cfg.height;
    let seed = cfg.seed;

    let capture_handle = std::thread::spawn(move || {
        if let Some(g) = grabber {
            let period = Duration::from_secs_f64(1.0 / 60.0);
            let mut next = Instant::now();
            let mut idx = 0u64;
            while !stop_capture.load(Ordering::Relaxed) {
                if let Ok(mut f) = g.grab() {
                    f.index = idx;
                    idx += 1;
                    let _ = producer.push(f);
                } else {
                    std::thread::sleep(Duration::from_millis(5));
                }
                next += period;
                let now = Instant::now();
                if next > now {
                    std::thread::sleep(next - now);
                } else {
                    next = now;
                }
            }
        } else {
            let mut src = SyntheticSource::new(pw, ph, seed);
            let period = Duration::from_millis(16);
            let mut next = Instant::now();
            let mut i = 0u64;
            while !stop_capture.load(Ordering::Relaxed) {
                let f = src.frame_at(i as f64 / 60.0);
                let _ = producer.push(f);
                i += 1;
                next += period;
                let now = Instant::now();
                if next > now {
                    std::thread::sleep(next - now);
                } else {
                    next = now;
                }
            }
        }
    });

    let _mmcss = if args.no_mmcss {
        None
    } else {
        enter_game_mode()
    };
    if _mmcss.is_some() {
        println!("MMCSS: 'Games' scheduling class granted");
    } else {
        println!("MMCSS: normal priority (Games class not granted)");
    }

    let mut motion = MotionEstimator::from_config(&cfg);
    let temporal = TemporalFabric::new(cfg.confidence_gate, 96.0);
    let detail = DetailFabric::new(cfg.detail_strength);
    let mut governor = Governor::new_with_mode(cfg.budget_ms(), cfg.vram_budget_mb as f64, cfg.flow_scale, mode);
    let mut active_mode = match mode { Mode::Auto => Mode::Quality, m => m };
    let mut active_synth = cfg.synthesis_for(active_mode);
    let mut t_val = match active_synth { Synthesis::Interpolate => 0.5, Synthesis::Extrapolate => 1.5 };
    let mut signals = kairos_governor::InputSignals::default();
    let mut last_switch_reason = String::from("init"); let _ = &last_switch_reason;
    let mut telemetry = Telemetry::new(cfg.vram_budget_mb as f64, cfg.multiplier);
    telemetry.latency_budget_ms = cfg.budget_ms();
    let mut pacer = Pacer::new(target_hz, true);
    pacer.begin();



    let _ = execute!(stdout(), Hide);

    let start = Instant::now();
    let mut prev: Option<Frame> = None;
    let mut last_gpu = sample_gpu();
    let mut gpu_counter: u32 = 0;
    let mut bypass = false;
    let mut run_detail = true;
    let mut active_flow = cfg.flow_scale;
    let mut out_index: u64 = 0;

    while start.elapsed().as_secs_f64() < args.seconds as f64 {
        // Drain to the newest captured frame (keeps latency low under load).
        let mut newest = None;
        while let Ok(f) = consumer.pop() {
            newest = Some(f);
        }
        let cur = match newest {
            Some(f) => f,
            None => {
                std::thread::sleep(Duration::from_millis(1));
                continue;
            }
        };
        let prev_frame = match prev.take() {
            Some(p) => p,
            None => {
                prev = Some(cur);
                continue;
            }
        };

        let sw = Stopwatch::new();
        // semantic stress simulation (deterministic): bursts of fast mouse flicks
        if args.semantic_stress {
            let tsec = start.elapsed().as_secs_f64();
            // 1.2s fast bursts separated by 2.4s calm windows (exceeds 500ms dwell; allows 2000ms calm return)
            let cycle = tsec % 3.6;
            let burst = cycle < 1.2;
            if burst {
                signals.mouse_velocity = 1800.0; signals.mouse_acceleration = 12000.0; signals.apm = 260.0; signals.scene_change_rate = 0.45;
            } else {
                signals.mouse_velocity = 40.0; signals.mouse_acceleration = 200.0; signals.apm = 20.0; signals.scene_change_rate = 0.02;
            }
        }
        signals.gpu_temp_c = last_gpu.temp_c; signals.gpu_power_w = last_gpu.power_w; signals.vram_used_mb = last_gpu.used_mb;
        let now_ms = start.elapsed().as_secs_f64() * 1000.0;
        let (_out, latency, origin, dec) = if bypass {
            let mut f = prev_frame;
            f.origin = FrameOrigin::Duplicated;
            f.index = out_index;
            let d = sw.elapsed_ms();
            let dec = governor.sample_v3(d, last_gpu.used_mb, 0.0, 0, &signals, 8.3, now_ms);
            let o = f.origin;
            (f, d, o, dec)
        } else {
            let est = motion.estimate(&prev_frame, &cur);
            signals.scene_change_rate = signals.scene_change_rate.max(est.complexity as f64);
            let syn = temporal.synthesize(&prev_frame, &cur, &est, t_val, active_synth, out_index);
            let (o, _sal) = detail.refine(&syn.frame, est.complexity, run_detail);
            let d = sw.elapsed_ms();
            let dec = governor.sample_v3(d, last_gpu.used_mb, est.complexity, 0, &signals, 8.3, now_ms);
            let origin = o.origin;
            (o, d, origin, dec)
        };

        bypass = !dec.run_synth;
        run_detail = dec.run_detail;
        telemetry.governor = format!("{}|{}", dec.state.as_str(), dec.active_mode.as_str());
        last_switch_reason = dec.reason.clone();
        if dec.active_mode != active_mode {
            active_mode = dec.active_mode;
            active_synth = cfg.synthesis_for(active_mode);
        }
        t_val = dec.t_value;
        if (dec.flow_scale - active_flow).abs() > 0.02 {
            active_flow = dec.flow_scale;
            let mut scaled = cfg.clone();
            scaled.flow_scale = active_flow;
            motion = MotionEstimator::from_config(&scaled);
        }

        out_index += 1;
        telemetry.record(origin, latency);

        if std::env::var("KAIROS_DEBUG").is_ok()
            && (out_index <= 6 || dec.reason.contains("probe") || dec.reason.contains("upgrade"))
        {
            eprintln!(
                "dbg f={} bypass_next={} state={} flow={:.2} d={:.2} origin={:?} reason={}",
                out_index,
                bypass,
                dec.state.as_str(),
                dec.flow_scale,
                latency,
                origin,
                dec.reason
            );
        }

        if pacer.is_stale(cur.qpc, 60.0) {
            telemetry.record_drop();
        } else {
            pacer.wait_next();
        }
        prev = Some(cur);

        gpu_counter += 1;
        if gpu_counter % 60 == 0 {
            // nvidia-smi is a subprocess; sample rarely so telemetry never dominates.
            last_gpu = sample_gpu();
            telemetry.vram_used_mb = last_gpu.used_mb;
            telemetry.gpu_temp_c = last_gpu.temp_c;
            telemetry.gpu_clock_mhz = last_gpu.clock_mhz;
            telemetry.gpu_util = last_gpu.util_pct;
        }
        if gpu_counter % 3 == 0 {
            let dash = telemetry.dashboard();
            let _ = execute!(stdout(), MoveTo(0, 0), Clear(ClearType::All));
            print!("{}", dash);
            println!("| mode {:<11} t={:.2} flow={:.2} switches={} reason: {}", active_mode.as_str(), t_val, active_flow, governor.mode_switches(), last_switch_reason.chars().take(52).collect::<String>());
            let _ = stdout().flush();
        }
    }

    stop.store(true, Ordering::Relaxed);
    let _ = capture_handle.join();
    let _ = execute!(stdout(), Show, MoveTo(0, 14));

    let snap = telemetry.snapshot();
    println!("\nKAIROS live summary");
    println!(
        "  frames {}  dropped {}  EMA {:.2} ms  p95 {:.2} ms  in {:.1} fps  out {:.1} fps",
        snap.frames, snap.dropped, snap.ema_ms, snap.p95_ms, snap.input_fps, snap.output_fps
    );
    println!(
        "  origin native/interp/extrap/dup = {}/{}/{}/{}",
        snap.origin_native,
        snap.origin_interpolated,
        snap.origin_extrapolated,
        snap.origin_duplicated
    );
    println!(
        "  governor {}  avg flow scale {:.2}  bypass rate {:.3}",
        governor.state.as_str(),
        governor.avg_flow_scale(),
        governor.bypass_rate()
    );

    let json = serde_json::json!({
        "source": args.source,
        "mode": mode.as_str(),
        "active_mode_final": active_mode.as_str(),
        "provider": cfg.flow_provider.as_str(),
        "overlay": args.overlay,
        "semantic_stress": args.semantic_stress,
        "resolution": format!("{}x{}", cfg.width, cfg.height),
        "target_hz": round2(target_hz),
        "snapshot": snap,
        "governor_avg_flow_scale": round2(governor.avg_flow_scale()),
        "governor_bypass_rate": round2(governor.bypass_rate()),
        "governor_final_state": governor.state.as_str(),
        "mode_switches": governor.mode_switches(),
        "t_final": round2(governor.t_current()),
        "dwell_policy_ms": {"to_competitive": 500, "to_quality": 2000, "t_ramp_ms": 100}
    });
    if let Some(parent) = Path::new(&args.out).parent() {
        let _ = fs::create_dir_all(parent);
    }
    fs::write(&args.out, serde_json::to_string_pretty(&json)?)?;
    println!("wrote {}", args.out);
    Ok(())
}
