---
title: Building an RDP Server on macOS in Joyeer
date: 2026-12-24
author: Qing Xu
tags: [joyeer, rdp, macos]
summary: Why I got tired of VNC from Windows to macOS and wrote a native macOS RDP server for mstsc.exe in Joyeer.
---

# Building an RDP Server on macOS in Joyeer

![Windows Remote Desktop Connection (mstsc.exe) connecting to macOS via Joyeer Remote Desktop](/assets/windows-rdp-macos.gif)

My main machine is a Windows PC, and I keep a Mac around for macOS builds and testing. Every time I want to remote into the Mac from Windows, the experience is worse than it should be.

Windows already ships with `mstsc.exe`. It is fast, handles HiDPI properly, decodes H.264 on the GPU, and needs zero installation. On macOS, Apple's built-in Screen Sharing only speaks VNC.

I tried sticking with VNC for a while. It is fine for clicking a button or checking a terminal, but actually working inside it gets old fast. Scrolling a browser or dragging a window feels choppy because VNC sends bitmap updates instead of a real video stream. Moving the mouse has noticeable lag when the cursor is baked into the screen frames. Resizing the window usually gives you black bars or blurry scaling, and fighting `Ctrl` vs `Cmd` every time you copy and paste is annoying. Third-party remote apps exist, but I did not want another account, background daemon, or separate client on Windows when `mstsc.exe` is already there.

So I wrote [joyeer-remote-desktop](https://github.com/joyeer-lang/joyeer-remote-desktop), a macOS RDP server in [Joyeer](https://github.com/joyeer-lang/joyeer) that `mstsc.exe` can connect to directly.

## Why RDP works better than VNC here

With RDP (`[MS-RDPBCGR]` and `[MS-RDPEGFX]`), the hard parts are already supported by the built-in Windows client.

Instead of pushing bitmap tiles over TCP, the server streams hardware-encoded H.264 (`AVC420`) and `mstsc.exe` decodes it with D3D11 on Windows. The mouse cursor does not ride inside the video frames either. The server hides it from screen capture and sends `NSCursor` bitmaps over RDP's pointer channel (`CAPSTYPE_LARGE_POINTER`), so moving the mouse feels local. On macOS, `CGVirtualDisplay` lets the display resolution follow the client window instead of stretching a fixed screen. And since the server translates Windows XT scancodes before calling `CGEventPost`, I added a keymap option that maps `Ctrl` to `Cmd`, `Win` to `Ctrl`, and `Alt` to `Opt`.

## How it is built

The pipeline stays short and avoids copying raw pixels on the CPU:

```text
ScreenCaptureKit (IOSurface)
        |
        v
VideoToolbox (hardware H.264, no B-frames)
        |
        v
Joyeer RDP stack (MS-RDPBCGR / MS-RDPEGFX AVC420 / OpenSSL 3 TLS)
        |
        v
Windows mstsc.exe (hardware D3D11 decode)
```

On the Mac, `ScreenCaptureKit` passes GPU-backed `IOSurface` frames straight into `VideoToolbox`, and Joyeer only touches the compressed Annex-B packets and RDP control PDUs over OpenSSL 3 TLS.

At first I used small Objective-C and C glue files for the Apple frameworks, then kept adding what was missing to Joyeer until I could delete all of them. That ended up being the best side effect of building this, and it is also a good way to see what Joyeer can actually do in systems code.

### Calling macOS frameworks directly

Joyeer lets you describe C-layout structs with `@c_struct()` and export native C function pointers with `@c_callback()`. That means CoreGraphics types and VideoToolbox's asynchronous encode callback live directly in `.joyeer` files instead of a separate C wrapper:

```joyeer
@c_struct()
private struct CGPoint {
    let x: Double
    let y: Double
}

@c_callback()
private func onVtEncodeOutput(
    sessionPtr: Int,
    sourceFrameRefCon: Int,
    status: Int32,
    infoFlags: UInt32,
    sampleBuffer: Int
): Void {
    if sessionPtr == 0 || status != 0 || sampleBuffer == 0 { return }
    if !hostCmSampleDataIsReady(sample: sampleBuffer) { return }
    // Extract SPS/PPS + Annex-B H.264 bytes and queue for the RDP loop
}
```

Together with `@c_extern`, `@c_indirect()` (for Objective-C `objc_msgSend`), and `--link-framework`, the whole macOS HAL compiles straight to native ARM64 code with zero C or Objective-C source files.

### Deterministic cleanup without a GC

In a 60 fps streaming server, you do not want a garbage collector pausing the loop or leaving OS handles dangling when a client drops. In Joyeer, any `struct` with a `deinit()` is noncopyable and runs its cleanup deterministically when its owner goes out of scope:

```joyeer
public struct MacHostSession {
    private var handle: Int
    private let foreignGuard: HostForeignGuard

    deinit() {
        if self.handle > 0 {
            nativeHostDestroy(handle: self.handle)
            &self.handle = 0
        }
    }

    public borrowing func startCapture(): Result<Void, HostHalError> {
        let rc = nativeHostStartCapture(handle: self.handle)
        // ...
    }
}
```

Methods declare whether they borrow (`borrowing`), mutate (`mutating` / `inout` with `&`), or take ownership (`consuming` with `consume`). When an RDP session ends, `MacHostSession` tears down ScreenCaptureKit and VideoToolbox in order, right before `foreignGuard` releases its callback slot.

### Moving work across tasks with bounded channels

Screen capture and encoding run on a dedicated task connected to the RDP network loop through a bounded channel. Ownership transfer is explicit at the call site:

```joyeer
var capSender: ChannelSender<RdpCaptureEvent>
var capReceiver: ChannelReceiver<RdpCaptureEvent>
channel(capacity: 2, sender: &capSender, receiver: &capReceiver)

let captureTask = spawn(function: rdpCaptureWorker, input: consume RdpCaptureInput(
    control: control,
    output: consume capSender,
    syntheticOnly: options.syntheticOnly,
    maxFrames: options.maxFrames))
```

Once `capSender` is moved into `rdpCaptureWorker` with `consume`, the session loop cannot touch it anymore. The compiler enforces single ownership across threads, and the bounded capacity naturally applies backpressure if the network slows down.

Implementing `[MS-RDPEUDP]` also pushed us to add IPv4 UDP support to Joyeer's `System` standard library.

To make it usable day to day, it packages as a small macOS menu bar app written directly against AppKit from Joyeer. It checks Screen Recording and Accessibility permissions, lists your Mac's LAN IPs so you can copy one straight into `mstsc.exe`, and saves your bitrate, FPS, and keymap settings.

## Trying it

If you have an Apple Silicon Mac and a Windows PC on the same network, you can build it from [github.com/joyeer-lang/joyeer-remote-desktop](https://github.com/joyeer-lang/joyeer-remote-desktop), grant Screen Recording and Accessibility permissions, switch access from **This Mac Only** to **All Interfaces**, and connect from `mstsc.exe` using `<mac-ip>:3389`.

Traffic is encrypted with TLS, but client authentication is not implemented yet, so only run it on a trusted local network.
