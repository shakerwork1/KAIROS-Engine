//! MMCSS ("Multimedia Class Scheduler Service") registration for the synthesis
//! thread. Uses `AvSetMmThreadCharacteristicsW("Games")`, the same user-mode path
//! games use to request elevated scheduling priority.

#[cfg(windows)]
pub struct MmcssGuard {
    handle: windows_sys::Win32::Foundation::HANDLE,
}

#[cfg(windows)]
impl Drop for MmcssGuard {
    fn drop(&mut self) {
        unsafe {
            windows_sys::Win32::System::Threading::AvRevertMmThreadCharacteristics(self.handle);
        }
    }
}

#[cfg(windows)]
pub fn enter_game_mode() -> Option<MmcssGuard> {
    use windows_sys::Win32::System::Threading::AvSetMmThreadCharacteristicsW;

    let mut name: Vec<u16> = "Games\0".encode_utf16().collect();
    let mut task_index: u32 = 0;
    let handle = unsafe { AvSetMmThreadCharacteristicsW(name.as_mut_ptr(), &mut task_index) };
    if (handle as isize) == 0 {
        None
    } else {
        Some(MmcssGuard { handle })
    }
}

#[cfg(not(windows))]
pub struct MmcssGuard;

#[cfg(not(windows))]
pub fn enter_game_mode() -> Option<MmcssGuard> {
    None
}
