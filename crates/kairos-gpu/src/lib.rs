//! KAIROS v2 — GPU synthesis plane.
//!
//! This crate owns the measured wgpu compute pipeline:
//!
//! 1. `flow_main` (dispatched twice, A→B and B→A) performs reduced-resolution
//!    SAD block matching entirely on the GPU.
//! 2. `warp_main` is a *single fused pass*: forward/backward consistency,
//!    occlusion/ghosting guard, interpolation or extrapolation warp, and luma
//!    high-pass detail transfer.
//!
//! Provenance: kernels execute on the selected hardware adapter and are timed
//! with GPU timestamp queries where supported. Textures are uploaded from the
//! deterministic synthetic source for the benchmark; the zero-copy DXGI capture
//! hand-off is a designed path (see `docs/PHASE2_FEASIBILITY.md`).

use std::sync::mpsc;
use std::time::Instant;

use anyhow::{anyhow, Result};
use kairos_core::timing::now_qpc;
use kairos_core::{Config, Frame, FrameOrigin, Synthesis};
use serde::Serialize;

const PARAMS_FLOATS: usize = 12;
const PARAMS_BYTES: usize = PARAMS_FLOATS * 4;

/// Provenance-preserving description of the compute device actually used.
#[derive(Clone, Debug, Serialize, Default)]
pub struct GpuInfo {
    pub name: String,
    pub backend: String,
    pub device_type: String,
    pub driver: String,
    pub driver_info: String,
    pub vendor: u32,
    pub timestamp_supported: bool,
    pub max_storage_buffers: u32,
    pub max_compute_invocations: u32,
    pub max_texture_dimension_2d: u32,
}

/// Per-frame result with the timing decomposition measured on hardware.
pub struct GpuOutput {
    pub frame: Frame,
    /// GPU-only time for the three dispatches (timestamp queries).
    pub gpu_ms: f64,
    pub flow_fwd_ms: f64,
    pub flow_bwd_ms: f64,
    pub warp_ms: f64,
    /// Host-side RGB→RGBA pack + texture upload.
    pub upload_ms: f64,
    /// Submit → GPU completion → mapped read-back (includes RDMA over PCIe).
    pub readback_ms: f64,
    /// Full host-observed round trip.
    pub e2e_ms: f64,
    pub timestamp_supported: bool,
}

/// Owns the device, pipelines and the per-resolution resident resources.
pub struct GpuEngine {
    device: wgpu::Device,
    queue: wgpu::Queue,
    info: GpuInfo,
    flow_bgl: wgpu::BindGroupLayout,
    warp_bgl: wgpu::BindGroupLayout,
    flow_pipeline: wgpu::ComputePipeline,
    warp_pipeline: wgpu::ComputePipeline,
    resident: Option<Resident>,
}

struct Resident {
    w: u32,
    h: u32,
    bw: u32,
    bh: u32,
    block: u32,
    radius: f32,
    scale: f32,

    rgba_a: Vec<u8>,
    rgba_b: Vec<u8>,
    rgb_out: Vec<u8>,

    tex_a: wgpu::Texture,
    tex_b: wgpu::Texture,
    out_tex: wgpu::Texture,

    params: wgpu::Buffer,
    staging: wgpu::Buffer,
    padded_row: u32,

    flow_bg_fwd: wgpu::BindGroup,
    flow_bg_bwd: wgpu::BindGroup,
    warp_bg: wgpu::BindGroup,

    query_set: wgpu::QuerySet,
    query_buf: wgpu::Buffer,
    query_read: wgpu::Buffer,
}

fn div8(n: u32) -> u32 {
    n.div_ceil(8)
}

fn pack_rgba(frame: &Frame, out: &mut Vec<u8>) {
    let n = frame.width * frame.height;
    out.clear();
    out.reserve(n * 4);
    for px in frame.data.chunks_exact(3) {
        out.push(px[0]);
        out.push(px[1]);
        out.push(px[2]);
        out.push(255);
    }
}

fn upload_texture(queue: &wgpu::Queue, tex: &wgpu::Texture, data: &[u8], w: u32, h: u32) {
    queue.write_texture(
        wgpu::ImageCopyTexture {
            texture: tex,
            mip_level: 0,
            origin: wgpu::Origin3d::ZERO,
            aspect: wgpu::TextureAspect::All,
        },
        data,
        wgpu::ImageDataLayout {
            offset: 0,
            bytes_per_row: Some(w * 4),
            rows_per_image: Some(h),
        },
        wgpu::Extent3d {
            width: w,
            height: h,
            depth_or_array_layers: 1,
        },
    );
}

fn make_color_texture(device: &wgpu::Device, w: u32, h: u32, label: &str) -> wgpu::Texture {
    device.create_texture(&wgpu::TextureDescriptor {
        label: Some(label),
        size: wgpu::Extent3d {
            width: w,
            height: h,
            depth_or_array_layers: 1,
        },
        mip_level_count: 1,
        sample_count: 1,
        dimension: wgpu::TextureDimension::D2,
        format: wgpu::TextureFormat::Rgba8Unorm,
        usage: wgpu::TextureUsages::TEXTURE_BINDING | wgpu::TextureUsages::COPY_DST,
        view_formats: &[],
    })
}

impl Resident {
    fn new(
        device: &wgpu::Device,
        cfg: &Config,
        flow_bgl: &wgpu::BindGroupLayout,
        warp_bgl: &wgpu::BindGroupLayout,
    ) -> Self {
        let w = cfg.width as u32;
        let h = cfg.height as u32;
        let block = 4u32;
        let scale = cfg.flow_scale as f32;
        let radius = cfg.search_radius.clamp(2, 4) as f32;
        let bw = (((w as f32 * scale) / block as f32).ceil() as u32).max(1);
        let bh = (((h as f32 * scale) / block as f32).ceil() as u32).max(1);

        let tex_a = make_color_texture(device, w, h, "kairos-a");
        let tex_b = make_color_texture(device, w, h, "kairos-b");
        let out_tex = device.create_texture(&wgpu::TextureDescriptor {
            label: Some("kairos-out"),
            size: wgpu::Extent3d {
                width: w,
                height: h,
                depth_or_array_layers: 1,
            },
            mip_level_count: 1,
            sample_count: 1,
            dimension: wgpu::TextureDimension::D2,
            format: wgpu::TextureFormat::Rgba8Unorm,
            usage: wgpu::TextureUsages::STORAGE_BINDING | wgpu::TextureUsages::COPY_SRC,
            view_formats: &[],
        });

        let a_view = tex_a.create_view(&wgpu::TextureViewDescriptor::default());
        let b_view = tex_b.create_view(&wgpu::TextureViewDescriptor::default());
        let out_view = out_tex.create_view(&wgpu::TextureViewDescriptor::default());

        let sampler = device.create_sampler(&wgpu::SamplerDescriptor {
            label: Some("kairos-bilinear-clamp"),
            address_mode_u: wgpu::AddressMode::ClampToEdge,
            address_mode_v: wgpu::AddressMode::ClampToEdge,
            address_mode_w: wgpu::AddressMode::ClampToEdge,
            mag_filter: wgpu::FilterMode::Linear,
            min_filter: wgpu::FilterMode::Linear,
            mipmap_filter: wgpu::FilterMode::Nearest,
            lod_min_clamp: 0.0,
            lod_max_clamp: 1.0,
            compare: None,
            anisotropy_clamp: 1,
            border_color: None,
        });

        let flow_bytes = (bw as u64) * (bh as u64) * 8;
        let flow_fwd = device.create_buffer(&wgpu::BufferDescriptor {
            label: Some("kairos-flow-fwd"),
            size: flow_bytes,
            usage: wgpu::BufferUsages::STORAGE,
            mapped_at_creation: false,
        });
        let flow_bwd = device.create_buffer(&wgpu::BufferDescriptor {
            label: Some("kairos-flow-bwd"),
            size: flow_bytes,
            usage: wgpu::BufferUsages::STORAGE,
            mapped_at_creation: false,
        });
        let params = device.create_buffer(&wgpu::BufferDescriptor {
            label: Some("kairos-params"),
            size: PARAMS_BYTES as u64,
            usage: wgpu::BufferUsages::UNIFORM | wgpu::BufferUsages::COPY_DST,
            mapped_at_creation: false,
        });

        let padded_row = (w * 4).div_ceil(256) * 256;
        let staging = device.create_buffer(&wgpu::BufferDescriptor {
            label: Some("kairos-staging"),
            size: (padded_row as u64) * (h as u64),
            usage: wgpu::BufferUsages::MAP_READ | wgpu::BufferUsages::COPY_DST,
            mapped_at_creation: false,
        });

        let flow_bg_layout = flow_bgl;
        let warp_bg_layout = warp_bgl;

        let flow_bg_fwd = device.create_bind_group(&wgpu::BindGroupDescriptor {
            label: Some("kairos-flow-fwd-bg"),
            layout: flow_bg_layout,
            entries: &[
                wgpu::BindGroupEntry {
                    binding: 0,
                    resource: wgpu::BindingResource::TextureView(&a_view),
                },
                wgpu::BindGroupEntry {
                    binding: 1,
                    resource: wgpu::BindingResource::TextureView(&b_view),
                },
                wgpu::BindGroupEntry {
                    binding: 2,
                    resource: wgpu::BindingResource::Buffer(flow_fwd.as_entire_buffer_binding()),
                },
                wgpu::BindGroupEntry {
                    binding: 3,
                    resource: wgpu::BindingResource::Buffer(params.as_entire_buffer_binding()),
                },
            ],
        });
        let flow_bg_bwd = device.create_bind_group(&wgpu::BindGroupDescriptor {
            label: Some("kairos-flow-bwd-bg"),
            layout: flow_bg_layout,
            entries: &[
                wgpu::BindGroupEntry {
                    binding: 0,
                    resource: wgpu::BindingResource::TextureView(&b_view),
                },
                wgpu::BindGroupEntry {
                    binding: 1,
                    resource: wgpu::BindingResource::TextureView(&a_view),
                },
                wgpu::BindGroupEntry {
                    binding: 2,
                    resource: wgpu::BindingResource::Buffer(flow_bwd.as_entire_buffer_binding()),
                },
                wgpu::BindGroupEntry {
                    binding: 3,
                    resource: wgpu::BindingResource::Buffer(params.as_entire_buffer_binding()),
                },
            ],
        });
        let warp_bg = device.create_bind_group(&wgpu::BindGroupDescriptor {
            label: Some("kairos-warp-bg"),
            layout: warp_bg_layout,
            entries: &[
                wgpu::BindGroupEntry {
                    binding: 0,
                    resource: wgpu::BindingResource::TextureView(&a_view),
                },
                wgpu::BindGroupEntry {
                    binding: 1,
                    resource: wgpu::BindingResource::TextureView(&b_view),
                },
                wgpu::BindGroupEntry {
                    binding: 2,
                    resource: wgpu::BindingResource::Buffer(flow_fwd.as_entire_buffer_binding()),
                },
                wgpu::BindGroupEntry {
                    binding: 3,
                    resource: wgpu::BindingResource::Buffer(params.as_entire_buffer_binding()),
                },
                wgpu::BindGroupEntry {
                    binding: 4,
                    resource: wgpu::BindingResource::Buffer(flow_bwd.as_entire_buffer_binding()),
                },
                wgpu::BindGroupEntry {
                    binding: 5,
                    resource: wgpu::BindingResource::TextureView(&out_view),
                },
                wgpu::BindGroupEntry {
                    binding: 6,
                    resource: wgpu::BindingResource::Sampler(&sampler),
                },
            ],
        });

        // Keep the pipeline layouts recoverable from the bind groups by
        // re-creating them in the engine; these locals are returned via the
        // `ResidentBgls` side-channel instead.
        let query_set = device.create_query_set(&wgpu::QuerySetDescriptor {
            label: Some("kairos-ts"),
            ty: wgpu::QueryType::Timestamp,
            count: 4,
        });
        let query_buf = device.create_buffer(&wgpu::BufferDescriptor {
            label: Some("kairos-ts-resolve"),
            size: 4 * 8,
            usage: wgpu::BufferUsages::QUERY_RESOLVE
                | wgpu::BufferUsages::COPY_DST
                | wgpu::BufferUsages::COPY_SRC,
            mapped_at_creation: false,
        });
        let query_read = device.create_buffer(&wgpu::BufferDescriptor {
            label: Some("kairos-ts-read"),
            size: 4 * 8,
            usage: wgpu::BufferUsages::MAP_READ | wgpu::BufferUsages::COPY_DST,
            mapped_at_creation: false,
        });

        Self {
            w,
            h,
            bw,
            bh,
            block,
            radius,
            scale,
            rgba_a: vec![0u8; (w as usize) * (h as usize) * 4],
            rgba_b: vec![0u8; (w as usize) * (h as usize) * 4],
            rgb_out: vec![0u8; (w as usize) * (h as usize) * 3],
            tex_a,
            tex_b,
            out_tex,
            params,
            staging,
            padded_row,
            flow_bg_fwd,
            flow_bg_bwd,
            warp_bg,
            query_set,
            query_buf,
            query_read,
        }
    }
}

impl GpuEngine {
    /// Create the highest-performance adapter and request timestamp queries
    /// when the hardware exposes them.
    pub fn new() -> Result<Self> {
        let instance = wgpu::Instance::default();
        let adapter = pollster::block_on(instance.request_adapter(&wgpu::RequestAdapterOptions {
            power_preference: wgpu::PowerPreference::HighPerformance,
            compatible_surface: None,
            force_fallback_adapter: false,
        }))
        .ok_or_else(|| anyhow!("no suitable GPU adapter"))?;

        let raw = adapter.get_info();
        let supported = adapter.features();
        let mut want = wgpu::Features::empty();
        let timestamp_supported = supported.contains(wgpu::Features::TIMESTAMP_QUERY)
            && supported.contains(wgpu::Features::TIMESTAMP_QUERY_INSIDE_ENCODERS);
        if timestamp_supported {
            want |= wgpu::Features::TIMESTAMP_QUERY;
            want |= wgpu::Features::TIMESTAMP_QUERY_INSIDE_ENCODERS;
        }

        let (device, queue) = pollster::block_on(adapter.request_device(
            &wgpu::DeviceDescriptor {
                label: Some("kairos-gpu-v2"),
                required_features: want,
                required_limits: adapter.limits(),
                memory_hints: wgpu::MemoryHints::Performance,
            },
            None,
        ))?;

        let shader = device.create_shader_module(wgpu::ShaderModuleDescriptor {
            label: Some("kairos-synth"),
            source: wgpu::ShaderSource::Wgsl(include_str!("synth.wgsl").into()),
        });

        // Layouts must match the shader declarations and the bind groups we
        // create in `Resident`. They are rebuilt here so the pipelines can be
        // constructed before any resolution is known.
        let flow_bgl = device.create_bind_group_layout(&wgpu::BindGroupLayoutDescriptor {
            label: Some("kairos-flow-bgl"),
            entries: &[
                wgpu::BindGroupLayoutEntry {
                    binding: 0,
                    visibility: wgpu::ShaderStages::COMPUTE,
                    ty: wgpu::BindingType::Texture {
                        sample_type: wgpu::TextureSampleType::Float { filterable: true },
                        view_dimension: wgpu::TextureViewDimension::D2,
                        multisampled: false,
                    },
                    count: None,
                },
                wgpu::BindGroupLayoutEntry {
                    binding: 1,
                    visibility: wgpu::ShaderStages::COMPUTE,
                    ty: wgpu::BindingType::Texture {
                        sample_type: wgpu::TextureSampleType::Float { filterable: true },
                        view_dimension: wgpu::TextureViewDimension::D2,
                        multisampled: false,
                    },
                    count: None,
                },
                wgpu::BindGroupLayoutEntry {
                    binding: 2,
                    visibility: wgpu::ShaderStages::COMPUTE,
                    ty: wgpu::BindingType::Buffer {
                        ty: wgpu::BufferBindingType::Storage { read_only: false },
                        has_dynamic_offset: false,
                        min_binding_size: None,
                    },
                    count: None,
                },
                wgpu::BindGroupLayoutEntry {
                    binding: 3,
                    visibility: wgpu::ShaderStages::COMPUTE,
                    ty: wgpu::BindingType::Buffer {
                        ty: wgpu::BufferBindingType::Uniform,
                        has_dynamic_offset: false,
                        min_binding_size: None,
                    },
                    count: None,
                },
            ],
        });

        let warp_bgl = device.create_bind_group_layout(&wgpu::BindGroupLayoutDescriptor {
            label: Some("kairos-warp-bgl"),
            entries: &[
                wgpu::BindGroupLayoutEntry {
                    binding: 0,
                    visibility: wgpu::ShaderStages::COMPUTE,
                    ty: wgpu::BindingType::Texture {
                        sample_type: wgpu::TextureSampleType::Float { filterable: true },
                        view_dimension: wgpu::TextureViewDimension::D2,
                        multisampled: false,
                    },
                    count: None,
                },
                wgpu::BindGroupLayoutEntry {
                    binding: 1,
                    visibility: wgpu::ShaderStages::COMPUTE,
                    ty: wgpu::BindingType::Texture {
                        sample_type: wgpu::TextureSampleType::Float { filterable: true },
                        view_dimension: wgpu::TextureViewDimension::D2,
                        multisampled: false,
                    },
                    count: None,
                },
                wgpu::BindGroupLayoutEntry {
                    binding: 2,
                    visibility: wgpu::ShaderStages::COMPUTE,
                    ty: wgpu::BindingType::Buffer {
                        ty: wgpu::BufferBindingType::Storage { read_only: false },
                        has_dynamic_offset: false,
                        min_binding_size: None,
                    },
                    count: None,
                },
                wgpu::BindGroupLayoutEntry {
                    binding: 3,
                    visibility: wgpu::ShaderStages::COMPUTE,
                    ty: wgpu::BindingType::Buffer {
                        ty: wgpu::BufferBindingType::Uniform,
                        has_dynamic_offset: false,
                        min_binding_size: None,
                    },
                    count: None,
                },
                wgpu::BindGroupLayoutEntry {
                    binding: 4,
                    visibility: wgpu::ShaderStages::COMPUTE,
                    ty: wgpu::BindingType::Buffer {
                        ty: wgpu::BufferBindingType::Storage { read_only: false },
                        has_dynamic_offset: false,
                        min_binding_size: None,
                    },
                    count: None,
                },
                wgpu::BindGroupLayoutEntry {
                    binding: 5,
                    visibility: wgpu::ShaderStages::COMPUTE,
                    ty: wgpu::BindingType::StorageTexture {
                        access: wgpu::StorageTextureAccess::WriteOnly,
                        format: wgpu::TextureFormat::Rgba8Unorm,
                        view_dimension: wgpu::TextureViewDimension::D2,
                    },
                    count: None,
                },
                wgpu::BindGroupLayoutEntry {
                    binding: 6,
                    visibility: wgpu::ShaderStages::COMPUTE,
                    ty: wgpu::BindingType::Sampler(wgpu::SamplerBindingType::Filtering),
                    count: None,
                },
            ],
        });

        let flow_layout = device.create_pipeline_layout(&wgpu::PipelineLayoutDescriptor {
            label: Some("kairos-flow-pl"),
            bind_group_layouts: &[&flow_bgl],
            push_constant_ranges: &[],
        });
        let warp_layout = device.create_pipeline_layout(&wgpu::PipelineLayoutDescriptor {
            label: Some("kairos-warp-pl"),
            bind_group_layouts: &[&warp_bgl],
            push_constant_ranges: &[],
        });

        let flow_pipeline = device.create_compute_pipeline(&wgpu::ComputePipelineDescriptor {
            label: Some("kairos-flow"),
            layout: Some(&flow_layout),
            module: &shader,
            entry_point: "flow_main",
            compilation_options: Default::default(),
            cache: None,
        });
        let warp_pipeline = device.create_compute_pipeline(&wgpu::ComputePipelineDescriptor {
            label: Some("kairos-warp"),
            layout: Some(&warp_layout),
            module: &shader,
            entry_point: "warp_main",
            compilation_options: Default::default(),
            cache: None,
        });

        let limits = adapter.limits();
        let info = GpuInfo {
            name: raw.name,
            backend: format!("{:?}", raw.backend),
            device_type: format!("{:?}", raw.device_type),
            driver: raw.driver,
            driver_info: raw.driver_info,
            vendor: raw.vendor,
            timestamp_supported,
            max_storage_buffers: limits.max_storage_buffers_per_shader_stage,
            max_compute_invocations: limits.max_compute_invocations_per_workgroup,
            max_texture_dimension_2d: limits.max_texture_dimension_2d,
        };

        Ok(Self {
            device,
            queue,
            info,
            flow_bgl,
            warp_bgl,
            flow_pipeline,
            warp_pipeline,
            resident: None,
        })
    }

    pub fn info(&self) -> &GpuInfo {
        &self.info
    }

    /// Active flow-grid geometry: (bw, bh, block, scale, radius).
    pub fn debug_grid(&self) -> Option<(u32, u32, u32, f32, f32)> {
        self.resident
            .as_ref()
            .map(|r| (r.bw, r.bh, r.block, r.scale, r.radius))
    }

    pub fn ensure_resolution(&mut self, cfg: &Config) -> Result<()> {
        let ok = self
            .resident
            .as_ref()
            .map(|r| {
                (r.w as usize, r.h as usize) == (cfg.width, cfg.height)
                    && r.block == 4
                    && r.radius == cfg.search_radius.clamp(2, 4) as f32
                    && (r.scale as f64 - cfg.flow_scale).abs() < 1e-6
            })
            .unwrap_or(false);
        if !ok {
            self.resident = Some(Resident::new(
                &self.device,
                cfg,
                &self.flow_bgl,
                &self.warp_bgl,
            ));
        }
        Ok(())
    }

    fn write_params(queue: &wgpu::Queue, res: &Resident, t: f64, synth: Synthesis) {
        let mut p = [0f32; PARAMS_FLOATS];
        p[0] = res.w as f32;
        p[1] = res.h as f32;
        p[2] = res.bw as f32;
        p[3] = res.bh as f32;
        p[4] = res.block as f32;
        p[5] = res.radius;
        p[6] = t as f32;
        p[7] = match synth {
            Synthesis::Interpolate => 0.0,
            Synthesis::Extrapolate => 1.0,
        };
        p[8] = if p[7] < 0.5 { 0.8 } else { 0.55 };
        p[9] = 0.45;
        p[10] = 64.0;
        p[11] = res.scale;
        let mut bytes = [0u8; PARAMS_BYTES];
        for (i, v) in p.iter().enumerate() {
            bytes[i * 4..i * 4 + 4].copy_from_slice(&v.to_le_bytes());
        }
        queue.write_buffer(&res.params, 0, &bytes);
    }

    /// Run one GPU synthesis frame. Frames must be RGB8 and match the
    /// resolution configured at `ensure_resolution`.
    pub fn synthesize(
        &mut self,
        a: &Frame,
        b: &Frame,
        t: f64,
        synth: Synthesis,
        cfg: &Config,
    ) -> Result<GpuOutput> {
        if (a.width, a.height) != (cfg.width, cfg.height)
            || (b.width, b.height) != (cfg.width, cfg.height)
        {
            return Err(anyhow!(
                "frame dimensions {}x{} do not match configured {}x{}",
                a.width,
                a.height,
                cfg.width,
                cfg.height
            ));
        }
        self.ensure_resolution(cfg)?;
        let use_ts = self.info.timestamp_supported;
        let res = self.resident.as_mut().unwrap();

        let e2e_start = Instant::now();

        // Host-side pack + upload (kept out of the GPU timestamp window).
        let up0 = Instant::now();
        pack_rgba(a, &mut res.rgba_a);
        pack_rgba(b, &mut res.rgba_b);
        upload_texture(&self.queue, &res.tex_a, &res.rgba_a, res.w, res.h);
        upload_texture(&self.queue, &res.tex_b, &res.rgba_b, res.w, res.h);
        Self::write_params(&self.queue, res, t, synth);
        let upload_ms = up0.elapsed().as_secs_f64() * 1000.0;

        let mut encoder =
            self.device
                .create_command_encoder(&wgpu::CommandEncoderDescriptor {
                    label: Some("kairos-gpu-frame"),
                });

        if use_ts {
            encoder.write_timestamp(&res.query_set, 0);
        }
        {
            let mut pass = encoder.begin_compute_pass(&wgpu::ComputePassDescriptor {
                label: Some("kairos-flow-fwd"),
                timestamp_writes: None,
            });
            pass.set_pipeline(&self.flow_pipeline);
            pass.set_bind_group(0, &res.flow_bg_fwd, &[]);
            pass.dispatch_workgroups(div8(res.bw), div8(res.bh), 1);
        }
        if use_ts {
            encoder.write_timestamp(&res.query_set, 1);
        }
        {
            let mut pass = encoder.begin_compute_pass(&wgpu::ComputePassDescriptor {
                label: Some("kairos-flow-bwd"),
                timestamp_writes: None,
            });
            pass.set_pipeline(&self.flow_pipeline);
            pass.set_bind_group(0, &res.flow_bg_bwd, &[]);
            pass.dispatch_workgroups(div8(res.bw), div8(res.bh), 1);
        }
        if use_ts {
            encoder.write_timestamp(&res.query_set, 2);
        }
        {
            let mut pass = encoder.begin_compute_pass(&wgpu::ComputePassDescriptor {
                label: Some("kairos-warp"),
                timestamp_writes: None,
            });
            pass.set_pipeline(&self.warp_pipeline);
            pass.set_bind_group(0, &res.warp_bg, &[]);
            pass.dispatch_workgroups(div8(res.w), div8(res.h), 1);
        }
        if use_ts {
            encoder.write_timestamp(&res.query_set, 3);
        }

        encoder.copy_texture_to_buffer(
            wgpu::ImageCopyTexture {
                texture: &res.out_tex,
                mip_level: 0,
                origin: wgpu::Origin3d::ZERO,
                aspect: wgpu::TextureAspect::All,
            },
            wgpu::ImageCopyBuffer {
                buffer: &res.staging,
                layout: wgpu::ImageDataLayout {
                    offset: 0,
                    bytes_per_row: Some(res.padded_row),
                    rows_per_image: Some(res.h),
                },
            },
            wgpu::Extent3d {
                width: res.w,
                height: res.h,
                depth_or_array_layers: 1,
            },
        );
        if use_ts {
            encoder.resolve_query_set(&res.query_set, 0..4, &res.query_buf, 0);
            encoder.copy_buffer_to_buffer(&res.query_buf, 0, &res.query_read, 0, 4 * 8);
        }
        let cmd = encoder.finish();

        let rb0 = Instant::now();
        self.queue.submit(Some(cmd));

        let (tx, rx) = mpsc::channel();
        res.staging
            .slice(..)
            .map_async(wgpu::MapMode::Read, move |r| {
                let _ = tx.send(r);
            });
        let (qtx, qrx) = mpsc::channel();
        if use_ts {
            res.query_read
                .slice(..)
                .map_async(wgpu::MapMode::Read, move |r| {
                    let _ = qtx.send(r);
                });
        }
        self.device.poll(wgpu::Maintain::Wait);
        rx.recv()
            .map_err(|_| anyhow!("staging map channel closed"))?
            .map_err(|e| anyhow!("staging map failed: {e:?}"))?;

        let mut flow_fwd_ms = 0.0;
        let mut flow_bwd_ms = 0.0;
        let mut warp_ms = 0.0;
        let mut gpu_ms = 0.0;
        if use_ts {
            qrx.recv()
                .map_err(|_| anyhow!("timestamp map channel closed"))?
                .map_err(|e| anyhow!("timestamp map failed: {e:?}"))?;
            let period = self.queue.get_timestamp_period() as f64;
            {
                let slice = res.query_read.slice(..);
                let data = slice.get_mapped_range();
                let mut ts = [0u64; 4];
                for (i, slot) in ts.iter_mut().enumerate() {
                    let s = i * 8;
                    *slot = u64::from_le_bytes(data[s..s + 8].try_into().unwrap());
                }
                drop(data);
                res.query_read.unmap();
                let to_ms = |dt: u64| (dt as f64 * period) / 1e6;
                flow_fwd_ms = to_ms(ts[1].saturating_sub(ts[0]));
                flow_bwd_ms = to_ms(ts[2].saturating_sub(ts[1]));
                warp_ms = to_ms(ts[3].saturating_sub(ts[2]));
                gpu_ms = to_ms(ts[3].saturating_sub(ts[0]));
            }
        }

        {
            let slice = res.staging.slice(..);
            let data = slice.get_mapped_range();
            let w = res.w as usize;
            let h = res.h as usize;
            let row_bytes = w * 4;
            let padded = res.padded_row as usize;
            for y in 0..h {
                let start = y * padded;
                let row = &data[start..start + row_bytes];
                let dst = &mut res.rgb_out[y * w * 3..(y + 1) * w * 3];
                for x in 0..w {
                    let s = x * 4;
                    let d = x * 3;
                    dst[d] = row[s];
                    dst[d + 1] = row[s + 1];
                    dst[d + 2] = row[s + 2];
                }
            }
            drop(data);
            res.staging.unmap();
        }

        let readback_ms = rb0.elapsed().as_secs_f64() * 1000.0;
        let e2e_ms = e2e_start.elapsed().as_secs_f64() * 1000.0;

        let origin = match synth {
            Synthesis::Interpolate => FrameOrigin::Interpolated,
            Synthesis::Extrapolate => FrameOrigin::Extrapolated,
        };
        let frame = Frame::new(
            a.width,
            a.height,
            res.rgb_out.clone(),
            origin,
            0,
            now_qpc(),
        );

        Ok(GpuOutput {
            frame,
            gpu_ms,
            flow_fwd_ms,
            flow_bwd_ms,
            warp_ms,
            upload_ms,
            readback_ms,
            e2e_ms,
            timestamp_supported: use_ts,
        })
    }
}
