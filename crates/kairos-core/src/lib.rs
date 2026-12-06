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
/// Primary author / researcher attribution.
pub const AUTHOR: &str = "Shaker Ahmed Tawfiq Al-Aroury (???? ???? ????? ????????)";
pub const AFFILIATION: &str = "Undergraduate Researcher, B.Sc. in Data Science and Artificial Intelligence, Amman Arab University (????? ???? ???????), Amman, Jordan";
pub const PROJECT_NATURE: &str = "Applied Real-Time Systems & Computer Vision Research Preprint & Open-Source Rust Engine (MIT License)";
pub const TAGLINE: &str = "Motion Synthesis at the Speed of Perception";
