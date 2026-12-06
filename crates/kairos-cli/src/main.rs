//! KAIROS command line interface.

mod bench;
mod bench_gpu;
mod gpu;
mod hardware;
mod info;
mod live;

use clap::{Parser, Subcommand};
use kairos_core::{PROJECT, VERSION};

#[derive(Parser)]
#[command(
    name = "kairos",
    version = VERSION,
    about = "KAIROS — real-time frame synthesis & low-latency pacing engine",
    long_about = "KAIROS is a six-plane, zero-copy-oriented frame synthesis and low-latency presentation architecture. \
                  This build ships a measured CPU-reference pipeline plus a GPU (DX12/Vulkan) adapter probe, \
                  a reproducible benchmark harness, and a live telemetry loop."
)]
struct Cli {
    #[command(subcommand)]
    command: Command,
}

#[derive(Subcommand)]
enum Command {
    /// Audit local hardware, GPU adapters, and governor budgets.
    Info,
    /// Run the reproducible 720p / 1080p benchmark matrix and write results.json.
    Bench(bench::BenchArgs),
    /// Run the live low-latency loop with the telemetry dashboard.
    Live(live::LiveArgs),
}

fn main() -> anyhow::Result<()> {
    let cli = Cli::parse();
    match cli.command {
        Command::Info => info::run()?,
        Command::Bench(args) => bench::run(args)?,
        Command::Live(args) => live::run(args)?,
    }
    Ok(())
}

#[allow(dead_code)]
fn banner() -> String {
    format!("{} {}", PROJECT, VERSION)
}
