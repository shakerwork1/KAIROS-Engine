//! Hardware / capability audit.

use anyhow::Result;

use kairos_core::{Config, Mode, Synthesis, PROJECT, TAGLINE, VERSION};

use crate::gpu::probe_adapters;
use crate::hardware::collect;

pub fn run() -> Result<()> {
    let hw = collect();
    println!("{} v{} — {}", PROJECT, VERSION, TAGLINE);
    println!("  author            : {}", kairos_core::AUTHOR);
    println!("  affiliation       : {}", kairos_core::AFFILIATION);
    println!("  nature            : {}", kairos_core::PROJECT_NATURE);
    println!("  project root      : KAIROS Rust workspace");
    println!("  cpu               : {} ({} logical cores)", hw.cpu, hw.logical_cores);
    println!("  ram               : {:.1} GB", hw.ram_gb);
    println!("  os                : {}", hw.os);
    println!(
        "  gpu               : {}",
        if hw.gpu.name.is_empty() {
            "unavailable"
        } else {
            &hw.gpu.name
        }
    );
    println!(
        "  vram              : {:.0} / {:.0} MB used",
        hw.gpu.used_mb, hw.gpu.total_mb
    );
    println!("  driver / cuda     : {} / {}", hw.gpu.driver, hw.gpu.cuda);
    println!(
        "  temp / clock / pwr: {:.0} C  {:.0} MHz  {:.1} W / {:.0} W",
        hw.gpu.temp_c, hw.gpu.clock_mhz, hw.gpu.power_w, hw.gpu.power_limit_w
    );

    println!("  wgpu adapters (DX12 / Vulkan probe):");
    let adapters = probe_adapters();
    if adapters.is_empty() {
        println!("    (none — GPU compute path is DESIGNED; CPU reference active)");
    }
    for a in &adapters {
        println!(
            "    - {:<42} [{}, {}] compute wg {}x{}x{}",
            a.name,
            a.backend,
            a.device_type,
            a.max_compute_size_x,
            a.max_compute_size_y,
            a.max_compute_invocations
        );
    }

    println!("  governor budgets:");
    for m in [Mode::Competitive, Mode::Quality, Mode::Offline, Mode::Auto] {
        let cfg = Config::for_mode(1280, 720, m);
        let active = match m { Mode::Auto => Mode::Quality, x => x };
        println!(
            "    {:<12} budget {:>5.1} ms  target {:>3.0} Hz  flow {:>3.0}%  synthesis {}{}",
            m.as_str(),
            cfg.budget_ms_for(active),
            active.target_hz(),
            cfg.flow_scale * 100.0,
            match cfg.synthesis_for(active) { Synthesis::Interpolate => "interpolate", Synthesis::Extrapolate => "extrapolate" },
            if m == Mode::Auto { " (semantic 500/2000ms dwell, t ramp 1.2->1.5)" } else { "" }
        );
    }
    println!("  vram synthesis ceiling: 2560 MB (game retains headroom)");
    println!("  presentation (v3):  CASO/Flip-Discard = DESIGNED (runtime query hook; DXGI single-copy swapchain pending integration)");
    println!("  overlay HUD:        opt-in --overlay (DESIGNED; click-through WS_EX_LAYERED/TRANSPARENT/NOACTIVATE)");
    println!("  sidecar:            KAIROS_SIDECAR_V1 protocol IMPLEMENTED (shared-memory mapping integration point)");
    println!("  flow providers:     ffx_wgsl_hierarchical (default, cross-vendor) | tiled_fp16_shared_memory (high-speed)");
    Ok(())
}
