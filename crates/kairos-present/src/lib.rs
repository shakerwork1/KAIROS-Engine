//! P5 — Presentation & Telemetry
//!
//! VRR-aware pacing, stale-frame dropping, transparent frame-origin accounting,
//! a lock-free frame hand-off queue, MMCSS "Games" thread priority, and a live
//! CLI telemetry model.

pub mod mmcss;
pub mod pacer;
pub mod ring;
pub mod telemetry;

pub use mmcss::{enter_game_mode, MmcssGuard};
pub use pacer::Pacer;
pub use ring::{frame_queue, frame_queue_parts, FrameQueue};
pub use telemetry::{Snapshot, Telemetry};
