//! Local hardware audit: CPU, RAM, GPU and driver, sampled via documented,
//! read-only system queries (`nvidia-smi` and CIM).

use std::process::Command;
use std::time::{SystemTime, UNIX_EPOCH};

use serde::Serialize;

#[derive(Clone, Debug, Serialize, Default)]
pub struct GpuSample {
    pub name: String,
    pub total_mb: f64,
    pub used_mb: f64,
    pub temp_c: f64,
    pub clock_mhz: f64,
    pub util_pct: f64,
    pub power_w: f64,
    pub power_limit_w: f64,
    pub driver: String,
    pub cuda: String,
}

#[derive(Clone, Debug, Serialize, Default)]
pub struct HardwareInfo {
    pub cpu: String,
    pub logical_cores: usize,
    pub ram_gb: f64,
    pub os: String,
    pub gpu: GpuSample,
}

fn ps_query(expr: &str) -> Option<String> {
    let out = Command::new("powershell")
        .args(["-NoProfile", "-NonInteractive", "-Command", expr])
        .output()
        .ok()?;
    if out.status.success() {
        let s = String::from_utf8_lossy(&out.stdout).trim().to_string();
        if s.is_empty() {
            None
        } else {
            Some(s)
        }
    } else {
        None
    }
}

fn parse_num(parts: &[&str], i: usize) -> f64 {
    parts
        .get(i)
        .and_then(|s| s.trim().parse::<f64>().ok())
        .unwrap_or(0.0)
}

/// Sample the primary NVIDIA GPU. Returns a zeroed struct if unavailable.
pub fn sample_gpu() -> GpuSample {
    let out = Command::new("nvidia-smi")
        .args([
            "--query-gpu=name,memory.total,memory.used,temperature.gpu,clocks.current.graphics,utilization.gpu,power.draw,power.limit,driver_version",
            "--format=csv,noheader,nounits",
        ])
        .output();
    let out = match out {
        Ok(o) if o.status.success() => o,
        _ => return GpuSample::default(),
    };
    let text = String::from_utf8_lossy(&out.stdout);
    let line = text.lines().next().unwrap_or("");
    let parts: Vec<&str> = line.split(',').map(|s| s.trim()).collect();
    GpuSample {
        name: parts.first().map(|s| s.to_string()).unwrap_or_default(),
        total_mb: parse_num(&parts, 1),
        used_mb: parse_num(&parts, 2),
        temp_c: parse_num(&parts, 3),
        clock_mhz: parse_num(&parts, 4),
        util_pct: parse_num(&parts, 5),
        power_w: parse_num(&parts, 6),
        power_limit_w: parse_num(&parts, 7),
        driver: parts.get(8).map(|s| s.to_string()).unwrap_or_default(),
        cuda: String::new(),
    }
}

/// Parse the CUDA UMD version from the `nvidia-smi` banner.
fn cuda_version() -> String {
    let out = match Command::new("nvidia-smi").output() {
        Ok(o) if o.status.success() => o,
        _ => return String::new(),
    };
    let text = String::from_utf8_lossy(&out.stdout);
    for line in text.lines() {
        if let Some(pos) = line.find("CUDA") {
            let rest = &line[pos..];
            if let Some(vpos) = rest.find("Version:") {
                let v = rest[vpos + "Version:".len()..].trim();
                return v
                    .split_whitespace()
                    .next()
                    .unwrap_or("")
                    .trim_end_matches('|')
                    .trim()
                    .to_string();
            }
        }
    }
    String::new()
}

pub fn collect() -> HardwareInfo {
    let logical_cores = std::thread::available_parallelism()
        .map(|n| n.get())
        .unwrap_or(0);
    let cpu = ps_query("(Get-CimInstance Win32_Processor).Name")
        .unwrap_or_else(|| "unknown".to_string());
    let ram_bytes: f64 = ps_query("(Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory")
        .and_then(|s| s.trim().parse::<f64>().ok())
        .unwrap_or(0.0);
    let ram_gb = ram_bytes / 1024.0 / 1024.0 / 1024.0;

    let mut gpu = sample_gpu();
    gpu.cuda = cuda_version();

    HardwareInfo {
        cpu: cpu.trim().to_string(),
        logical_cores,
        ram_gb: round1(ram_gb),
        os: format!(
            "{} {} ({})",
            os_name(),
            std::env::consts::ARCH,
            std::env::consts::OS
        ),
        gpu,
    }
}

fn os_name() -> String {
    ps_query("(Get-CimInstance Win32_OperatingSystem).Caption")
        .map(|s| s.trim().to_string())
        .unwrap_or_else(|| std::env::consts::OS.to_string())
}

pub fn round1(v: f64) -> f64 {
    if !v.is_finite() {
        return 0.0;
    }
    (v * 10.0).round() / 10.0
}

pub fn round2(v: f64) -> f64 {
    if !v.is_finite() {
        return 0.0;
    }
    (v * 100.0).round() / 100.0
}

pub fn round3(v: f64) -> f64 {
    if !v.is_finite() {
        return 0.0;
    }
    (v * 1000.0).round() / 1000.0
}

/// ISO-8601 UTC timestamp without external crates.
pub fn timestamp_utc() -> String {
    let secs = SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map(|d| d.as_secs() as i64)
        .unwrap_or(0);
    let days = secs.div_euclid(86_400);
    let rem = secs.rem_euclid(86_400);
    let (hh, mm, ss) = (rem / 3600, (rem % 3600) / 60, rem % 60);

    let z = days + 719_468;
    let era = if z >= 0 { z } else { z - 146_096 } / 146_097;
    let doe = z - era * 146_097;
    let yoe = (doe - doe / 1460 + doe / 36_524 - doe / 146_096) / 365;
    let y = yoe + era * 400;
    let doy = doe - (365 * yoe + yoe / 4 - yoe / 100);
    let mp = (5 * doy + 2) / 153;
    let d = doy - (153 * mp + 2) / 5 + 1;
    let mo = if mp < 10 { mp + 3 } else { mp - 9 };
    let yy = if mo <= 2 { y + 1 } else { y };

    format!(
        "{:04}-{:02}-{:02}T{:02}:{:02}:{:02}Z",
        yy, mo, d, hh, mm, ss
    )
}
