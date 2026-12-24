---
title: Building an RDP Server on macOS in Joyeer
date: 2026-12-24
author: Qing Xu
tags: [joyeer, rdp, macos]
summary: I wanted to type my Mac's address into Remote Desktop on Windows. That meant writing an RDP server, and eventually changing the Joyeer compiler.
---

# Building an RDP Server on macOS in Joyeer

![Windows Remote Desktop Connection (mstsc.exe) connecting to macOS via Joyeer Remote Desktop](/assets/windows-rdp-macos.gif)

I do most of my work on Windows. When I need to build or test something on macOS, I'd like to hit `Win+R`, type `mstsc`, and enter my Mac's address.

The catch is that macOS doesn't come with an RDP server.

I used a VNC viewer with macOS Screen Sharing for a while. It was fine for checking whether a build had finished. I noticed the lag when I had to scroll back through the build log to find the first error.

I already liked the Windows client, so I wrote [an RDP server for the Mac](https://github.com/joyeer-lang/joyeer-remote-desktop) in [Joyeer](https://github.com/joyeer-lang/joyeer). It runs in the Mac's menu bar. There's nothing to install on Windows.

[Download Joyeer Remote Desktop for macOS](https://github.com/joyeer-lang/joyeer-remote-desktop/releases)

## The mouse shouldn't have to wait for a video frame

Say you move the mouse across an empty desktop. If the Mac draws the pointer into the screen capture, that little movement has to make a round trip. Windows sends the mouse position to the Mac, the Mac draws the pointer, and you wait for the next frame to come back just to see where you're pointing.

I leave the pointer out of the capture. When its shape changes, say from an arrow to an I-beam, the server sends the new shape to `mstsc.exe`. Windows draws it locally. You still have to wait for the Mac to respond to a click, but you don't have to wait to see the pointer move.

Some VNC viewers can do that too. What I liked about RDP was that the client I already had could also play an H.264 stream from the Mac's hardware encoder. That's useful when a whole window's worth of text is scrolling.

Here's the path a frame takes. The Mac can pass the capture buffer straight to the encoder without copying the raw pixels on the CPU:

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
Windows mstsc.exe (H.264 decode)
```

## Getting rid of the Objective-C wrapper

The first version had a little C and Objective-C code between Joyeer and the Apple frameworks. One reason was that I could call the encoder from Joyeer, but I also needed the encoder to call me back.

VideoToolbox takes a C function pointer. When it's done encoding a frame, it calls that function on its own thread. I added `@c_callback()` to Joyeer so I could pass it a Joyeer function. Here's the start of [that callback](https://github.com/joyeer-lang/joyeer-remote-desktop/blob/main/hal/host_hal.joyeer):

```joyeer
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
    let keyframe = isKeyframeSample(sampleBuffer: sampleBuffer)
    let fmt = hostCmSampleFormatDesc(sample: sampleBuffer)
    let block = hostCmSampleDataBuffer(sample: sampleBuffer)
    if fmt == 0 || block == 0 { return }
    // ...
}
```

The rest of the callback pulls the compressed bytes out of `sampleBuffer` and puts them in the format the RDP client expects. By the time the session code sees a frame, it's already H.264.

## What happens if I close the Remote Desktop window?

The capture task hands frames to the [RDP session loop](https://github.com/joyeer-lang/joyeer-remote-desktop/blob/main/rdp/session/session.joyeer) through a channel. I gave it room for two events. If the network falls behind, I'd rather have the capture task wait than queue up a few seconds of desktop history.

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

`consume capSender` moves the sending end into the worker's input. If I try to send anything through `capSender` from the session loop after that, the compiler rejects it. The loop keeps the receiving end.

Suppose I disconnect while the worker is blocked on a full channel. The session loop won't read another frame. If it calls `join()` now, it'll wait for the worker to exit, and the worker will wait for the loop to make room.

That's why the first two lines here are in this order:

```joyeer
consume capReceiver.close()
let _produced = consume captureTask.join()
consume conn.close()
consume hostSession.close()
```

Closing the receiver wakes up the blocked sender. Its `send()` returns an error, the worker exits, and `join()` can return.

There's one more thread to account for: VideoToolbox can still call back into Joyeer. Here's the relevant part of `MacHostSession`:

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
    // ...
}
```

The field to watch is `foreignGuard`, even though `deinit()` never mentions it. Joyeer runs the body of `deinit()` before it destroys the fields. That gives the server time to stop capture and shut down the encoder while the callback is still registered with the Joyeer runtime. Only then does the guard release the callback slot.

## Trying it

**The server doesn't authenticate clients yet.** TLS encrypts the connection, but anyone who can reach the port can control the Mac. Use an isolated network you trust. Don't expose it to the internet.

On an Apple Silicon Mac, [build the menu bar app](https://github.com/joyeer-lang/joyeer-remote-desktop#macos-menu-bar-app) and grant it Screen Recording and Accessibility permissions. It listens on localhost by default. Stop the server, choose **Access → All Interfaces**, then start it again.

On Windows, hit `Win+R`, type `mstsc`, and enter the address from the Mac's menu bar.
