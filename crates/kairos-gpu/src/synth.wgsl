// KAIROS v2 — GPU synthesis kernels (WGSL)
//
// Two entry points share one module and one parameter block:
//   * flow_main : reduced-resolution block matching (SAD) -> forward/backward flow
//   * warp_main : single fused pass = confidence gate + occlusion-aware warp +
//                 ghosting guard (nearest-frame fallback) + luma detail transfer
//
// All colour data stays in VRAM textures / storage buffers. Only the final
// RGBA8 texture is read back for quality metrics.

struct Params {
    // xy = full resolution
    size: vec2<f32>,
    // xy = flow-grid dimensions in blocks
    blocks: vec2<f32>,
    // x = block size, y = search radius, z = t, w = 0 interp / 1 extrap
    misc: vec4<f32>,
    // x = detail strength, y = confidence gate, z = max flow px, w = flow scale
    misc2: vec4<f32>,
};

@group(0) @binding(0) var tex_a: texture_2d<f32>;
@group(0) @binding(1) var tex_b: texture_2d<f32>;
@group(0) @binding(2) var<storage, read_write> flow_fwd: array<vec2<f32>>;
@group(0) @binding(3) var<uniform> params: Params;
@group(0) @binding(4) var<storage, read_write> flow_bwd: array<vec2<f32>>;
@group(0) @binding(5) var out_tex: texture_storage_2d<rgba8unorm, write>;
@group(0) @binding(6) var samp: sampler;

fn luma_of(c: vec3<f32>) -> f32 {
    return dot(c, vec3<f32>(0.299, 0.587, 0.114));
}

fn load_luma_a(ix: i32, iy: i32, w: i32, h: i32) -> f32 {
    let x = clamp(ix, 0, w - 1);
    let y = clamp(iy, 0, h - 1);
    return luma_of(textureLoad(tex_a, vec2<i32>(x, y), 0).rgb);
}

fn load_luma_b(ix: i32, iy: i32, w: i32, h: i32) -> f32 {
    let x = clamp(ix, 0, w - 1);
    let y = clamp(iy, 0, h - 1);
    return luma_of(textureLoad(tex_b, vec2<i32>(x, y), 0).rgb);
}

// One invocation per flow block. Writes the displacement (in reduced-grid
// pixels) that best maps this block of A onto B. The forward and backward
// passes reuse this entry point with swapped textures and destination buffers.
//
// A workgroup of 8x8 blocks cooperatively stages a (8*BLOCK + 2*RADIUS) square
// region of A and B luma into shared memory, so the exhaustive search does not
// re-fetch global memory for overlapping candidate windows.
const BLOCK: i32 = 4;
const RADIUS_MAX: i32 = 4;
const TILE: i32 = 8 * BLOCK + 2 * RADIUS_MAX;
const TILE_N: i32 = TILE * TILE;

var<workgroup> tile_a: array<f32, 1600>;
var<workgroup> tile_b: array<f32, 1600>;

@compute @workgroup_size(8, 8)
fn flow_main(
    @builtin(global_invocation_id) gid: vec3<u32>,
    @builtin(local_invocation_id) lid: vec3<u32>,
    @builtin(workgroup_id) wid: vec3<u32>,
) {
    let bw = u32(params.blocks.x);
    let bh = u32(params.blocks.y);
    let w = i32(params.size.x);
    let h = i32(params.size.y);
    let radius = i32(params.misc.y);
    let scale = params.misc2.w;

    let base_x = i32(wid.x) * 8 * BLOCK - RADIUS_MAX;
    let base_y = i32(wid.y) * 8 * BLOCK - RADIUS_MAX;
    let tid = i32(lid.y) * 8 + i32(lid.x);

    for (var i = tid; i < TILE_N; i = i + 64) {
        let tx = base_x + (i % TILE);
        let ty = base_y + (i / TILE);
        let fx = (f32(tx) + 0.5) / scale;
        let fy = (f32(ty) + 0.5) / scale;
        tile_a[i] = load_luma_a(i32(fx), i32(fy), w, h);
        tile_b[i] = load_luma_b(i32(fx), i32(fy), w, h);
    }
    workgroupBarrier();

    if (gid.x >= bw || gid.y >= bh) {
        return;
    }

    let lx = i32(lid.x) * BLOCK + RADIUS_MAX;
    let ly = i32(lid.y) * BLOCK + RADIUS_MAX;

    var best = 1.0e30;
    var bestd = vec2<i32>(0, 0);

    for (var dy = -radius; dy <= radius; dy = dy + 1) {
        for (var dx = -radius; dx <= radius; dx = dx + 1) {
            var sad = 0.0;
            for (var yy = 0; yy < BLOCK; yy = yy + 1) {
                for (var xx = 0; xx < BLOCK; xx = xx + 1) {
                    let ia = (ly + yy) * TILE + (lx + xx);
                    let ib = (ly + yy + dy) * TILE + (lx + xx + dx);
                    sad = sad + abs(tile_a[ia] - tile_b[ib]);
                }
            }
            if (sad < best) {
                best = sad;
                bestd = vec2<i32>(dx, dy);
            }
        }
    }

    flow_fwd[gid.y * bw + gid.x] = vec2<f32>(f32(bestd.x), f32(bestd.y));
}

fn sample_flow_fwd(fx: f32, fy: f32) -> vec2<f32> {
    let bw = params.blocks.x;
    let bh = params.blocks.y;
    let x = clamp(fx, 0.0, bw - 1.0);
    let y = clamp(fy, 0.0, bh - 1.0);
    let x0 = i32(floor(x));
    let y0 = i32(floor(y));
    let x1 = min(x0 + 1, i32(bw) - 1);
    let y1 = min(y0 + 1, i32(bh) - 1);
    let fxr = x - f32(x0);
    let fyr = y - f32(y0);
    let iw = u32(bw);
    let i00 = u32(y0) * iw + u32(x0);
    let i10 = u32(y0) * iw + u32(x1);
    let i01 = u32(y1) * iw + u32(x0);
    let i11 = u32(y1) * iw + u32(x1);
    let top = flow_fwd[i00] * (1.0 - fxr) + flow_fwd[i10] * fxr;
    let bot = flow_fwd[i01] * (1.0 - fxr) + flow_fwd[i11] * fxr;
    return top * (1.0 - fyr) + bot * fyr;
}

fn sample_flow_bwd(fx: f32, fy: f32) -> vec2<f32> {
    let bw = params.blocks.x;
    let bh = params.blocks.y;
    let x = clamp(fx, 0.0, bw - 1.0);
    let y = clamp(fy, 0.0, bh - 1.0);
    let x0 = i32(floor(x));
    let y0 = i32(floor(y));
    let x1 = min(x0 + 1, i32(bw) - 1);
    let y1 = min(y0 + 1, i32(bh) - 1);
    let fxr = x - f32(x0);
    let fyr = y - f32(y0);
    let iw = u32(bw);
    let i00 = u32(y0) * iw + u32(x0);
    let i10 = u32(y0) * iw + u32(x1);
    let i01 = u32(y1) * iw + u32(x0);
    let i11 = u32(y1) * iw + u32(x1);
    let top = flow_bwd[i00] * (1.0 - fxr) + flow_bwd[i10] * fxr;
    let bot = flow_bwd[i01] * (1.0 - fxr) + flow_bwd[i11] * fxr;
    return top * (1.0 - fyr) + bot * fyr;
}

fn sample_color_a(pos: vec2<f32>) -> vec3<f32> {
    let uv = (pos + vec2<f32>(0.5, 0.5)) / params.size;
    return textureSampleLevel(tex_a, samp, uv, 0.0).rgb;
}

fn sample_color_b(pos: vec2<f32>) -> vec3<f32> {
    let uv = (pos + vec2<f32>(0.5, 0.5)) / params.size;
    return textureSampleLevel(tex_b, samp, uv, 0.0).rgb;
}

fn highpass_a(pos: vec2<f32>) -> f32 {
    let c = luma_of(sample_color_a(pos));
    let l = luma_of(sample_color_a(pos + vec2<f32>(-1.0, 0.0)));
    let r = luma_of(sample_color_a(pos + vec2<f32>(1.0, 0.0)));
    let u = luma_of(sample_color_a(pos + vec2<f32>(0.0, -1.0)));
    let d = luma_of(sample_color_a(pos + vec2<f32>(0.0, 1.0)));
    return c - (c + l + r + u + d) * 0.2;
}

fn highpass_b(pos: vec2<f32>) -> f32 {
    let c = luma_of(sample_color_b(pos));
    let l = luma_of(sample_color_b(pos + vec2<f32>(-1.0, 0.0)));
    let r = luma_of(sample_color_b(pos + vec2<f32>(1.0, 0.0)));
    let u = luma_of(sample_color_b(pos + vec2<f32>(0.0, -1.0)));
    let d = luma_of(sample_color_b(pos + vec2<f32>(0.0, 1.0)));
    return c - (c + l + r + u + d) * 0.2;
}

// Single fused pass: warp + ghosting guard + detail transfer.
@compute @workgroup_size(8, 8)
fn warp_main(@builtin(global_invocation_id) gid: vec3<u32>) {
    let w = u32(params.size.x);
    let h = u32(params.size.y);
    if (gid.x >= w || gid.y >= h) {
        return;
    }
    let scale = params.misc2.w;
    let blk = params.misc.x;
    let t = params.misc.z;
    let mode = params.misc.w;
    let detail = params.misc2.x;
    let gate = params.misc2.y;
    let mag = params.misc2.z;

    let p = vec2<f32>(f32(gid.x), f32(gid.y));

    // Flow lives on the reduced block grid; interpolate and rescale to px.
    let fbx = (p.x * scale) / blk - 0.5;
    let fby = (p.y * scale) / blk - 0.5;
    let f_red = sample_flow_fwd(fbx, fby);
    var flow = f_red / scale;
    let fl = length(flow);
    if (fl > mag) {
        flow = flow * (mag / max(fl, 1.0e-6));
    }

    // Forward-backward consistency.
    let q = p + flow;
    let bbx = (q.x * scale) / blk - 0.5;
    let bby = (q.y * scale) / blk - 0.5;
    let b_red = sample_flow_bwd(bbx, bby);
    let bflow = b_red / scale;
    let err = length(flow + bflow);
    let conf = clamp(1.0 / (1.0 + err * err * 0.1), 0.0, 1.0);

    let use_nearest_a = (mode < 0.5) && (t < 0.5);
    let nearest = select(sample_color_b(p), sample_color_a(p), use_nearest_a);

    var out = nearest;
    if (conf >= gate) {
        if (mode < 0.5) {
            let pa = p - t * flow;
            let pb = p + (1.0 - t) * flow;
            let ca = sample_color_a(pa);
            let cb = sample_color_b(pb);
            out = mix(ca, cb, t);
            let hp = mix(highpass_a(pa), highpass_b(pb), t);
            out = out + vec3<f32>(detail * hp * conf);
        } else {
            let pb = p + (1.0 - t) * flow;
            out = sample_color_b(pb);
            let hp = highpass_b(pb);
            out = out + vec3<f32>(detail * hp * conf);
        }
    }

    let col = clamp(out, vec3<f32>(0.0), vec3<f32>(1.0));
    textureStore(out_tex, vec2<i32>(i32(gid.x), i32(gid.y)), vec4<f32>(col, 1.0));
}
