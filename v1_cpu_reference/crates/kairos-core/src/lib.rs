//! KAIROS shared types and primitives.

pub mod config;
pub mod frame;
pub mod quality;
pub mod scene;
pub mod timing;

pub use config::{Config, Mode, Synthesis};
pub use frame::{Frame, FrameOrigin};
pub use scene::SyntheticScene;

/// Project identity constants shared across crates.
pub const PROJECT: &str = "KAIROS";
pub const VERSION: &str = env!("CARGO_PKG_VERSION");
pub const TAGLINE: &str = "Motion Synthesis at the Speed of Perception";
