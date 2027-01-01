# radical

* imported

Story: In the orbiton package (often misspelled as orbitrom—a lightweight, configuration-free Go terminal editor and IDE), o is the primary executable binary (orbiton is the package name, while o is the command you run in the terminal). The trailing tokens (o ← hx ← go ← hz ← hh) do not match any standard orbiton CLI flags, subcommands, or package filters. [1] (https://archlinux.org/packages/extra/x86_64/orbiton/), [2] (https://github.com/xyproto/orbiton), [3] (https://formulae.brew.sh/formula/orbiton), [4] (https://www.linuxlinks.com/orbiton-configuration-free-text-editor-ide/)

Key Details in the orbiton Package

• Primary binary (o): Launching o filename opens the terminal editor directly.
• Companion binaries: Depending on your distribution (such as Homebrew or Termux), the package also bundles obuild, osudo, and vs.
• Go-based architecture: Orbiton is written in Go (go is its build dependency), which aligns with go appearing in your chain, though hx, hz, and hh are not part of Orbiton's command structure. [1] (https://github.com/xyproto/orbiton), [2] (https://formulae.brew.sh/formula/orbiton), [3] (https://www.linuxlinks.com/orbiton-configuration-free-text-editor-ide/)
For full installation flags, keybindings, and bundled utilities, check the xyproto/orbiton GitHub repository. [1] (https://github.com/xyproto/orbiton)
If those tokens (hx, go, hz, hh) are part of a custom script, shell pipeline, or package query you're working on, let me know:
• What environment or tool generated that filter chain (e.g., Termux pkg, a custom indexer, or a shell script)
• What output you want from filtering the orbiton package
I can help write or debug the exact command.

