// fm1audio: play the FM-1's USB audio through the Mac's current output device, without clicks.
//
//   fm1audio [input device name, default "FM-1"]
//
// The FM-1 and the Mac's output run on two clocks. Copying one to the other with a small buffer overruns and
// crackles (measured: sox --buffer 256 discarded data 29 times in 20 s). So this makes a private aggregate device of
// the two, the output its clock and the FM-1 drift-compensated by macOS, and copies its input to its output in the
// device's own IO callback.
// The output is always the system's default output device: when that changes (headphones, a Bluetooth speaker) the
// aggregate and the engine are built again on the new one. Runs until killed or until the FM-1 goes away; the
// aggregate is private to this process and goes with it.
import CoreAudio
import Foundation

setvbuf(stdout, nil, _IOLBF, 0)
let wanted = CommandLine.arguments.count > 1 ? CommandLine.arguments[1] : "FM-1"
let sys = AudioObjectID(kAudioObjectSystemObject)

func addr(_ sel: AudioObjectPropertySelector, _ scope: AudioObjectPropertyScope = kAudioObjectPropertyScopeGlobal) -> AudioObjectPropertyAddress {
    AudioObjectPropertyAddress(mSelector: sel, mScope: scope, mElement: kAudioObjectPropertyElementMain)
}
func cfString(_ id: AudioObjectID, _ sel: AudioObjectPropertySelector) -> String {
    var s: Unmanaged<CFString>?
    var a = addr(sel)
    var size = UInt32(MemoryLayout<Unmanaged<CFString>?>.size)
    guard AudioObjectGetPropertyData(id, &a, 0, nil, &size, &s) == noErr, let v = s else { return "" }
    return v.takeRetainedValue() as String
}
func name(_ id: AudioDeviceID) -> String { cfString(id, kAudioObjectPropertyName) }
func uid(_ id: AudioDeviceID) -> String { cfString(id, kAudioDevicePropertyDeviceUID) }
func devices() -> [AudioDeviceID] {
    var a = addr(kAudioHardwarePropertyDevices)
    var size: UInt32 = 0
    guard AudioObjectGetPropertyDataSize(sys, &a, 0, nil, &size) == noErr else { return [] }
    var ids = [AudioDeviceID](repeating: 0, count: Int(size) / MemoryLayout<AudioDeviceID>.size)
    guard AudioObjectGetPropertyData(sys, &a, 0, nil, &size, &ids) == noErr else { return [] }
    return ids
}
func channels(_ id: AudioDeviceID, _ scope: AudioObjectPropertyScope) -> Int {
    var a = addr(kAudioDevicePropertyStreamConfiguration, scope)
    var size: UInt32 = 0
    guard AudioObjectGetPropertyDataSize(id, &a, 0, nil, &size) == noErr, size > 0 else { return 0 }
    let p = UnsafeMutableRawPointer.allocate(byteCount: Int(size), alignment: 16)
    defer { p.deallocate() }
    guard AudioObjectGetPropertyData(id, &a, 0, nil, &size, p) == noErr else { return 0 }
    let list = UnsafeMutableAudioBufferListPointer(p.assumingMemoryBound(to: AudioBufferList.self))
    return list.reduce(0) { $0 + Int($1.mNumberChannels) }
}
func inputDevice() -> AudioDeviceID? {
    devices().first { name($0) == wanted && channels($0, kAudioDevicePropertyScopeInput) > 0 }
}
func defaultOutput() -> AudioDeviceID {
    var id = AudioDeviceID(0)
    var a = addr(kAudioHardwarePropertyDefaultOutputDevice)
    var size = UInt32(MemoryLayout<AudioDeviceID>.size)
    AudioObjectGetPropertyData(sys, &a, 0, nil, &size, &id)
    return id
}
func rate(_ id: AudioDeviceID) -> Float64 {
    var r = Float64(0)
    var a = addr(kAudioDevicePropertyNominalSampleRate)
    var size = UInt32(MemoryLayout<Float64>.size)
    AudioObjectGetPropertyData(id, &a, 0, nil, &size, &r)
    return r
}
func setRate(_ id: AudioDeviceID, _ r: Float64) {
    var v = r
    var a = addr(kAudioDevicePropertyNominalSampleRate)
    AudioObjectSetPropertyData(id, &a, 0, nil, UInt32(MemoryLayout<Float64>.size), &v)
}
func setBuffer(_ id: AudioDeviceID, _ frames: UInt32) {
    var v = frames
    var a = addr(kAudioDevicePropertyBufferFrameSize)
    AudioObjectSetPropertyData(id, &a, 0, nil, UInt32(MemoryLayout<UInt32>.size), &v)
}

var aggregate = AudioDeviceID(0)
var shownOut = AudioDeviceID(0)
var procID: AudioDeviceIOProcID?
var cycles: UInt64 = 0                                   // IO cycles run (the main thread watches it move)

func tearDown() {
    if aggregate != 0 {
        if let p = procID { AudioDeviceStop(aggregate, p); AudioDeviceDestroyIOProcID(aggregate, p) }
        procID = nil
        AudioHardwareDestroyAggregateDevice(aggregate)
        aggregate = 0
    }
}

// One device (the aggregate), one clock, one callback a cycle: the FM-1's input copied straight to the output.
// No engine, no second buffer between: nothing to overrun. Float32, each stream's channels interleaved.
func start() {
    tearDown()
    guard let fm = inputDevice() else { print("fm1audio: no input device named \(wanted): leaving"); exit(3) }
    let out = defaultOutput()
    shownOut = out
    guard out != 0, out != fm, channels(out, kAudioDevicePropertyScopeOutput) > 0 else {
        print("fm1audio: no usable output device; waiting"); return
    }
    let r = rate(out)
    if rate(fm) != r {                                    // the two of an aggregate run at one rate: the FM-1 has 44.1 and 48 kHz
        setRate(fm, r)
        Thread.sleep(forTimeInterval: 0.6)
    }
    if rate(fm) != r { print("fm1audio: \(wanted) cannot run at the output's \(Int(r)) Hz; waiting"); return }
    let desc: [String: Any] = [
        kAudioAggregateDeviceNameKey: "FM-1 through the Mac",
        kAudioAggregateDeviceUIDKey: "com.launchkeyfm1.through.\(getpid()).\(out)",
        kAudioAggregateDeviceIsPrivateKey: 1,
        kAudioAggregateDeviceIsStackedKey: 0,
        kAudioAggregateDeviceMainSubDeviceKey: uid(out),
        kAudioAggregateDeviceSubDeviceListKey: [
            [kAudioSubDeviceUIDKey: uid(fm), kAudioSubDeviceDriftCompensationKey: 1],   // first: its inputs come first
            [kAudioSubDeviceUIDKey: uid(out)]
        ]
    ]
    var agg = AudioDeviceID(0)
    let st = AudioHardwareCreateAggregateDevice(desc as CFDictionary, &agg)
    guard st == noErr, agg != 0 else { print("fm1audio: the aggregate device was not made (\(st))"); return }
    aggregate = agg
    Thread.sleep(forTimeInterval: 0.8)                    // (it takes a moment to come up)
    setBuffer(agg, 256)
    var p: AudioDeviceIOProcID?
    let ps = AudioDeviceCreateIOProcIDWithBlock(&p, agg, nil) { _, inData, _, outData, _ in
        let ins = UnsafeMutableAudioBufferListPointer(UnsafeMutablePointer(mutating: inData))
        let outs = UnsafeMutableAudioBufferListPointer(outData)
        for o in outs { if let d = o.mData { memset(d, 0, Int(o.mDataByteSize)) } }
        guard let i0 = ins.first, let src = i0.mData?.assumingMemoryBound(to: Float32.self), i0.mNumberChannels > 0 else { return }
        let ic = Int(i0.mNumberChannels), frames = Int(i0.mDataByteSize) / (4 * ic)
        for o in outs {                                   // every output stream gets the FM-1's left and right
            guard let dst = o.mData?.assumingMemoryBound(to: Float32.self), o.mNumberChannels > 0 else { continue }
            let oc = Int(o.mNumberChannels), n = min(frames, Int(o.mDataByteSize) / (4 * oc))
            for f in 0..<n {
                let l = src[f * ic], rr = ic > 1 ? src[f * ic + 1] : l
                dst[f * oc] = l
                if oc > 1 { dst[f * oc + 1] = rr }
            }
        }
        cycles &+= 1
    }
    guard ps == noErr, let pid = p else { print("fm1audio: no IO callback (\(ps))"); tearDown(); return }
    procID = pid
    let ss = AudioDeviceStart(agg, pid)
    guard ss == noErr else { print("fm1audio: the device did not start (\(ss))"); tearDown(); return }
    print("fm1audio: \(wanted) -> \(name(out)) at \(Int(r)) Hz, one clock (drift-compensated), 256-frame cycles")
}

var lastCycles: UInt64 = 0
var stalls = 0
Timer.scheduledTimer(withTimeInterval: 1.0, repeats: true) { _ in
    if inputDevice() == nil { print("fm1audio: \(wanted) is gone: leaving"); tearDown(); exit(0) }
    if defaultOutput() != shownOut { start(); return }                       // another output chosen: built again
    if cycles == lastCycles { stalls += 1; if stalls >= 2 { print("fm1audio: stalled, starting again"); stalls = 0; start() } } else { stalls = 0 }
    lastCycles = cycles
}
signal(SIGTERM) { _ in if aggregate != 0 { AudioHardwareDestroyAggregateDevice(aggregate) }; exit(0) }
signal(SIGINT) { _ in if aggregate != 0 { AudioHardwareDestroyAggregateDevice(aggregate) }; exit(0) }
start()
RunLoop.main.run()
