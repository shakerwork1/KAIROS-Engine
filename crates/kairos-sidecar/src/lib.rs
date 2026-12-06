//! KAIROS Engine Sidecar Protocol (v1)
//!
//! Lightweight shared-memory ring/header so indie engines (Godot/Unity/Unreal)
//! can optionally pass camera + depth priors for zero-artifact reprojection.
//! Ring 3 only, no hooks.

use serde::{Deserialize, Serialize};

pub const MAGIC: u32 = 0x4B53_5631; // "KSV1"
pub const VERSION: u16 = 1;

#[repr(C)]
#[derive(Clone, Copy, Debug, Serialize, Deserialize, Default)]
pub struct SidecarHeader {
    pub magic: u32,
    pub version: u16,
    pub flags: u16,
    pub frame_index: u64,
    pub qpc_ticks: i64,
    /// Row-major 4x4 camera view-projection matrix.
    pub view_proj: [f32; 16],
    /// Optional previous frame view-projection (for motion reprojection).
    pub prev_view_proj: [f32; 16],
    pub depth_width: u32,
    pub depth_height: u32,
    pub depth_format: u32, // 0=none, 1=r32f, 2=d24s8
    pub reserved: u32,
}

impl SidecarHeader {
    pub fn new(frame_index: u64, qpc_ticks: i64, view_proj: [f32; 16]) -> Self {
        Self {
            magic: MAGIC,
            version: VERSION,
            flags: 0,
            frame_index,
            qpc_ticks,
            view_proj,
            prev_view_proj: view_proj,
            depth_width: 0,
            depth_height: 0,
            depth_format: 0,
            reserved: 0,
        }
    }

    pub fn is_valid(&self) -> bool {
        self.magic == MAGIC && self.version == VERSION
    }
}

#[derive(Clone, Debug, Default, Serialize, Deserialize)]
pub struct SidecarSnapshot {
    pub header: SidecarHeader,
    pub available: bool,
}

/// In-process stand-in for the shared-memory ring. Real deployment maps a named
/// file mapping (`Local\\KAIROS_SIDECAR_V1`) with this header as the first slot.
#[derive(Default)]
pub struct SidecarReader {
    last: Option<SidecarHeader>,
}

impl SidecarReader {
    pub fn new() -> Self {
        Self::default()
    }

    /// Poll the sidecar (non-blocking). In this build returns the last published
    /// in-process header; OS shared-memory mapping is the integration point.
    pub fn poll(&mut self) -> SidecarSnapshot {
        match self.last {
            Some(h) => SidecarSnapshot {
                header: h,
                available: h.is_valid(),
            },
            None => SidecarSnapshot::default(),
        }
    }

    pub fn publish_local(&mut self, header: SidecarHeader) {
        self.last = Some(header);
    }
}
