---
title: Joyeer
summary: A general-purpose programming language for the AI era.
---

AI writes the bulk of the code. Humans review, audit, and refine. Joyeer is
designed for **compile-time verifiability and explicit intent** — zero-cost
abstractions, value semantics, explicit ownership, and native code.

```joyeer
enum Role {
    Compiler(String),
    Tooling(String),
    BuildApp(String),
}

func pitch(role: consuming Role): String {
    return match role {
        .Compiler(area) => "Hack on Joyeer's \(area) compiler",
        .Tooling(tool)  => "Shape our build tool \(tool)",
        .BuildApp(app)  => "Build \(app) in Joyeer itself",
    }
}

func main() {
    let next: Role = .BuildApp("real-world apps")
    print(value: pitch(role: consume next))
}
```

## Featured Projects

- **[joyeer-lang/joyeer](https://github.com/joyeer-lang/joyeer)** — The Joyeer
  language, compiler, LLVM backend, standard library, and `fern` build tool.
- **[joyeer-lang/joyeer-remote-desktop](https://github.com/joyeer-lang/joyeer-remote-desktop)** —
  Native, low-latency macOS RDP server for Windows Remote Desktop
  (`mstsc.exe`), built in pure Joyeer.
- **[joyeer-lang/joyeer.net](https://github.com/joyeer-lang/joyeer.net)** —
  This website (specs, blog, and docs), served by pure Joyeer.

Read [Why Joyeer](/specs/00-preamble.md) · Browse the
[Language Specification](/specs/) · Open an
[Issue](https://github.com/joyeer-lang/joyeer/issues) on GitHub.
