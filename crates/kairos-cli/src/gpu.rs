//! GPU probe: wgpu adapter enumeration across DX12 / Vulkan.

use serde::Serialize;

#[derive(Clone, Debug, Serialize, Default)]
pub struct AdapterRecord {
    pub name: String,
    pub backend: String,
    pub device_type: String,
    pub driver: String,
    pub driver_info: String,
    pub vendor: u32,
    pub max_compute_invocations: u32,
    pub max_compute_size_x: u32,
    pub max_compute_size_y: u32,
    pub features_bits: u64,
}

/// Enumerate every GPU adapter visible through wgpu (DX12, Vulkan, etc.).
pub fn probe_adapters() -> Vec<AdapterRecord> {
    let instance = wgpu::Instance::default();
    let adapters = instance.enumerate_adapters(wgpu::Backends::all());
    adapters
        .into_iter()
        .map(|a| {
            let info = a.get_info();
            let limits = a.limits();
            let features = a.features();
            AdapterRecord {
                name: info.name,
                backend: format!("{:?}", info.backend),
                device_type: format!("{:?}", info.device_type),
                driver: info.driver,
                driver_info: info.driver_info,
                vendor: info.vendor,
                max_compute_invocations: limits.max_compute_invocations_per_workgroup,
                max_compute_size_x: limits.max_compute_workgroup_size_x,
                max_compute_size_y: limits.max_compute_workgroup_size_y,
                features_bits: features.bits(),
            }
        })
        .collect()
}
