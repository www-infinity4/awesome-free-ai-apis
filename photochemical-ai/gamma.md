# gamma

* imported

Story: A binary code like 10011 physically dumps and replaces a number in memory by routing voltage through a decoder to turn on a sequence of electronic switches—called tri-state buffers and latches—timed to a master clock pulse.
Because you already have an electrical background, the easiest way to picture this is as a relay switchboard connected to a common copper highway (called a data bus). Every component in the computer—RAM, the arithmetic register, and the instruction decoder—is wired to this exact same bundle of parallel wires.

1. The Three Physical Parts Involved

To move a number from Memory into a Register using 10011, the hardware relies on three physical circuits:
• The Data Bus: A shared set of parallel wires (e.g., 5 or 8 wires wide) that carries high (5V = 1) and low (0V = 0) voltages between all parts of the machine. Only one component is allowed to put voltage onto the bus at any given instant, or the signals will collide and short out.
• Tri-State Buffers (Output Gates): Electronic switches placed between a component's output pins and the Data Bus. When a buffer's control pin is OFF, the component is physically disconnected from the bus (high-impedance state). When the control pin turns ON, the component's stored 1s and 0s flow onto the copper bus wires.
• Latches / Flip-Flops (Input Gates): Storage circuits inside a register that hold onto bits. They ignore whatever voltage is on the Data Bus until their "Load" (or "Write") control pin receives a pulse, at which point they snap shut and trap the current bus voltages inside themselves.

2. How 10011 Triggers the Exact Sequence

A single instruction like "dump the old number and load a new number from memory" actually takes multiple steps (clock ticks) to happen so signals don't crash into each other.
1. Decoding the Pattern (10011): The 5 wires carrying 10011 feed into a grid of AND and NOT gates. Specifically, wires 1, 4, and 5 go straight into a 5-input AND gate, while wires 2 and 3 pass through NOT inverters first (flipping their 0s to 1s). Because all five inputs to that specific AND gate are now 1, its single output wire goes HIGH (5V). Every other AND gate in the decoder stays LOW (0V).
2. Stepping Through the Sequence (Ring Counter / Microcode): That single HIGH wire from the decoder enables a step-sequencer driven by a square-wave clock pulse (like a 555 timer). Each tick of the clock energizes a different control line in strict order:
	• Clock Tick 1 (Dump / Clear): A pulse hits the Register's Clear pin, grounding its internal flip-flops so its old number is wiped to 00000.
	• Clock Tick 2 (Open Memory Output): A pulse hits Memory's Output Enable pin. Memory's tri-state buffers close their switches, dumping the stored binary number onto the shared Data Bus.
	• Clock Tick 3 (Trap in Register): While Memory is still holding that number on the bus, a pulse hits the Register's Load pin. The Register reads the voltages on the Data Bus and locks them into its flip-flops.
	• Clock Tick 4 (Disconnect): All control pins drop back to 0V, isolating the components so the bus is clear for the next instruction.

3. How to Build This on a Breadboard Yourself

You can wire up this exact physical mechanism on a breadboard using standard, inexpensive 74HC series logic chips—no microcontrollers or hidden software required:

Hardware Function	Standard Chip to Use	What It Does on Your Breadboard
Clock Pulse	NE555 Timer	Generates a slow, visible square wave (1 pulse per second) so you can watch LEDs step through the sequence.
Instruction Decoder	74HC04 (NOT) + 74HC08 (AND)	Reads your 5 DIP switches (10011) and turns on one dedicated control wire.
Step Sequencer	74HC161 Counter + 74HC138 Decoder	Breaks the instruction into sequential clock ticks (Tick 1, Tick 2, Tick 3) to control timing.
Register (Storage)	74HC173 (4-bit D-Type Register)	Has built-in Clear, Load, and Tri-State Output pins—literally designed for bus transfers.
Memory	74HC189 (64-bit RAM) or DIP Switches	Holds the number waiting to be dumped onto the bus when its Output Enable pin goes active.

3. How to Build This on a Breadboard YourselfExport to Sheets
If you want to start wiring this up, let me know if you'd like:
A pin-by-pin wiring diagram connecting a 74HC173 register, a 555 clock, and DIP switches on a breadboardHow to wire a 74HC283 binary adder chip to actually add two registers together on the busA parts list for building a minimal 4-bit breadboard ALU and bus system

