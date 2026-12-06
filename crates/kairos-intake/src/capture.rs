//! Safe, user-mode screen capture via GDI `BitBlt`.
//!
//! GDI capture runs entirely in Ring 3 using documented APIs and never touches a
//! game's process, memory, or rendering pipeline, so it cannot trip anti-cheat
//! protection. It is also a useful fallback when the zero-copy DXGI Desktop
//! Duplication path is unavailable (e.g. protected or exclusive-fullscreen
//! content). It does incur a GPU->CPU copy, which is exactly what the DXGI path
//! is designed to eliminate.

use anyhow::Result;

#[cfg(windows)]
pub struct ScreenGrabber {
    pub width: usize,
    pub height: usize,
}

#[cfg(windows)]
impl ScreenGrabber {
    pub fn new() -> Result<Self> {
        use windows_sys::Win32::UI::WindowsAndMessaging::{
            GetSystemMetrics, SM_CXSCREEN, SM_CYSCREEN,
        };
        let w = unsafe { GetSystemMetrics(SM_CXSCREEN) };
        let h = unsafe { GetSystemMetrics(SM_CYSCREEN) };
        if w <= 0 || h <= 0 {
            return Err(anyhow::anyhow!("screen metrics unavailable"));
        }
        Ok(Self {
            width: w as usize,
            height: h as usize,
        })
    }

    pub fn grab(&self) -> Result<kairos_core::Frame> {
        use windows_sys::Win32::Graphics::Gdi::{
            BitBlt, CreateCompatibleBitmap, CreateCompatibleDC, DeleteDC, DeleteObject, GetDC,
            GetDIBits, ReleaseDC, SelectObject, BITMAPINFO, BITMAPINFOHEADER, BI_RGB,
            DIB_RGB_COLORS, SRCCOPY,
        };

        let w = self.width as i32;
        let h = self.height as i32;

        unsafe {
            let screen = GetDC(0 as _);
            if (screen as isize) == 0 {
                return Err(anyhow::anyhow!("GetDC failed"));
            }
            let mem = CreateCompatibleDC(screen);
            if (mem as isize) == 0 {
                ReleaseDC(0 as _, screen);
                return Err(anyhow::anyhow!("CreateCompatibleDC failed"));
            }
            let bmp = CreateCompatibleBitmap(screen, w, h);
            if (bmp as isize) == 0 {
                DeleteDC(mem);
                ReleaseDC(0 as _, screen);
                return Err(anyhow::anyhow!("CreateCompatibleBitmap failed"));
            }
            let old = SelectObject(mem, bmp as _);
            let blt = BitBlt(mem, 0, 0, w, h, screen, 0, 0, SRCCOPY);

            let mut buf = vec![0u8; self.width * self.height * 4];
            let mut bmi: BITMAPINFO = std::mem::zeroed();
            bmi.bmiHeader.biSize = std::mem::size_of::<BITMAPINFOHEADER>() as u32;
            bmi.bmiHeader.biWidth = w;
            bmi.bmiHeader.biHeight = -h; // top-down
            bmi.bmiHeader.biPlanes = 1;
            bmi.bmiHeader.biBitCount = 32;
            bmi.bmiHeader.biCompression = BI_RGB;

            let lines = if blt != 0 {
                GetDIBits(
                    mem,
                    bmp,
                    0,
                    h as u32,
                    buf.as_mut_ptr() as *mut _,
                    &mut bmi,
                    DIB_RGB_COLORS,
                )
            } else {
                0
            };

            SelectObject(mem, old);
            DeleteObject(bmp as _);
            DeleteDC(mem);
            ReleaseDC(0 as _, screen);

            if lines == 0 {
                return Err(anyhow::anyhow!("BitBlt/GetDIBits failed"));
            }

            let mut rgb = vec![0u8; self.width * self.height * 3];
            for i in 0..self.width * self.height {
                let s = i * 4;
                let d = i * 3;
                rgb[d] = buf[s + 2]; // R
                rgb[d + 1] = buf[s + 1]; // G
                rgb[d + 2] = buf[s]; // B
            }

            Ok(kairos_core::Frame::new(
                self.width,
                self.height,
                rgb,
                kairos_core::FrameOrigin::Native,
                0,
                kairos_core::timing::now_qpc(),
            ))
        }
    }
}

#[cfg(not(windows))]
#[allow(dead_code)]
pub struct ScreenGrabber {
    pub width: usize,
    pub height: usize,
}

#[cfg(not(windows))]
impl ScreenGrabber {
    pub fn new() -> Result<Self> {
        Err(anyhow::anyhow!("screen capture is only implemented on Windows"))
    }

    pub fn grab(&self) -> Result<kairos_core::Frame> {
        Err(anyhow::anyhow!("screen capture is only implemented on Windows"))
    }
}
