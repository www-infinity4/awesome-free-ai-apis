# ion

* imported

Story: A signal generator is an electronic test instrument or circuit that creates controlled, repeatable electrical waveforms—such as sine, square, triangle, pulse, and arbitrary waves—with adjustable frequency, amplitude, and DC offset.

Core Waveforms & What They Do

• Sine wave: A smooth, single-frequency oscillation used to test frequency response, filter behavior, audio paths, and amplifier distortion.
• Square wave: Rapidly switches between high and low voltage levels; ideal for testing digital logic timing, clock inputs, and switching speed.
• Pulse wave: Similar to a square wave, but lets you independently adjust pulse width (duty cycle) and rise/fall edges to simulate triggers or PWM control signals.
• Triangle & ramp (sawtooth) waves: Linear voltage rises and falls used to check amplifier linearity, threshold switching, and sweep timing.
• Arbitrary waveform (AWG): Lets you program custom, complex, or noisy wave shapes point-by-point from memory.

Main Controls & Parameters

• Frequency (Hz, kHz, MHz, GHz): How many cycles occur per second.
• Amplitude (\(V_{\text{pp}}\) or \(V_{\text{rms}}\)): The voltage height of the signal.
• DC Offset: Shifts the entire waveform up or down in voltage (for example, shifting a \(5\text{ V}_{\text{pp}}\) wave by +2.5 V so it stays between 0 V and +5 V instead of going negative).
• Duty Cycle (%): For pulse/square waves, the percentage of one period that the signal stays high.
• Modulation (AM, FM, PM, PWM): Varies the main carrier wave's amplitude, frequency, phase, or pulse width using a second modulating signal.

Common Types of Signal Generators


Type	Primary Output	Typical Use Case
Function Generator	Sine, square, triangle, pulse	General bench testing, audio, analog/digital hobby and lab circuits
Arbitrary Waveform Generator (AWG)	Custom mathematical or captured waveforms	Simulating sensor signals, serial protocols, and edge-case glitches
RF Signal Generator	High-frequency sine waves with modulation	Testing radios, antennas, receivers, and wireless transceivers
Oscillator IC / Module	Fixed or programmable clock/sine output (e.g., 555 timer, crystal oscillator, AD9833 DDS)	Embedded directly into custom circuits as a built-in signal source

Common Types of Signal GeneratorsExport to Sheets

Output Impedance Rule (50 Ω vs. High-Z)

Most bench generators have an internal 50 Ω output impedance. If the generator is set to "High-Z" mode while connected to a high-impedance oscilloscope input (1 MΩ), the voltage on screen matches the generator display. If connected to a 50 Ω load without changing the generator's load setting, the actual voltage delivered to the circuit drops to half of what is displayed due to voltage division.
If you'd like to dive deeper, let me know:
• Whether you are looking at a bench test instrument or building a generator circuit (e.g., DDS chip, crystal oscillator, or op-amp/timer circuit)
• Your target frequency range (audio, kHz, MHz, or RF) and waveform shape
Sponsored
High Frequency Signal Generators
Rohde & Schwarz offers signal generators with frequency ranges up to 67 GHz and modulation software for testing.
Rohde & Schwarz
https://www.rohde-schwarz.com
Signal Generators by R&S - Test Signals with Accuracy
Precise, reliable, versatile. Signal generators built for advanced RF & microwave testing.
RF Signal Generators
Analog Signal Generators
AI can make mistakes, so double-check responses. Conversations aren't shared with advertisers, and they don't control AI responses.

