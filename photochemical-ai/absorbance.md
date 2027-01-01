# absorbance

* imported

Story: 

that occurs in a brain synapse.

Since I cannot execute or render complex real-time graphics like an AVSquantum visualizer directly, I will provide a **Python script using a simple library like `networkx` and a visual backend like `matplotlib`**. This script will model the **synaptic "ping"** and visually show nodes **"lighting up"** based on the signal transmission.

-----

## 💻 Python Script: Synaptic Vector Pinging Simulation

This script uses an **adjacency matrix** to represent the connection strengths (synaptic weights/vectors) between neurons. The "ping" is an event that causes the receiving node's state (color) to change.

### Prerequisites (Install these if you don't have them)

```bash
pip install networkx matplotlib
```

### The Python Code (`synapse_ping.py`)

```python
import networkx as nx
import matplotlib.pyplot as plt
import numpy as np
import time

# --- 1. System Setup ---
def setup_neural_network(num_nodes=10):
    """Initializes the network graph and synaptic weights."""
    G = nx.complete_graph(num_nodes)
    
    # Initialize the "membrane potential" for each node (0 = resting)
    # A threshold of 1.0 means it takes a certain amount of input to fire
    node_data = {
        i: {'potential': 0.0, 'threshold': 1.0, 'state': 'resting', 'color': 'gray'} 
        for i in G.nodes()
    }
    nx.set_node_attributes(G, node_data)
    
    # Initialize "synaptic weights" (vector strength) for all edges (connections)
    # The weight determines how much input a spike delivers
    weights = {
        (u, v): {'weight': np.random.uniform(0.1, 0.5)} 
        for u, v in G.edges()
    }
    nx.set_edge_attributes(G, weights)
    
    return G

# --- 2. The Neuromorphic Ping (Signal Generation) ---
def fire_spike(G, source_node):
    """Simulates a neuron firing and transmitting its signal."""
    
    # 1. Source Node Fires (Lights Up)
    print(f"--- Node {source_node} FIRES! (Ping Generated) ---")
    G.nodes[source_node]['color'] = 'yellow' # Visually show the source is active
    
    # 2. Transmit to Neighbors
    for target_node in G.neighbors(source_node):
        # The synaptic weight is the 'vector' or magnitude of the signal
        weight = G[source_node][target_node]['weight']
        
        # 3. Target Node Integrates (Updates Potential)
        G.nodes[target_node]['potential'] += weight
        
        print(f"  -> Signal transmitted to Node {target_node} with weight: {weight:.2f}")

# --- 3. Threshold Check (Synaptic Trigger) ---
def check_for_firing(G):
    """Checks all nodes to see if their potential reached the threshold."""
    newly_fired = []
    
    for i in G.nodes():
        node = G.nodes[i]
        
        # The state change: Potential > Threshold
        if node['potential'] >= node['threshold'] and node['state'] == 'resting':
            node['state'] = 'firing' # Change state
            node['color'] = 'red'    # Change color to show activity
            node['potential'] = 0.0  # Reset potential after firing (Integrate-and-Fire)
            newly_fired.append(i)
        
        # Also, decay the potential for nodes that aren't firing (Leaky aspect)
        elif node['state'] == 'resting' and node['potential'] > 0:
            node['potential'] *= 0.85 # Gentle decay
            
        # Reset firing nodes back to resting for the next step
        elif node['state'] == 'firing':
            node['state'] = 'resting'
            node['color'] = 'gray'
            
    return newly_fired

# --- 4. Visualizer Function ---
def draw_network(G, step):
    """Visualizes the network state using Matplotlib."""
    plt.figure(figsize=(8, 6))
    
    # Use spring layout for a brain-like appearance
    pos = nx.spring_layout(G, seed=42) 
    
    # Set colors and labels based on the current state
    node_colors = [G.nodes[i]['color'] for i in G.nodes()]
    node_labels = {i: f"{i}\nP={G.nodes[i]['potential']:.2f}" for i in G.nodes()}

    nx.draw(
        G, pos, 
        with_labels=True, 
        node_size=800, 
        node_color=node_colors,
        font_size=10, 
        font_color='black',
        labels=node_labels
    )
    plt.title(f"Synaptic Ping Simulation - Step {step}")
    plt.show(block=False)
    plt.pause(0.5) # Pause to visualize the state
    plt.close()

# --- 5. Simulation Loop ---
if __name__ == "__main__":
    G = setup_neural_network(num_nodes=8)
    
    # Start the "ping" from Node 0
    starting_node = 0
    draw_network(G, 0)
    
    steps = 1
    
    # Initial spike
    fire_spike(G, starting_node)
    draw_network(G, steps)
    steps += 1
    
    # Run the simulation for several steps to see propagation
    for _ in range(5):
        newly_fired = check_for_firing(G)
        
        if not newly_fired:
            print("--- No new nodes fired. System is at rest. ---")
            break
            
        # The newly fired nodes generate the next round of pings
        for node in newly_fired:
            fire_spike(G, node)
            
        draw_network(G, steps)
        steps += 1
        time.sleep(0.5)

    print("\nSimulation complete.")
```

-----

## 🧠 How the Script Models Synaptic Activity

1.  **Nodes and Vectors (Neurons and Synapses):**
      * Each node (circle) is a **neuron**.
      * Each edge (line) connecting nodes is a **synapse** with a **weight**, which acts as the **vector magnitude**.
2.  **Signal Generation (The Ping):**
      * The `fire_spike(G, source_node)` function is the signal generator. It sets the source node's color to `yellow`.
      * It then iterates through all connected neighbors, transmitting a signal equal to the synaptic weight (the vector).
3.  **Integration and Threshold:**
      * The receiving neuron adds the incoming weight to its `potential` (mimicking a neuron's **membrane potential**).
      * The `check_for_firing(G)` function checks if a node's potential has reached its defined `threshold`.
4.  **Synaptic Trigger (The Lighting Up):**
      * If the potential exceeds the threshold, the node is triggered (it **fires**).
      * It is visually shown by its color turning **red** (your "lit node").
      * This red node then immediately becomes the **source** for the next round of pings, propagating the signal through the network, similar to how an electrical signal travels between neurons.
      * Nodes slowly **decay** their potential (`node['potential'] *= 0.85`), modeling the **Leaky** aspect of biological neurons.
